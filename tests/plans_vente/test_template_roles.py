# -*- coding: utf-8 -*-
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "OutilsTAA.extension/OutilsTAA.tab/PlansDeVente.panel"
sys.path.insert(0, str(PANEL / "services"))
sys.path.insert(0, str(ROOT / "OutilsTAA.extension/lib"))

import full_generation_service as generation
from plans_vente_controller import PlansVenteController
from plans_vente_settings_service import PlansVenteSettingsService


class FilledRegionType:
    def __init__(self, uid, name):
        self.UniqueId = uid
        self.safe_name = name

    @property
    def Name(self):
        raise AttributeError("IronPython ElementType.Name")


class Collector:
    def __init__(self, document, view_id):
        self.regions = document.regions.get(view_id, [])

    def OfClass(self, cls):
        assert cls is REGION_CLASS
        return self

    def WhereElementIsNotElementType(self):
        return self

    def ToElements(self):
        return self.regions


REGION_CLASS = object()


@pytest.fixture
def model(monkeypatch):
    sheet = NS(Id="sheet", UniqueId="sheet", SheetNumber="M", Name="Modèle")
    values = {"sheet": sheet}
    regions = {}
    placed_ids = []
    sheet.GetAllViewports = lambda: placed_ids

    def add_view(uid, name, scale=50, x=0, y=0, kind="floor", primary_id=None):
        view = NS(
            Id=uid, UniqueId=uid, Name=name, Scale=scale, ViewType=kind,
            GetPrimaryViewId=lambda: primary_id,
        )
        viewport = NS(
            Id="vp-" + uid, UniqueId="vp-" + uid, ViewId=uid,
            GetBoxCenter=lambda: NS(X=x, Y=y),
            GetBoxOutline=lambda: NS(
                MinimumPoint=NS(X=x, Y=y), MaximumPoint=NS(X=x + 1, Y=y + 1)
            ),
        )
        placed_ids.append(viewport.Id)
        values.update({uid: view, viewport.Id: viewport})
        return view

    def add_region(view_id, type_id, owner_id=None):
        regions.setdefault(view_id, []).append(NS(
            OwnerViewId=owner_id or view_id, GetTypeId=lambda: type_id
        ))

    db = NS(
        ViewType=NS(FloorPlan="floor", Legend="legend"),
        ElementId=NS(InvalidElementId=-1),
        FilledRegion=REGION_CLASS,
        FilledRegionType=FilledRegionType,
        FilteredElementCollector=Collector,
        Element=NS(Name=NS(GetValue=lambda element: element.safe_name)),
        TransactionGroup=Mock(return_value=Mock()),
    )
    monkeypatch.setitem(sys.modules, "Autodesk.Revit.DB", db)
    for uid, name in (("rep", "Hachure logement"), ("poche", "Pochage"), ("unused", "Autre")):
        values[uid] = FilledRegionType(uid, name)

    document = NS(GetElement=values.get, regions=regions)
    service = generation.FullGenerationService(
        document, Mock(), Mock(), Mock(), Mock(), Mock(), Mock()
    )
    monkeypatch.setattr(service, "_schedule_instances", lambda sheet: [])
    monkeypatch.setattr(service, "_dominant_element_type", lambda *args: None)
    return NS(
        values=values, placed_ids=placed_ids, sheet=sheet, add_view=add_view,
        add_region=add_region, service=service, db=db,
    )


def roles(mains=("main",), location="ref", fill="rep", sheet="sheet"):
    return {
        "sheet_unique_id": sheet,
        "main_view_unique_ids": list(mains),
        "location_view_unique_id": location,
        "filled_region_type_unique_id": fill,
    }


def test_template_proposes_selected_hatch_despite_more_fills_on_main_plan(model):
    model.add_view("main", "102")
    model.add_view("ref", "REP 102", 200)
    model.add_view("legend", "Légende", kind="legend")
    model.add_view("section", "Coupe", kind="section")
    for _ in range(10):
        model.add_region("main", "poche")
    model.add_region("ref", "poche")
    model.add_region("ref", "rep")
    model.add_region("legend", "unused")
    model.add_region("section", "rep")

    catalog = model.service.template_role_catalog("sheet")
    assert catalog["types"] == [("rep", "Hachure logement"), ("poche", "Pochage")]
    assert catalog["views"] == [("main", "102 — 1:50"), ("ref", "REP 102 — 1:200")]
    assert generation.propose_template_roles(catalog, "rep") == (["main"], "ref", "")


@pytest.mark.parametrize("view_ids", [(), ("main", "ref")])
def test_ambiguous_hatch_requires_manual_attribution(model, view_ids):
    for uid in ("main", "ref"):
        model.add_view(uid, uid)
    for uid in view_ids:
        model.add_region(uid, "rep")

    catalog = model.service.template_role_catalog("sheet")
    mains, location, warning = generation.propose_template_roles(catalog, "rep")
    assert mains == []
    assert location == ""
    assert ("plusieurs" if view_ids else "absente") in warning


