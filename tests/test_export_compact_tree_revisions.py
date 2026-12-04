# -*- coding: utf-8 -*-
"""Contrats de l'arbre compact et de la dernière révision active."""
import ast
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace as NS

PANEL = Path(__file__).resolve().parents[1] / "OutilsTAA.extension/OutilsTAA.tab/Export.panel"


def method(path, name, class_name=None):
    source = ast.parse((PANEL / path).read_text(encoding="utf-8"))
    body = source.body
    if class_name:
        body = next(n.body for n in body if isinstance(n, ast.ClassDef)
                    and n.name == class_name)
    fn = next(n for n in body if isinstance(n, ast.FunctionDef) and n.name == name)
    namespace = {}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), path, "exec"), namespace)
    return namespace[name]


def test_latest_unissued_revision_by_sequence_and_membership():
    revision_ids = [NS(Value=11), NS(Value=33), NS(Value=22)]
    doc = NS(GetElement=lambda rid: NS(Issued=rid.Value == 22))
    def sheet(uid, ids):
        return NS(UniqueId=uid, GetAllRevisionIds=lambda: [NS(Value=i) for i in ids])
    sheets = [sheet("old", [11]), sheet("cloud", [33]), sheet("manual", [11,33]),
              sheet("issued", [22]), sheet("none", [])]
    fn = method("services/export_service.py", "_latest_active_revision_sheet_ids")
    assert fn(doc, sheets, revision_ids) == {"cloud", "manual"}
    assert fn(NS(GetElement=lambda rid: NS(Issued=True)), sheets, revision_ids) == set()
    assert fn(doc, sheets, []) == set()


def test_tree_layout_and_checkbox_contract():
    root = ET.parse(str(PANEL / "ui.xaml")).getroot()
    ns = "{http://schemas.microsoft.com/winfx/2006/xaml/presentation}"
    xname = "{http://schemas.microsoft.com/winfx/2006/xaml}Name"
    tree = next(n for n in root.iter(ns+"TreeView") if n.get(xname) == "PublicationTree")
    assert tree.get("ScrollViewer.HorizontalScrollBarVisibility") == "Disabled"
    assert tree.get("HorizontalContentAlignment") == "Stretch"
    check = next(n for n in root.iter(ns+"CheckBox") if n.get(xname) == "RevisionHighlightCheckBox")
    assert check.get("Checked") == check.get("Unchecked") == "RevisionHighlight_Changed"
    assert check.get("IsChecked") == "False"
    source = (PANEL / "export_window.py").read_text(encoding="utf-8")
    assert "Grid(Height=22)" in source
    assert "Grid.SetColumn(badge, index + 2)" in source
    assert "TextTrimming.CharacterEllipsis" in source
    assert "self._set_folder_count(node, value.name, count)" in source


def test_explorer_always_starts_closed():
    source = (PANEL / "sheet_explorer.py").read_text(encoding="utf-8")
    assert "self._visible = False" in source
    assert 'state.get("visible"' not in source
    assert 'state.get("width", 310)' in source
    assert 'json.dump({"width": self._last_width}' in source
