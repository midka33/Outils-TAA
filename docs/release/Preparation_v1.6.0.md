# Préparation Outils TAA v1.6.0

Base main vérifiée : `aee7549ed5d786d5b7e3d53dd9a85d2f94ba647d`. Toutes les PR #62 à #68 sont fusionnées ; aucune branche métier non fusionnée n'est incorporée. Version mineure choisie pour deux nouvelles commandes.

- Recette Paramètres PR #64–66 : utilisateur 30/11/2026.
- Recette Export PR #67 : DYN-21 à DYN-24 ; PR #68 : 12 contrôles puis 5 correctifs de glisser-déposer, utilisateur 04/12/2026.
- Conserver les anciens modules et le stockage JSON schéma 8. Ne pas mélanger les versions sur le même JSON partagé.
- Tester le manifeste 1.6.0 stable, les suites Export (incluant contrats Paramètres), ruban, Calculs et Plans de vente ; vérifier également les tests Paramètres ciblés.
- Construire le ZIP depuis le commit exact de checkout, exclure les répertoires de tests, refuser fichiers temporaires/cache, RVT, DWG et MSI ; vérifier les scripts, bundles, icônes et interfaces des deux nouveaux boutons ainsi que les modules historiques.
- PR de release dédiée : aucun code métier modifié. Fusion uniquement après CI verte. Publication automatique sur main après validation de son SHA, sans remplacer les anciens tags.
- Cinq assets : ZIP et quatre tutoriels. SHA-256 interne CI, vérifier les octets téléchargés après publication et la cible du tag.
- Recette Windows du ZIP et campagne SMB multi-postes à faire sur poste pilote ; les attestations utilisateur ne sont pas des tests de l'archive installée.

## Publication vérifiée — 4 décembre 2026

La PR #69 est fusionnée dans main ; le tag v1.6.0 pointe sur `1c107768f128418a240ce1e816af2afba5c5e96d` (comparaison GitHub identique). La [release stable](https://github.com/midka33/Outils-TAA/releases/tag/v1.6.0) est publiée, ni brouillon ni prérelease. CI de publication sur ce SHA : [run 47318655650](https://github.com/midka33/Outils-TAA/actions/runs/47318655650) vert, 570 tests Export/transverses dont Paramètres, 3 ruban, 125 Calculs, 301 Plans de vente, soit 999 réussis ; 44 tests Paramètres ciblés réexécutés (déjà compris). Les workflows Export 47318655594, Calculs 47318655535 et ruban 47318656028 sont également verts.
ZIP de 241 entrées avec les deux commandes Paramètres, manifeste stable vérifié, exactement cinq assets publiés et retéléchargés par la CI ; cinq SHA-256 conformes. SHA-256 ZIP : `cd1e94c49b6c426bdf2d80df98f9416b913d56dd04b266dc97afb4d024b8ae3d`. Tag v1.5.0 inchangé. Aucun code métier modifié dans la PR de release ; recette de l'installation du ZIP sur Windows/Revit et campagne collaborative SMB multi-postes restent à réaliser avant déploiement général. Cette clôture est documentaire et ne modifie pas le tag publié.