def test_dependent_view_considers_only_annotations_in_its_view_context(model):
    model.add_view("main", "Plan principal")
    model.add_view("ref", "Dépendante", primary_id="parent")
    model.add_region("ref", "rep", owner_id="parent")
    model.add_region("ref", "poche", owner_id="ref")
    model.add_region("parent", "unused")
    model.add_region("ref", "unused", owner_id="sibling")
    catalog = model.service.template_role_catalog("sheet")
    assert catalog["views_by_type"] == {"rep": {"ref"}, "poche": {"ref"}}


def test_sheet_without_location_plan_can_be_confirmed(model):
    model.add_view("main", "102")
    catalog = model.service.template_role_catalog("sheet")
    assert generation.propose_template_roles(catalog, "") == (["main"], "", "")
    inspection = model.service.inspect_template("sheet", NS(), roles(location="", fill=""))
    assert inspection.main_viewport_unique_id == "vp-main"
    assert inspection.location_viewport_unique_id == ""
    assert any("sans plan de repérage" in warning for warning in inspection.warnings)


def test_confirmed_manual_assignment_drives_preview_and_duplex_zone_diagnostic(model):
    model.add_view("main", "102", x=1)
    model.add_view("second", "103", x=2)
    model.add_view("ref", "REP 102", x=3)
    model.add_view("legend", "Légende", kind="legend")
    for uid in ("main", "ref"):
        model.add_region(uid, "rep")

    confirmed = roles(("second", "ref"), location="main")
    inspection = model.service.inspect_template("sheet", NS(), confirmed)
    assert inspection.main_view_name == "103"
    assert inspection.location_view_name == "102"
    assert [item["kind"] for item in inspection.preview_items] == [
        "main_view", "main_view_extra", "location_view", "legend",
    ]
    assert model.service.detect_multilevel_template_mode("sheet", confirmed)["mode"] == "one_sheet"
    diagnose = model.service.sheet_assembly_service.diagnose_titleblock_zones
    diagnose.return_value = {}
    model.service.diagnose_template_zones("sheet", template_roles=confirmed)
    assert [vp.UniqueId for vp in diagnose.call_args.args[1]] == ["vp-second", "vp-ref"]


def test_duplex_proposal_includes_both_floor_plans(model):
    model.add_view("main", "A")
    model.add_view("second", "B")
    model.add_view("ref", "REP")
    model.add_region("ref", "rep")
    catalog = model.service.template_role_catalog("sheet")
    assert generation.propose_template_roles(catalog, "rep") == (["main", "second"], "ref", "")


def test_roles_persist_per_project_and_sheet_and_survive_renaming(model, tmp_path):
    main = model.add_view("main", "102")
    model.add_view("ref", "REP 102", 200)
    saved = {"sheet": roles(), "another-sheet": roles(sheet="another-sheet")}
    path = str(tmp_path / "pdv.json")
    store = PlansVenteSettingsService(storage_path=path, project_identity="SITE")
    store.save({"crop_margin_mm": 500}, None, saved)
    reopened = PlansVenteSettingsService(storage_path=path, project_identity="SITE")
    reopened.save({"crop_margin_mm": 750}, None)
    assert reopened.load()["template_roles"] == saved
    assert reopened.load()["settings"]["crop_margin_mm"] == 750
    main.Name = "Nouveau nom"
    inspection = model.service.inspect_template("sheet", NS(), reopened.load()["template_roles"]["sheet"])
    assert inspection.main_view_name == "Nouveau nom"


@pytest.mark.parametrize("change", ["removed_view", "new_view", "removed_type", "wrong_type", "different_scale"])
def test_obsolete_roles_are_rejected(model, change):
    model.add_view("main", "102")
    model.add_view("ref", "REP 102")
    confirmed = roles()
    if change == "removed_view":
        model.placed_ids.remove("vp-ref")
    elif change == "new_view":
        model.add_view("new", "Nouveau plan")
    elif change == "removed_type":
        del model.values["rep"]
    elif change == "wrong_type":
        model.values["rep"] = NS()
    else:
        model.add_view("second", "Deuxième plan", scale=100)
        confirmed = roles(("main", "second"))

    with pytest.raises(ValueError):
        model.service.inspect_template("sheet", NS(), confirmed)


@pytest.mark.parametrize("confirmed", [None, roles(location="main"), roles(sheet="other")])
def test_generation_rejects_unconfirmed_duplicate_or_wrong_sheet_roles(model, confirmed):
    model.add_view("main", "102")
    model.add_view("ref", "REP 102")
    with pytest.raises(ValueError):
        model.service.generate(NS(key="A"), NS(), "sheet", template_roles=confirmed)
    model.db.TransactionGroup.assert_not_called()


