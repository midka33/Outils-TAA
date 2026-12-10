# Tutoriel — Paramètres

**Outils TAA v1.6.1 — Revit 2025.4 / pyRevit 5.x**

Le panneau **Paramètres** de l'onglet OutilsTAA propose deux commandes autonomes. Elles ne remplacent pas Calculs des pièces.

## Numéroter les pièces

1. Ouvrir **Numéroter les pièces**.
2. Choisir le paramètre de destination (N° Appartement présélectionné), le type de séquence, la valeur initiale et le pas.
3. Choisir les pièces et vérifier l'ordre de la sélection.
4. Contrôler le tableau avant/après et les exclusions ou conflits signalés.
5. Confirmer puis appliquer. Vérifier les valeurs dans Revit et le rapport.

Ne pas contourner les protections des pièces groupées ou des paramètres en lecture seule. Tester les conventions de numérotation sur une copie de la maquette.

## Modifier le texte

**Étape 1 — sélection :** choisir Pièces, Textes (notes textuelles), Fenêtres, Sols, Plafonds, Toits, Murs ou Portes ; choisir la sélection actuelle, la vue active ou le projet entier ; sélectionner les éléments et le paramètre de texte modifiable (instance ou type selon catégorie). Pour les notes textuelles le sélecteur de paramètre est désactivé.

**Étape 2 — édition :** contrôler les valeurs actuelles dans la liste et choisir l'opération. Vérifier l'aperçu avant/après de chaque élément, retirer les lignes à exclure, puis confirmer et appliquer. Le bouton **Retour à l'étape 1** permet de reprendre les choix sans écrire.

| Opération | Usage |
|---|---|
| Ajouter | Préfixe ou suffixe, séparateur facultatif ; éviter les répétitions si demandé. Une valeur vide reçoit le texte sans séparateur parasite. |
| Supprimer | Retirer le texte ciblé au début ou à la fin. |
| Remplacer | Remplacer littéralement le texte recherché. |
| Formater | Composer un format à partir des valeurs existantes, index, famille et paramètres lisibles. Utiliser Paramètre à insérer ; le paramètre cible est proposé par défaut. |

## Sécurité

- Une modification de paramètre de type affecte toutes les instances de ce type, même hors de la sélection visible. Vérifier le périmètre avant confirmation.
- Vérifier les paramètres homonymes, les valeurs vides et les éléments non modifiables. Pour les notes textuelles, contrôler la mise en forme locale.
- Les écritures sont transactionnelles et les incohérences peuvent provoquer un rollback. Ne pas prendre l'aperçu pour la réussite de l'écriture ; contrôler le rapport et les propriétés Revit.
- Pour toute première utilisation en agence, tester sur une copie de RVT.

Recette fonctionnelle confirmée par l'utilisateur le 30/11/2026, PR #64 à #66. Référence détaillée : `docs/29_Parametres_Pieces.md`.
