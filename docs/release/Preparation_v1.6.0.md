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

Résultats CI et publication à consigner après vérification effective.
