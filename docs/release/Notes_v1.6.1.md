# Outils TAA v1.6.1 — correctif Plans de vente

**Prérequis** Windows, Autodesk Revit 2025.4 et pyRevit 5.x.

## Plans de vente

La PR #71 corrige BUG-PDV-034. Choisissez la feuille modèle puis le type de
zone remplie utilisé pour la hachure. Le module propose les rôles d'après ce
type. Vous pouvez les corriger en cas d'ambiguïté puis les confirmer. Les
choix valides sont mémorisés par projet et feuille. Ils pilotent l'aperçu,
le diagnostic des emplacements et la génération mono-niveau et multiniveau.

L'étape 2 présente les champs en deux colonnes, avec le résumé sous la
confirmation. Le bouton de création reste visible pendant le défilement.

## Périmètre et validation

Export, Calculs des pièces et Paramètres reprennent le comportement de la
v1.6.0. Le schéma des configurations reste identique.

L'utilisateur a validé dans Revit 2025.4 la sélection feuille et hachure,
l'identification automatique, la confirmation et la correction des rôles,
la disposition en deux colonnes, la visibilité des trois étapes et du bouton
de création, ainsi que l'aperçu. La recette complémentaire du duplex, des
vues dépendantes complexes et du DPI élevé reste à effectuer. L'installation
de l'archive sur un poste Windows/Revit fait l'objet d'un contrôle distinct.

## Livrables

Le ZIP contient l'extension et les quatre tutoriels sont fournis séparément.
La procédure de préparation décrit le contrôle des cinq fichiers par
SHA-256 et la vérification du tag sur le commit testé.
