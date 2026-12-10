# Préparation Outils TAA v1.6.1

**Candidat en revue.** Base `origin/main` vérifiée au SHA
`02f116e9d8d591d97e6a10d1f88bc7d9aad5c7d8`, fusion de la PR #71.
La comparaison avec le tag v1.6.0 (`1c107768f128418a240ce1e816af2afba5c5e96d`)
limite l'évolution métier à Plans de vente. La recette utilisateur et ses
limites sont consignées dans [les notes](Notes_v1.6.1.md).

## Contrôles du candidat

- [ ] Revue indépendante de la PR `release/1.6.1` et accord explicite avant fusion.
- [ ] Vérifier la CI du SHA de tête. Le workflow v1.6.1 utilise le SHA exact
  de la PR, puis s'exécute à la demande sur `main` après fusion.
- [ ] Contrôler le manifeste cible `1.6.1`, canal `stable`, ainsi que les
  quatre modules, scripts, interfaces et ressources du ZIP.
- [ ] Télécharger l'artefact Actions `outils-taa-v1.6.1` et vérifier
  `COMMIT.txt` et `SHA256SUMS.txt`. Ce sont les preuves de construction,
  conservées avec l'exécution CI.

Reconstruction locale depuis un checkout du SHA à vérifier :

```bash
bash .github/scripts/package-v1.6.1.sh /tmp/taa-release-1.6.1
(cd /tmp/taa-release-1.6.1 && sha256sum -c SHA256SUMS.txt)
```

Le script réutilise la méthode de v1.6.0 basée sur `git archive`, exclut
les tests et contrôle les fichiers interdits, le manifeste et les octets
des entrées conservées par rapport à l'archive source.

## Résultats locaux sur le candidat

Python 3.11, hors Revit. La suite `python -m pytest -q` a donné **1 019 réussites**.
Les commandes spécialisées ont également réussi :

| Commande (après `python -m pytest`) | Réussites |
|---|---:|
| `tests OutilsTAA.extension/OutilsTAA.tab/Export.panel/tests --ignore=tests/calculation --ignore=tests/plans_vente --ignore=tests/test_export_ribbon_contract.py --import-mode=importlib -q` | 571 |
| `tests/test_room_parameter_engines.py tests/test_room_parameter_wpf_contract.py -q` | 44 |
| `tests/test_export_ribbon_contract.py tests/test_about_version.py tests/test_release_v1_6_1.py -q` | 10 |
| `tests/calculation -q` | 125 |
| `tests/plans_vente -q` avec `PYTHONPATH=OutilsTAA.extension/lib` | 320 |

Les sélections se recouvrent. La suite complète donne le total de référence.

## Publication officielle après accord

1. Après l'accord explicite et la fusion de la PR, relancer le workflow sur
   `main` et relever l'ID de l'exécution réussie et son `headSha`. Vérifier
   le diff depuis la PR et l'état de la CI sur ce SHA. Le workflow prépare
   les fichiers avec `contents: read`, y compris après fusion.
2. Télécharger le résultat de **cette** exécution. Vérifier que le SHA
   correspond au commit de fusion attendu sur `main`, puis contrôler les
   sommes des cinq assets.

   ```bash
   gh workflow run release-v1.6.1.yml --ref main
   gh run list --workflow release-v1.6.1.yml --branch main
   gh run view "$run_id" --json headSha,headBranch,conclusion,url
   gh run download "$run_id" --name outils-taa-v1.6.1 --dir dist-v1.6.1
   test "$(cat dist-v1.6.1/COMMIT.txt)" = "$sha"
   (cd dist-v1.6.1 && sha256sum -c SHA256SUMS.txt)
   ```

3. Vérifier le ZIP sur un poste pilote Windows avec Revit 2025.4 / pyRevit
   5.x et contrôler **À propos**, le ruban et un lancement de chaque outil.
   Consigner ce contrôle d'installation séparément des résultats Python.
4. Confirmer l'absence de tag et de release v1.6.1 et conserver le tag
   v1.6.0. Depuis le checkout du SHA testé, publier avec les cinq fichiers
   vérifiés. GitHub crée le tag sur le SHA fourni.

   ```bash
   gh release create v1.6.1 \
     dist-v1.6.1/Outils-TAA_v1.6.1.zip \
     dist-v1.6.1/Tutoriel_{Export,Calculs_Pieces,Plans_de_Vente,Parametres}_v1.6.1.md \
     --target "$sha" --title "Outils TAA v1.6.1 — correctif Plans de vente" \
     --notes-file docs/release/Notes_v1.6.1.md
   ```

5. Vérifier le SHA du tag distant, le statut public stable de la release,
   les cinq noms d'assets et les octets téléchargés.

   ```bash
   git ls-remote --tags origin refs/tags/v1.6.0 refs/tags/v1.6.1
   gh release view v1.6.1 --json tagName,isDraft,isPrerelease,assets,url
   gh release download v1.6.1 --dir verification-v1.6.1
   (cd verification-v1.6.1 && sha256sum -c ../dist-v1.6.1/SHA256SUMS.txt)
   ```

## Déploiement et retour arrière

Sauvegarder le dossier de l'extension, les préférences locales et le JSON
partagé avant une mise à jour centralisée. Valider sur poste pilote, vérifier
les droits et les accès SMB si utilisés, puis coordonner le basculement et le
rechargement de pyRevit. Éviter les sessions concurrentes de versions
différentes sur le même JSON collaboratif. En cas de retour arrière,
rebasculer l'extension vers le ZIP officiel v1.6.0 et ne restaurer les
configurations qu'après vérification de leur compatibilité et coordination
avec les utilisateurs. Les nouvelles préférences Plans de vente sont locales
au projet et la v1.6.0 ne les exploite pas.
