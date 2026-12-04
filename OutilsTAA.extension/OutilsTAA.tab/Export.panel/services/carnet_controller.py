# -*- coding: utf-8 -*-
"""Façade métier préparant les données consommées par l'interface WPF."""


class CarnetController(object):
    """Orchestre découverte, création, résolution et publication des carnets."""

    def __init__(self, export_service, carnet_service, parameter_service,
                 repository=None, publication_service=None):
        self.export_service = export_service
        self.carnet_service = carnet_service
        self.parameter_service = parameter_service
        self.repository = repository
        self.publication_service = publication_service
        self.document = getattr(export_service, "document", None)

    def get_context(self):
        sheets = self.export_service.get_sheets()
        return {"sheets": sheets, "sheet_count": len(sheets),
                "parameters": self.parameter_service.get_sheet_parameter_names(sheets)}

    def get_parameter_preview(self, parameter_name):
        sheets = self.export_service.get_sheets()
        summary = self.parameter_service.get_parameter_summary(sheets, parameter_name)
        return {"parameter_name": parameter_name, "sheet_count": len(sheets),
                "values": summary, "carnet_count": len(summary),
                "assigned_sheet_count": sum(item["count"] for item in summary)}

    def create_from_parameter(self, parameter_name, name_template=None):
        return self.carnet_service.create_from_parameter(parameter_name, name_template)

    def preview_dynamic(self, parameter_name, parameter_value,
                        group_parameter=None):
        """Aperçu en mémoire, calculé avec la règle utilisée à la création.

        Ne lit ni ne modifie les dossiers du repository et n'écrit pas de JSON.
        """
        from publication_source import PublicationSource
        from publication_set import PublicationSet
        from dynamic_sheet_groups import resolve_dynamic
        source = PublicationSource(
            PublicationSource.DYNAMIC, parameter_name,
            parameter_value, group_parameter)
        sample = PublicationSet(
            "Aperçu", items=[], source=source, set_id="dynamic-preview",
            persistent=False, folder_id="default")
        direct, groups = resolve_dynamic(
            sample, self.export_service.get_sheets())
        return {
            "sheet_count": len(direct) + sum(len(g.items or []) for g in groups),
            "group_count": len(groups),
            "groups": [(group.name, len(group.items or [])) for group in groups],
        }

    def create_dynamic_persistent(self, name, parameter_name, parameter_value,
                                  group_parameter=None, parent_id='default'):
        import uuid
        from publication_source import PublicationSource
        from publication_set import PublicationSet
        if not name or not str(name).strip() or not parameter_name:
            raise ValueError('Nom et paramètre de sélection obligatoires.')
        source = PublicationSource(PublicationSource.DYNAMIC, parameter_name,
                                   parameter_value, group_parameter)
        obj = PublicationSet(str(name).strip(), items=[], source=source,
                             set_id=str(uuid.uuid4()), persistent=True,
                             folder_id=parent_id)
        # Vérifier la règle avant de créer le dossier en stockage.
        from dynamic_sheet_groups import resolve_dynamic
        resolve_dynamic(obj, self.export_service.get_sheets())
        return self.save_persistent(obj)

    def freeze_dynamic(self, publication_set):
        from dynamic_sheet_groups import resolve_dynamic
        direct, groups = resolve_dynamic(
            publication_set, self.export_service.get_sheets())
        return self.repository.freeze_dynamic(publication_set, direct, groups)

    def freeze_dynamic_group(self, selected_group):
        """Fige uniquement le groupe sélectionné, depuis l'état Revit courant."""
        from publication_source import PublicationSource
        from dynamic_sheet_groups import resolve_dynamic
        if not getattr(selected_group, "dynamic_virtual", False):
            raise ValueError("Sélectionnez un sous-dossier automatique.")
        parent_id = getattr(selected_group, "folder_id", None)
        parent = self.repository.get(parent_id) if self.repository else None
        if (parent is None or parent.source is None
                or parent.source.mode != PublicationSource.DYNAMIC):
            raise ValueError("Le dossier automatique parent a changé. Actualisez Export.")
        _, current_groups = resolve_dynamic(
            parent, self.export_service.get_sheets())
        current = next((group for group in current_groups
                        if str(group.id) == str(selected_group.id)), None)
        if current is None:
            raise ValueError(
                "Ce sous-dossier n'existe plus dans les feuilles Revit. Actualisez Export.")
        return self.repository.freeze_dynamic_group(parent.id, current)

    def unfreeze_dynamic_group(self, selected_group):
        """Rend un enfant figé à nouveau dynamique suivant son parent Revit."""
        from copy import copy
        from publication_source import PublicationSource
        from dynamic_sheet_groups import resolve_dynamic
        if (selected_group is None
                or not getattr(selected_group, "persistent", False)
                or getattr(selected_group, "dynamic_virtual", False)):
            raise ValueError("Sélectionnez un sous-dossier manuel précédemment figé.")
        group_id = str(getattr(selected_group, "id", "") or "")
        parent_id = getattr(selected_group, "folder_id", None)
        parent = self.repository.get(parent_id) if self.repository else None
        if (not group_id or parent is None or parent.source is None
                or parent.source.mode != PublicationSource.DYNAMIC
                or group_id not in parent.source.frozen_group_ids):
            raise ValueError(
                "Ce sous-dossier n'est plus figé sous un dossier automatique. "
                "Actualisez Export.")

        # Vérifie la lisibilité des paramètres Revit avant de remplacer
        # la copie manuelle ; ce contrôle ne modifie jamais le stockage.
        candidate = copy(parent)
        candidate.source = PublicationSource(
            PublicationSource.DYNAMIC, parent.source.parameter_name,
            parent.source.parameter_value, parent.source.group_parameter,
            [uid for uid in parent.source.frozen_group_ids
             if str(uid) != group_id])
        resolve_dynamic(candidate, self.export_service.get_sheets())
        return self.repository.unfreeze_dynamic_group(parent.id, group_id)

    def create_manual_persistent(self, name, items, output_directory=None,
                                 filename_template_id=None):
        publication_set = self.carnet_service.create_manual_persistent(
            name, items, output_directory, filename_template_id)
        return self.save_persistent(publication_set)

    def save_dynamic_group_settings(self, group, settings):
        if self.repository is None:
            raise RuntimeError("Le dépôt des carnets n'est pas configuré.")
        return self.repository.save_dynamic_group_settings(group, settings)

    def save_persistent(self, publication_set):
        if self.repository is None:
            raise RuntimeError("Le dépôt des carnets n'est pas configuré.")
        return self.repository.save(publication_set)

    def create_manual_temporary(self, name, items):
        return self.carnet_service.create_manual_temporary(name, items)

    def list_persistent(self):
        values = self.repository.list_all() if self.repository else []
        return self._refresh_sheet_metadata(values)

    def _refresh_sheet_metadata(self, publication_sets):
        """Actualise les libellés persistants depuis le document Revit courant.

        Le JSON conserve le snapshot historique, mais l'interface doit toujours
        afficher le numéro, le nom et l'ElementId courants de la feuille
        référencée par UniqueId. Cette étape ne réécrit rien sur disque.
        """
        values = list(publication_sets or [])
        sheets = self.export_service.get_sheets()
        current = {}
        for sheet in sheets or []:
            unique_id = getattr(sheet, "UniqueId", None)
            if unique_id:
                current[str(unique_id)] = sheet

        for publication_set in values:
            for item in getattr(publication_set, "items", []) or []:
                sheet = current.get(str(getattr(item, "unique_id", "") or ""))
                if sheet is None:
                    continue
                try:
                    item.sheet_id = sheet.Id.IntegerValue
                except Exception:
                    pass
                try:
                    item.sheet_number = sheet.SheetNumber
                except Exception:
                    pass
                try:
                    item.sheet_name = sheet.Name
                except Exception:
                    pass
        return values

    def list_folders(self):
        return self.repository.list_folders() if self.repository else []

    def save_folder(self, folder):
        if self.repository is None:
            raise RuntimeError("Le dépôt des carnets n'est pas configuré.")
        return self.repository.save_folder(folder)

    def delete_folder(self, folder_id):
        if self.repository is None:
            return False
        return self.repository.delete_folder(folder_id)

    def add_sheets_to_folder(self, items, folder_id):
        if self.repository is None:
            raise RuntimeError("Le dépôt de publication n’est pas configuré.")
        return self.repository.add_sheets_to_folder(items, folder_id)

    def move_sheets_into_folder(self, sheet_refs, folder_id):
        if not self.repository:
            return False
        return self.repository.move_sheets_into_folder(sheet_refs, folder_id)

    def move_persistent(self, set_id, folder_id, before_set_id=None):
        if self.repository is None:
            raise RuntimeError("Le dépôt des carnets n'est pas configuré.")
        return self.repository.move_set(set_id, folder_id, before_set_id)

    def move_persistent_many(self, set_ids, folder_id, before_set_id=None):
        if self.repository is None:
            raise RuntimeError("Le dépôt des carnets n'est pas configuré.")
        return self.repository.move_sets(set_ids, folder_id, before_set_id)

    def move_folders_many(self, folder_ids, parent_id=None, before_folder_id=None):
        if self.repository is None:
            raise RuntimeError("Le dépôt des dossiers n'est pas configuré.")
        return self.repository.move_folders(folder_ids, parent_id, before_folder_id)

    def move_tree_nodes(self, nodes, parent_id, before_node=None):
        """Déplace/reclasse dossiers d'organisation et dossiers de publication."""
        if self.repository is None:
            raise RuntimeError("Le dépôt des dossiers n'est pas configuré.")
        return self.repository.move_tree_nodes(nodes, parent_id, before_node)

    def resolve_persistent(self, publication_set):
        if self.repository is None:
            raise RuntimeError("Le dépôt des carnets n'est pas configuré.")
        sheets = self.export_service.get_sheets()
        return self.carnet_service.resolve_persistent_carnet(publication_set, sheets)

    def publish(self, publication_set, output_directory, export_pdf=True,
                export_dwg=False, pdf_combined=True, dwg_combined=False,
                dwg_setup_name=None, dwg_true_color=True, items=None, progress=None,
                dwg_merge_views=True):
        """Publie un carnet ; dwg_combined reste accepté mais n'est plus utilisé."""
        if self.publication_service is None:
            raise RuntimeError("Le service de publication n'est pas configuré.")
        from publication_progress import progress_kwargs
        return self.publication_service.publish(
            publication_set, output_directory, export_pdf=export_pdf,
            export_dwg=export_dwg, pdf_combined=pdf_combined,
            dwg_setup_name=dwg_setup_name,
            dwg_true_color=dwg_true_color, items=items,
            dwg_merge_views=dwg_merge_views, **progress_kwargs(progress))
