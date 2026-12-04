# Export — Interface compacte et paramètres PDF

## État

Implémentation terminée et validation Revit 2025.4 confirmée par l'utilisateur le 2026-10-01.
Références consultées : 04_UI_Guidelines, 09_Export, registre des bugs et les trois
images officielles de docs/assets/ui. Les captures du retour utilisateur précisent
les pictogrammes PDF/DWG, le bloc d'héritage et les groupes du dialogue PDF.

## Périmètre

- Police courante conservée à 13 px, fenêtre initiale 1320 × 760 unités WPF.
- Profil compact, héritage sur une ligne de 30 px, détails en infobulle.
- PDF et DWG sur des rangées repliables ; destination et nommage directs.
- Options avancées repliées ; résumé et actions toujours hors du défilement.
- Aperçu de consultation sans publication ; flux Publier/confirmation conservé.
- Dialogue PDF : sept cases natives, vectoriel/raster, défauts, annuler, appliquer.
- Arrière-plan désactivé avec explication : limitation du flux synchrone TAA.
- Sous-dossier du carnet activé par défaut en séparé, désactivable explicitement.
- Icônes vectorielles PDF/DWG, Export sans texte intégré et mieux cadré.

Seuls les ajustements métier nécessaires aux contrôles demandés sont réalisés :
champs de réglages, transmission aux options PDF, préférence de dossier partagé
par aperçu/export. Les handlers de sélection, suppression, drag-and-drop et ordre
ne sont pas modifiés dans cette passe.

## Vérifications

205 tests Python réellement exécutés : `python -m pytest -q --import-mode=importlib`.
La couverture ajoute héritage, profils et persistance de chaque option, transmission
aux deux modes natifs avec doubles d'API, export séparé sécurisé, annulation et
sauvegarde différentielle, sous-dossiers et chemins d'aperçu, handlers XAML,
destination manuelle et aperçu sans publication. XML et ressources vérifiés,
encodages UTF-8, absence de syntaxe Python 3 dans le code de production modifié,
PNG contrôlés et diff relu.

Les tests automatisés ont été exécutés hors Revit ; la validation complémentaire a ensuite
été réalisée dans Revit 2025.4 par l'utilisateur, y compris le sélecteur de paramètres,
le rendu compact et les workflows concernés.

## Test court dans Revit 2025.4

1. Récupérer la branche feat/export-taa-ui puis recharger pyRevit. Vérifier l'icône
   agrandie et les feuilles PDF/DWG/both, sans changer la sélection de l'arbre.
2. En 1920 × 1080 / Windows 100 %, ouvrir Export et sélectionner un dossier puis un
   carnet : PDF, DWG, destination et nommage visibles sans scroll ; résumé/Aperçu/
   Publier fixes. Répéter à 125 %, puis réduire la fenêtre : retour à la ligne et
   défilement de secours, aucun contrôle superposé ou hors d'atteinte.
3. Modifier une option PDF au parent, contrôler l'héritage au carnet. Ouvrir la
   fenêtre PDF : tester Annuler, Appliquer, défauts, puis sauvegarder un profil et
   le réappliquer. Vérifier la persistance après fermeture/réouverture.
4. Exporter un carnet PDF combiné, puis séparé, en vectoriel et raster avec options
   visibles (plans de référence, cadrages). Comparer aux choix natifs Revit ; tester
   les DPI 144/600. Vérifier noms, nombre de fichiers et rapport.
5. Tester le sous-dossier activé/désactivé en séparé avec PDF+DWG, vérifier les chemins
   dans l'aperçu puis sur disque. Tester destination tapée, profils, retour à
   l'héritage, déplacement Ctrl/Maj et conservation des dossiers ouverts.

| Contrôle réel | État |
|---|---|
| Full HD 100 % — réglages courants sans scroll | OK |
| Full HD 125 % et réduction manuelle | OK |
| Options PDF et comparaison native Revit 2025.4 | OK |
| Profils/héritage, sous-dossiers, aperçu/publication PDF/DWG | OK |
| Arbre, ordre, multi-sélection et drag-and-drop | OK |

## Fichiers de cette passe

La liste ci-dessous est relative à la racine du dépôt et inclut créations et modifications.

```text
CHANGELOG.md
OutilsTAA.extension/OutilsTAA.tab/Export.panel/Export.pushbutton/icon.dark.png
OutilsTAA.extension/OutilsTAA.tab/Export.panel/Export.pushbutton/icon.png
OutilsTAA.extension/OutilsTAA.tab/Export.panel/export_window.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/pdf_settings.xaml
OutilsTAA.extension/OutilsTAA.tab/Export.panel/pdf_settings_window.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/services/pdf_export_service.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/services/pdf_options.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/services/publication_paths.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/services/publication_preview_service.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/services/publication_profile_service.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/services/publication_service.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/services/publication_settings.py
OutilsTAA.extension/OutilsTAA.tab/Export.panel/ui.xaml
OutilsTAA.extension/resources/ui/Theme.xaml
OutilsTAA.extension/resources/ui/icons/export-16.png
OutilsTAA.extension/resources/ui/icons/export-32.png
OutilsTAA.extension/resources/ui/icons/export-96.png
OutilsTAA.extension/resources/ui/icons/export.svg
ROADMAP.md
docs/04_UI_Guidelines.md
docs/09_Export.md
docs/11_BUGS_Prevention_Registry.md
docs/18_Export_Charte_UI_V1.md
docs/19_Export_UI_Compacte_PDF.md
tests/test_export_ui_completion.py
tests/test_folder_inheritance_ui.py
tests/test_pdf_advanced_ui.py
tests/test_pdf_delivery.py
tests/test_publication_folder_paths.py
tests/test_taa_ui_contract.py
```

## Validation finale

