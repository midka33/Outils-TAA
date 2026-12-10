# -*- coding: utf-8 -*-
"""Contrats du candidat de livraison v1.6.1."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_current_manifest_is_stable_and_matches_release():
    manifest = ROOT / "OutilsTAA.extension/version.json"
    assert json.loads(manifest.read_text(encoding="utf-8")) == {
        "version": "1.6.1", "channel": "stable", "last_published": "1.6.1",
    }


def test_release_prepares_all_assets_without_publication():
    workflow = (ROOT / ".github/workflows/release-v1.6.1.yml").read_text(encoding="utf-8")
    assert "contents: read" in workflow
    assert "package-v1.6.1.sh dist" in workflow
    assert "actions/upload-artifact" in workflow
    assert "gh release create" not in workflow
    for module in ("Export", "Calculs_Pieces", "Plans_de_Vente", "Parametres"):
        assert (ROOT / "docs/release" / ("Tutoriel_" + module + "_v1.6.1.md")).is_file()
