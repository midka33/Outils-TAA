# -*- coding: utf-8 -*-
"""Contrats de la livraison v1.6.0."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "docs" / "release"


def test_release_covers_new_and_existing_modules():
    notes = (RELEASE / "Notes_v1.6.0.md").read_text(encoding="utf-8")
    for topic in ("Numéroter les pièces", "Modifier le texte", "Calculs des pièces",
                  "Plans de vente", "Dernière révision en bleu", "BUG-EXPORT-068",
                  "BUG-EXPORT-069", "Revit 2025.4", "SHA-256"):
        assert topic in notes
    for tool in ("Export", "Calculs_Pieces", "Plans_de_Vente", "Parametres"):
        assert (RELEASE / ("Tutoriel_" + tool + "_v1.6.0.md")).is_file()


def test_release_workflow_verifies_exact_version_and_downloaded_assets():
    workflow = (ROOT / ".github/workflows/release-v1.6.0.yml").read_text(encoding="utf-8")
    for token in ("pull_request:", 'branches: ["main"]', "needs: validate",
                  "github.event_name != 'pull_request'", "github.ref == 'refs/heads/main'",
                  '--target "$RELEASE_COMMIT"', "gh release download", "sha256sum -c",
                  "TAA_NumeroterPieces", "TAA_ModifierTextePieces", "Outils-TAA_v1.6.0.zip",
                  "Tutoriel_Parametres_v1.6.0.md"):
        assert token in workflow
    assert "gh release delete" not in workflow
    assert "gh release upload" not in workflow
    assert "INSTALLER_" not in workflow
