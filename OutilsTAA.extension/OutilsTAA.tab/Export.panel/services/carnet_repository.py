# -*- coding: utf-8 -*-
"""Persistance de l'arborescence Export, locale ou collaborative.

Le stockage historique conserve deux types internes :
- PublicationFolder : dossier d'organisation ;
- PublicationSet : dossier de publication contenant des mises en page.

L'interface présente désormais les deux comme des dossiers. Le champ tree_order
fournit un ordre commun entre les deux types pour retrouver un comportement proche
de l'Explorateur Windows sans casser les anciens JSON.
"""

import json
import os

from publication_item import PublicationItem
from publication_set import PublicationSet
from publication_source import PublicationSource
from publication_folder import PublicationFolder
from publication_settings import PublicationSettings


class CarnetRepository(object):
    """Enregistre l'arborescence Export dans un fichier JSON isolé par projet."""

    SCHEMA_VERSION = 8
    DEFAULT_FOLDER_ID = "default"
    DEFAULT_FOLDER_NAME = "Général"

    def __init__(self, storage_path=None, project_identity=None,
                 shared_storage=None):
        if not storage_path and shared_storage is None:
            raise ValueError("Le chemin de stockage est obligatoire.")

        self.shared_storage = shared_storage
        self.storage_path = (
            storage_path
            or getattr(shared_storage, "config_path", None)
        )
        self.project_identity = (
            project_identity
            or getattr(shared_storage, "project_identity", None)
        )
        self._shared_cache = None

        shared_identity = getattr(
            shared_storage,
            "project_identity",
            None,
        )
        if (
            shared_identity
            and self.project_identity
            and str(shared_identity).lower()
            != str(self.project_identity).lower()
        ):
            raise ValueError(
                "L'identité du repository et du stockage partagé diffèrent."
            )

    def _empty_data(self):
        return {
            "schema_version": self.SCHEMA_VERSION,
            "project_identity": self.project_identity,
            "folders": [{
                "id": self.DEFAULT_FOLDER_ID,
                "name": self.DEFAULT_FOLDER_NAME,
                "parent_id": None,
                "persistent": True,
                "sort_order": 0,
                "tree_order": 0,
            }],
            "sets": [],
        }

    @staticmethod
    def _same_parent(left, right):
        return str(left) == str(right)

    def _children(self, data, parent_id, excluded=None):
        excluded = set(excluded or [])
        result = []

        for value in data.get("folders", []):
            key = ("FOLDER", str(value.get("id")))
            if key in excluded:
                continue
            if self._same_parent(value.get("parent_id"), parent_id):
                result.append(("FOLDER", value))

        for value in data.get("sets", []):
            key = ("CARNET", str(value.get("id")))
            if key in excluded:
                continue
            if self._same_parent(
                    value.get("folder_id", self.DEFAULT_FOLDER_ID),
                    parent_id):
                result.append(("CARNET", value))

        return result

    @staticmethod
    def _legacy_sort_key(entry):
        kind, value = entry
        return (
            0 if kind == "FOLDER" else 1,
            value.get("sort_order", 0),
            str(value.get("name", "")),
        )

    @staticmethod
    def _tree_sort_key(entry):
        kind, value = entry
        order = value.get("tree_order")
        if order is None:
            order = 10 ** 9
        return (
            order,
            0 if kind == "FOLDER" else 1,
            value.get("sort_order", 0),
            str(value.get("name", "")),
        )

    def _assign_orders(self, entries):
        """Normalise ordre commun et ordres historiques par type."""
        ordered = list(entries or [])
        ordered.sort(key=self._tree_sort_key)

        folder_index = 0
        set_index = 0
        for index, entry in enumerate(ordered):
            kind, value = entry
            value["tree_order"] = index
            if kind == "FOLDER":
                value["sort_order"] = folder_index
                folder_index += 1
            else:
                value["sort_order"] = set_index
                set_index += 1
        return ordered

    def _normalize_tree_order(self, data):
        """Migre sans perte l'ancien ordre dossiers puis carnets vers schema 7."""
        folders = data.get("folders", [])
        sets = data.get("sets", [])

        parent_ids = set([None])
        for folder in folders:
            parent_ids.add(folder.get("id"))
            parent_ids.add(folder.get("parent_id"))
        for value in sets:
            # Un dossier de publication peut désormais être parent lui-même.
            parent_ids.add(value.get("id"))
            parent_ids.add(
                value.get("folder_id", self.DEFAULT_FOLDER_ID)
            )

        for parent_id in parent_ids:
            entries = self._children(data, parent_id)
            if not entries:
                continue

            if not any(
                    entry[1].get("tree_order") is not None
                    for entry in entries):
                # Migration : reproduire exactement l'affichage historique,
                # c.-à-d. sous-dossiers d'abord puis dossiers de publication.
                entries.sort(key=self._legacy_sort_key)
                for index, entry in enumerate(entries):
                    entry[1]["tree_order"] = index

            self._assign_orders(entries)

        return data

    def _ensure_structure(self, data):
        if (
            self.project_identity
            and data.get("project_identity") != self.project_identity
        ):
            raise ValueError(
                "Le stockage Export ne correspond pas au projet Revit courant."
            )

        if "folders" not in data:
            data["folders"] = []
        if "sets" not in data:
            data["sets"] = []

        if not data["folders"]:
            data["folders"].append({
                "id": self.DEFAULT_FOLDER_ID,
                "name": self.DEFAULT_FOLDER_NAME,
                "parent_id": None,
                "persistent": True,
                "sort_order": 0,
                "tree_order": 0,
            })

        if not any(
                str(value.get("id")) == self.DEFAULT_FOLDER_ID
                for value in data["folders"]):
            data["folders"].insert(0, {
                "id": self.DEFAULT_FOLDER_ID,
                "name": self.DEFAULT_FOLDER_NAME,
                "parent_id": None,
                "persistent": True,
                "sort_order": 0,
                "tree_order": 0,
            })

        for index, value in enumerate(data.get("folders", [])):
            value.setdefault("sort_order", index)
            value.setdefault("tree_order", None)

        for index, value in enumerate(data.get("sets", [])):
            value.setdefault("folder_id", self.DEFAULT_FOLDER_ID)
            value.setdefault("sort_order", index)
            value.setdefault("tree_order", None)

        self._normalize_tree_order(data)
        data["schema_version"] = self.SCHEMA_VERSION
        return data

    def list_all(self):
        values = self._read().get("sets", [])
        values = sorted(
            values,
            key=lambda value: (
                str(value.get("folder_id", self.DEFAULT_FOLDER_ID)),
                value.get("tree_order", value.get("sort_order", 0)),
            ),
        )
        return [self._from_dict(value) for value in values]

    def list_folders(self):
        values = self._read().get("folders", [])
        values = sorted(
            values,
            key=lambda value: (
                str(value.get("parent_id") or ""),
                value.get("tree_order", value.get("sort_order", 0)),
            ),
        )
        return [self._folder_from_dict(value) for value in values]

    def get(self, set_id):
        if not set_id:
            return None
        for publication_set in self.list_all():
            if publication_set.id == set_id:
                return publication_set
        return None

    def _append_tree_order(self, data, parent_id):
        entries = self._children(data, parent_id)
        if not entries:
            return 0
        return max(
            entry[1].get("tree_order", 0)
            for entry in entries
        ) + 1

    def save(self, publication_set):
        if publication_set is None or not publication_set.id:
            raise ValueError(
                "Le dossier de publication doit posséder un identifiant."
            )

        publication_set.persistent = True
        if publication_set.source is None:
            publication_set.source = PublicationSource(
                PublicationSource.MANUAL
            )
        if not publication_set.folder_id:
            publication_set.folder_id = self.DEFAULT_FOLDER_ID
        if publication_set.publication_settings is None:
            publication_set.publication_settings = PublicationSettings(
                output_directory=publication_set.output_directory
            )

        def mutation(data):
            sets = data.get("sets", [])
            existing_index = None
            existing = None

            for index, value in enumerate(sets):
                if str(value.get("id")) == str(publication_set.id):
                    existing_index = index
                    existing = value
                    break

            if getattr(publication_set, "tree_order", None) is None:
                if existing is not None:
                    publication_set.tree_order = existing.get("tree_order")
                else:
                    publication_set.tree_order = self._append_tree_order(
                        data,
                        publication_set.folder_id,
                    )

            if getattr(publication_set, "sort_order", None) is None:
                publication_set.sort_order = 0

            serialized = self._to_dict(publication_set)
            if existing_index is not None:
                sets[existing_index] = serialized
            else:
                sets.append(serialized)

            data["sets"] = sets
            self._normalize_tree_order(data)
            return True, publication_set

        return self._mutate(mutation)

    def save_dynamic_group_settings(self, group, settings):
        """Enregistre seulement les surcharges du groupe, jamais ses feuilles."""
        from dynamic_sheet_groups import group_identifier
        if not getattr(group, "dynamic_virtual", False):
            raise ValueError("Le sous-dossier sélectionné n'est pas automatique.")
        parent_id = str(group.folder_id)
        group_id = group_identifier(parent_id, group.dynamic_group_key)
        if str(group.id) != group_id:
            raise ValueError("Identifiant de sous-dossier automatique incohérent.")
        overrides = dict((field, getattr(settings, field))
                         for field in PublicationSettings.ACTIVE_FIELDS
                         if getattr(settings, field) is not None)

        def mutation(data):
            sets = data.get("sets", [])
            parent = next((item for item in sets
                           if str(item.get("id")) == parent_id), None)
            source = (parent or {}).get("source") or {}
            if (source.get("mode") != PublicationSource.DYNAMIC
                    or not source.get("group_parameter")):
                raise ValueError("Le dossier parent a changé. Actualisez Export.")
            if (group_id in (source.get("frozen_group_ids") or [])
                    or any(str(item.get("id")) == group_id for item in sets)):
                raise ValueError("Ce sous-dossier a été figé. Actualisez Export.")
            values = dict(source.get("group_settings") or {})
            previous = values.get(group_id)
            if overrides:
                values[group_id] = overrides
            else:
                values.pop(group_id, None)
            source["group_settings"] = values
            return previous != (overrides or None), values

        return self._mutate(mutation)

    def unfreeze_dynamic_group(self, parent_id, group_id):
        """Réactive un seul groupe figé : retrait de la copie manuelle et
        de son exclusion en une seule mutation du JSON collaboratif.

        Les autres groupes et la règle du dossier parent restent inchangés.
        Les descendants sont interdits pour éviter toute perte en cascade.
        """
        parent_id = str(parent_id)
        group_id = str(group_id)
        if not parent_id or not group_id:
            raise ValueError("Identifiant de sous-dossier manquant.")

        def mutation(data):
            sets = data.get("sets", [])
            parent = next((item for item in sets
                           if str(item.get("id")) == parent_id), None)
            if parent is None:
                raise ValueError("Dossier automatique parent introuvable.")
            source = parent.get("source") or {}
            if (source.get("mode") != PublicationSource.DYNAMIC
                    or not source.get("group_parameter")):
                raise ValueError("Le dossier parent n'est plus automatique.")
            frozen_ids = [str(value) for value in
                          (source.get("frozen_group_ids") or [])]
            if group_id not in frozen_ids:
                raise ValueError("Ce sous-dossier n'est plus figé. Actualisez Export.")
            group = next((item for item in sets
                          if str(item.get("id")) == group_id), None)
            if (group is None
                    or str(group.get("folder_id")) != parent_id
                    or (group.get("source") or {}).get("mode")
                    != PublicationSource.MANUAL):
                raise ValueError("Le sous-dossier figé a changé. Actualisez Export.")
            if any(str(item.get("parent_id")) == group_id
                   for item in data.get("folders", [])):
                raise ValueError(
                    "Ce sous-dossier contient des dossiers enfants. "
                    "Déplacez-les avant de le rendre automatique.")
            if any(str(item.get("folder_id")) == group_id
                   for item in sets if str(item.get("id")) != group_id):
                raise ValueError(
                    "Ce sous-dossier contient des sous-dossiers. "
                    "Déplacez-les avant de le rendre automatique.")

            # Suppression et réactivation indissociables : aucun doublon
            # ni modification accidentelle d'un autre dossier manuel.
            data["sets"] = [item for item in sets
                            if str(item.get("id")) != group_id]
            source["frozen_group_ids"] = [
                value for value in frozen_ids if value != group_id]
            # Le retour automatique abandonne les réglages du dossier manuel.
            (source.get("group_settings") or {}).pop(group_id, None)
            self._normalize_tree_order(data)
            return True, True

        return self._mutate(mutation)

    def freeze_dynamic_group(self, parent_id, group):
        """Fige un seul sous-dossier, sans désactiver son parent automatique.

        Mutation atomique du JSON (verrou/révision en mode collaboratif) :
        mémorise l'exclusion ET le snapshot manuel dans la même écriture.
        """
        from dynamic_sheet_groups import group_identifier
        if (group is None or not getattr(group, "dynamic_virtual", False)
                or not getattr(group, "id", None)):
            raise ValueError("Le sous-dossier sélectionné n'est pas automatique.")
        if str(group.folder_id) != str(parent_id):
            raise ValueError("Ce sous-dossier n'appartient pas au dossier choisi.")
        group_key = getattr(group, "dynamic_group_key", None)
        expected_id = group_identifier(parent_id, group_key)
        if str(group.id) != expected_id:
            raise ValueError("Identifiant de sous-dossier automatique incohérent.")

        def mutation(data):
            sets = data.get("sets", [])
            root = next((item for item in sets
                         if str(item.get("id")) == str(parent_id)), None)
            if root is None:
                raise ValueError("Dossier automatique parent introuvable.")
            source = root.get("source") or {}
            if (source.get("mode") != PublicationSource.DYNAMIC
                    or not source.get("group_parameter")):
                raise ValueError("Le dossier parent n'est plus un regroupement automatique.")
            if any(str(item.get("id")) == expected_id for item in sets):
                raise ValueError("Sous-dossier déjà figé : actualisez Export.")
            frozen = list(source.get("frozen_group_ids") or [])
            if expected_id in frozen:
                raise ValueError("Sous-dossier déjà figé : actualisez Export.")

            # Une seule écriture : jamais de règle modifiée sans snapshot.
            group.persistent = True
            snapshot = self._to_dict(group)
            frozen.append(expected_id)
            source["frozen_group_ids"] = frozen
            # Les réglages locaux sont désormais portés par le snapshot manuel.
            (source.get("group_settings") or {}).pop(expected_id, None)
            root["source"] = source
            sets.append(snapshot)
            self._normalize_tree_order(data)
            return True, True

        return self._mutate(mutation)

    def freeze_dynamic(self, publication_set, direct_items, group_sets):
        """Fige atomiquement un dossier dynamique et ses groupes virtuels.

        Les sous-dossiers existants non générés restent intacts. En stockage
        collaboratif, toutes les écritures passent par le verrou de _mutate.
        """
        if publication_set is None or not publication_set.id:
            raise ValueError("Dossier automatique manquant.")
        from publication_source import PublicationSource
        group_sets = list(group_sets or [])
        direct_items = list(direct_items or [])
        def item_dict(item):
            return {
                "unique_id": item.unique_id, "sheet_id": item.sheet_id,
                "item_type": item.item_type,
                "sheet_number": item.sheet_number, "sheet_name": item.sheet_name,
                "parameter_value": item.parameter_value,
            }
        def mutation(data):
            root = next((entry for entry in data.get("sets", [])
                         if str(entry.get("id")) == str(publication_set.id)), None)
            if root is None:
                raise ValueError("Dossier dynamique introuvable.")
            if (root.get("source") or {}).get("mode") != PublicationSource.DYNAMIC:
                raise ValueError("Ce dossier n'est plus automatique. Actualisez Export.")
            ids = set(str(entry.get("id")) for entry in data["sets"])
            for group in group_sets:
                if str(group.id) in ids:
                    raise ValueError("Identifiant de sous-dossier déjà utilisé.")
            root["source"] = {"mode": PublicationSource.MANUAL,
                              "parameter_name": None, "parameter_value": None,
                              "group_parameter": None}
            root["items"] = [item_dict(item) for item in direct_items]
            for group in group_sets:
                group.persistent = True
                data["sets"].append(self._to_dict(group))
            self._normalize_tree_order(data)
            return True, True
        return self._mutate(mutation)

    def save_folder(self, folder):
        if folder is None or not folder.id:
            raise ValueError("Le dossier doit posséder un identifiant.")

        folder.persistent = True

        def mutation(data):
            folders = data.get("folders", [])
            existing_index = None
            existing = None

            for index, value in enumerate(folders):
                if str(value.get("id")) == str(folder.id):
                    existing_index = index
                    existing = value
                    break

            if getattr(folder, "tree_order", None) is None:
                if existing is not None:
                    folder.tree_order = existing.get("tree_order")
                else:
                    folder.tree_order = self._append_tree_order(
                        data,
                        folder.parent_id,
                    )

            serialized = self._folder_to_dict(folder)
            if existing_index is not None:
                folders[existing_index] = serialized
            else:
                folders.append(serialized)

            data["folders"] = folders
            self._normalize_tree_order(data)
            return True, folder

        return self._mutate(mutation)

    def _record(self, data, kind, item_id):
        item_id = str(item_id)
        values = (
            data.get("folders", [])
            if kind == "FOLDER"
            else data.get("sets", [])
        )
        for value in values:
            if str(value.get("id")) == item_id:
                return value
        return None

    def move_tree_nodes(self, nodes, parent_id, before_node=None):
        """Déplace/reclasse des dossiers de types internes différents."""
        nodes = list(nodes or [])
        if not nodes:
            return False

        def mutation(data):
            folders = data.get("folders", [])
            sets = data.get("sets", [])
            container_map = {}
            container_kind = {}

            for value in folders:
                key = str(value.get("id"))
                container_map[key] = value
                container_kind[key] = "FOLDER"

            for value in sets:
                key = str(value.get("id"))
                container_map[key] = value
                container_kind[key] = "CARNET"

            if (
                parent_id is not None
                and str(parent_id) not in container_map
            ):
                return False, False

            normalized = []
            seen = set()
            for kind, item_id in nodes:
                kind = str(kind)
                item_id = str(item_id)
                if kind not in ("FOLDER", "CARNET"):
                    return False, False

                key = (kind, item_id)
                if key in seen:
                    continue
                seen.add(key)

                value = self._record(data, kind, item_id)
                if value is None:
                    return False, False
                if (
                    kind == "FOLDER"
                    and item_id == self.DEFAULT_FOLDER_ID
                ):
                    return False, False
                normalized.append((kind, value))

            if not normalized:
                return False, False

            moving_keys = set(
                (kind, str(value.get("id")))
                for kind, value in normalized
            )

            if before_node is not None:
                before_key = (
                    str(before_node[0]),
                    str(before_node[1]),
                )
                if before_key in moving_keys:
                    return False, False
            else:
                before_key = None

            if any(kind == "CARNET" for kind, value in normalized):
                if parent_id is None:
                    return False, False

            for kind, value in normalized:
                source_id = str(value.get("id"))
                current = (
                    str(parent_id)
                    if parent_id is not None
                    else None
                )
                visited = set()

                while current is not None and current not in visited:
                    if current == source_id:
                        return False, False
                    visited.add(current)
                    parent = container_map.get(current)
                    if parent is None:
                        current = None
                        continue

                    parent_kind = container_kind.get(current)
                    parent_id_value = (
                        parent.get("parent_id")
                        if parent_kind == "FOLDER"
                        else parent.get(
                            "folder_id",
                            self.DEFAULT_FOLDER_ID,
                        )
                    )
                    current = (
                        str(parent_id_value)
                        if parent_id_value is not None
                        else None
                    )

            source_parents = set()
            for kind, value in normalized:
                if kind == "FOLDER":
                    source_parents.add(value.get("parent_id"))
                    value["parent_id"] = parent_id
                else:
                    source_parents.add(
                        value.get(
                            "folder_id",
                            self.DEFAULT_FOLDER_ID,
                        )
                    )
                    value["folder_id"] = parent_id

            destination = self._children(
                data,
                parent_id,
                excluded=moving_keys,
            )
            destination.sort(key=self._tree_sort_key)

            insert_at = len(destination)
            if before_key is not None:
                for index, entry in enumerate(destination):
                    key = (
                        entry[0],
                        str(entry[1].get("id")),
                    )
                    if key == before_key:
                        insert_at = index
                        break
                else:
                    return False, False

            destination[insert_at:insert_at] = normalized

            for index, entry in enumerate(destination):
                entry[1]["tree_order"] = index
            self._assign_orders(destination)

            source_parents.add(parent_id)
            for source_parent in source_parents:
                if self._same_parent(source_parent, parent_id):
                    continue
                self._assign_orders(
                    self._children(data, source_parent)
                )

            return True, True

        return self._mutate(mutation)

        self._write(data)
        return True

    def add_sheets_to_folder(self, items, folder_id):
        """Ajoute sans déplacer les feuilles sources ; une écriture atomique.

        Un dossier d'organisation non racine est promu en dossier publiable,
        avec son ID, sa place dans l'arbre et ses réglages conservés.
        Retourne (nombre_ajoute, nombre_ignore).
        """
        items = list(items or [])
        if not items:
            return (0, 0)
        data = self._ensure_structure(self._read())
        target = next((value for value in data["sets"]
                       if str(value.get("id")) == str(folder_id)), None)
        if target is None:
            folder = next((value for value in data["folders"]
                           if str(value.get("id")) == str(folder_id)), None)
            if folder is None:
                raise ValueError("Selectionnez un dossier de publication valide.")
            if str(folder_id) == self.DEFAULT_FOLDER_ID:
                # Le dossier racine est un identifiant valide mais ne peut pas
                # recevoir de mises en page directement : message distinct
                # pour ne pas laisser croire que la cible est inconnue.
                raise ValueError(
                    "Le dossier racine « {0} » ne peut pas recevoir de mises en "
                    "page ; choisissez un sous-dossier.".format(
                        self.DEFAULT_FOLDER_NAME
                    )
                )
            target = {
                "id": folder["id"],
                "name": folder.get("name", ""),
                "persistent": True,
                "folder_id": folder.get("parent_id"),
                "sort_order": folder.get("sort_order", 0),
                "tree_order": folder.get("tree_order"),
                "output_directory": None,
                "filename_template_id": None,
                "publication_settings": folder.get("publication_settings"),
                "source": {"mode": PublicationSource.MANUAL,
                           "parameter_name": None, "parameter_value": None},
                "items": [],
            }
            data["folders"] = [
                value for value in data["folders"]
                if str(value.get("id")) != str(folder_id)
            ]
            data["sets"].append(target)

        if (target.get("source") or {}).get("mode") == PublicationSource.DYNAMIC:
            raise ValueError("Ce dossier est automatique : rendez-le manuel pour modifier ses feuilles.")

        existing = set(str(value.get("unique_id"))
                       for value in target.get("items", []))
        added = 0
        for item in items:
            # Contrat d'entrée : des PublicationItem complets, comme pour
            # `_to_dict`. Un item vide ou sans identifiant est ignoré, pas ajouté.
            if item is None:
                continue
            uid = str(item.unique_id or "")
            if not uid or uid in existing:
                continue
            target["items"].append({
                "unique_id": item.unique_id,
                "sheet_id": item.sheet_id,
                "item_type": item.item_type,
                "sheet_number": item.sheet_number,
                "sheet_name": item.sheet_name,
                "parameter_value": item.parameter_value,
            })
            existing.add(uid)
            added += 1
        if added:
            self._normalize_tree_order(data)
            self._write(data)
        return (added, len(items) - added)

    def move_sheets_into_folder(self, sheet_refs, folder_id):
        """Déplace des feuilles dans un dossier avec promotion atomique."""
        refs = [
            (str(sid), str(uid))
            for sid, uid in (sheet_refs or [])
        ]
        if not refs or len(refs) != len(set(refs)):
            return False

        def mutation(data):
            folder = next((
                value
                for value in data["folders"]
                if str(value.get("id")) == str(folder_id)
            ), None)
            if folder is None:
                return False, False
            if str(folder_id) == self.DEFAULT_FOLDER_ID:
                return False, False

            sources = dict(
                (str(value.get("id")), value)
                for value in data["sets"]
            )
            moved = []

            for sid, uid in refs:
                source = sources.get(sid)
                if source is None:
                    return False, False
                item = next((
                    value
                    for value in source.get("items", [])
                    if str(value.get("unique_id")) == uid
                ), None)
                if item is None:
                    return False, False
                moved.append(item)

            promoted = {
                "id": folder["id"],
                "name": folder.get("name", ""),
                "persistent": True,
                "folder_id": folder.get("parent_id"),
                "sort_order": folder.get("sort_order", 0),
                "tree_order": folder.get("tree_order"),
                "output_directory": None,
                "filename_template_id": None,
                "publication_settings": folder.get(
                    "publication_settings"
                ),
                "source": {
                    "mode": PublicationSource.MANUAL,
                    "parameter_name": None,
                    "parameter_value": None,
                },
                "items": list(moved),
            }

            removals = {}
            for sid, uid in refs:
                removals.setdefault(sid, set()).add(uid)

            for sid, removed in removals.items():
                source = sources[sid]
                source["items"] = [
                    value
                    for value in source.get("items", [])
                    if str(value.get("unique_id")) not in removed
                ]

            data["folders"] = [
                value
                for value in data["folders"]
                if str(value.get("id")) != str(folder_id)
            ]
            data["sets"].append(promoted)
            self._normalize_tree_order(data)
            return True, True

        return self._mutate(mutation)

    def move_set(self, set_id, folder_id, before_set_id=None):
        return self.move_sets([set_id], folder_id, before_set_id)

    def move_sets(self, set_ids, folder_id, before_set_id=None):
        set_ids = list(set_ids or [])
        if not set_ids or not folder_id:
            return False
        before = (
            ("CARNET", before_set_id)
            if before_set_id else None
        )
        return self.move_tree_nodes(
            [("CARNET", value) for value in set_ids],
            folder_id,
            before,
        )

    def move_folders(self, folder_ids, parent_id=None, before_folder_id=None):
        folder_ids = list(folder_ids or [])
        if not folder_ids:
            return False
        before = (
            ("FOLDER", before_folder_id)
            if before_folder_id else None
        )
        return self.move_tree_nodes(
            [("FOLDER", value) for value in folder_ids],
            parent_id,
            before,
        )

    def rename_publication_folder(self, folder_id, new_name):
        """Renomme un dossier sans toucher aux ID, enfants ni réglages."""
        folder_id = str(folder_id)
        name = (new_name or "").strip()
        if not name:
            raise ValueError("Le nom du dossier ne peut pas être vide.")
        if folder_id == self.DEFAULT_FOLDER_ID:
            raise ValueError("Le dossier Général ne peut pas être renommé.")
        data = self._ensure_structure(self._read())
        for collection in ("folders", "sets"):
            for item in data.get(collection, []):
                if str(item.get("id")) == folder_id:
                    if item.get("name") != name:
                        item["name"] = name
                        self._write(data)
                    return True
        raise ValueError("Dossier introuvable.")

    def remove_sheets_from_publications(self, sheet_refs):
        """Retire les références de feuilles sans supprimer les feuilles Revit.

        sheet_refs: couples (id du dossier publiable, UniqueId de feuille).
        Le dossier reste présent même lorsque sa dernière feuille est retirée.
        """
        refs = set((str(sid), str(uid)) for sid, uid in (sheet_refs or []))
        if not refs:
            return 0
        data = self._ensure_structure(self._read())
        removed = 0
        for publication in data.get("sets", []):
            sid = str(publication.get("id"))
            items = publication.get("items", [])
            remaining = [item for item in items
                         if (sid, str(item.get("unique_id"))) not in refs]
            removed += len(items) - len(remaining)
            publication["items"] = remaining
        if removed:
            self._write(data)
        return removed

    def delete(self, set_id):
        set_id = str(set_id)

        def mutation(data):
            if any(
                    str(value.get("parent_id")) == set_id
                    for value in data.get("folders", [])):
                return False, False

            if any(
                    str(value.get("folder_id")) == set_id
                    for value in data.get("sets", [])
                    if str(value.get("id")) != set_id):
                return False, False

            sets = data.get("sets", [])
            filtered = [
                value
                for value in sets
                if str(value.get("id")) != set_id
            ]
            if len(filtered) == len(sets):
                return False, False

            data["sets"] = filtered
            self._normalize_tree_order(data)
            return True, True

        return self._mutate(mutation)

    def delete_folder(self, folder_id):
        if str(folder_id) == self.DEFAULT_FOLDER_ID:
            return False

        def mutation(data):
            folders = data.get("folders", [])

            if any(
                    str(value.get("parent_id")) == str(folder_id)
                    for value in folders):
                return False, False

            if any(
                    str(value.get("folder_id")) == str(folder_id)
                    for value in data.get("sets", [])):
                return False, False

            filtered = [
                value
                for value in folders
                if str(value.get("id")) != str(folder_id)
            ]
            if len(filtered) == len(folders):
                return False, False

            data["folders"] = filtered
            self._normalize_tree_order(data)
            return True, True

        return self._mutate(mutation)

    def _read(self):
        if self.shared_storage is not None:
            if self._shared_cache is None:
                return self.refresh()
            return self._shared_cache

        if not os.path.exists(self.storage_path):
            return self._empty_data()

        with open(self.storage_path, "r") as handle:
            data = json.load(handle)

        if not isinstance(data, dict):
            raise ValueError(
                "Le fichier d'arborescence Export est invalide."
            )

        data.setdefault("sets", [])
        if (
            self.project_identity
            and data.get("project_identity") != self.project_identity
        ):
            return self._empty_data()

        return self._ensure_structure(data)

    def _write(self, data):
        if self.shared_storage is not None:
            payload = self.shared_storage.write(data)
            self._shared_cache = self._ensure_structure(payload)
            return payload

        directory = os.path.dirname(self.storage_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)

        temporary_path = self.storage_path + ".tmp"
        with open(temporary_path, "w") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)

        if os.path.exists(self.storage_path):
            os.remove(self.storage_path)
        os.rename(temporary_path, self.storage_path)
        return data

    @property
    def uses_shared_storage(self):
        return self.shared_storage is not None

    @property
    def storage_revision(self):
        if self.shared_storage is None:
            return None
        return self.shared_storage.known_revision

    def refresh(self):
        """Relit explicitement la configuration partagée."""
        if self.shared_storage is None:
            return self._read()

        data = self.shared_storage.refresh()
        if data is None:
            data = self._empty_data()
        self._shared_cache = self._ensure_structure(data)
        return self._shared_cache

    def has_external_change(self):
        if self.shared_storage is None:
            return False
        if self._shared_cache is None:
            self.refresh()
            return False
        return self.shared_storage.has_external_change()

    def _mutate(self, callback):
        """Point unique de mutation locale ou collaborative."""
        if callback is None:
            raise ValueError("Le callback de mutation est obligatoire.")

        if self.shared_storage is None:
            data = self._ensure_structure(self._read())
            changed, result = callback(data)
            if changed:
                self._write(data)
            return result

        if self._shared_cache is None:
            self.refresh()

        def shared_mutation(data):
            prepared = self._ensure_structure(data)
            return callback(prepared)

        result = self.shared_storage.mutate(
            shared_mutation,
            default_factory=self._empty_data,
        )
        self.refresh()
        return result

    @staticmethod
    def _folder_to_dict(folder):
        return {
            "id": folder.id,
            "name": folder.name,
            "parent_id": folder.parent_id,
            "persistent": True,
            "sort_order": getattr(folder, "sort_order", 0),
            "tree_order": getattr(folder, "tree_order", None),
            "publication_settings": (
                folder.publication_settings.to_dict()
                if folder.publication_settings else None
            ),
        }

    @staticmethod
    def _to_dict(publication_set):
        settings = publication_set.publication_settings
        return {
            "id": publication_set.id,
            "name": publication_set.name,
            "persistent": True,
            "folder_id": publication_set.folder_id,
            "sort_order": getattr(publication_set, "sort_order", 0),
            "tree_order": getattr(publication_set, "tree_order", None),
            "output_directory": publication_set.output_directory,
            "filename_template_id": publication_set.filename_template_id,
            "publication_settings": (
                settings.to_dict() if settings else None
            ),
            "source": {
                "mode": publication_set.source.mode,
                "parameter_name": publication_set.source.parameter_name,
                "parameter_value": publication_set.source.parameter_value,
                "group_parameter": getattr(publication_set.source, "group_parameter", None),
                "frozen_group_ids": list(
                    getattr(publication_set.source, "frozen_group_ids", None) or []),
                "group_settings": getattr(publication_set.source, "group_settings", None) or {},
            },
            "items": [{
                "unique_id": item.unique_id,
                "sheet_id": item.sheet_id,
                "item_type": item.item_type,
                "sheet_number": item.sheet_number,
                "sheet_name": item.sheet_name,
                "parameter_value": item.parameter_value,
            } for item in publication_set.items],
        }

    @staticmethod
    def _from_dict(value):
        source_data = value.get("source") or {}
        source = PublicationSource(
            source_data.get("mode", PublicationSource.MANUAL),
            source_data.get("parameter_name"),
            source_data.get("parameter_value"),
            source_data.get("group_parameter"),
            source_data.get("frozen_group_ids"),
            source_data.get("group_settings"),
        )
        items = [
            PublicationItem(
                item_data.get("unique_id"),
                item_data.get("sheet_id"),
                item_data.get("item_type", "SHEET"),
                item_data.get("sheet_number"),
                item_data.get("sheet_name"),
                item_data.get("parameter_value"),
            )
            for item_data in value.get("items", [])
        ]
        settings = PublicationSettings.from_dict(
            value.get("publication_settings")
        )
        if value.get("publication_settings") is None:
            settings.output_directory = value.get("output_directory")

        publication_set = PublicationSet(
            name=value.get("name", ""),
            items=items,
            source=source,
            output_directory=value.get("output_directory"),
            filename_template_id=value.get("filename_template_id"),
            set_id=value.get("id"),
            persistent=True,
            folder_id=value.get(
                "folder_id",
                CarnetRepository.DEFAULT_FOLDER_ID,
            ),
            publication_settings=settings,
        )
        publication_set.sort_order = value.get("sort_order", 0)
        publication_set.tree_order = value.get("tree_order")
        return publication_set

    @staticmethod
    def _folder_from_dict(value):
        return PublicationFolder(
            value.get("name", ""),
            value.get("id"),
            value.get("parent_id"),
            True,
            PublicationSettings.from_dict(
                value.get("publication_settings")
            ),
            value.get("sort_order", 0),
            value.get("tree_order"),
        )