- Sélecteur de paramètres de feuilles : **OK**
- Sélecteur Informations sur le projet : **OK**
- Anciens modèles de nommage : **compatibles**
- PDF combiné : paramètres de feuille issus de la première feuille du carnet
- Validation utilisateur dans Revit 2025.4 : **OK — 2026-10-01**


## Export — arborescence compacte et révision active (4 décembre 2026)

Branche `feature/export-compact-tree-revisions`, base main `1420cb5fe3acfb9e6a920c2c81f469df37dc8b1a`.
L'arbre conserve les tags et la sélection existants. Lignes de 22 unités WPF,
indentation de 16, noms tronqués avec infobulle, pictogramme 16, badges PDF/DWG
à droite dans deux emplacements fixes, compteur récursif des références de
feuilles par dossier (une feuille présente dans deux dossiers compte deux fois).
Le panneau Mises en page Revit est fermé à chaque ouverture ; seule sa largeur
est mémorisée. Le bouton Feuilles reste disponible.
La case « Dernière révision en bleu » (désactivée au lancement, session locale)
identifie la dernière révision non émise dans l'ordre de séquence du projet,
par Revision.GetAllRevisionIds et ViewSheet.GetAllRevisionIds. Aucune coloration
si aucune révision non émise ; aucune modification des feuilles, du JSON
collaboratif, du périmètre ni des moteurs de publication. Cache des identifiants
calculé à l'activation et au rafraîchissement, pas à chaque clic.
Recette Revit : 100/125 % et fenêtre réduite, badges PDF seul/DWG seul/deux/aucun,
nom long, arbre profond, sélection Ctrl/Maj, glisser-déposer avant/après/dedans,
révision non émise avec nuage ou ajout manuel, plusieurs révisions ouvertes,
aucune révision active, désactivation, actualisation, fermeture/réouverture,
explorateur et largeur, conservation des surcharges PR #67 et aperçu/publication.
État : implémenté sur [PR #68](https://github.com/midka33/Outils-TAA/pull/68) Draft,
non fusionnée. CI du commit de code `00210479e52e412b85ebb2b94a430d60010de1a3` :
567 tests Export hors Revit réussis (run 47314461981), 89 tests collaboratifs
réussis (run 47314461687), 3 contrats ruban réussis (run 47314461830) ; ces
suites peuvent se recouper. Le premier run a signalé un contrat statique
d'icône (566 réussis, 1 échec) ; l'affectation de la brosse a été rétablie
sans retirer le test. Couleurs locales de badges renforcées pour la lisibilité.
**Recette Revit utilisateur — 4 décembre 2026 :** les 12 contrôles transmis
pour la PR #68 sont déclarés OK par l'utilisateur sur la branche au dernier
SHA communiqué `9007fd47c0073e15fb78a49dd7f781d6b37a1239` : panneau Revit
masqué au lancement et après réouverture, densité et lisibilité, alignement
PDF/DWG, compteur de feuilles, noms longs et infobulles, sélection Ctrl/Maj,
glisser-déposer, activation et désactivation du surlignage de révision,
surcharges des sous-dossiers automatiques, aperçu et publication PDF/DWG.
Validation fonctionnelle sur attestation utilisateur, sans capture ni journal
joint ni détail individuel des variantes de DPI ou des cas limites de révision.
**CI sur le SHA communiqué :** trois workflows verts (Export 47314641438,
collaboratif 47314641174, ruban 47314641322). Aucun changement de code depuis
le SHA testé initialement ; cette mise à jour est documentaire.
**Prochaine action :** fusion de la PR #68 après accord explicite de
l'utilisateur et contrôle CI final ; aucune release publiée.


### Retour de recette — indicateur de glisser-déposer (4 décembre 2026)

La validation précédente est nuancée : le déplacement fonctionne, mais
le repère de destination est absent (BUG-EXPORT-069). La PR #68 reste Draft.
Correction implémentée dans le template compact : superposition d'une
bordure limitée à l'en-tête, liée à BorderBrush et BorderThickness du
TreeViewItem ; pas d'impact sur les zones de dépôt, la hauteur, la sélection,
les réglages ni la publication. Test de contrat ajouté dans
tests/test_export_compact_tree_revisions.py. CI de la correction à contrôler.
Recette ciblée Revit : repères avant/après/dedans, disparition après
dépôt ou annulation, dossiers ouverts/fermés et absence de saut de ligne.
Les autres contrôles utilisateur du 4 décembre restent acquis sur le SHA
précédent ; le glisser-déposer visuel n'est plus considéré validé.
Ne pas fusionner avant confirmation de ce correctif.


**Validation Revit utilisateur — 4 décembre 2026 :** les cinq contrôles
ciblés de BUG-EXPORT-069 sont déclarés OK : indicateurs orange avant et
après une mise en page, contour orange du dossier de destination,
disparition après dépôt ou annulation, hauteur des lignes inchangée.
Recette sur la version de branche communiquée `81d98113562dbd65bd999f5eb7cfe3282d812226`,
sur attestation utilisateur sans capture ou journal joint ; pas de
confirmation distincte des cas dossier ouvert/fermé. Les douze contrôles
précédents et ce complément permettent de valider fonctionnellement la PR #68.
CI verte sur ce SHA : Export (47316258237), collaboratif (47316258245),
ruban (47316258403). Aucun changement de code dans la présente mise à jour.
Accord explicite de fusion donné par l'utilisateur le 4 décembre 2026.
Intégration dans main autorisée, sans nouvelle release ni changement de version.
CI du SHA `c821a90b33c7c0f994ecb1ea43ef47d175eeb422` entièrement verte :
Export 47316892450, collaboratif 47316892304, ruban 47316892366.
La fusion effective sera attestée par l'état GitHub de la PR #68.
