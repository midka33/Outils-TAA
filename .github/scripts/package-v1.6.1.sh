#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
mkdir -p "${1:?Indiquer le répertoire de destination}"
dist="$(cd "$1" && pwd)"
source_zip="$(mktemp)"
trap 'rm -f "$source_zip"' EXIT
export dist source_zip
git archive --format=zip --output="$source_zip" HEAD OutilsTAA.extension
for module in Export Calculs_Pieces Plans_de_Vente Parametres; do
    file="Tutoriel_${module}_v1.6.1.md"
    git show "HEAD:docs/release/$file" > "$dist/$file"
done
git rev-parse HEAD > "$dist/COMMIT.txt"
python - <<'PY'
import json
import os
from pathlib import Path
import zipfile
root = "OutilsTAA.extension/"
tab = root + "OutilsTAA.tab/"
required = {
    root + "version.json",
    tab + "bundle.yaml",
    tab + "Export.panel/ui.xaml",
    tab + "Calculs.panel/CalculsPieces.pushbutton/script.py",
    tab + "Export.panel/Export.smartbutton/script.py",
    tab + "PlansDeVente.panel/PlansDeVente.pushbutton/script.py",
    tab + "PlansDeVente.panel/ui/plans_vente_final.xaml",
    tab + "Informations.panel/APropos.pushbutton/script.py",
    tab + "Informations.panel/APropos.pushbutton/icon.png",
    tab + "Parametres.panel/Commandes.stack/bundle.yaml",
    tab + "Parametres.panel/ui/numbering_parameters.xaml",
    tab + "Parametres.panel/ui/rename_selection.xaml",
    tab + "Parametres.panel/ui/rename_editor.xaml",
    root + "lib/room_parameters/numbering_engine.py",
    root + "lib/room_parameters/text_transform_engine.py",
}
for button in ("TAA_NumeroterPieces", "TAA_ModifierTextePieces"):
    for file in ("script.py", "bundle.yaml", "icon.png"):
        required.add(tab + "Parametres.panel/Commandes.stack/" + button + ".pushbutton/" + file)
forbidden_suffixes = (".tmp", ".bak", ".pyc", ".pyo", ".msi", ".rvt", ".dwg")
path = Path(os.environ["dist"]) / "Outils-TAA_v1.6.1.zip"
with zipfile.ZipFile(os.environ["source_zip"]) as source, zipfile.ZipFile(path, "w") as target:
    for info in source.infolist():
        parts = info.filename.lower().split("/")
        if "tests" in parts:
            continue
        target.writestr(info, source.read(info))
with zipfile.ZipFile(path) as z:
    if z.testzip():
        raise SystemExit("ZIP corrompu")
    names = set(z.namelist())
    missing = [p for p in required if not any(n.startswith(p) if p.endswith("/") else n == p for n in names)]
    bad = [n for n in names if n.lower().endswith(forbidden_suffixes)
           or {"__pycache__", ".pytest_cache", "tests"} & set(n.lower().split("/"))]
    if missing or bad:
        raise SystemExit("Archive non distribuable : missing={!r}; bad={!r}".format(missing, bad))
    with zipfile.ZipFile(os.environ["source_zip"]) as source:
        expected = {n for n in source.namelist() if "tests" not in n.lower().split("/")}
        if names != expected or any(z.read(n) != source.read(n) for n in expected):
            raise SystemExit("Archive differente du commit source")
    manifest = json.loads(z.read(root + "version.json").decode("utf-8"))
    if manifest != {"version": "1.6.1", "last_published": "1.6.1", "channel": "stable"}:
        raise SystemExit("Manifeste incoherent")
    print("Archive ZIP valide : {} entrees ; v1.6.1 stable ; Parametres inclus".format(len(names)))
PY
cd "$dist"
sha256sum Outils-TAA_v1.6.1.zip Tutoriel_{Export,Calculs_Pieces,Plans_de_Vente,Parametres}_v1.6.1.md > SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt
