# Outils TAA v1.6.0 — Paramètres et Export compact

**4 décembre 2026 — Autodesk Revit 2025.4 / pyRevit 5.x / Windows.**

Cette livraison cumulative contient le code de main (PR #62 à #68 depuis v1.5.0).
Les modules existants restent disponibles ; aucune branche non fusionnée n'est incluse.

## Nouveaux outils — Paramètres

Dans l'onglet OutilsTAA, le panneau **Paramètres** propose deux commandes indépendantes (PR #64) :
- **Numéroter les pièces** : renseigner une séquence dans un paramètre de texte (N° Appartement présélectionné), choisir la valeur initiale, le pas et les pièces ; vérifier l'aperçu puis confirmer.
- **Modifier le texte** : sélectionner catégorie, périmètre, éléments et paramètre ; ajouter, supprimer, remplacer ou formater un texte dans l'éditeur avec aperçu avant/après. Catégories : pièces, notes textuelles, fenêtres, sols, plafonds, toits, murs et portes. Paramètres d'instance ou de type lorsque disponibles ; une modification de type affecte toutes ses occurrences. Retour à l'étape 1 possible sans écrire.

Les guides et la recette sont consolidés par les PR #65 et #66. L'utilisateur a confirmé les scénarios fonctionnels dans Revit le 30 novembre 2026.

## Export — dossiers automatiques et ergonomie

- **PR #67 / BUG-EXPORT-068** : les sous-dossiers automatiques conservent leurs propres réglages PDF/DWG, destination, nommage et options, sans figer leur contenu. Le bouton Revenir à l'héritage reste disponible. La publication utilise les réglages effectifs du sous-dossier.
- **PR #68** : arborescence compacte, hauteur de ligne 22 unités WPF, badges PDF/DWG alignés à droite, compteurs de feuilles par dossier et noms longs accessibles au survol.
- Option **Dernière révision en bleu** : feuilles portant la dernière révision non émise selon la séquence Revit (nuage ou attribution manuelle) ; désactivée à chaque ouverture et sans effet sur la sélection ni la publication.
- Le panneau **Mises en page Revit** est fermé à l'ouverture. Cliquer sur **Feuilles** pour le réafficher, avec sa largeur mémorisée.
- **BUG-EXPORT-069** : repères orange de dépôt avant/après et dans un dossier, restaurés sans changement de hauteur des lignes.
- Les dossiers automatiques, profils, configuration collaborative JSON, PDF et DWG de v1.5.0 sont conservés.

Recette Revit utilisateur : DYN-21 à DYN-24 et 17 contrôles PR #68 confirmés le 4 décembre 2026.

## Modules conservés

Calculs des pièces (groupes et variantes), Plans de vente V1.1 (liens Revit) et À propos, désormais avec version **1.6.0**. Pas de nouvelles fonctions de cotation, étiquetage, légendes ni giration.

## Installation / mise à jour

1. Fermer entièrement Revit sur les postes concernés.
2. Télécharger **Outils-TAA_v1.6.0.zip** (et les tutoriels utiles).
3. Sauvegarder le dossier de l'extension réellement chargée par pyRevit et les configurations Export importantes. Extraire le ZIP dans un emplacement temporaire.
4. Remplacer la copie active de `OutilsTAA.extension` par celle de l'archive, sans installer une deuxième extension concurrente. Pour l'agence, remplacer la copie réseau commune en fenêtre de maintenance, après essai sur poste pilote.
5. Redémarrer Revit. Dans OutilsTAA > À propos, vérifier **1.6.0** et l'apparition du panneau Paramètres. Ouvrir les modules sur une copie de maquette et contrôler les opérations représentatives.

**Important :** ne pas mélanger v1.5.0 et v1.6.0 sur le même JSON collaboratif Export : les anciennes versions ne connaissent pas les surcharges des sous-dossiers et risquent de les perdre. Le schéma reste 8 ; conserver les sauvegardes avant mise à jour.

## Fichiers et limites

ZIP utilisateur et quatre tutoriels Markdown : Export, Calculs des pièces, Plans de vente, Paramètres. Les archives Source code sont ajoutées par GitHub et ne sont pas le paquet utilisateur. Les sommes SHA-256 sont contrôlées dans la CI ; pas d'installateur CMD ni de checksum comme asset séparé, conformément au choix de la PR #63.

Les validations Revit sont des attestations utilisateur sur les branches fonctionnelles ; elles ne constituent pas une recette du ZIP installé. Le test simultané sur deux postes SMB, certains cas complexes de groupes et la recette d'installation Windows restent à réaliser avant diffusion générale.

[Comparaison v1.5.0…v1.6.0](https://github.com/midka33/Outils-TAA/compare/v1.5.0...v1.6.0).
