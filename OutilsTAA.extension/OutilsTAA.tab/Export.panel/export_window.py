# -*- coding: utf-8 -*-
"""Fenêtre WPF principale du module Export."""

import os

from pyrevit import forms, script
from dwg_setup_command import command_id
from dwg_ui_session import capture
from taa_ui_theme import apply_theme
from System import Guid
from System.Windows import FontWeights, Thickness, VerticalAlignment, HorizontalAlignment, Visibility
from System.Windows.Controls import TreeViewItem, TextBlock, StackPanel, Orientation, Grid, ContextMenu, MenuItem, ColumnDefinition, Border
from System.Windows import GridLength, GridUnitType, TextTrimming, CornerRadius
from System.Windows.Media import Stretch
from System.Windows.Shapes import Path as IconPath

from export_report_window import PublicationReportWindow
from about_window import AboutWindow
from carnet_manager_window import CarnetManagerWindow
from publication_folder import PublicationFolder, _folder_targets, _set_targets
from publication_overview import formats_for, summarize_publication
from publication_selection import publication_targets
from pdf_settings_window import PdfSettingsWindow
from pdf_options import PDF_OPTIONS, defaults as pdf_defaults
from publication_settings import PublicationSettings
from publication_set import PublicationSet
from filename_service import FilenameService
from publication_profile_service import PublicationProfileService
from settings_resolver import SettingsResolver
from publication_tree_drag_drop import PublicationTreeDragDrop
from sheet_explorer import SheetExplorer
from dynamic_sheet_groups import resolve_dynamic
from publication_source import PublicationSource
from manual_config_import import (
    ManualImportError,
    prepare_manual_import,
    create_shared_from_manual_import,
)
from shared_json_storage import (
    ConcurrentModificationError,
    ProjectIdentityMismatchError,
    StorageAccessDeniedError,
    StorageCorruptedError,
    StorageError,
    StorageLockTimeoutError,
    StorageUnavailableError,
)


