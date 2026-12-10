# -*- coding: utf-8 -*-
from __future__ import unicode_literals

"""Interface finale Étape 09 — création batch des plans de vente."""

import os
import time

from pyrevit import forms

from common.wpf_resources import load_resource_dictionary
from full_generation_service import propose_template_roles
from plans_vente.defaults import preferred_housing_parameter_index
from plans_vente.housing_filter import FILTER_OPERATORS
from plans_vente_advanced_window import PlansVenteAdvancedWindow
from plans_vente_progress_window import PlansVenteProgressSession


class ParameterChoice(object):
    def __init__(self, label, descriptor):
        self.label = label
        self.descriptor = descriptor


class FilterOperatorChoice(object):
    def __init__(self, key, label):
        self.key = key
        self.label = label

    def __str__(self):
        return self.label


class TemplateRoleChoice(object):
    def __init__(self, unique_id, label):
        self.unique_id = unique_id
        self.Label = label


class SheetTemplateChoice(object):
    def __init__(self, candidate):
        self.Candidate = candidate
        self.Label = candidate.label

    def __str__(self):
        return self.Label


class HousingRow(object):
    def __init__(self, housing):
        self.Housing = housing
        self.Key = housing.display_key
        self.Source = housing.source_name
        self.RoomCount = housing.room_count
        self.LevelCount = len(housing.level_names or [])
        self.Levels = housing.levels_label