@pytest.mark.parametrize("duplex", [False, True])
def test_controller_generation_uses_confirmed_roles_and_selected_hatch(model, monkeypatch, duplex):
    service = model.service
    model.add_view("main", "102", x=0)
    model.add_view("ref", "REP 102", x=2)
    model.add_region("main", "poche")
    model.add_region("main", "rep")
    model.add_region("ref", "rep")
    confirmed = roles(("ref",), location="main")
    if duplex:
        model.add_view("second", "103", x=1)
        confirmed = roles(("ref", "second"), location="main")
        monkeypatch.setattr(generation, "split_housing_by_level", lambda housing: [
            NS(level_names=["N0"]), NS(level_names=["N1"]),
        ])
    monkeypatch.setattr(service, "_resolve_source_view", lambda h, v: (NS(unique_id=v.UniqueId), []))
    monkeypatch.setattr(service, "_resolve_location_source_view", lambda h, v: (NS(unique_id=v.UniqueId), []))
    monkeypatch.setattr(service, "_room_metadata", lambda *args, **kwargs: ({}, []))
    service.prototype_view_service.create_dependent_crop_view.return_value = NS(view_unique_id="created-main")
    service.schedule_service.duplicate_templates_for_housing.return_value = NS(warnings=[], items=[])
    service.location_plan_service.create_location_plan.return_value = NS(view_unique_id="created-ref", warnings=[])
    service.sheet_assembly_service.create_sheet_from_blueprint.return_value = NS(warnings=[])
    service.sheet_assembly_service.create_multilevel_sheet_from_blueprint.return_value = NS(warnings=[])
    controller = object.__new__(PlansVenteController)
    controller.full_generation_service = service

    method = controller.generate_multilevel_one_sheet if duplex else controller.generate_full_plan
    method(NS(key="A"), NS(name="Logement"), "sheet", template_roles=confirmed)

    create_location = service.location_plan_service.create_location_plan
    assert create_location.call_args.kwargs["filled_region_type_unique_id"] == "rep"
    assert create_location.call_args.kwargs["crop_reference_view_unique_id"] == "main"
    if duplex:
        assemble = service.sheet_assembly_service.create_multilevel_sheet_from_blueprint
        assert assemble.call_args.kwargs["template_main_viewport_unique_ids"] == ["vp-second", "vp-ref"]
    else:
        assemble = service.sheet_assembly_service.create_sheet_from_blueprint
        assert assemble.call_args.kwargs["template_main_viewport_unique_id"] == "vp-ref"
    assert assemble.call_args.kwargs["template_location_viewport_unique_id"] == "vp-main"
    model.db.TransactionGroup.return_value.Assimilate.assert_called_once()


def test_final_wpf_window_connects_hatch_role_and_confirmation_handlers():
    xaml = ElementTree.parse(PANEL / "ui/plans_vente_final.xaml")
    controls = {
        node.get("{http://schemas.microsoft.com/winfx/2006/xaml}Name"): node
        for node in xaml.iter()
    }
    assert controls["LocationFillCombo"].get("SelectionChanged") == "LocationFillChanged"
    for name in ("FirstMainPlanCombo", "SecondMainPlanCombo", "LocationPlanCombo"):
        assert controls[name].get("SelectionChanged") == "TemplateRoleChanged"
    assert controls["ConfirmTemplateRolesButton"].get("Click") == "ConfirmTemplateRoles_Click"
    window = (PANEL / "ui/plans_vente_final_window.py").read_text(encoding="utf-8")
    assert "and self._confirmed_template_roles is not None" in window
    assert window.count("template_roles=self._confirmed_template_roles,") >= 4


def test_template_layout_balances_fields_and_keeps_creation_outside_scroll():
    root = ElementTree.parse(PANEL / "ui/plans_vente_final.xaml").getroot()
    namespace = {"wpf": "http://schemas.microsoft.com/winfx/2006/xaml/presentation"}
    name_key = "{http://schemas.microsoft.com/winfx/2006/xaml}Name"
    named = {node.get(name_key): node for node in root.iter() if node.get(name_key)}
    parent = {child: node for node in root.iter() for child in node}

    left = parent[named["SheetTemplateCombo"]]
    right = parent[named["FirstMainPlanCombo"]]
    assert [node.get(name_key) for node in left if node.get(name_key)] == [
        "SheetTemplateCombo", "LocationFillCombo", "LocationPlanCombo",
    ]
    assert [node.get(name_key) for node in right if node.get(name_key)] == [
        "FirstMainPlanCombo", "SecondMainPlanCombo", "MainViewZoneLineStyleCombo",
    ]
    fields = parent[left]
    assert parent[right] is fields
    columns = fields.findall("wpf:Grid.ColumnDefinitions/wpf:ColumnDefinition", namespace)
    assert columns[0].get("Width") == columns[2].get("Width") == "*"

    confirm = named["ConfirmTemplateRolesButton"]
    details = named["TemplateDetailsText"]
    section = parent[fields]
    assert parent[confirm] is parent[details] is section
    assert list(section).index(fields) < list(section).index(confirm) < list(section).index(details)
    assert details.get("TextWrapping") == "Wrap"

    scroll = root.find(".//wpf:ScrollViewer", namespace)
    assert scroll.get("VerticalScrollBarVisibility") == "Auto"
    assert fields in list(scroll.iter())
    assert named["CreateBatchButton"] not in list(scroll.iter())
    assert named["CreateBatchButton"].get("Click") == "CreateBatch_Click"