class ExportWindow(forms.WPFWindow):
    """Interface principale de publication, organisée comme un Publisher."""

    INHERITABLE_FIELDS = PublicationSettings.ACTIVE_FIELDS

    def __init__(self, controller, repository, storage_context=None):
        self.controller = controller
        self.repository = repository
        self.storage_context = storage_context
        self.session_carnets = []
        self.current_project_unique_ids = set()
        self._highlight_revisions = False
        self._revision_sheet_ids = set()
        self._loading_settings = False
        self._loading_profile = False
        self._folders = []
        self._carnets = []
        self._selected_set = None
        self._selected_item = None
        self._selected_kind = None
        self._selected_folder = None
        self.filename_service = FilenameService(controller.document)
        self.profile_service = PublicationProfileService()
        self.settings_resolver = SettingsResolver(self.profile_service)
        xaml_path = os.path.join(os.path.dirname(__file__), "ui.xaml")
        forms.WPFWindow.__init__(self, xaml_path)
        apply_theme(self)
        self._load_context()
        self._update_storage_status()
        self._drag_drop_manager = PublicationTreeDragDrop(self)
        self._sheet_explorer = SheetExplorer(self, self._available_sheets)

    def _load_context(self):
        sheets = self.controller.export_service.get_sheets()
        self._available_sheets = list(sheets)
        self.current_project_unique_ids = set(sheet.UniqueId for sheet in sheets if sheet is not None and getattr(sheet, "UniqueId", None))
        self.PdfQualityCombo.ItemsSource = list(PublicationSettings.PDF_QUALITIES)
        self._load_dwg_setups()
        self._load_profiles()
        self._filename_variables = self.filename_service.variable_catalogue(sheets)
        self.FilenameTokenCombo.ItemsSource = self._filename_variables
        self._refresh_tree()
        self._update_selection_info()

    def _update_storage_status(self, warning=None):
        context = self.storage_context
        repository = self.repository

        is_shared = bool(
            getattr(context, "is_shared", False)
            or getattr(repository, "uses_shared_storage", False)
        )
        fallback = bool(
            getattr(context, "fallback_from_shared", False)
        )

        if is_shared:
            self.StorageModeText.Text = "Configuration : Partagée"
            revision = getattr(repository, "storage_revision", None)
            self.StorageRevisionText.Text = (
                "Révision : {0}".format(revision)
                if revision is not None
                else "Révision : —"
            )
            self.StoragePathText.Text = (
                getattr(context, "shared_config_path", None)
                or getattr(repository, "storage_path", "")
                or ""
            )
            self.StorageRefreshButton.Content = "Actualiser"
        else:
            self.StorageModeText.Text = (
                "Configuration : Locale — serveur indisponible"
                if fallback
                else "Configuration : Locale"
            )
            self.StorageRevisionText.Text = ""
            self.StoragePathText.Text = (
                getattr(context, "local_config_path", None)
                or getattr(repository, "storage_path", "")
                or ""
            )
            self.StorageRefreshButton.Content = (
                "Réessayer"
                if fallback
                else "Actualiser"
            )

        # Proposed only when a shared central is resolved and its JSON does
        # not exist yet. Once a configuration has been created, never offer
        # an import that might overwrite it.
        shared_storage = getattr(repository, "shared_storage", None)
        target = getattr(shared_storage, "config_path", None)
        self.StorageImportButton.Visibility = (
            Visibility.Visible
            if is_shared and target and not os.path.exists(target)
            else Visibility.Collapsed
        )

        context_warning = getattr(context, "warning", None)
        self.StorageWarningText.Text = (
            warning
            if warning is not None
            else (context_warning or "")
        )

    def _show_storage_error(self, exc, action=None):
        if not isinstance(exc, StorageError):
            return False

        action = action or "modifier la configuration Export"

        if isinstance(exc, ConcurrentModificationError):
            message = (
                "La configuration partagée a été modifiée par un autre "
                "utilisateur.\n\n"
                "Vos modifications n'ont pas été enregistrées.\n"
                "Cliquez sur « Actualiser », vérifiez la nouvelle "
                "configuration puis recommencez."
            )
            status = "Modification externe détectée — actualisation requise."
        elif isinstance(exc, StorageLockTimeoutError):
            message = (
                "La configuration Export est actuellement en cours de "
                "modification par un autre utilisateur.\n\n"
                "Réessayez dans quelques instants."
            )
            status = "Configuration momentanément verrouillée."
        elif isinstance(
                exc,
                (StorageUnavailableError, StorageAccessDeniedError)):
            message = (
                "Impossible de {0} :\n\n{1}\n\n"
                "La configuration partagée n'a pas été modifiée."
            ).format(action, exc)
            status = str(exc)
        elif isinstance(
                exc,
                (StorageCorruptedError, ProjectIdentityMismatchError)):
            message = (
                "La configuration partagée ne peut pas être utilisée :\n\n"
                "{0}\n\nAucune correction automatique n'a été effectuée."
            ).format(exc)
            status = str(exc)
        else:
            message = "Impossible de {0} :\n\n{1}".format(action, exc)
            status = str(exc)

        script.get_logger().exception(
            "Erreur de stockage collaboratif Export"
        )
        self._update_storage_status(status)
        forms.alert(
            message,
            title="Export — configuration collaborative",
        )
        return True

    def _execute_storage_action(self, callback, action=None):
        try:
            result = callback()
            self._update_storage_status()
            return True, result
        except StorageError as exc:
            self._show_storage_error(exc, action)
            return False, None

    def About_Click(self, sender, args):
        """Informations sur la version installée de la suite Outils TAA."""
        AboutWindow(owner=self).ShowDialog()

    def Window_Activated(self, sender, args):
        """Signale une révision plus récente sans recharger automatiquement."""
        try:
            if not getattr(
                    self.repository,
                    "uses_shared_storage",
                    False):
                return

            if self.repository.has_external_change():
                self._update_storage_status(
                    "Une version plus récente est disponible — "
                    "cliquez sur Actualiser."
                )
            elif (
                    self.StorageWarningText.Text
                    == "Une version plus récente est disponible — "
                       "cliquez sur Actualiser."
            ):
                self._update_storage_status()

        except StorageError as exc:
            # Ne pas ouvrir une alerte à chaque activation de fenêtre. Le
            # message reste visible et l'utilisateur garde la main.
            self._update_storage_status(
                "Vérification du serveur impossible : {0}".format(exc)
            )

    def StorageImport_Click(self, sender, args):
        """Crée explicitement une configuration centrale depuis un JSON choisi."""
        context = self.storage_context
        storage = getattr(self.repository, "shared_storage", None)
        if not getattr(context, "is_shared", False) or storage is None:
            return
        if os.path.exists(storage.config_path):
            forms.alert(
                "Une configuration existe déjà pour ce projet. "
                "L'import n'est autorisé qu'à la première ouverture.",
                title="Export — migration",
            )
            self._update_storage_status()
            return

        from Microsoft.Win32 import OpenFileDialog
        dialog = OpenFileDialog()
        dialog.Title = "Choisir une configuration Export comme base"
        dialog.Filter = "Configuration Export (export.json)|export.json|Fichiers JSON (*.json)|*.json"
        dialog.CheckFileExists = True
        dialog.Multiselect = False
        if not dialog.ShowDialog():
            return

        try:
            preview = prepare_manual_import(
                dialog.FileName,
                context.project_identity,
                self.current_project_unique_ids,
            )
        except ManualImportError as exc:
            forms.alert(str(exc), title="Export — import impossible")
            return

        summary = (
            "Configuration choisie :\n{0}\n\n"
            "Identité source : {1}\n\n"
            "{2} dossier(s), {3} dossier(s) de publication.\n"
            "{4} mise(s) en page dans la source, dont {5} "
            "retrouvée(s) dans le projet ouvert.\n\n"
            "Les mises en page absentes du projet cible ne seront "
            "pas importées. Les dossiers et réglages sont conservés.\n"
            "Le JSON source restera intact.\n\n"
            "Créer la configuration partagée de ce projet ?"
        ).format(
            preview["source_path"],
            preview["source_identity"],
            preview["folder_count"],
            preview["publication_count"],
            preview["source_sheet_count"],
            preview["matching_sheet_count"],
        )
        if not forms.alert(
                summary, title="Export — migration vers ce projet",
                yes=True, no=True):
            return

        try:
            create_shared_from_manual_import(preview, storage)
            self.repository.refresh()
            self._refresh_tree()
            self._update_selection_info()
            self._update_storage_status(
                "Configuration créée depuis le JSON sélectionné."
            )
        except ManualImportError as exc:
            forms.alert(str(exc), title="Export — import impossible")
        except StorageError as exc:
            self._show_storage_error(exc, "importer la configuration")
        finally:
            self._update_storage_status()

    def StorageRefresh_Click(self, sender, args):
        """Relit la configuration ou réessaie le partage après un fallback."""
        try:
            context = self.storage_context
            previous_fallback = bool(
                getattr(context, "fallback_from_shared", False)
            )

            if previous_fallback and context is not None:
                new_context = context.retry()
                self.storage_context = new_context
                self.repository = new_context.repository
                self.controller.repository = self.repository

            if getattr(self.repository, "uses_shared_storage", False):
                self.repository.refresh()
            elif not previous_fallback:
                # Le stockage local n'est pas mis en cache, mais relire ici
                # donne au bouton Actualiser un comportement explicite.
                self.repository.refresh()

            self._refresh_tree()
            self._update_selection_info()

            if (
                previous_fallback
                and getattr(self.storage_context, "is_shared", False)
            ):
                self._update_storage_status(
                    "Connexion au stockage partagé rétablie."
                )
            else:
                self._update_storage_status()

        except StorageError as exc:
            self._show_storage_error(
                exc,
                "actualiser la configuration Export",
            )

    def _load_profiles(self):
        self.ProfileCombo.ItemsSource = self.profile_service.list_profiles()
        self.ProfileCombo.SelectedIndex = -1

    def _select_dwg_setup(self, name):
        # Conserver le nom d'un preset supprimé : l'export signalera l'erreur.
        # Ne jamais remplacer silencieusement les réglages par les valeurs Revit.
        name = name or ""
        values = list(self.DwgSetupCombo.ItemsSource or [""])
        if name not in values:
            values.append(name)
            self.DwgSetupCombo.ItemsSource = values
        self.DwgSetupCombo.SelectedItem = name

    def _load_dwg_setups(self):
        previous = self.DwgSetupCombo.SelectedItem or ""
        loading = self._loading_settings
        self._loading_settings = True
        try:
            setups = self.controller.publication_service.dwg_service.get_predefined_setups()
            self.DwgSetupCombo.ItemsSource = [""] + list(setups)
            self._select_dwg_setup(previous)
        except Exception as exc:
            script.get_logger().exception("Lecture des configurations DWG impossible")
            forms.alert("Impossible de lire les configurations DWG Revit :\n{}".format(exc), title="Export DWG")
        finally:
            self._loading_settings = loading

    def RefreshDwgSetups_Click(self, sender, args):
        self._load_dwg_setups()

    def DwgSettings_Click(self, sender, args):
        try:
            # Vérifier avant de fermer ; poster uniquement après ShowDialog.
            command_id(self._ui_application)
            self._dwg_ui_session.save(capture(self))
            self._open_dwg_settings = True
            self.Close()
        except Exception as exc:
            self._open_dwg_settings = False
            script.get_logger().exception("Ouverture des réglages DWG impossible")
            forms.alert("Impossible d'ouvrir les réglages DWG Revit :\n{}".format(exc), title="Export DWG")

    def _refresh_tree(self):
        """Construit une arborescence unique : tout conteneur est un dossier."""
        self._folders = self.controller.list_folders()
        current_sheets = self.controller.export_service.get_sheets()
        self._available_sheets = list(current_sheets)
        if getattr(self, "_highlight_revisions", False):
            self._refresh_revision_highlight()
        self.current_project_unique_ids = set(
            str(sheet.UniqueId) for sheet in current_sheets
            if sheet is not None and getattr(sheet, "UniqueId", None))
        self._dynamic_errors = {}
        self._carnets = [
            value
            for value in self.controller.list_persistent()
            if self._belongs_to_current_project(value)
        ]
        for value in self.session_carnets:
            if self._belongs_to_current_project(value):
                self._carnets.append(value)

        generated = []
        for publication in self._carnets:
            if (getattr(getattr(publication, "source", None), "mode", None)
                    != PublicationSource.DYNAMIC):
                continue
            try:
                direct, children = resolve_dynamic(publication, current_sheets)
                publication.items = direct
                generated.extend(children)
            except Exception as exc:
                self._dynamic_errors[str(publication.id)] = str(exc)
                publication.items = []
        self._carnets.extend(generated)

        self._folders_by_id = dict(
            (str(folder.id), folder)
            for folder in self._folders
        )
        self._sets_by_id = dict(
            (str(value.id), value)
            for value in self._carnets
            if getattr(value, "id", None) is not None
        )
        self.PublicationTree.Items.Clear()

        def tree_order(value, kind_rank):
            order = getattr(value, "tree_order", None)
            if order is None:
                order = 10 ** 9 + getattr(value, "sort_order", 0)
            return (
                order,
                kind_rank,
                getattr(value, "name", ""),
            )

        def container_children(parent_id):
            children = []
            for child in self._folders:
                if str(getattr(child, "parent_id", None)) == str(parent_id):
                    children.append(("FOLDER", child))
            for publication in self._carnets:
                if str(getattr(publication, "folder_id", None)) == str(parent_id):
                    children.append(("CARNET", publication))
            children.sort(
                key=lambda entry: tree_order(
                    entry[1],
                    0 if entry[0] == "FOLDER" else 1,
                )
            )
            return children

        def populate(kind, value, node, visited):
            key = "{0}:{1}".format(kind, getattr(value, "id", ""))
            if key in visited:
                return 0
            visited = set(visited)
            visited.add(key)
            count = 0

            for child_kind, child_value in container_children(value.id):
                if child_kind == "FOLDER":
                    child_node = self._make_folder_node(child_value)
                else:
                    child_node = self._make_carnet_node(child_value)
                node.Items.Add(child_node)
                count += populate(
                    child_kind,
                    child_value,
                    child_node,
                    visited,
                )

            # Les mises en page appartiennent directement au dossier de
            # publication historique. Les sous-dossiers restent affichés
            # au-dessus afin de conserver une lecture naturelle.
            if kind == "CARNET":
                for item in (value.items or []):
                    child = TreeViewItem()
                    child.AllowDrop = True
                    child.Tag = ("SHEET", item, value)
                    child.Header = self._sheet_header(
                        item,
                        self._resolve_settings(value),
                    )
                    node.Items.Add(child)
                    count += 1
            if hasattr(self, "_set_folder_count"):
                self._set_folder_count(node, value.name, count)
            return count

        # Les dossiers publiables peuvent eux aussi être à la racine.
        # Lorsqu'un dossier ordinaire hors « Général » reçoit sa première
        # feuille, le dépôt le promeut en PublicationSet avec folder_id=None.
        # Ne pas le perdre à la reconstruction de l'arborescence.
        roots = container_children(None)
        for kind, value in roots:
            if kind == "FOLDER":
                node = self._make_folder_node(value)
            else:
                node = self._make_carnet_node(value)
            self.PublicationTree.Items.Add(node)
            populate(kind, value, node, set())

        self._load_selected_settings()
        if getattr(self, "_sheet_explorer", None) is not None:
            self._sheet_explorer.update_available_sheets(current_sheets)
            self._sheet_explorer.refresh()

    def _node_header(self, text, icon_key, bold=False,
                     brush_key="TaaAccentPressed"):
        """En-tête compact, étiré et tronqué sans modifier les tags WPF."""
        panel = Grid(Height=22)
        panel.ColumnDefinitions.Add(ColumnDefinition(Width=GridLength(20)))
        panel.ColumnDefinitions.Add(ColumnDefinition(
            Width=GridLength(1, GridUnitType.Star)))
        icon = IconPath(Data=self.FindResource(icon_key),
                        StrokeThickness=1.5, Width=16, Height=16,
                        Stretch=Stretch.Uniform)
        icon.Stroke = self.FindResource(brush_key)
        label = TextBlock(Text=text, FontSize=12,
                          VerticalAlignment=VerticalAlignment.Center,
                          TextTrimming=TextTrimming.CharacterEllipsis,
                          ToolTip=text)
        if bold:
            label.FontWeight = FontWeights.SemiBold
        Grid.SetColumn(label, 1)
        panel.Children.Add(icon)
        panel.Children.Add(label)
        return panel

    def _set_folder_count(self, node, name, count):
        label = node.Header.Children[1]
        label.Text = "{0} ({1})".format(name, count)
        label.ToolTip = label.Text

    def _make_folder_node(self, folder):
        node = TreeViewItem()
        node.AllowDrop = True
        node.Tag = ("FOLDER", folder)
        node.Header = self._node_header(folder.name, "TaaFolderIcon", True)
        node.ContextMenu = self._context_menu_for_folder(node.Tag)
        return node

    def _make_carnet_node(self, carnet):
        """Compatibilité interne : un PublicationSet est affiché comme dossier."""
        node = TreeViewItem()
        is_virtual = bool(getattr(carnet, "dynamic_virtual", False))
        is_dynamic = (
            getattr(getattr(carnet, "source", None), "mode", None)
            == PublicationSource.DYNAMIC)
        node.AllowDrop = not (is_virtual or is_dynamic)
        node.Tag = ("CARNET", carnet)
        node.Header = self._node_header(
            carnet.name,
            "TaaAutoFolderIcon" if (is_dynamic or is_virtual)
            else "TaaFolderIcon",
            True,
            "TaaAutoFolderBrush" if (is_dynamic or is_virtual)
            else "TaaAccentPressed",
        )
        if is_virtual:
            node.ToolTip = "Sous-dossier automatique — généré depuis Revit"
        elif getattr(getattr(carnet, "source", None), "mode", None) == PublicationSource.DYNAMIC:
            node.ToolTip = ("Dossier automatique — " +
                            self._dynamic_errors.get(str(carnet.id),
                                "Actualisé depuis les feuilles Revit"))
        else:
            node.ToolTip = "Dossier • {0} mise(s) en page".format(
                len(carnet.items or [])
            )
        node.ContextMenu = self._context_menu_for_folder(node.Tag)
        return node

    def _sheet_header(self, item, settings):
        """Nom prioritaire ; deux emplacements de format à droite."""
        text = "{0} — {1}".format(item.sheet_number or "", item.sheet_name or "")
        formats = formats_for(settings)
        panel = self._node_header(text, "TaaSheetIcon", brush_key="TaaSecondary")
        label = panel.Children[1]
        if str(item.unique_id) in getattr(self, "_revision_sheet_ids", set()):
            label.Foreground = self.PublicationTree.FindResource("ExportRevisionBlue")
        for index, name in enumerate(("PDF", "DWG")):
            panel.ColumnDefinitions.Add(ColumnDefinition(Width=GridLength(34)))
            color = self.PublicationTree.FindResource(
                "ExportPdfBadge" if name == "PDF" else "ExportRevisionBlue")
            badge = Border(Width=30, Height=15, CornerRadius=CornerRadius(2),
                           BorderThickness=Thickness(1), BorderBrush=color,
                           VerticalAlignment=VerticalAlignment.Center,
                           IsHitTestVisible=False)
            badge.Child = TextBlock(Text=name, FontSize=10,
                                    FontWeight=FontWeights.SemiBold,
                                    Foreground=color,
                                    VerticalAlignment=VerticalAlignment.Center,
                                    HorizontalAlignment=HorizontalAlignment.Center)
            badge.Visibility = (Visibility.Visible if name in formats
                                else Visibility.Hidden)
            Grid.SetColumn(badge, index + 2)
            panel.Children.Add(badge)
        panel.ToolTip = " + ".join(formats) or "Aucun format activé"
        return panel

    def _refresh_revision_highlight(self):
        self._revision_sheet_ids = set()
        try:
            self._revision_sheet_ids = (
                self.controller.export_service.latest_active_revision_sheet_ids(
                    self._available_sheets))
            self.RevisionHighlightCheckBox.ToolTip = (
                "Dernière révision non émise selon la séquence Revit ; "
                "{0} mise(s) en page concernée(s).".format(
                    len(self._revision_sheet_ids)))
        except Exception as exc:
            script.get_logger().exception("Lecture des révisions impossible")
            self.RevisionHighlightCheckBox.ToolTip = (
                "Révisions indisponibles : {0}".format(exc))

    def RevisionHighlight_Changed(self, sender, args):
        if not hasattr(self, "_available_sheets"):
            return
        self._highlight_revisions = bool(sender.IsChecked)
        if self._highlight_revisions:
            self._refresh_revision_highlight()
        else:
            self._revision_sheet_ids = set()
        # Modifier les en-têtes seuls : ni sélection, ni expansion, ni JSON.
        def refresh(nodes):
            for node in nodes:
                tag = node.Tag
                if tag and tag[0] == "SHEET":
                    node.Header = self._sheet_header(tag[1], self._resolve_settings(tag[2]))
                refresh(node.Items)
        refresh(self.PublicationTree.Items)

    def _update_publication_overview(self):
        """Actualise les formats et le périmètre sans reconstruire la sélection."""
        def refresh(nodes):
            for node in nodes:
                tag = node.Tag
                if tag and tag[0] == "SHEET":
                    settings = self._resolve_settings(tag[2])
                    expected = " + ".join(formats_for(settings)) or "Aucun format activé"
                    # Préserver la source du clic pendant les événements Preview WPF.
                    if getattr(node.Header, "ToolTip", None) != expected:
                        node.Header = self._sheet_header(tag[1], settings)
                refresh(node.Items)
        refresh(self.PublicationTree.Items)
        tags = self._publication_selection_tags()
        targets = self._publication_targets()
        context = "Aucune publication sélectionnée."
        if len(tags) > 1:
            context = "Périmètre : sélection multiple ({0} éléments)".format(len(tags))
        elif tags and tags[0][0] == "FOLDER":
            context = "Dossier : {0} | Périmètre : dossier et sous-dossiers".format(tags[0][1].name)
        elif tags:
            tag = tags[0]
            parent = tag[2] if tag[0] == "SHEET" else tag[1]
            chain = self.settings_resolver.container_chain(
                parent,
                folders=self._folders,
                publication_sets=getattr(self, "_carnets", []),
                include_self=True,
            )
            path = " / ".join(
                value.name for value in reversed(chain)
            )
            scope = (
                "cette mise en page"
                if tag[0] == "SHEET"
                else "tout le dossier"
            )
            full_path = path
            context = "Dossier : {0} | Périmètre : {1}".format(
                full_path,
                scope,
            )
        self.PublicationSummaryText.Text = context
        if targets:
            self.PublicationSummaryText.Text += "\n" + summarize_publication(
                targets, self._resolve_settings)

    def _publication_selection_tags(self):
        manager = getattr(self, "_drag_drop_manager", None)
        if manager is not None:
            return manager.selected_tags()
        node = self.PublicationTree.SelectedItem
        return [node.Tag] if node is not None and getattr(node, "Tag", None) else []

    def _publication_targets(self):
        return publication_targets(
            self._publication_selection_tags(),
            lambda folder: _folder_targets(self, folder),
            lambda publication_set: _set_targets(
                self, publication_set
            ),
        )

    def _publication_selection_changed(self):
        """Ctrl/Maj ne déclenche pas l'événement natif de sélection WPF."""
        self.Tree_SelectedItemChanged(None, None)

    def _belongs_to_current_project(self, publication_set):
        if publication_set is None:
            return False
        items = list(publication_set.items or [])
        # Keep a persistent publication folder when its last sheet moves out.
        # Repository storage is scoped by project identity.
        if not items:
            return bool(getattr(publication_set, "persistent", False))
        # Exclude nonempty sets belonging only to another project.
        return any(
            item is not None
            and item.unique_id in self.current_project_unique_ids
            for item in items
        )

    def _container_by_id(self, value_id):
        if value_id is None:
            return None
        key = str(value_id)
        return (
            self._folders_by_id.get(key)
            or self._sets_by_id.get(key)
        )

    @staticmethod
    def _container_parent_id(value):
        if value is None:
            return None
        if hasattr(value, "parent_id"):
            return getattr(value, "parent_id", None)
        return getattr(value, "folder_id", None)

    def _container_chain(self, value, include_self=True):
        return self.settings_resolver.container_chain(
            value,
            folders=self._folders,
            publication_sets=self._carnets,
            include_self=include_self,
        )

    def _folder_for_set(self, publication_set):
        """Compatibilité : retourne le parent visuel, quel que soit son type."""
        return self._container_by_id(
            getattr(publication_set, "folder_id", None)
        )

    def _resolve_settings(self, publication_set):
        return self.settings_resolver.resolve_node(
            publication_set,
            folders=self._folders,
            publication_sets=self._carnets,
        )

    def _resolve_container_settings(self, value):
        return self.settings_resolver.resolve_node(
            value,
            folders=self._folders,
            publication_sets=self._carnets,
        )

    def _setting_source(self, publication_set, field):
        return self.settings_resolver.source_for_node(
            publication_set,
            field,
            folders=self._folders,
            publication_sets=self._carnets,
        )

    def Tree_SelectedItemChanged(self, sender, args):
        node = self.PublicationTree.SelectedItem
        self._selected_set = None
        self._selected_item = None
        self._selected_kind = None
        self._selected_folder = None
        tags = self._publication_selection_tags()
        if not tags:
            self._set_no_selection()
            return
        native_tag = getattr(node, "Tag", None)
        tag = native_tag if native_tag in tags else tags[0]
        if tag[0] == "CARNET":
            self._selected_kind = "CARNET"
            self._selected_set = tag[1]
            self._load_selected_settings()
            self._update_selection_info()
            return
        if tag[0] == "SHEET":
            self._selected_kind = "SHEET"
            self._selected_item = tag[1]
            self._selected_set = tag[2]
            self._load_selected_settings()
            self._update_selection_info()
            return
        self._selected_kind = "FOLDER"
        self._selected_folder = tag[1]
        self._load_folder_settings()
        self._update_selection_info()

    def _set_no_selection(self):
        self.SelectedNodeText.Text = "Sélectionnez un dossier ou une mise en page dans l'arborescence."
        self.SelectionInfo.Text = "Aucune publication sélectionnée."
        self.PublicationSummaryText.Text = "Aucune publication sélectionnée."
        self.PublishButton.Content = "Publier…"
        self.PublishButton.IsEnabled = False
        self.FilenamePreviewText.Text = "—"
        self._set_inheritance_ui(False, {})
        self._loading_profile = True
        try:
            self.ProfileCombo.SelectedIndex = -1
        finally:
            self._loading_profile = False

    def Tree_MouseDoubleClick(self, sender, args):
        """Comportement Explorateur : double-clic = ouvrir/fermer un dossier."""
        node = self.PublicationTree.SelectedItem
        if node is None or not getattr(node, "Tag", None):
            return
        tag = node.Tag
        if tag[0] in ("FOLDER", "CARNET"):
            node.IsExpanded = not bool(node.IsExpanded)
            try:
                args.Handled = True
            except Exception:
                pass

    def _load_selected_settings(self):
        if self._selected_set is None:
            return
        effective = self._resolve_settings(self._selected_set)
        self._loading_settings = True
        self._loading_profile = True
        try:
            if self._selected_kind == "SHEET":
                item = self._selected_item
                self.SelectedNodeText.Text = "Mise en page : {0} — {1}".format(item.sheet_number or "", item.sheet_name or "")
            else:
                self.SelectedNodeText.Text = "Dossier : {0} • {1} mise(s) en page".format(
                    self._selected_set.name,
                    len(self._selected_set.items or []),
                )
            self.CarnetSubfolderCheckBox.IsChecked = effective.separate_carnet_subfolder
            self.FormatSubfoldersCheckBox.IsChecked = effective.separate_format_subfolders
            self.PdfQualityCombo.SelectedItem = effective.pdf_quality
            self.PdfCheckBox.IsChecked = effective.pdf_enabled
            self.PdfCombinedRadio.IsChecked = effective.pdf_mode == "COMBINED"
            self.PdfSeparateRadio.IsChecked = effective.pdf_mode == "SEPARATE"
            self.DwgCheckBox.IsChecked = effective.dwg_enabled
            self.DwgTrueColorCheckBox.IsChecked = effective.dwg_true_color
            self.DwgMergeViewsCheckBox.IsChecked = effective.dwg_merge_views
            self.OutputDirectoryTextBox.Text = effective.output_directory or ""
            self.FilenameTemplateTextBox.Text = (effective.filename_template or "{nom_dossier}").replace("{carnet}", "{nom_dossier}")
            self._sync_dwg_naming(effective)
            self._select_dwg_setup(effective.dwg_setup_name)
            self.ProfileCombo.SelectedIndex = -1
            self._update_inheritance_info(self._selected_set)
        finally:
            self._loading_profile = False
            self._loading_settings = False
        self._update_filename_preview(effective)
        self._update_publication_overview()

    def _load_folder_settings(self):
        folder = self._selected_folder
        if folder is None:
            return
        settings = self._resolve_container_settings(folder)
        self._loading_settings = True
        self._loading_profile = True
        try:
            self.SelectedNodeText.Text = "Dossier : {0}".format(folder.name)
            self.CarnetSubfolderCheckBox.IsChecked = settings.separate_carnet_subfolder if settings.separate_carnet_subfolder is not None else True
            self.FormatSubfoldersCheckBox.IsChecked = (settings.separate_format_subfolders
                                                        if settings.separate_format_subfolders is not None
                                                        else self.CarnetSubfolderCheckBox.IsChecked)
            self.PdfQualityCombo.SelectedItem = settings.pdf_quality
            self.PdfCheckBox.IsChecked = settings.pdf_enabled
            self.PdfCombinedRadio.IsChecked = settings.pdf_mode == "COMBINED"
            self.PdfSeparateRadio.IsChecked = settings.pdf_mode == "SEPARATE"
            self.DwgCheckBox.IsChecked = settings.dwg_enabled
            self.DwgTrueColorCheckBox.IsChecked = settings.dwg_true_color
            self.DwgMergeViewsCheckBox.IsChecked = settings.dwg_merge_views
            self.OutputDirectoryTextBox.Text = settings.output_directory or ""
            self.FilenameTemplateTextBox.Text = (settings.filename_template or "{nom_dossier}").replace("{carnet}", "{nom_dossier}")
            self._sync_dwg_naming(settings)
            self._select_dwg_setup(settings.dwg_setup_name)
            self.ProfileCombo.SelectedIndex = -1
            self._update_folder_inheritance_info(folder)
            self.ProfileInfoText.Text = "Réglages effectifs : les valeurs non définies ici proviennent des dossiers parents."
        finally:
            self._loading_profile = False
            self._loading_settings = False
        self._update_filename_preview(settings)
        self._update_publication_overview()

    def _inheritance_description(self, publication_set, folder):
        value = publication_set if publication_set is not None else folder
        groups = []
        labels = {}
        for field in self.INHERITABLE_FIELDS:
            label = self.settings_resolver.source_label_node(
                value,
                field,
                folders=self._folders,
                publication_sets=getattr(self, "_carnets", []),
            )
            if label not in labels:
                labels[label] = []
                groups.append(label)
            labels[label].append(self._field_label(field))
        return " | ".join(
            "{0} : {1}".format(label, ", ".join(labels[label]))
            for label in groups
        )

    def _update_folder_inheritance_info(self, folder):
        settings = folder.publication_settings
        local = settings is not None and any(
            getattr(settings, field, None) is not None for field in self.INHERITABLE_FIELDS)
        self.InheritanceRow.Visibility = Visibility.Visible
        self.RevertInheritanceButton.Content = "Revenir à l'héritage"
        self.RevertInheritanceButton.IsEnabled = bool(
            getattr(folder, "parent_id", None) is not None and local
        )
        self.InheritanceInfoText.Text = "Dossier « {0} » • {1}".format(folder.name, "réglages locaux" if local else "réglages hérités")
        self.InheritanceInfoText.ToolTip = self._inheritance_description(None, folder)

    def _update_inheritance_info(self, publication_set):
        sources = dict((field, self._setting_source(publication_set, field)) for field in self.INHERITABLE_FIELDS)
        self._set_inheritance_ui(True, sources)
        parent = self._folder_for_set(publication_set)
        local = any(
            source is publication_set
            for source in sources.values()
            if source not in ("Profil", "Défaut")
        )
        self.InheritanceInfoText.Text = (
            "Réglages locaux + héritage"
            if local
            else "Hérité du dossier : {0}".format(
                getattr(parent, "name", "Général")
            )
        )
        self.InheritanceInfoText.ToolTip = self._inheritance_description(
            publication_set,
            parent,
        )

    def _set_inheritance_ui(self, enabled, sources):
        self.InheritanceRow.Visibility = Visibility.Visible if enabled else Visibility.Collapsed
        self.InheritanceInfoText.Text = ""
        self.RevertInheritanceButton.Content = "Revenir à l'héritage"
        self.RevertInheritanceButton.IsEnabled = (
            enabled
            and self._selected_set is not None
            and any(
                sources.get(field) is self._selected_set
                for field in self.INHERITABLE_FIELDS
            )
        )

    @staticmethod
    def _field_label(field):
        labels = {"pdf_quality": "qualité PDF", "pdf_enabled": "PDF", "pdf_mode": "mode PDF", "dwg_enabled": "DWG", "dwg_setup_name": "configuration DWG", "dwg_true_color": "True Color", "dwg_merge_views": "fusion des vues/liens DWG", "output_directory": "destination", "filename_template": "nommage PDF", "dwg_filename_template": "nommage DWG", "dwg_filename_independent": "nommage DWG indépendant"}
        labels.update(dict((field, label) for field, prop, default, label in PDF_OPTIONS))
        labels["separate_carnet_subfolder"] = "dossier de publication dans la sortie"
        labels["separate_format_subfolders"] = "sous-dossiers PDF et DWG"
        return labels.get(field, field)

    def RevertInheritance_Click(self, sender, args):
        if self._selected_kind == "FOLDER":
            folder = self._selected_folder
            if folder is None or not folder.parent_id or folder.publication_settings is None:
                return
            # Action explicite sur ce dossier uniquement, jamais sur ses descendants.
            for field in self.INHERITABLE_FIELDS:
                setattr(folder.publication_settings, field, None)
            executor = getattr(self, "_execute_storage_action", None)
            if executor is None:
                self.controller.save_folder(folder)
            else:
                ok, _ = executor(
                    lambda: self.controller.save_folder(folder),
                    "réinitialiser les réglages du dossier",
                )
                if not ok:
                    return
            self._load_folder_settings()
            return
        if self._selected_set is None or self._selected_set.publication_settings is None:
            return
        if getattr(self._selected_set, "dynamic_virtual", False):
            settings = self._selected_set.publication_settings.copy()
            for field in self.INHERITABLE_FIELDS:
                setattr(settings, field, None)
            if self._save_dynamic_group_settings(self._selected_set, settings):
                self._load_selected_settings()
            return
        settings = self._selected_set.publication_settings
        for field in self.INHERITABLE_FIELDS:
            setattr(settings, field, None)
        self._selected_set.publication_settings = settings
        self._selected_set.output_directory = None
        if self._selected_set.persistent:
            executor = getattr(self, "_execute_storage_action", None)
            if executor is None:
                self.controller.save_persistent(self._selected_set)
            else:
                ok, _ = executor(
                    lambda: self.controller.save_persistent(
                        self._selected_set
                    ),
                    "réinitialiser les réglages de publication",
                )
                if not ok:
                    return
        self._load_selected_settings()

    def _sync_dwg_naming(self, settings):
        """Keep the DWG naming field visible, safely locked when shared."""
        combined = settings.pdf_mode == "COMBINED"
        independent = combined or bool(
            getattr(settings, "dwg_filename_independent", False)
        )
        # Updating IsChecked/Text can raise SettingsChanged in WPF.
        was_loading = self._loading_settings
        self._loading_settings = True
        try:
            self.DwgFilenameIndependentCheckBox.IsChecked = independent
            self.DwgFilenameIndependentCheckBox.IsEnabled = not combined
            self.DwgFilenameTemplateTextBox.IsEnabled = independent
            if independent:
                template = (
                    getattr(settings, "dwg_filename_template", None)
                    or "{numero} {nom}"
                )
            else:
                template = (settings.filename_template or "{nom_dossier}").replace("{carnet}", "{nom_dossier}")
            self.DwgFilenameTemplateTextBox.Text = template
        finally:
            self._loading_settings = was_loading

    def _control_value(self, field):
        values = {
            "pdf_quality": int(self.PdfQualityCombo.SelectedItem or 300),
            "separate_carnet_subfolder": bool(self.CarnetSubfolderCheckBox.IsChecked),
            "separate_format_subfolders": bool(self.FormatSubfoldersCheckBox.IsChecked),
            "pdf_enabled": bool(self.PdfCheckBox.IsChecked),
            "pdf_mode": "COMBINED" if self.PdfCombinedRadio.IsChecked else "SEPARATE",
            "dwg_enabled": bool(self.DwgCheckBox.IsChecked),
            "dwg_setup_name": self.DwgSetupCombo.SelectedItem or None,
            "dwg_true_color": bool(self.DwgTrueColorCheckBox.IsChecked),
            "dwg_merge_views": bool(self.DwgMergeViewsCheckBox.IsChecked),
            "output_directory": (self.OutputDirectoryTextBox.Text or "").strip() or None,
            "filename_template": self.FilenameTemplateTextBox.Text or "{nom_dossier}",
            "dwg_filename_independent": bool(self.DwgFilenameIndependentCheckBox.IsChecked),
            "dwg_filename_template": self.DwgFilenameTemplateTextBox.Text or "{numero} {nom}"
        }
        return values.get(field)

    def _freeze_legacy_format_folder_setting(self, target, settings, field):
        """Découple les anciens réglages dès la première modification du dossier.

        Historiquement, la création de PDF/DWG dépendait de la case « Créer ce
        dossier ». Quand l'utilisateur change cette case, conserver le choix
        actuel des dossiers par format, sauf si un parent fournit déjà une
        valeur explicite qui doit continuer à être héritée.
        """
        if field != "separate_carnet_subfolder":
            return
        if getattr(settings, "separate_format_subfolders", None) is not None:
            return
        if self._setting_source(target, "separate_format_subfolders") != "Défaut":
            return
        effective = self._resolve_container_settings(target)
        settings.separate_format_subfolders = bool(
            effective.separate_format_subfolders)

    def _save_dynamic_group_settings(self, target, settings):
        """Enregistre les surcharges du groupe sans figer son contenu."""
        parent = self._folder_for_set(target)
        if parent is None:
            forms.alert("Le dossier parent a changé. Actualisez Export.", title="Export")
            self._load_selected_settings()
            return False
        try:
            ok, values = self._execute_storage_action(
                lambda: self.controller.save_dynamic_group_settings(target, settings),
                "enregistrer les réglages du sous-dossier automatique")
        except ValueError as exc:
            forms.alert(str(exc), title="Export")
            ok = False
        if not ok:
            # L'objet affiché n'a pas été modifié avant la réussite de l'écriture.
            self._load_selected_settings()
            return False
        parent.source.group_settings = values
        target.publication_settings = settings
        target.output_directory = settings.output_directory
        return True

    def _save_selected_field(self, field):
        if (self._selected_set is None or self._loading_settings
                or field not in self.INHERITABLE_FIELDS):
            return
        settings = self._selected_set.publication_settings or PublicationSettings()
        virtual = getattr(self._selected_set, "dynamic_virtual", False)
        if virtual:
            settings = settings.copy()
        self._freeze_legacy_format_folder_setting(self._selected_set, settings, field)
        value = self._control_value(field)
        # Une configuration DWG vide choisie explicitement utilise les défauts
        # Revit ; None reste réservé à l'héritage dans un groupe automatique.
        if virtual and field == "dwg_setup_name" and value is None:
            value = ""
        setattr(settings, field, value)
        if virtual and not self._save_dynamic_group_settings(self._selected_set, settings):
            return
        self._selected_set.publication_settings = settings
        self._selected_set.output_directory = settings.output_directory
        if self._selected_set.persistent:
            ok, _ = self._execute_storage_action(
                lambda: self.controller.save_persistent(
                    self._selected_set
                ),
                "enregistrer les réglages de publication",
            )
            if not ok:
                return
        self._update_inheritance_info(self._selected_set)
        self._update_filename_preview(self._resolve_settings(self._selected_set))
        self._update_publication_overview()

    def _save_selected_settings(self):
        return

    def _save_folder_settings(self, field=None):
        folder = self._selected_folder
        if folder is None or self._loading_settings:
            return
        settings = folder.publication_settings or PublicationSettings()
        if field is None:
            return
        self._freeze_legacy_format_folder_setting(folder, settings, field)
        setattr(settings, field, self._control_value(field))
        folder.publication_settings = settings
        ok, _ = self._execute_storage_action(
            lambda: self.controller.save_folder(folder),
            "enregistrer les réglages du dossier",
        )
        if not ok:
            return
        self._load_folder_settings()

    def _apply_profile_values(self, values):
        if not values or self._selected_set is None:
            return False
        virtual = getattr(self._selected_set, "dynamic_virtual", False)
        settings = self._selected_set.publication_settings or PublicationSettings()
        if virtual:
            settings = settings.copy()
        settings.pdf_enabled = bool(values.get("pdf_enabled", True))
        settings.pdf_quality = values.get("pdf_quality") or 300
        for field, default in pdf_defaults().items():
            setattr(settings, field, values.get(field, default))
        settings.pdf_mode = values.get("pdf_mode", "COMBINED")
        settings.dwg_enabled = bool(values.get("dwg_enabled", True))
        settings.dwg_setup_name = values.get("dwg_setup_name")
        settings.dwg_true_color = bool(values.get("dwg_true_color", True))
        settings.dwg_merge_views = values.get("dwg_merge_views") is not False
        for folder_field in ("separate_carnet_subfolder", "separate_format_subfolders"):
            if values.get(folder_field) is not None:
                setattr(settings, folder_field, bool(values[folder_field]))
        if virtual and not self._save_dynamic_group_settings(self._selected_set, settings):
            return False
        self._selected_set.publication_settings = settings
        # Un profil ancien peut ne pas contenir les deux réglages de dossiers.
        # Montrer les valeurs héritées réelles, pas des valeurs locales None.
        effective = self._resolve_settings(self._selected_set)
        self._loading_settings = True
        try:
            self.CarnetSubfolderCheckBox.IsChecked = effective.separate_carnet_subfolder
            self.FormatSubfoldersCheckBox.IsChecked = effective.separate_format_subfolders
            self.PdfQualityCombo.SelectedItem = settings.pdf_quality
            self.PdfCheckBox.IsChecked = settings.pdf_enabled
            self.PdfCombinedRadio.IsChecked = settings.pdf_mode == "COMBINED"
            self.PdfSeparateRadio.IsChecked = settings.pdf_mode == "SEPARATE"
            self.DwgCheckBox.IsChecked = settings.dwg_enabled
            self.DwgTrueColorCheckBox.IsChecked = settings.dwg_true_color
            self.DwgMergeViewsCheckBox.IsChecked = settings.dwg_merge_views
            self._select_dwg_setup(settings.dwg_setup_name)
        finally:
            self._loading_settings = False
        if self._selected_set.persistent:
            ok, _ = self._execute_storage_action(
                lambda: self.controller.save_persistent(
                    self._selected_set
                ),
                "appliquer le profil de publication",
            )
            if not ok:
                return False
        self._update_inheritance_info(self._selected_set)
        self._update_filename_preview(self._resolve_settings(self._selected_set))
        self._update_publication_overview()
        return True

    def _update_filename_preview(self, settings):
        try:
            if self._selected_set is None:
                self.FilenamePreviewText.Text = "—"
                return
            folder = self._folder_for_set(self._selected_set)
            item = self._selected_item if self._selected_kind == "SHEET" else None
            preview, unknown = self.filename_service.resolve(
                settings.filename_template or "{nom_dossier}", self._selected_set,
                item=item, folder_name=getattr(folder, "name", None))
            if unknown:
                preview += " — Variables non résolues : " + ", ".join(unknown)
            self.FilenamePreviewText.Text = preview or "—"
        except Exception as exc:
            self.FilenamePreviewText.Text = "Aperçu indisponible : {0}".format(exc)

    def FilenameVariableSearchChanged(self, sender, args):
        query = (self.FilenameVariableSearch.Text or "").strip().lower()
        self.FilenameTokenCombo.ItemsSource = [
            variable for variable in getattr(self, "_filename_variables", [])
            if query in variable.Label.lower()]

    def InsertFilenameToken_Click(self, sender, args):
        variable = self.FilenameTokenCombo.SelectedItem
        if variable is None:
            return
        box = self.FilenameTemplateTextBox
        text = box.Text or ""
        start = box.SelectionStart
        end = start + box.SelectionLength
        box.Text = text[:start] + variable.Token + text[end:]
        box.CaretIndex = start + len(variable.Token)
        box.Focus()

    def Preview_Click(self, sender, args):
        refresh = getattr(self, "_refresh_tree", None)
        if refresh is not None:
            refresh()
        if getattr(self, "_dynamic_errors", None):
            forms.alert("Publication dynamique indisponible :\n" +
                        "\n".join(self._dynamic_errors.values()),
                        title="Export")
            return
        # Réutilise le constructeur d'aperçu actif, y compris le raccordement Stage 07.
        import publication_preview_integration as preview_flow
        targets = self._publication_targets()
        if not targets:
            return
        dialog = preview_flow.PublicationPreviewWindow(preview_flow._build_preview(self, targets), owner=self)
        dialog.ConfirmButton.Visibility = Visibility.Collapsed
        dialog.ConfirmButton.IsDefault = False
        dialog.CancelButton.Content = "Fermer"
        dialog.ShowDialog()

    def PdfSettings_Click(self, sender, args):
        target = self._selected_folder if self._selected_kind == "FOLDER" else self._selected_set
        if target is None:
            return
        effective = (
            self._resolve_container_settings(target)
            if self._selected_kind == "FOLDER"
            else self._resolve_settings(target)
        )
        dialog = PdfSettingsWindow(effective, owner=self)
        dialog.ShowDialog()
        if not dialog.result:
            return
        settings = target.publication_settings or PublicationSettings()
        virtual = getattr(target, "dynamic_virtual", False)
        if virtual:
            settings = settings.copy()
        for field, value in dialog.result.items():
            setattr(settings, field, value)
        if virtual:
            if self._save_dynamic_group_settings(target, settings):
                self._load_selected_settings()
            return
        target.publication_settings = settings
        if self._selected_kind == "FOLDER":
            ok, _ = self._execute_storage_action(
                lambda: self.controller.save_folder(target),
                "enregistrer les réglages PDF du dossier",
            )
            if not ok:
                return
            self._load_folder_settings()
        else:
            if target.persistent:
                ok, _ = self._execute_storage_action(
                    lambda: self.controller.save_persistent(target),
                    "enregistrer les réglages PDF",
                )
                if not ok:
                    return
            self._load_selected_settings()

    def SettingsChanged(self, sender, args):
        if self._loading_settings:
            return
        mapping = {
            "PdfQualityCombo": "pdf_quality",
            "CarnetSubfolderCheckBox": "separate_carnet_subfolder",
            "FormatSubfoldersCheckBox": "separate_format_subfolders",
            "PdfCheckBox": "pdf_enabled", "PdfCombinedRadio": "pdf_mode", "PdfSeparateRadio": "pdf_mode",
            "DwgCheckBox": "dwg_enabled",
            "DwgSetupCombo": "dwg_setup_name", "DwgTrueColorCheckBox": "dwg_true_color",
            "DwgMergeViewsCheckBox": "dwg_merge_views",
            "OutputDirectoryTextBox": "output_directory", "FilenameTemplateTextBox": "filename_template",
            "DwgFilenameIndependentCheckBox": "dwg_filename_independent",
            "DwgFilenameTemplateTextBox": "dwg_filename_template"
        }
        field = mapping.get(getattr(sender, "Name", ""))
        if self._selected_kind == "FOLDER":
            self._save_folder_settings(field)
        else:
            self._save_selected_field(field)
        # Re-evaluate forced independence when PDF mode or checkbox changes,
        # and mirror live PDF edits when the DWG field is shared.
        if field in ("pdf_mode", "filename_template",
                     "dwg_filename_independent", "dwg_filename_template"):
            node = (self._selected_folder if self._selected_kind == "FOLDER"
                    else self._selected_set)
            if node is not None:
                self._sync_dwg_naming(
                    self._resolve_container_settings(node)
                    if self._selected_kind == "FOLDER"
                    else self._resolve_settings(node)
                )


    def _context_menu_for_folder(self, tag):
        """Chaque nœud possède son menu : aucun clic droit ambigu sur le TreeView."""
        if str(tag[1].id) == "default":
            return None
        if getattr(tag[1], "dynamic_virtual", False):
            menu = ContextMenu()
            freeze_one = MenuItem()
            freeze_one.Header = "Figer uniquement ce sous-dossier"
            freeze_one.Tag = tag
            freeze_one.Click += self.FreezeDynamicGroup_Click
            menu.Items.Add(freeze_one)
            return menu
        menu = ContextMenu()
        # Un sous-dossier figé reste un dossier manuel persistant ; le parent
        # indique sans ambiguïté s'il peut revenir au mode automatique.
        parent = getattr(self, "_sets_by_id", {}).get(
            str(getattr(tag[1], "folder_id", None)))
        frozen = (getattr(getattr(parent, "source", None),
                          "frozen_group_ids", None) or [])
        if (parent is not None
                and getattr(getattr(parent, "source", None), "mode", None)
                == PublicationSource.DYNAMIC
                and str(tag[1].id) in [str(value) for value in frozen]):
            unfreeze = MenuItem()
            unfreeze.Header = "Rendre ce sous-dossier automatique"
            unfreeze.Tag = tag
            unfreeze.Click += self.UnfreezeDynamicGroup_Click
            menu.Items.Add(unfreeze)
        if (getattr(getattr(tag[1], "source", None), "mode", None)
                == PublicationSource.DYNAMIC):
            freeze = MenuItem()
            freeze.Header = "Rendre ce dossier manuel (figer les feuilles)"
            freeze.Tag = tag
            freeze.Click += self.FreezeDynamic_Click
            menu.Items.Add(freeze)
        rename = MenuItem()
        rename.Header = "Renommer (F2)"
        rename.Tag = tag
        rename.Click += self.RenameFolder_Click
        menu.Items.Add(rename)
        return menu

    def UnfreezeDynamicGroup_Click(self, sender, args):
        """Réactive la règle du parent sur le sous-dossier figé sélectionné."""
        tag = getattr(sender, "Tag", None)
        if not isinstance(tag, tuple) or len(tag) < 2:
            return
        group = tag[1]
        if not forms.alert(
                "Rendre « {} » à nouveau automatique ?"
                "\\nLe contenu manuel et les éventuels réglages propres à ce "
                "sous-dossier seront remplacés par les paramètres Revit actuels."
                "\\nLes autres sous-dossiers ne seront pas modifiés."
                "\\nSi aucune feuille ne correspond, ce sous-dossier "
                "réapparaîtra lorsqu'une feuille correspondra de nouveau."
                .format(group.name),
                title="Export — réactiver un sous-dossier",
                yes=True, no=True):
            return
        try:
            ok, _ = self._execute_storage_action(
                lambda: self.controller.unfreeze_dynamic_group(group),
                "rendre un sous-dossier automatique")
        except Exception as exc:
            forms.alert("Réactivation impossible : {}".format(exc),
                        title="Export")
            return
        if ok:
            self._refresh_tree()

    def FreezeDynamicGroup_Click(self, sender, args):
        """Convertit un groupe calculé en manuel et laisse les autres dynamiques."""
        tag = getattr(sender, "Tag", None)
        if not isinstance(tag, tuple) or len(tag) < 2:
            return
        group = tag[1]
        if not getattr(group, "dynamic_virtual", False):
            return
        if not forms.alert(
                "Figer uniquement le sous-dossier « {} » ?"
                "\\nSes feuilles seront conservées, même si leurs paramètres changent."
                "\\nLes autres sous-dossiers resteront automatiques."
                .format(group.name),
                title="Export — figer un sous-dossier", yes=True, no=True):
            return
        ok, _ = self._execute_storage_action(
            lambda: self.controller.freeze_dynamic_group(group),
            "figer un sous-dossier automatique")
        if ok:
            self._refresh_tree()

    def FreezeDynamic_Click(self, sender, args):
        tag = getattr(sender, "Tag", None)
        if not isinstance(tag, tuple) or len(tag) < 2:
            return
        obj = tag[1]
        if getattr(getattr(obj, "source", None), "mode", None) != PublicationSource.DYNAMIC:
            return
        if not forms.alert(
                "Figer les feuilles et les sous-dossiers de « {} » ?"
                "\nLes futures feuilles Revit ne seront plus ajoutées automatiquement."
                .format(obj.name),
                title="Export — rendre manuel", yes=True, no=True):
            return
        ok, _ = self._execute_storage_action(
            lambda: self.controller.freeze_dynamic(obj),
            "rendre ce dossier manuel")
        if ok:
            self._refresh_tree()

    def RenameFolder_Click(self, sender, args):
        # Le clic droit se rapporte au nœud sous le pointeur, même si la
        # sélection de gauche est restée sur un autre dossier.
        context_tag = getattr(sender, "Tag", None)
        if isinstance(context_tag, tuple) and len(context_tag) > 1:
            tags = [context_tag]
        else:
            tags = self._publication_selection_tags()
        if any(getattr(tag[1], "dynamic_virtual", False) for tag in tags):
            forms.alert("Sous-dossier calculé : rendez d'abord le parent manuel.",
                        title="Export")
            return
        if len(tags) != 1 or tags[0][0] not in ("FOLDER", "CARNET"):
            forms.alert("Sélectionnez un seul dossier à renommer.", title="Export")
            return
        tag = tags[0]
        folder = tag[1]
        if str(folder.id) == "default":
            forms.alert("Le dossier Général ne peut pas être renommé.",
                        title="Export")
            return
        new_name = forms.ask_for_string(
            default=folder.name, prompt="Nouveau nom du dossier :",
            title="Renommer le dossier")
        if new_name is None:
            return
        if not new_name.strip():
            forms.alert("Le nom du dossier ne peut pas être vide.", title="Export")
            return
        try:
            self.repository.rename_publication_folder(folder.id, new_name)
        except Exception as exc:
            forms.alert("Renommage impossible : {0}".format(exc), title="Export")
            return
        manager = self._drag_drop_manager
        expanded = manager._expanded()
        offset = manager._scroll_offset()
        selected_key = manager._key(tag)
        self._refresh_tree()
        manager._restore_expanded(expanded)
        manager._restore_scroll(offset)
        manager._select([selected_key])

    def DeleteNode_Click(self, sender, args):
        """Suppression ciblée dans la publication, jamais dans le projet Revit."""
        tags = self._publication_selection_tags()
        if not tags:
            forms.alert("Sélectionnez une mise en page ou un dossier à supprimer.",
                        title="Export")
            return
        if any(getattr(tag[2] if tag[0] == "SHEET" else tag[1],
                       "dynamic_virtual", False) for tag in tags):
            forms.alert("Ce contenu est calculé depuis Revit. Figez d'abord le "
                        "dossier automatique en manuel.", title="Export")
            return
        kinds = set(tag[0] for tag in tags)
        if len(kinds) != 1:
            forms.alert("Sélectionnez uniquement des mises en page ou uniquement "
                        "des dossiers.", title="Export")
            return
        kind = next(iter(kinds))
        if kind == "SHEET":
            refs = [(tag[2].id, tag[1].unique_id) for tag in tags]
            removed = self.repository.remove_sheets_from_publications(refs)
            if not removed:
                forms.alert("Aucune mise en page retirée.", title="Export")
                return
        elif kind == "FOLDER":
            if any(str(tag[1].id) == "default" for tag in tags):
                forms.alert("Le dossier Général ne peut pas être supprimé.",
                            title="Export")
                return
            if not forms.alert("Supprimer les dossiers sélectionnés ? "
                               "Les sous-dossiers doivent être vides.",
                               title="Export", yes=True, no=True):
                return
            removed = sum(bool(self.controller.delete_folder(tag[1].id))
                          for tag in tags)
        elif kind == "CARNET":
            if not forms.alert("Supprimer les dossiers de publication sélectionnés "
                               "et leurs références de feuilles ?",
                               title="Export", yes=True, no=True):
                return
            removed = sum(bool(self.repository.delete(tag[1].id))
                          for tag in tags)
        else:
            return
        if not removed:
            forms.alert("Suppression impossible : le dossier contient peut-être "
                        "des sous-dossiers.", title="Export")
            return
        self._selected_set = None
        self._selected_item = None
        self._selected_folder = None
        self._selected_kind = None
        self._drag_drop_manager._select([], notify=False)
        self._refresh_tree()
        self._set_no_selection()

    # Explorateur source Revit (les interactions de publication existantes
    # restent gérées indépendamment par PublicationTreeDragDrop).
    def SheetExplorerToggle_Click(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.toggle()

    def SheetExplorerSearch_Changed(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.refresh()

    def SheetExplorerGrouping_Changed(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.refresh()

    def SheetExplorerParameter_Changed(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.parameter_changed()

    def SheetExplorerValue_Changed(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.value_changed()

    def SheetExplorerFilter_Changed(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.refresh()

    def SheetExplorerSelection_Changed(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.selection_changed(args)

    def SheetExplorerClearSelection_Click(self, sender, args):
        explorer = getattr(self, "_sheet_explorer", None)
        if explorer is not None:
            explorer.clear_selection()

    def SheetExplorerAdd_Click(self, sender, args):
        explorer = getattr(self, "_sheet_explorer", None)
        if explorer is not None:
            explorer.add_to_current()

    def SheetExplorerDoubleClick(self, sender, args):
        explorer = getattr(self, "_sheet_explorer", None)
        if explorer is not None:
            explorer.add_to_current()
            args.Handled = True

    def SheetExplorerMouseDown(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.mouse_down(args)

    def SheetExplorerMouseMove(self, sender, args):
        if getattr(self, "_sheet_explorer", None):
            self._sheet_explorer.mouse_move(args)