class PlansVenteFinalWindow(forms.WPFWindow):

    UI_BUILD = "linked-rooms-v1.1"

    def __init__(self, controller, settings_service=None):
        self.controller = controller
        self._settings_service = settings_service
        self._project_settings_loaded = False
        self._parameter_choices = []
        self._active_descriptor = None
        self._all_housings = []
        self._filtered_housings = []
        self._housing_rows = []
        self._sheet_template_choices = []
        self._sheet_templates_loaded = False
        self._saved_template_roles = {}
        self._confirmed_template_roles = None
        self._template_role_catalog = None
        self._updating_template_roles = False
        self._role_detection_warning = ""
        self._template_inspection = None
        self._template_preview_path = None
        self._multilevel_mode = "sheet_per_level"
        self._multilevel_template_info = None
        self._busy = False
        self._analysis_warnings = []
        self._settings = {
            "skip_existing": True,
            "crop_margin_mm": 500.0,
            "auto_scale": True,
            "allowed_scales": [50, 75, 100, 125, 150],
            "detailed_report": True,
            "log_warnings": True,
            "building_parameter_name": "",
            "typology_parameter_name": "",
            "main_view_template_unique_id": "",
            "location_view_template_unique_id": "",
            "room_tag_type_unique_id": "",
            "dimension_type_unique_id": "",
        }

        current_dir = os.path.dirname(__file__)
        xaml_path = os.path.join(
            current_dir,
            "plans_vente_final.xaml",
        )
        forms.WPFWindow.__init__(self, xaml_path)

        self._load_theme()
        self._load_filter_operators()
        self._load_context()

    def _load_theme(self):
        panel_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..")
        )
        extension_dir = os.path.abspath(
            os.path.join(panel_dir, "..", "..")
        )
        resource_path = os.path.join(
            extension_dir,
            "resources",
            "ui",
            "taa_theme.xaml",
        )
        load_resource_dictionary(self, resource_path)

    def _load_filter_operators(self):
        choices = [
            FilterOperatorChoice(key, label)
            for key, label in FILTER_OPERATORS
        ]
        self.FilterOperatorCombo.ItemsSource = choices
        self.FilterOperatorCombo.SelectedIndex = 0 if choices else -1

    def _load_context(self):
        self.StatusText.Text = "Lecture des pièces et paramètres..."
        try:
            include_links = bool(getattr(self.IncludeLinksCheck, "IsChecked", False))
            context = self.controller.load_context(include_links=include_links)
            self._analysis_warnings = list(getattr(context, "warnings", []) or [])
        except Exception as error:
            self.StatusText.Text = "Impossible de lire les pièces."
            forms.alert(
                str(error),
                title="Plans de vente",
                warn_icon=True,
            )
            self.CreateBatchButton.IsEnabled = False
            return

        self._parameter_choices = self._build_parameter_choices(
            context.parameters
        )
        self.FilterParameterCombo.ItemsSource = self._parameter_choices

        if not self._parameter_choices:
            self.StatusText.Text = (
                "Aucun paramètre texte n'a été trouvé sur les pièces."
            )
            self.CreateBatchButton.IsEnabled = False
            return

        preferred_index = preferred_housing_parameter_index(
            context.parameters
        )
        if preferred_index < 0 or preferred_index >= len(
            self._parameter_choices
        ):
            preferred_index = 0

        if (
            self._settings_service is not None
            and not self._project_settings_loaded
        ):
            try:
                saved = self._settings_service.load()
                self._settings.update(dict(saved.get("settings") or {}))
                self._saved_template_roles = saved.get("template_roles", {})
                restored = self._settings_service.match_descriptor(
                    saved.get("active_parameter"),
                    context.parameters,
                )
                if restored is not None:
                    for index, choice in enumerate(self._parameter_choices):
                        candidate = getattr(choice, "descriptor", None)
                        if (
                            candidate is restored
                            or getattr(candidate, "identity_key", None)
                            == getattr(restored, "identity_key", None)
                        ):
                            preferred_index = index
                            break
            except Exception as error:
                self._analysis_warnings.append(
                    "Options avancées non restaurées : {}".format(
                        str(error) or repr(error)
                    )
                )
            self._project_settings_loaded = True

        self._active_descriptor = (
            self._parameter_choices[preferred_index].descriptor
        )
        self.FilterParameterCombo.SelectedIndex = preferred_index

        self._analyze_housings()
        self._load_sheet_templates()

    @staticmethod
    def _build_parameter_choices(descriptors):
        descriptors = list(descriptors or [])
        counts = {}
        for descriptor in descriptors:
            key = descriptor.name.lower()
            counts[key] = counts.get(key, 0) + 1

        choices = []
        for descriptor in descriptors:
            label = descriptor.name
            if counts.get(descriptor.name.lower(), 0) > 1:
                label = "{} [{}]".format(
                    descriptor.name,
                    PlansVenteFinalWindow._identity_label(descriptor),
                )
            choices.append(ParameterChoice(label, descriptor))
        return choices

    @staticmethod
    def _identity_label(descriptor):
        kind = getattr(descriptor, "identity_kind", "")
        if kind == "SHARED_GUID":
            return "partagé"
        if kind == "BUILT_IN":
            return "Revit"
        if kind == "DEFINITION":
            return "projet"
        return "nom"

    def _analyze_housings(self):
        if self._active_descriptor is None:
            return

        self.StatusText.Text = (
            "Analyse des logements avec « {} »...".format(
                self._active_descriptor.name
            )
        )
        try:
            result = self.controller.analyze(
                self._active_descriptor
            )
        except Exception as error:
            self._all_housings = []
            self._filtered_housings = []
            self._refresh_scope()
            forms.alert(
                str(error),
                title="Plans de vente — Analyse",
                warn_icon=True,
            )
            return

        self._all_housings = list(result.housings or [])
        self._refresh_scope()

        message = "{} logement(s), {} pièce(s) affectée(s).".format(
            result.housing_count,
            result.room_count,
        )
        if result.empty_value_count:
            message += " {} pièce(s) sans identifiant ignorée(s).".format(
                result.empty_value_count
            )
        if self._analysis_warnings:
            message += "\n" + "\n".join(self._analysis_warnings)
        self.StatusText.Text = message

    def IncludeLinksChanged(self, sender, args):
        if not hasattr(self, "HousingGrid") or self._busy:
            return
        self._all_housings = []
        self._filtered_housings = []
        self._active_descriptor = None
        self._refresh_scope()
        self._load_context()

    def ScopeModeChanged(self, sender, args):
        if not hasattr(self, "FilterPanel"):
            return
        filtered = bool(
            getattr(self.FilteredHousingRadio, "IsChecked", False)
        )
        self.FilterPanel.IsEnabled = filtered
        self._refresh_scope()

    def FilterChoiceChanged(self, sender, args):
        if not hasattr(self, "FilterValueTextBox"):
            return
        operator = self._selected_filter_operator()
        no_value = operator in ("is_empty", "is_not_empty")
        self.FilterValueTextBox.IsEnabled = not no_value
        self._refresh_scope()

    def FilterValueChanged(self, sender, args):
        if not hasattr(self, "HousingGrid"):
            return
        self._refresh_scope()

    def _refresh_scope(self):
        housings = list(self._all_housings or [])
        filtered_mode = bool(
            getattr(self.FilteredHousingRadio, "IsChecked", False)
        )

        if filtered_mode and housings:
            item = self.FilterParameterCombo.SelectedItem
            descriptor = (
                getattr(item, "descriptor", None)
                if item is not None
                else None
            )
            operator = self._selected_filter_operator()
            expected = str(
                getattr(self.FilterValueTextBox, "Text", "") or ""
            )

            if descriptor is not None and operator:
                try:
                    housings = self.controller.filter_housings(
                        housings,
                        descriptor,
                        operator,
                        expected,
                    )
                except Exception as error:
                    housings = []
                    self.StatusText.Text = (
                        "Filtre invalide : {}"
                    ).format(str(error) or repr(error))

        self._filtered_housings = list(housings)
        self._housing_rows = [
            HousingRow(housing)
            for housing in self._filtered_housings
        ]
        self.HousingGrid.ItemsSource = self._housing_rows

        count = len(self._filtered_housings)
        total = len(self._all_housings)
        if filtered_mode:
            self.ScopeSummaryText.Text = (
                "{} logement(s) correspondant(s) seront traités."
            ).format(count)
        else:
            self.ScopeSummaryText.Text = (
                "{} logement(s) détecté(s) seront traités."
            ).format(count)

        self.HousingGridCaption.Text = (
            "Affichage de {} logement(s) sur {}"
        ).format(count, total)

        self._refresh_creation_state()

    def _selected_filter_operator(self):
        item = self.FilterOperatorCombo.SelectedItem
        return getattr(item, "key", "") if item is not None else ""

    def SheetTemplateDropDownOpened(self, sender, args):
        if not self._sheet_templates_loaded:
            self._load_sheet_templates()

    def _load_sheet_templates(self):
        try:
            candidates = self.controller.sheet_templates()
        except Exception as error:
            self._sheet_template_choices = []
            self.SheetTemplateCombo.ItemsSource = []
            self.TemplateDetailsText.Text = (
                "Erreur de lecture des feuilles : {}"
            ).format(str(error) or repr(error))
            return

        self._sheet_template_choices = [
            SheetTemplateChoice(candidate)
            for candidate in candidates
        ]
        self.SheetTemplateCombo.ItemsSource = (
            self._sheet_template_choices
        )
        self._sheet_templates_loaded = True

        self.SheetTemplateCombo.SelectedIndex = -1
        if self._sheet_template_choices:
            self.TemplateDetailsText.Text = (
                "Choisissez la feuille qui sert de modèle de plan de vente."
            )
            self.TemplatePreviewTitle.Text = (
                "Aucun modèle sélectionné"
            )
        else:
            self.TemplateDetailsText.Text = (
                "Aucune feuille modèle n'a été trouvée."
            )
        self._refresh_creation_state()

    def _clear_main_view_zone_line_styles(self):
        combo = getattr(self, "MainViewZoneLineStyleCombo", None)
        if combo is None:
            return
        try:
            combo.ItemsSource = []
            combo.SelectedIndex = -1
            combo.IsEnabled = False
        except Exception:
            pass

    def _load_main_view_zone_line_styles(self, choice):
        combo = getattr(self, "MainViewZoneLineStyleCombo", None)
        if combo is None:
            return

        self._clear_main_view_zone_line_styles()
        if choice is None:
            return

        try:
            diagnostic = self.controller.diagnose_template_zones(
                choice.unique_id,
                subcategory_name="Cartouches",
                template_roles=self._confirmed_template_roles,
            )
            style_counts = diagnostic.get("style_counts", {}) or {}
            styles = sorted(
                [str(name) for name in style_counts.keys() if str(name).strip()],
                key=lambda value: value.lower(),
            )
        except Exception:
            styles = []

        combo.ItemsSource = styles
        combo.IsEnabled = bool(styles)
        if not styles:
            return

        preferred = None
        for candidate in styles:
            if candidate.strip().lower() == "<lignes>":
                preferred = candidate
                break
        if preferred is None:
            for candidate in styles:
                if candidate.strip().lower() == "cartouches":
                    preferred = candidate
                    break
        if preferred is None:
            preferred = styles[0]

        try:
            combo.SelectedItem = preferred
        except Exception:
            combo.SelectedIndex = 0

    def _selected_main_view_zone_line_style(self):
        combo = getattr(self, "MainViewZoneLineStyleCombo", None)
        if combo is None:
            return ""
        try:
            selected = combo.SelectedItem
        except Exception:
            selected = None
        return str(selected or "").strip()

    def _invalidate_template_confirmation(self):
        self._confirmed_template_roles = None
        self._template_inspection = None
        self._multilevel_template_info = None
        self._clear_main_view_zone_line_styles()
        self._clear_preview_overlays()
        self._refresh_creation_state()

    def SheetTemplateChanged(self, sender, args):
        self._invalidate_template_confirmation()
        self._template_preview_path = None
        self._show_sheet_preview(None, None)
        self._template_role_catalog = None
        self.TemplateRolesPanel.IsEnabled = False
        self.LocationFillCombo.IsEnabled = False
        self.LocationFillCombo.ItemsSource = []
        for combo in self._template_role_combos():
            combo.ItemsSource = []

        choice = self._selected_sheet_template()
        if choice is None or self._active_descriptor is None:
            self.TemplateDetailsText.Text = "Choisissez une feuille modèle."
            self.TemplatePreviewTitle.Text = "Aucun modèle sélectionné"
            return

        self.TemplatePreviewTitle.Text = choice.label
        try:
            self._show_template_activity("Lecture des hachures de la feuille modèle…")
            catalog = self.controller.template_role_catalog(choice.unique_id)
        except Exception as error:
            self.TemplateDetailsText.Text = "Lecture de la feuille impossible : {}".format(error)
            self.StatusText.Text = "Feuille modèle indisponible."
            return
        finally:
            self._hide_template_activity()
        self._template_role_catalog = catalog
        views = [TemplateRoleChoice(uid, label) for uid, label in catalog["views"]]
        self.StatusText.Text = "Choisissez la hachure de repérage."
        if not views:
            self.TemplateDetailsText.Text = "La feuille modèle doit contenir au moins un plan d'étage."
            return

        self.FirstMainPlanCombo.ItemsSource = views
        self.SecondMainPlanCombo.ItemsSource = [TemplateRoleChoice("", "Aucun")] + views
        self.LocationPlanCombo.ItemsSource = views
        fills = [TemplateRoleChoice(uid, label) for uid, label in catalog["types"]]
        self.LocationFillCombo.ItemsSource = fills + [TemplateRoleChoice("", "Sans repérage")]
        self.LocationFillCombo.IsEnabled = True
        self.TemplateDetailsText.Text = (
            "Choisissez le type de zone remplie utilisé pour la hachure."
            if fills else "Aucune hachure sur les plans placés. Choisissez Sans repérage."
        )

        saved = self._saved_template_roles.get(str(choice.unique_id))
        if not isinstance(saved, dict):
            return
        fill_uid = saved.get("filled_region_type_unique_id")
        if not self._select_role_choice(self.LocationFillCombo, fill_uid):
            self.TemplateDetailsText.Text = "La hachure mémorisée a changé. Choisissez un type."
            return
        # La sélection de la hachure déclenche la proposition. Les rôles
        # mémorisés la remplacent uniquement si tous les choix sont valides.
        self._updating_template_roles = True
        try:
            main_ids = saved.get("main_view_unique_ids")
            if not isinstance(main_ids, list) or len(main_ids) not in (1, 2):
                valid = False
            else:
                desired = [main_ids[0], main_ids[1] if len(main_ids) == 2 else "",
                           saved.get("location_view_unique_id", "")]
                valid = all([
                    self._select_role_choice(combo, uid)
                    for combo, uid in zip(self._template_role_combos(), desired)
                ])
        finally:
            self._updating_template_roles = False
        if valid and self._apply_confirmed_template(choice, saved):
            return
        self.LocationFillChanged(None, None)
        self.TemplateDetailsText.Text = (
            "Les rôles mémorisés ne correspondent plus à la feuille. "
            + self.TemplateDetailsText.Text
        )

    def _template_role_combos(self):
        return (self.FirstMainPlanCombo, self.SecondMainPlanCombo, self.LocationPlanCombo)

    @staticmethod
    def _select_role_choice(combo, unique_id):
        if unique_id is None:
            combo.SelectedIndex = -1
            return False
        if not unique_id:
            for index, item in enumerate(combo.ItemsSource or []):
                if not item.unique_id:
                    combo.SelectedIndex = index
                    return True
            combo.SelectedIndex = -1
            return True
        for index, item in enumerate(combo.ItemsSource or []):
            if item.unique_id == unique_id:
                combo.SelectedIndex = index
                return True
        combo.SelectedIndex = -1
        return False

    def LocationFillChanged(self, sender, args):
        fill = self.LocationFillCombo.SelectedItem
        catalog = self._template_role_catalog
        if self._updating_template_roles or fill is None or catalog is None:
            return

        self._invalidate_template_confirmation()
        self.TemplateRolesPanel.IsEnabled = True
        self.LocationPlanCombo.IsEnabled = bool(fill.unique_id)
        main_ids, location_id, self._role_detection_warning = propose_template_roles(
            catalog, fill.unique_id
        )

        self._updating_template_roles = True
        try:
            self._select_role_choice(self.LocationPlanCombo, location_id)
            self._select_role_choice(self.FirstMainPlanCombo, main_ids[0] if main_ids else "")
            self._select_role_choice(self.SecondMainPlanCombo, main_ids[1] if len(main_ids) == 2 else "")
        finally:
            self._updating_template_roles = False
        self._show_role_confirmation_state()

    def TemplateRoleChanged(self, sender, args):
        if self._updating_template_roles or self.LocationFillCombo.SelectedItem is None:
            return
        self._invalidate_template_confirmation()
        selected_uid = getattr(sender.SelectedItem, "unique_id", "")
        if selected_uid:
            self._updating_template_roles = True
            try:
                for combo in self._template_role_combos():
                    if combo != sender and getattr(combo.SelectedItem, "unique_id", "") == selected_uid:
                        self._select_role_choice(combo, "")
            finally:
                self._updating_template_roles = False
        self._show_role_confirmation_state()

    def _selected_template_roles(self):
        template = self._selected_sheet_template()
        fill = self.LocationFillCombo.SelectedItem
        first, second, location = [
            getattr(combo.SelectedItem, "unique_id", "")
            for combo in self._template_role_combos()
        ]
        if template is None or fill is None or not first:
            return None
        if bool(fill.unique_id) != bool(location):
            return None
        mains = [first] + ([second] if second else [])
        assigned = mains + ([location] if location else [])
        if (
            len(assigned) != len(set(assigned))
            or set(assigned) != set(uid for uid, _label in self._template_role_catalog["views"])
        ):
            return None
        return {
            "sheet_unique_id": str(template.unique_id),
            "main_view_unique_ids": mains,
            "location_view_unique_id": location,
            "filled_region_type_unique_id": fill.unique_id,
        }

    def _show_role_confirmation_state(self):
        ready = self._selected_template_roles() is not None
        self.ConfirmTemplateRolesButton.IsEnabled = ready
        self.TemplateDetailsText.Text = "\n".join(filter(None, [
            self._role_detection_warning,
            "Vérifiez les vues et confirmez les rôles." if ready else
            "Attribuez un rôle distinct à chaque plan d'étage placé.",
        ]))

    def ConfirmTemplateRoles_Click(self, sender, args):
        roles = self._selected_template_roles()
        if roles is None:
            return
        if not self._apply_confirmed_template(self._selected_sheet_template(), roles):
            return
        self._saved_template_roles[roles["sheet_unique_id"]] = roles
        if self._settings_service is not None:
            try:
                self._settings_service.save(
                    self._settings, self._active_descriptor, self._saved_template_roles
                )
            except Exception:
                self.TemplateDetailsText.Text += (
                    "\nLes rôles sont confirmés pour cette session. "
                    "Impossible de les mémoriser pour le projet."
                )

    def _show_template_activity(self, message):
        from System import Action
        from System.Windows import Visibility
        from System.Windows.Threading import DispatcherPriority

        self.TemplateActivityBar.Visibility = Visibility.Visible
        self.StatusText.Text = message
        self.UpdateLayout()
        self.Dispatcher.Invoke(DispatcherPriority.Render, Action(lambda: None))

    def _hide_template_activity(self):
        from System.Windows import Visibility

        self.TemplateActivityBar.Visibility = Visibility.Collapsed

    def _apply_confirmed_template(self, choice, roles):
        try:
            inspection = (
                self.controller.inspect_full_generation_template(
                    choice.unique_id,
                    self._active_descriptor,
                    template_roles=roles,
                )
            )
            template_mode = self.controller.detect_multilevel_template_mode(
                choice.unique_id, template_roles=roles
            )
            self._template_inspection = inspection
            self._confirmed_template_roles = roles
            self._multilevel_template_info = template_mode
            self._multilevel_mode = str(
                template_mode.get("mode", "sheet_per_level")
            )
        except Exception as error:
            self.TemplateDetailsText.Text = (
                "Modèle non exploitable : {}"
            ).format(str(error) or repr(error))
            self.TemplatePreviewTitle.Text = choice.label
            self._show_sheet_preview(None, None)
            self._refresh_creation_state()
            return False

        self.ConfirmTemplateRolesButton.IsEnabled = False
        self.TemplatePreviewTitle.Text = (
            inspection.template_sheet_label
        )
        self._load_main_view_zone_line_styles(choice)
        if self._template_preview_path:
            self._show_sheet_preview(self._template_preview_path, inspection)
        else:
            try:
                self._show_template_activity("Préparation de l’aperçu de la feuille modèle…")
                self._export_and_show_sheet_preview(choice, inspection)
            finally:
                self._hide_template_activity()
        self.TemplateDetailsText.Text = (
            "Rôles confirmés\n"
            "Échelle logement : 1:{}\n"
            "Nomenclatures : {}\n"
            "Repérage : {}\n"
            "Étiquette : {}\n"
            "Cote : {}"
        ).format(
            inspection.reference_scale or "?",
            len(inspection.schedule_names),
            inspection.location_view_name or "sans repérage",
            inspection.room_tag_type_name or "non détecté",
            inspection.dimension_type_name or "non détecté",
        )
        if self._multilevel_template_info is not None:
            self.TemplateDetailsText.Text += (
                "\nMulti-niveaux : {}"
            ).format(
                self._multilevel_template_info.get(
                    "summary",
                    "comportement automatique",
                )
            )
            if hasattr(self, "MultiLevelInfoText"):
                self.MultiLevelInfoText.Text = (
                    self._multilevel_template_info.get(
                        "summary",
                        "Comportement multi-niveaux détecté automatiquement.",
                    )
                )

        if inspection.warnings:
            self.TemplateDetailsText.Text += (
                "\n\nÀ vérifier :\n- {}"
            ).format(
                "\n- ".join(
                    str(item)
                    for item in inspection.warnings
                    if str(item).strip()
                )
            )
            self.StatusText.Text = (
                "Modèle analysé avec {} avertissement(s)."
            ).format(len(inspection.warnings))
        else:
            self.StatusText.Text = "Feuille modèle prête."

        self._refresh_creation_state()
        return True

    def TemplatePreviewOverlay_SizeChanged(self, sender, args):
        if self._template_inspection is not None:
            self._render_preview_overlays()

    def _export_and_show_sheet_preview(self, choice, inspection):
        import tempfile

        try:
            base_name = "OutilsTAA_PDV_preview_{}".format(
                abs(hash(str(choice.unique_id or "")))
            )
            output_base = os.path.join(
                tempfile.gettempdir(),
                base_name,
            )
            image_path = self.controller.export_sheet_preview(
                choice.unique_id,
                output_base,
            )
            self._template_preview_path = image_path
            self._show_sheet_preview(image_path, inspection)
        except Exception as error:
            self._template_preview_path = None
            self._show_sheet_preview(None, inspection)
            self.StatusText.Text = (
                "Feuille analysée, mais aperçu image indisponible : {}"
            ).format(str(error) or repr(error))

    def _show_sheet_preview(self, image_path, inspection):
        from System.Windows import Visibility

        preview_placeholder = getattr(
            self,
            "TemplatePreviewPlaceholder",
            None,
        )
        bitmap = self._load_bitmap(image_path)
        if bitmap is None:
            if hasattr(self, "TemplatePreviewImage"):
                self.TemplatePreviewImage.Source = None
            if preview_placeholder is not None:
                preview_placeholder.Visibility = Visibility.Visible
            self._clear_preview_overlays()
            return

        self.TemplatePreviewImage.Source = bitmap
        if preview_placeholder is not None:
            preview_placeholder.Visibility = Visibility.Collapsed
        self._render_preview_overlays()

    @staticmethod
    def _load_bitmap(image_path):
        if not image_path or not os.path.exists(image_path):
            return None
        try:
            from System import Uri, UriKind
            from System.Windows.Media.Imaging import (
                BitmapCacheOption,
                BitmapImage,
            )

            bitmap = BitmapImage()
            bitmap.BeginInit()
            bitmap.CacheOption = BitmapCacheOption.OnLoad
            bitmap.UriSource = Uri(
                os.path.abspath(image_path),
                UriKind.Absolute,
            )
            bitmap.EndInit()
            bitmap.Freeze()
            return bitmap
        except Exception:
            return None

    def _clear_preview_overlays(self):
        for name in (
            "TemplatePreviewOverlay",
        ):
            canvas = getattr(self, name, None)
            if canvas is None:
                continue
            try:
                canvas.Children.Clear()
            except Exception:
                pass

    def _render_preview_overlays(self):
        inspection = self._template_inspection
        if (
            inspection is None
            or not getattr(inspection, "preview_bounds", None)
            or not getattr(inspection, "preview_items", None)
        ):
            self._clear_preview_overlays()
            return

        self._render_overlay_canvas(
            self.TemplatePreviewOverlay,
            inspection,
            compact=True,
        )

    def _render_overlay_canvas(self, canvas, inspection, compact=False):
        from System.Windows import FontWeights, Thickness, TextWrapping
        from System.Windows.Controls import Canvas, TextBlock
        from System.Windows.Media import Brushes
        from System.Windows.Shapes import Rectangle

        try:
            canvas.Children.Clear()
            width = float(canvas.ActualWidth or 0.0)
            height = float(canvas.ActualHeight or 0.0)
        except Exception:
            return
        if width <= 10.0 or height <= 10.0:
            return

        bounds = inspection.preview_bounds
        if len(bounds) != 4:
            return
        min_x, min_y, max_x, max_y = [float(v) for v in bounds]
        sheet_width = max_x - min_x
        sheet_height = max_y - min_y
        if sheet_width <= 0.0 or sheet_height <= 0.0:
            return

        scale = min(width / sheet_width, height / sheet_height)
        draw_w = sheet_width * scale
        draw_h = sheet_height * scale
        origin_x = (width - draw_w) / 2.0
        origin_y = (height - draw_h) / 2.0

        labels = {
            "main_view": "Vue logement 1",
            "main_view_extra": "Vue logement 2",
            "location_view": "Repérage",
            "schedule": "Nomenclature",
            "legend": "Légende",
        }

        for item in inspection.preview_items or []:
            kind = str(item.get("kind", "") or "")
            if kind not in labels:
                continue

            try:
                item_min_x = float(item.get("min_x"))
                item_min_y = float(item.get("min_y"))
                item_max_x = float(item.get("max_x"))
                item_max_y = float(item.get("max_y"))
            except Exception:
                continue

            left = origin_x + ((item_min_x - min_x) * scale)
            top = origin_y + ((max_y - item_max_y) * scale)
            item_w = max(4.0, (item_max_x - item_min_x) * scale)
            item_h = max(4.0, (item_max_y - item_min_y) * scale)

            rect = Rectangle()
            rect.Width = item_w
            rect.Height = item_h
            rect.StrokeThickness = 3.0 if not compact else 2.0
            rect.Stroke = (
                Brushes.OrangeRed
                if kind in ("main_view", "main_view_extra")
                else (
                    Brushes.DarkOrange
                    if kind == "location_view"
                    else (
                        Brushes.DimGray
                        if kind == "legend"
                        else Brushes.DodgerBlue
                    )
                )
            )
            rect.Fill = Brushes.Transparent
            Canvas.SetLeft(rect, left)
            Canvas.SetTop(rect, top)
            canvas.Children.Add(rect)

            if compact and item_w < 45.0:
                continue

            label = TextBlock()
            label.Text = labels[kind]
            label.FontSize = 11.0
            label.FontWeight = FontWeights.SemiBold
            label.Foreground = rect.Stroke
            label.Background = Brushes.White
            label.Padding = Thickness(3, 1, 3, 1)
            label.TextWrapping = TextWrapping.NoWrap
            Canvas.SetLeft(label, left + 3.0)
            Canvas.SetTop(label, max(0.0, top - 20.0))
            canvas.Children.Add(label)

    def _selected_sheet_template(self):
        item = self.SheetTemplateCombo.SelectedItem
        return (
            getattr(item, "Candidate", None)
            if item is not None
            else None
        )

    def _refresh_creation_state(self):
        if hasattr(self, "IncludeLinksCheck"):
            self.IncludeLinksCheck.IsEnabled = not self._busy
        if not hasattr(self, "CreateBatchButton"):
            return

        count = len(self._filtered_housings or [])
        ready = (
            count > 0
            and self._active_descriptor is not None
            and self._selected_sheet_template() is not None
            and self._template_inspection is not None
            and self._confirmed_template_roles is not None
            and not self._busy
        )
        self.CreateBatchButton.IsEnabled = bool(ready)

        if count == 1:
            self.CreateBatchButton.Content = (
                "Créer le plan de vente"
            )
        else:
            self.CreateBatchButton.Content = (
                "Créer les {} plans de vente".format(count)
            )

        self.CreationInfoText.Text = (
            "{} logement(s) sélectionné(s).".format(count)
        )

    def AdvancedOptions_Click(self, sender, args):
        try:
            main_view_templates = self.controller.main_view_templates()
            location_view_templates = self.controller.location_view_templates()
            room_tag_types = self.controller.room_tag_types()
            dimension_types = self.controller.dimension_types()
        except Exception as error:
            forms.alert(
                "Impossible de charger les gabarits et types Revit :\n\n{}"
                .format(str(error) or repr(error)),
                title="Plans de vente — Options avancées",
                warn_icon=True,
            )
            return

        dialog = PlansVenteAdvancedWindow(
            parameter_choices=self._parameter_choices,
            active_descriptor=self._active_descriptor,
            settings=self._settings,
            owner=self,
            main_view_templates=main_view_templates,
            location_view_templates=location_view_templates,
            room_tag_types=room_tag_types,
            dimension_types=dimension_types,
        )
        dialog.ShowDialog()
        if not dialog.accepted:
            return

        previous_key = getattr(
            self._active_descriptor,
            "identity_key",
            None,
        )
        new_descriptor = dialog.active_descriptor
        new_key = getattr(new_descriptor, "identity_key", None)

        self._settings = dict(dialog.settings)
        self._active_descriptor = new_descriptor

        if self._settings_service is not None:
            try:
                self._settings_service.save(
                    self._settings,
                    self._active_descriptor,
                )
            except Exception as error:
                forms.alert(
                    "Les options ont été appliquées mais n'ont pas pu être "
                    "mémorisées pour ce projet :\n\n{}"
                    .format(str(error) or repr(error)),
                    title="Plans de vente — Options avancées",
                    warn_icon=True,
                )

        new_index = self._parameter_choice_index(
            new_descriptor
        )
        if new_index >= 0:
            self.FilterParameterCombo.SelectedIndex = new_index

        if previous_key != new_key:
            self._analyze_housings()
            # Le contrat du modèle dépend du paramètre logement actif.
            self.SheetTemplateChanged(None, None)
        else:
            self._refresh_scope()
            self._refresh_creation_state()

        self.StatusText.Text = (
            "Options avancées enregistrées."
        )

    def _parameter_choice_index(self, descriptor):
        target = getattr(descriptor, "identity_key", None)
        for index, choice in enumerate(self._parameter_choices):
            candidate = getattr(choice, "descriptor", None)
            if candidate is descriptor:
                return index
            if (
                target
                and getattr(candidate, "identity_key", None) == target
            ):
                return index
        return -1

    def _resolve_output_name_collisions(self, housings):
        """Demande un libellé uniquement lorsque plusieurs sources partagent le même numéro."""
        housings = list(housings or [])
        for housing in housings:
            try:
                housing.set_output_disambiguator("")
            except Exception:
                pass

        groups = {}
        for housing in housings:
            number = str(
                getattr(housing, "filter_key", "")
                or getattr(housing, "display_key", "")
                or ""
            ).strip()
            if not number:
                continue
            groups.setdefault(number.lower(), []).append(housing)

        duplicates = [
            group for group in groups.values()
            if len(group) > 1
        ]
        if not duplicates:
            return True

        forbidden = set('\\/:{}[];<>?`~|')
        for group in duplicates:
            number = str(
                getattr(group[0], "filter_key", "")
                or getattr(group[0], "display_key", "")
                or ""
            ).strip()
            used = set()

            for housing in group:
                source = str(
                    getattr(housing, "source_name", "")
                    or "Source inconnue"
                ).strip()

                while True:
                    value = forms.ask_for_string(
                        default="",
                        prompt=(
                            "Le numéro de logement « {} » existe dans plusieurs "
                            "sources.\n\nSource à différencier :\n{}\n\n"
                            "Saisissez le texte à ajouter au nom de sortie "
                            "(ex. BAT A, BAT B)."
                        ).format(number, source),
                        title="Plans de vente — Numéro logement en doublon",
                    )

                    if value is None:
                        forms.alert(
                            "Création annulée : les logements portant le numéro "
                            "« {} » doivent être différenciés.".format(number),
                            title="Plans de vente",
                            warn_icon=True,
                        )
                        return False

                    label = str(value or "").strip()
                    if not label:
                        forms.alert(
                            "Saisissez un texte de différenciation pour « {} ».".format(
                                number
                            ),
                            title="Plans de vente",
                            warn_icon=True,
                        )
                        continue

                    invalid = sorted(set(label).intersection(forbidden))
                    if invalid:
                        forms.alert(
                            "Le texte contient des caractères interdits dans les "
                            "noms Revit : {}".format(" ".join(invalid)),
                            title="Plans de vente",
                            warn_icon=True,
                        )
                        continue

                    if label.lower() in used:
                        forms.alert(
                            "Le libellé « {} » est déjà utilisé pour ce numéro. "
                            "Choisissez un libellé différent.".format(label),
                            title="Plans de vente",
                            warn_icon=True,
                        )
                        continue

                    used.add(label.lower())
                    housing.set_output_disambiguator(label)
                    break

        return True

    def CreateBatch_Click(self, sender, args):
        if self._busy:
            return

        template = self._selected_sheet_template()
        if (
            template is None
            or self._active_descriptor is None
            or self._template_inspection is None
            or self._confirmed_template_roles is None
        ):
            forms.alert(
                "Confirmez les rôles de la feuille modèle avant de lancer la création.",
                title="Plans de vente",
                warn_icon=True,
            )
            return

        line_style = self._selected_main_view_zone_line_style()
        if not line_style:
            forms.alert(
                "Choisissez le style de ligne utilisé pour dessiner les zones "
                "des vues principales sur la feuille modèle.",
                title="Plans de vente — Zones principales",
                warn_icon=True,
            )
            return

        try:
            zone_diagnostic = self.controller.diagnose_template_zones(
                template.unique_id,
                subcategory_name=line_style,
                template_roles=self._confirmed_template_roles,
            )
        except Exception as error:
            forms.alert(
                "Impossible de valider les zones des vues principales :\n\n{}"
                .format(str(error) or repr(error)),
                title="Plans de vente — Zones principales",
                warn_icon=True,
            )
            return

        zone_views = list(zone_diagnostic.get("views", []) or [])
        invalid_zone_views = [
            item for item in zone_views
            if item.get("zone") is None
        ]
        if not zone_views or invalid_zone_views:
            missing = ", ".join(
                str(item.get("index", "?"))
                for item in invalid_zone_views
            )
            forms.alert(
                (
                    "La feuille modèle ne définit pas correctement les zones "
                    "des vues principales avec le style « {} ».\n\n"
                    "Vue(s) sans rectangle fermé : {}"
                ).format(
                    line_style,
                    missing or "toutes",
                ),
                title="Plans de vente — Zones principales",
                warn_icon=True,
            )
            return

        selected = list(self._filtered_housings or [])
        if not selected:
            forms.alert(
                "Aucun logement ne correspond à la portée choisie.",
                title="Plans de vente",
                warn_icon=True,
            )
            return

        if not self._resolve_output_name_collisions(selected):
            return

        multilevel = [
            housing
            for housing in selected
            if len(housing.level_names or []) > 1
        ]
        single_level = [
            housing
            for housing in selected
            if len(housing.level_names or []) <= 1
        ]

        deferred_multilevel = []
        if self._multilevel_mode == "sheet_per_level":
            processable = list(single_level)
            for housing in multilevel:
                processable.extend(
                    self.controller.split_housing_by_level(housing)
                )
        else:
            # Modèle avec 2 vues logement : une feuille unique multi-niveaux.
            processable = list(single_level) + list(multilevel)

        existing_count = 0
        if self._settings.get("skip_existing", True):
            for housing in processable:
                try:
                    if self.controller.plan_exists(housing.key):
                        existing_count += 1
                except Exception:
                    pass

        message = (
            "Créer les plans de vente maintenant ?\n\n"
            "Feuille modèle : {}\n"
            "Zones principales : {} — {} rectangle(s) validé(s)\n"
            "Logements correspondant au filtre : {}\n"
            "Sorties à générer : {}\n"
            "Plans existants à ignorer : {}\n"
            "Logements multi-niveaux reportés : {}\n\n"
            "Chaque logement est généré dans sa propre transaction complète. "
            "Un échec sur un logement n'interrompt pas les suivants."
        ).format(
            template.label,
            line_style,
            len(zone_views),
            len(selected),
            len(processable),
            existing_count,
            len(deferred_multilevel),
        )

        confirmed = forms.alert(
            message,
            title="Plans de vente — Création par lot",
            yes=True,
            no=True,
        )
        if not confirmed:
            return

        self._run_batch(
            processable,
            deferred_multilevel,
            template,
        )

    def _run_batch(
        self,
        processable,
        deferred_multilevel,
        template,
    ):
        self._busy = True
        self._refresh_creation_state()
        batch_started_at = time.time()

        created = []
        skipped = []
        failures = []
        warnings = list(self._analysis_warnings)

        total = len(processable)
        try:
            with PlansVenteProgressSession(self, total) as progress:
                for index, housing in enumerate(processable, 1):
                    self.StatusText.Text = (
                        "Création {}/{} — {}..."
                    ).format(index, total, housing.key)

                    progress.update_progress(
                        float(index - 1) / float(max(1, total)),
                        index,
                        housing_key=housing.report_label,
                        phase="Préparation",
                        message="Préparation du plan de vente {}…".format(
                            housing.key
                        ),
                        item_label="Analyse du logement",
                    )

                    def _progress_callback(
                        fraction,
                        phase,
                        item_label,
                        message,
                        _index=index,
                        _housing_key=housing.report_label,
                    ):
                        try:
                            local_fraction = float(fraction)
                        except Exception:
                            local_fraction = 0.0
                        local_fraction = max(
                            0.0,
                            min(local_fraction, 1.0),
                        )
                        overall_fraction = (
                            float(_index - 1) + local_fraction
                        ) / float(max(1, total))
                        progress.update_progress(
                            overall_fraction,
                            _index,
                            housing_key=_housing_key,
                            phase=phase,
                            message=message,
                            item_label=item_label,
                        )

                    if self._settings.get("skip_existing", True):
                        try:
                            if self.controller.plan_exists(housing.key):
                                skipped.append(
                                    "{} : plan déjà existant".format(
                                        housing.key
                                    )
                                )
                                progress.update_progress(
                                    float(index) / float(max(1, total)),
                                    index,
                                    housing_key=housing.report_label,
                                    phase="Finalisation",
                                    message=(
                                        "{} ignoré : plan déjà existant."
                                    ).format(housing.key),
                                    item_label="Plan ignoré",
                                )
                                continue
                        except Exception as error:
                            warnings.append(
                                "{} : contrôle doublon impossible ({})".format(
                                    housing.key,
                                    str(error) or repr(error),
                                )
                            )

                    try:
                        is_multilevel = len(
                            getattr(housing, "level_names", []) or []
                        ) > 1
                        if (
                            is_multilevel
                            and self._multilevel_mode == "one_sheet"
                        ):
                            result = (
                                self.controller.generate_multilevel_one_sheet(
                                    housing=housing,
                                    descriptor=self._active_descriptor,
                                    template_sheet_unique_id=template.unique_id,
                                    template_roles=self._confirmed_template_roles,
                                    allowed_scales=self._settings.get(
                                        "allowed_scales"
                                    ),
                                    crop_margin_mm=self._settings.get(
                                        "crop_margin_mm",
                                        500.0,
                                    ),
                                    auto_fit_main_view=self._settings.get(
                                        "auto_scale",
                                        True,
                                    ),
                                    building_parameter_name=self._settings.get(
                                        "building_parameter_name",
                                        "",
                                    ),
                                    typology_parameter_name=self._settings.get(
                                        "typology_parameter_name",
                                        "",
                                    ),
                                    main_view_template_unique_id=self._settings.get(
                                        "main_view_template_unique_id",
                                        "",
                                    ),
                                    location_view_template_unique_id=self._settings.get(
                                        "location_view_template_unique_id",
                                        "",
                                    ),
                                    room_tag_type_unique_id=self._settings.get(
                                        "room_tag_type_unique_id",
                                        "",
                                    ),
                                    dimension_type_unique_id=self._settings.get(
                                        "dimension_type_unique_id",
                                        "",
                                    ),
                                    main_view_zone_line_style=(
                                        self._selected_main_view_zone_line_style()
                                    ),
                                    progress_callback=_progress_callback,
                                )
                            )
                        else:
                            result = self.controller.generate_full_plan(
                                housing=housing,
                                descriptor=self._active_descriptor,
                                template_sheet_unique_id=template.unique_id,
                                template_roles=self._confirmed_template_roles,
                                allowed_scales=self._settings.get(
                                    "allowed_scales"
                                ),
                                crop_margin_mm=self._settings.get(
                                    "crop_margin_mm",
                                    500.0,
                                ),
                                auto_fit_main_view=self._settings.get(
                                    "auto_scale",
                                    True,
                                ),
                                building_parameter_name=self._settings.get(
                                    "building_parameter_name",
                                    "",
                                ),
                                typology_parameter_name=self._settings.get(
                                    "typology_parameter_name",
                                    "",
                                ),
                                main_view_template_unique_id=self._settings.get(
                                    "main_view_template_unique_id",
                                    "",
                                ),
                                location_view_template_unique_id=self._settings.get(
                                    "location_view_template_unique_id",
                                    "",
                                ),
                                room_tag_type_unique_id=self._settings.get(
                                    "room_tag_type_unique_id",
                                    "",
                                ),
                                dimension_type_unique_id=self._settings.get(
                                    "dimension_type_unique_id",
                                    "",
                                ),
                                main_view_zone_line_style=(
                                    self._selected_main_view_zone_line_style()
                                ),
                                progress_callback=_progress_callback,
                            )

                        created.append(result)
                        if self._settings.get("log_warnings", True):
                            for warning in result.warnings or []:
                                warnings.append(
                                    "{} : {}".format(
                                        housing.report_label,
                                        warning,
                                    )
                                )

                        progress.update_progress(
                            float(index) / float(max(1, total)),
                            index,
                            housing_key=housing.report_label,
                            phase="Finalisation",
                            message="Plan de vente {} terminé.".format(
                                housing.key
                            ),
                            item_label="Plan terminé",
                        )

                    except Exception as error:
                        failures.append(
                            "{} : {}".format(
                                housing.report_label,
                                str(error) or repr(error),
                            )
                        )
                        progress.update_progress(
                            float(index) / float(max(1, total)),
                            index,
                            housing_key=housing.report_label,
                            phase="Finalisation",
                            message="Échec sur {} — voir le rapport.".format(
                                housing.key
                            ),
                            item_label="Échec du plan",
                        )

                progress.finish(
                    len(created),
                    len(skipped),
                    len(failures),
                )

        finally:
            self._busy = False
            self._refresh_creation_state()

        elapsed_seconds = max(0.0, time.time() - batch_started_at)

        self.StatusText.Text = (
            "{} plan(s) créé(s), {} ignoré(s), {} échec(s) — {}."
        ).format(
            len(created),
            len(skipped),
            len(failures),
            self._format_duration(elapsed_seconds),
        )

        if self._settings.get("detailed_report", True):
            self._show_batch_report(
                created,
                skipped,
                failures,
                warnings,
                elapsed_seconds,
            )
        elif failures:
            forms.alert(
                (
                    "{} plan(s) créé(s).\n"
                    "{} logement(s) en échec."
                ).format(
                    len(created),
                    len(failures),
                ),
                title="Plans de vente — Résultat du lot",
                warn_icon=True,
            )

    @staticmethod
    def _format_duration(seconds):
        total = int(round(float(seconds or 0.0)))
        minutes, secs = divmod(total, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return "{} h {:02d} min {:02d} s".format(
                hours,
                minutes,
                secs,
            )
        if minutes:
            return "{} min {:02d} s".format(minutes, secs)
        return "{} s".format(secs)

    def _show_batch_report(
        self,
        created,
        skipped,
        failures,
        warnings,
        elapsed_seconds,
    ):
        lines = [
            "Création terminée.",
            "",
            "Plans créés : {}".format(len(created)),
            "Logements ignorés : {}".format(len(skipped)),
            "Échecs : {}".format(len(failures)),
            "Durée totale : {}".format(
                self._format_duration(elapsed_seconds)
            ),
        ]

        if created:
            lines.append(
                "Temps moyen / plan créé : {}".format(
                    self._format_duration(
                        float(elapsed_seconds) / float(len(created))
                    )
                )
            )

        if created:
            lines.append("")
            lines.append("Créés :")
            lines.extend(
                "- {}".format(result.housing_key)
                for result in created[:30]
            )

        if skipped:
            lines.append("")
            lines.append("Ignorés :")
            lines.extend(
                "- {}".format(value)
                for value in skipped[:20]
            )

        if failures:
            lines.append("")
            lines.append("Échecs :")
            lines.extend(
                "- {}".format(value)
                for value in failures[:20]
            )

        if warnings and self._settings.get(
            "log_warnings",
            True,
        ):
            lines.append("")
            lines.append("Avertissements :")
            lines.extend(
                "- {}".format(value)
                for value in warnings[:20]
            )
            if len(warnings) > 20:
                lines.append(
                    "- ... {} autre(s) avertissement(s)".format(
                        len(warnings) - 20
                    )
                )

        forms.alert(
            "\n".join(lines),
            title="Plans de vente — Rapport de création",
            warn_icon=bool(failures),
        )

    def Close_Click(self, sender, args):
        self.Close()
