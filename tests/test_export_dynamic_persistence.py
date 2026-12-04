# -*- coding: utf-8 -*-
"""Régressions JSON et conversion dynamique -> manuel, hors Revit."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "OutilsTAA.extension" / "OutilsTAA.tab" / "Export.panel"
for path in (PANEL / "models", PANEL / "services"):
    sys.path.insert(0, str(path))

from carnet_repository import CarnetRepository
from publication_set import PublicationSet
from publication_source import PublicationSource
from publication_item import PublicationItem


def test_rule_roundtrips_with_legacy_schema(tmp_path):
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    dynamic = PublicationSet(
        "DEP", items=[], source=PublicationSource(
            PublicationSource.DYNAMIC, "Carnet", "A5000", "Sous-carnet"),
        set_id="dyn-parent", persistent=True, folder_id="default")
    repo.save(dynamic)
    loaded = repo.get("dyn-parent")
    assert loaded.source.mode == PublicationSource.DYNAMIC
    assert loaded.source.parameter_name == "Carnet"
    assert loaded.source.parameter_value == "A5000"
    assert loaded.source.group_parameter == "Sous-carnet"
    import json
    data = json.loads((tmp_path / "publication.json").read_text())
    assert data["schema_version"] == 8


def test_freeze_preserves_identifiers_and_creates_fixed_children(tmp_path):
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    root = PublicationSet(
        "DEP", source=PublicationSource(
            PublicationSource.DYNAMIC, "Carnet", "DEP", "Zone"),
        set_id="root", persistent=True, folder_id="default")
    repo.save(root)
    manual = PublicationSet("Manuel", items=[], source=PublicationSource(
        PublicationSource.MANUAL), set_id="manual", persistent=True)
    repo.save(manual)
    items = [PublicationItem("uid-A", 12, "SHEET", "A101", "Plan A")]
    group = PublicationSet("Zone A", items=items,
                           source=PublicationSource(PublicationSource.MANUAL),
                           set_id="dyn-root-zone", persistent=False,
                           folder_id="root")
    assert repo.freeze_dynamic(root, [], [group]) is True
    loaded = repo.get("root")
    assert loaded.source.mode == PublicationSource.MANUAL
    assert loaded.id == "root"
    child = repo.get("dyn-root-zone")
    assert child.folder_id == "root"
    assert [x.unique_id for x in child.items] == ["uid-A"]
    assert repo.get("manual") is not None


def test_freeze_cannot_repeat_or_misidentify(tmp_path):
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    source = PublicationSet("Auto", source=PublicationSource(
        PublicationSource.DYNAMIC, "P", "V"), set_id="p",
        persistent=True)
    repo.save(source)
    repo.freeze_dynamic(source, [], [])
    try:
        repo.freeze_dynamic(source, [], [])
    except ValueError as exc:
        assert "plus automatique" in str(exc)
    else:
        raise AssertionError("La conversion ne doit pas être répétée")


def test_legacy_source_without_group_loads(tmp_path):
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    obj = PublicationSet("Ancien", source=PublicationSource(
        PublicationSource.MANUAL), set_id="legacy", persistent=True)
    repo.save(obj)
    import json
    path = tmp_path / "publication.json"
    data = json.loads(path.read_text())
    for entry in data["sets"]:
        entry["source"].pop("group_parameter", None)
    path.write_text(json.dumps(data))
    loaded = repo.get("legacy")
    assert loaded.source.group_parameter is None


class _FakeParameter(object):
    def __init__(self, value):
        self.value = value

    def AsString(self):
        return self.value

    def AsValueString(self):
        return self.value


class _FakeSheet(object):
    def __init__(self, uid, group):
        self.UniqueId = uid
        self.SheetNumber = uid
        self.Name = "Plan " + uid
        self.Id = type("Id", (), {"IntegerValue": len(uid)})()
        self.params = {"Phase": "PRO", "Groupe": group}

    def LookupParameter(self, name):
        value = self.params.get(name)
        return _FakeParameter(value) if value is not None else None


def _create_parent(repo):
    obj = PublicationSet(
        "PRO", items=[], source=PublicationSource(
            PublicationSource.DYNAMIC, "Phase", "PRO", "Groupe"),
        set_id="auto-pro", persistent=True, folder_id="default")
    repo.save(obj)
    return obj


def test_one_group_freezes_and_others_remain_dynamic(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    a = _FakeSheet("A101", "A")
    b = _FakeSheet("B101", "B")
    direct, groups = resolve_dynamic(parent, [a, b])
    assert not direct and len(groups) == 2
    frozen = next(group for group in groups if group.name == "A")
    assert repo.freeze_dynamic_group(parent.id, frozen) is True

    reloaded = CarnetRepository(str(tmp_path / "publication.json"))
    root = reloaded.get(parent.id)
    assert root.source.mode == PublicationSource.DYNAMIC
    assert root.source.frozen_group_ids == [frozen.id]
    saved = reloaded.get(frozen.id)
    assert saved.folder_id == parent.id
    assert saved.source.mode == PublicationSource.MANUAL
    assert [item.unique_id for item in saved.items] == ["A101"]

    # La feuille existante A change de groupe et une nouvelle feuille A
    # apparaît : le dossier figé reste intact, B continue à se mettre à jour.
    a.params["Groupe"] = "C"
    new_b = _FakeSheet("B102", "B")
    new_a = _FakeSheet("A102", "A")
    _, remaining = resolve_dynamic(root, [a, b, new_b, new_a])
    assert [group.name for group in remaining] == ["B", "C"]
    assert [item.unique_id for item in remaining[0].items] == ["B101", "B102"]
    assert [item.unique_id for item in reloaded.get(frozen.id).items] == ["A101"]

    # Une conversion ultérieure de l'ensemble ne doit pas recréer A en double.
    assert reloaded.freeze_dynamic(root, [], remaining) is True
    assert reloaded.get(parent.id).source.mode == PublicationSource.MANUAL
    assert reloaded.get(frozen.id) is not None
    all_children = [item for item in reloaded.list_all()
                    if item.folder_id == parent.id]
    assert len(all_children) == 3
    assert len({item.id for item in all_children}) == 3


def test_freeze_same_group_twice_does_not_write_duplicates(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    selected = resolve_dynamic(parent, [_FakeSheet("A101", "A")])[1][0]
    assert repo.freeze_dynamic_group(parent.id, selected) is True
    try:
        repo.freeze_dynamic_group(parent.id, selected)
    except ValueError as exc:
        assert "déjà figé" in str(exc)
    else:
        raise AssertionError("Un groupe figé ne peut pas être enregistré deux fois.")
    assert sum(str(item.id) == str(selected.id)
               for item in repo.list_all()) == 1


def test_empty_group_identifier_is_not_literal_sans_valeur(tmp_path):
    from dynamic_sheet_groups import group_identifier, resolve_dynamic
    assert group_identifier("root", None) != group_identifier("root", "Sans valeur")
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    # Le groupe vide est volontairement représenté par None.
    empty = _FakeSheet("A000", "")
    literal = _FakeSheet("A001", "Sans valeur")
    direct, groups = resolve_dynamic(parent, [empty, literal])
    assert len(groups) == 2
    assert len(set(item.id for item in groups)) == 2
    frozen_empty = next(g for g in groups
                        if g.dynamic_group_key is None)
    repo.freeze_dynamic_group(parent.id, frozen_empty)
    _, remaining = resolve_dynamic(repo.get(parent.id), [empty, literal])
    assert len(remaining) == 1
    assert remaining[0].dynamic_group_key == "Sans valeur"


def test_frozen_exclusion_survives_regular_parent_save(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    sheets = [_FakeSheet("A101", "A"), _FakeSheet("B101", "B")]
    frozen = resolve_dynamic(parent, sheets)[1][0]
    assert repo.freeze_dynamic_group(parent.id, frozen)
    reloaded_parent = repo.get(parent.id)
    reloaded_parent.name = "PRO actualisé"
    repo.save(reloaded_parent)

    second_session = CarnetRepository(str(tmp_path / "publication.json"))
    new_parent = second_session.get(parent.id)
    assert new_parent.name == "PRO actualisé"
    assert new_parent.source.frozen_group_ids == [frozen.id]
    _, automatic_children = resolve_dynamic(new_parent, sheets)
    assert [item.name for item in automatic_children] == ["B"]
    assert second_session.get(frozen.id) is not None


def test_unfreeze_only_selected_group_and_restore_live_sheets(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    a = _FakeSheet("A101", "A")
    b = _FakeSheet("B101", "B")
    c = _FakeSheet("C101", "C")
    original_groups = resolve_dynamic(parent, [a, b, c])[1]
    frozen_a = original_groups[0]
    frozen_b = original_groups[1]
    assert repo.freeze_dynamic_group(parent.id, frozen_a) is True
    # Le gel d'un autre groupe doit continuer à fonctionner.
    assert repo.freeze_dynamic_group(parent.id, frozen_b) is True

    # Une modification manuelle n'est pas conservée après réactivation.
    stored = repo.get(frozen_a.id)
    stored.name = "A renommé manuellement"
    stored.items = []
    repo.save(stored)
    new_a = _FakeSheet("A102", "A")
    assert repo.unfreeze_dynamic_group(parent.id, frozen_a.id) is True

    second_session = CarnetRepository(str(tmp_path / "publication.json"))
    root = second_session.get(parent.id)
    assert root.source.mode == PublicationSource.DYNAMIC
    assert root.source.frozen_group_ids == [frozen_b.id]
    assert second_session.get(frozen_a.id) is None
    assert second_session.get(frozen_b.id) is not None
    _, groups = resolve_dynamic(root, [a, new_a, b, c])
    assert [group.name for group in groups] == ["A", "C"]
    assert [item.unique_id for item in groups[0].items] == ["A101", "A102"]
    assert [item.unique_id for item in second_session.get(frozen_b.id).items] == ["B101"]
    assert len(set(g.id for g in groups)) == len(groups)


def test_unfreeze_rejects_nested_folders_without_mutation(tmp_path):
    from publication_folder import PublicationFolder
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    group = resolve_dynamic(parent, [_FakeSheet("A101", "A")])[1][0]
    repo.freeze_dynamic_group(parent.id, group)
    child = PublicationFolder("Dossier manuel", "nested", group.id)
    repo.save_folder(child)
    try:
        repo.unfreeze_dynamic_group(parent.id, group.id)
    except ValueError as exc:
        assert "enfants" in str(exc)
    else:
        raise AssertionError("La conversion ne doit pas effacer des descendants")
    assert repo.get(group.id) is not None
    assert group.id in repo.get(parent.id).source.frozen_group_ids


def test_unfreeze_rejects_nested_publication_sets(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    group = resolve_dynamic(parent, [_FakeSheet("A101", "A")])[1][0]
    repo.freeze_dynamic_group(parent.id, group)
    nested = PublicationSet(
        "Sous-dossier manuel", source=PublicationSource(PublicationSource.MANUAL),
        set_id="nested-set", persistent=True, folder_id=group.id)
    repo.save(nested)
    try:
        repo.unfreeze_dynamic_group(parent.id, group.id)
    except ValueError as exc:
        assert "sous-dossiers" in str(exc)
    else:
        raise AssertionError("Des sous-dossiers manuels ne doivent pas être perdus")
    assert repo.get("nested-set") is not None
    assert repo.get(group.id) is not None


def test_unfreeze_invalid_selection_does_not_erase_manual_data(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    group = resolve_dynamic(parent, [_FakeSheet("A101", "A")])[1][0]
    repo.freeze_dynamic_group(parent.id, group)
    for bad_parent, bad_group in [
        ("wrong-parent", group.id),
        (parent.id, "ordinary-manual-group"),
    ]:
        try:
            repo.unfreeze_dynamic_group(bad_parent, bad_group)
        except ValueError:
            pass
        else:
            raise AssertionError("Un mauvais identifiant ne doit rien changer")
    assert repo.get(group.id) is not None
    assert group.id in repo.get(parent.id).source.frozen_group_ids


def test_unfreeze_when_no_current_matching_sheet_can_reappear(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    sheet = _FakeSheet("A101", "A")
    group = resolve_dynamic(parent, [sheet])[1][0]
    repo.freeze_dynamic_group(parent.id, group)
    # La valeur A a disparu : revenir au mode automatique permet de
    # réafficher le groupe si des feuilles A réapparaissent plus tard.
    repo.unfreeze_dynamic_group(parent.id, group.id)
    _, now = resolve_dynamic(repo.get(parent.id), [_FakeSheet("B101", "B")])
    assert [item.name for item in now] == ["B"]
    _, later = resolve_dynamic(repo.get(parent.id),
                               [sheet, _FakeSheet("B101", "B")])
    assert [item.name for item in later] == ["A", "B"]


def test_controller_rejects_unfreeze_when_revit_parameters_disappear(tmp_path):
    from carnet_controller import CarnetController
    from dynamic_sheet_groups import resolve_dynamic
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    sheet = _FakeSheet("A101", "A")
    group = resolve_dynamic(parent, [sheet])[1][0]
    repo.freeze_dynamic_group(parent.id, group)

    class Export(object):
        def get_sheets(self):
            return [sheet]

    controller = CarnetController(Export(), None, None, repository=repo)
    current_group = repo.get(group.id)
    del sheet.params["Phase"]
    try:
        controller.unfreeze_dynamic_group(current_group)
    except ValueError as exc:
        assert "Paramètre introuvable" in str(exc)
    else:
        raise AssertionError("Paramètre manquant : le gel doit être conservé")
    assert repo.get(group.id) is not None
    assert group.id in repo.get(parent.id).source.frozen_group_ids

def test_automatic_group_settings_survive_rebuild_parent_save_and_reset(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    from publication_settings import PublicationSettings
    from settings_resolver import SettingsResolver

    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    parent.publication_settings = PublicationSettings(
        pdf_enabled=True, dwg_enabled=True, dwg_setup_name="Couleur vraie",
        pdf_quality=300, filename_template="Parent")
    repo.save(parent)
    sheets = [_FakeSheet("A101", "A"), _FakeSheet("B101", "B")]
    _, groups = resolve_dynamic(parent, sheets)
    selected = groups[0]
    repo.save_dynamic_group_settings(selected, PublicationSettings(
        pdf_enabled=False, dwg_setup_name="PDV_Repérage", pdf_quality=600,
        filename_template="A_{numero}", dwg_merge_views=False))
    loaded = repo.get(parent.id)
    assert repo.get(selected.id) is None
    assert loaded.source.mode == PublicationSource.DYNAMIC
    assert loaded.items == []
    loaded.publication_settings.dwg_enabled = False
    repo.save(loaded)

    reopened = CarnetRepository(str(tmp_path / "publication.json"))
    parent = reopened.get(parent.id)
    # Une feuille supplémentaire entre toujours dans le groupe automatique.
    _, groups = resolve_dynamic(parent, sheets + [_FakeSheet("A102", "A")])
    a, b = groups
    resolver = SettingsResolver(None)
    effective = resolver.resolve_node(a, publication_sets=[parent] + groups)
    assert effective.pdf_enabled is False
    assert effective.dwg_setup_name == "PDV_Repérage"
    assert effective.pdf_quality == 600
    assert effective.filename_template == "A_{numero}"
    assert effective.dwg_merge_views is False
    assert effective.dwg_enabled is False
    assert a.dynamic_virtual and not a.persistent
    assert len(a.items) == 2
    assert resolver.resolve_node(b, publication_sets=[parent] + groups).pdf_enabled is True
    reopened.save_dynamic_group_settings(a, PublicationSettings(dwg_setup_name=""))
    parent = reopened.get(parent.id)
    a = resolve_dynamic(parent, sheets)[1][0]
    assert resolver.resolve_node(a, publication_sets=[parent]).dwg_setup_name == ""
    reopened.save_dynamic_group_settings(a, PublicationSettings())
    parent = reopened.get(parent.id)
    a = resolve_dynamic(parent, sheets)[1][0]
    assert parent.source.group_settings == {}
    assert resolver.resolve_node(a, publication_sets=[parent]).pdf_enabled is True
    assert resolver.resolve_node(a, publication_sets=[parent]).dwg_setup_name == "Couleur vraie"


def test_automatic_group_overrides_preserved_when_frozen_and_cleared_on_unfreeze(tmp_path):
    from dynamic_sheet_groups import resolve_dynamic
    from publication_settings import PublicationSettings
    repo = CarnetRepository(str(tmp_path / "publication.json"))
    parent = _create_parent(repo)
    sheets = [_FakeSheet("A101", "A"), _FakeSheet("B101", "B")]
    a, b = resolve_dynamic(parent, sheets)[1]
    repo.save_dynamic_group_settings(a, PublicationSettings(pdf_enabled=False))
    repo.save_dynamic_group_settings(b, PublicationSettings(dwg_enabled=False))
    parent = repo.get(parent.id)
    a, b = resolve_dynamic(parent, sheets)[1]
    repo.freeze_dynamic_group(parent.id, a)
    assert repo.get(a.id).publication_settings.pdf_enabled is False
    root = repo.get(parent.id)
    assert a.id not in root.source.group_settings
    assert b.id in root.source.group_settings
    repo.unfreeze_dynamic_group(parent.id, a.id)
    root = repo.get(parent.id)
    a, b = resolve_dynamic(root, sheets)[1]
    assert a.publication_settings.pdf_enabled is None
    assert b.publication_settings.dwg_enabled is False
    repo.freeze_dynamic(root, [], [a, b])
    assert repo.get(b.id).publication_settings.dwg_enabled is False
