# Changelog

Toutes les évolutions importantes du projet seront documentées ici.

Le format suit les principes de *Keep a Changelog*.

## [Unreleased]

## [1.6.1] — candidat

### Corrigé

- Plans de vente : choix de la hachure sur la feuille modèle, proposition des rôles par type de zone remplie et confirmation réutilisable par feuille. Les vues confirmées pilotent l'aperçu et les générations mono-niveau et duplex (BUG-PDV-034). Parcours feuille, hachure, rôles, interface et aperçu validé par l'utilisateur dans Revit 2025.4. Les cas duplex, vues dépendantes complexes et DPI élevé restent à contrôler.

## [1.6.0] — 2026-12-04 — Paramètres et Export compact

**Périmètre :** PR #62 à #68, intégrées dans main. Nouveaux outils Paramètres et améliorations Export ; recettes utilisateur validées les 30 novembre et 4 décembre 2026. Les entrées chronologiques ci-dessous décrivent les itérations historiques de cette version ; les réserves anciennes sont remplacées par les validations ultérieures.

### Ergonomie Export — 2026-12-04 (PR #68)

- Arborescence compacte (22 DIP), badges PDF/DWG alignés, compteurs de feuilles et noms longs accessibles au survol.
- Surlignage facultatif en bleu des feuilles de la dernière révision non émise ; explorateur Revit masqué à l'ouverture.
- Indicateurs de glisser-déposer restaurés sans modifier la hauteur des lignes (BUG-EXPORT-069).
- Recette utilisateur Revit 2025.4 : 12 contrôles initiaux et 5 contrôles complémentaires réussis ; intégration dans main autorisée, sans nouvelle release.

### Correctif Export — 2026-12-04

- Les sous-dossiers automatiques conservent leurs surcharges PDF/DWG, options, destination et nommage sans figer les feuilles (BUG-EXPORT-068). Le retour à l'héritage et les conversions restent explicites. Recette Revit DYN-21 à DYN-24 confirmée réussie par l'utilisateur le 4 décembre 2026 (PR #67).

### Validation utilisateur Paramètres — 2026-11-30

- L'utilisateur confirme avoir testé et validé l'ensemble des scénarios Revit de **Numéroter les pièces** et **Modifier le texte**, y compris les points précédemment ouverts dans la recette. Attestation fonctionnelle enregistrée ; aucune nouvelle exécution automatique n'est déduite de cette confirmation.

### Consolidation Paramètres — 2026-11-30

- Les commandes **Numéroter les pièces** et **Modifier le texte** sont intégrées dans `main` via la PR #64 ; elles ne faisaient pas partie du tag `v1.5.0` antérieur.
- Les interfaces actuelles sont une fenêtre de numérotation autonome et un renommage en deux étapes / trois colonnes ; documentation et état de recette actualisés, sans changement de code métier.
- Validation utilisateur Revit partielle confirmée ; recette exhaustive des paramètres de type, valeurs vides, groupes, annotations et non-régressions toujours requise.

### Correctif bêta Paramètres — 2026-11-23

- Corrigé le chargement IronPython de `System.Data` avant l'import de `DataTable` (erreur constatée sur les deux boutons dans Revit).
- Présentation compacte du ruban avec `Commandes.stack` (deux boutons empilés, icône et libellé), conformément à la capture utilisateur.
- Prévention du conflit de noms pyRevit lors du déplacement des boutons dans `Commandes.stack` : identifiants internes distincts ; vérification après redémarrage complet de Revit encore attendue.
- Paramètres des pièces : défaut « N° Appartement », remplacement littéral de texte, champs WPF explicitement éditables et aperçu compact ; validation sous Revit encore nécessaire.
- Paramètres des pièces : deux fenêtres WPF dédiées par commande, colonne de réglages densifiée et focus clavier initial explicite ; tests Revit à réaliser.
- Renommage multiple WPF : sélection initiale des pièces/familles et des paramètres d'instance/type, puis éditeur en trois colonnes avec ajout, remplacement et formatage sous transaction.
- Renommage multiple : séparation d'**Ajouter** et **Supprimer** pour quatre opérations indépendantes (Ajouter, Supprimer, Remplacer, Formater) ; aucune modification de la numérotation validée dans Revit.
- Renommage multiple : afficher dans la liste et l'aperçu les valeurs du paramètre choisi à l'étape de sélection, tout en conservant les identifiants internes de ciblage.
- Renommage multiple / Formater : liste des paramètres disponibles (texte, valeurs numériques et références lisibles) et insertion de jetons de paramètres Revit, avec résolution individuelle dans l'aperçu et protection contre les références manquantes.
- Renommage multiple / Formater : insertion de noms de paramètres lisibles dans le champ de format, avec résolution interne par identifiant et distinction des homonymes.
- Renommage multiple / Formater : sélecteur « Paramètre à insérer » déplacé au-dessus du champ FORMAT et suppression visuelle de la ligne « Non utilisé ».
- Renommage multiple / Formater : préselection du paramètre cible de l'étape 1 et initialisation du format avec son nom lisible (repli `{valeur}` si indisponible).
- Renommage multiple : sélection limitée à « Pièces » et « Textes ». Pour les annotations textuelles Revit, sélecteur de paramètre grisé et accès direct à l'éditeur, avec aperçu et écriture transactionnelle (attention aux mises en forme locales).
- Renommage multiple : retrait du champ « Niveau », inutile avec les seules catégories Pièces et Textes.
- Renommage multiple : ajout des fenêtres, sols, plafonds, toits, murs et portes en tant que catégories d'instances, avec choix d'un paramètre texte modifiable, aperçu et transaction contrôlée.
- Renommage multiple : collecte des portes/fenêtres explicitement limitée aux `FamilyInstance` et aide au diagnostic lorsque le périmètre « Sélection actuelle » est vide.
- Renommage multiple : correction de l'exception IronPython `Name` lors de la construction des libellés de portes/fenêtres ; lecture des noms via le descripteur `DB.Element.Name`.
- Renommage multiple : paramètres `[Instance]` et `[Type]` affichés ensemble pour les six catégories de composants ; chaque type n'est traité qu'une fois, avec avertissement sur l'impact sur toutes ses occurrences.
- Renommage multiple / Ajouter : initialisation des paramètres texte vides avec le texte fourni (sans séparateur initial ou final) ; suppression et remplacement des valeurs vides inchangés.
- Renommage multiple : bouton « Retour à l'étape 1 » dans l'éditeur, permettant de reprendre la sélection avec catégorie, périmètre, paramètre et cases cochées conservés sans appliquer l'aperçu.
- Tests statiques anti-régression et registre `docs/bugs/PARAMETRES.md` ; **971 tests hors Revit réussis**, recette Revit du correctif à effectuer.

### Branche `feature/room-parameter-tools` — 2026-11-23 (bêta non fusionnée)

- Ajout du panneau **Paramètres** avec deux boutons indépendants, **Numéroter les pièces** et **Modifier le texte**.
- Fenêtre WPF unique à deux colonnes, prévisualisation avant/après, exclusions par ligne et confirmation intégrée, thème et icônes TAA.
- Moteurs purs : séquences numériques/alphabétiques avec pas, transformations de texte, contrôle des collisions réévalué après exclusions.
- Service Revit spécifique pour la collecte, les paramètres et l'écriture en transaction avec rollback ; pièces groupées exclues en V1 et numéro natif protégé.
- Préférences locales via `JsonSettingsStore`, logger TAA et rapport synthétique intégré.
- **969 tests automatisés réussis hors Revit** au commit local `130ce71` ; 87 avertissements non bloquants.
- **Non testé sous Revit 2025.4 / pyRevit 5.x** : sélection par clic et retour WPF modal, interface, droits d'écriture en maquette réelle et performances restent à valider.


## [1.5.0] — 2026-11-17 — Dossiers automatiques, collaboration et version de la suite

**Tag `v1.5.0` confirmé** sur `b14ec914cc27e47c13561c54a1f9a841cb07ff10` (17 novembre 2026). La CI de préparation a réussi : 945 tests, ZIP de 214 entrées et SHA-256 vérifiés. Le contrôle indépendant des six actifs GitHub Releases reste à effectuer.

### Ajouté
- **Export :** dossiers automatiques alimentés par `paramètre de feuille = valeur`, regroupement optionnel par second paramètre, aperçu du nombre de feuilles et de sous-dossiers.
- **Export :** actualisation des groupes et des nouvelles feuilles avant aperçu/publication ; icône dédiée. Conversion parent entier en manuel ou gel d'un seul sous-dossier, avec **retour réversible au mode automatique**.
- **Export :** configuration collaborative JSON par projet central, avec état partagé/local, import d'anciennes configurations et protection des écritures concurrentes.
- **Suite :** bouton **À propos** en premier dans le ruban OutilsTAA ; version centrale dans `version.json` et dialogue WPF partagé avec Export.

### Amélioré
- **Calculs des pièces :** traitement des variantes et groupes Revit, confirmation WPF plus lisible, diagnostics et rollback ; évolution prudente des paramètres alignés entre occurrences.
- **Qualité / livraison :** contrôle des versions et de l'archive ; vérification SHA-256 de l'installateur CMD corrigée pour viser précisément le ZIP de v1.5.0.

### Conservé / limites
- Plans de vente V1.1 inchangé par rapport à la v1.4.1.
- Copie exacte du navigateur de projet Revit non incluse dans les dossiers automatiques ; configuration multi-postes SMB réelle non totalement qualifiée.
- Cas avancés de groupes Revit nécessitant une édition manuelle du type : ne jamais forcer une uniformisation incompatible.

### Validation
- Recettes Revit confirmées pour dossiers automatiques, gel individuel, réversibilité et fenêtre À propos.
- CI de release et recette de l'installateur Windows à enregistrer séparément avant la déclaration de publication.

## [1.4.1] — 2026-11-05 — Stabilisation Export et Plans de vente

Correctifs des noms DWG, actualisation des listes de feuilles, bouton d'effacement de sélection, options avancées et persistance des options des Plans de vente. Voir `docs/release/Notes_v1.4.1.md`.


## [1.4.0] — 2026-11-03 — Export : explorateur de feuilles et publication (PR #39)

**Publiée le 3 novembre 2026** : [GitHub Releases v1.4.0](https://github.com/midka33/Outils-TAA/releases/tag/v1.4.0), tag sur `21336b3df7f54ea2b4692384ba414e048bfae89e`. Validation sur ce SHA : **754 tests automatisés réussis**, ZIP contrôlé et empreintes SHA-256 vérifiées. L'installateur CMD attend encore sa recette d'installation Windows.

### Ajouté

- Explorateur **Mises en page Revit** escamotable et redimensionnable à gauche de l'arborescence, avec largeur/visibilité mémorisées.
- Recherche instantanée par numéro ou nom de feuille ; regroupement et filtre par paramètres Revit, filtre « Non ajoutées uniquement » et indicateurs d'utilisation.
- Sélection multiple Ctrl/Maj/Ctrl+A et ajout par bouton, double-clic, menu ou glisser-déposer, sans retirer les feuilles de leurs autres dossiers ; doublons refusés au sein d'un même dossier.
- Bouton **Renommer** visible, action F2 et menu contextuel attaché à chaque dossier, sans perte de contenu ni de réglages.
- Nouvelle option **Créer un sous-dossier par format (PDF et DWG)**, indépendante de la création du dossier de publication, héritable et persistante.
- Jeton de nommage **`{nom_dossier}`**, représentant le dossier de publication ; le jeton `{carnet}` reste compatible avec les configurations existantes.

### Corrigé / amélioré

- Réorganisation et déplacements multiples des feuilles et dossiers, maintien des ordres et blocage des cycles.
- Exclusion des dossiers parents sans feuilles du lot d'export réel, sans supprimer ces dossiers de l'arborescence ni affecter l'héritage des paramètres.
- Noms de colonnes, aperçus, progression et rapports centrés sur le terme métier **Dossier**, sans terme « carnet » visible pour les nouveaux utilisateurs.
- Calcul des chemins PDF et DWG cohérent entre aperçu et export réel pour les quatre combinaisons de dossiers, y compris les anciennes configurations dépourvues du nouveau champ.
- Préservation de la persistance par projet et des profils ; la migration n'efface pas les modèles de nommage ni les réglages existants.

### Validation

- **EXPORT-01 à EXPORT-06 : validés par l'utilisateur dans Revit 2025.4 / pyRevit 5.x le 3 novembre 2026**, couvrant l'export réel de 5 PDF combinés + 16 DWG, le renommage, la suppression, le glisser-déposer, l'héritage et la persistance après redémarrage et entre projets.
- **375 tests automatisés Export** et contrat ruban réussis sur la tête de la PR #39 ; le pipeline de release vérifie aussi les suites Calculs des pièces et Plans de vente sur le SHA exact publié avant de créer les artefacts.
- PR #39 fusionnée dans `main` (SHA `5a37be83e3d5893156399b242b838f4a9805ef58`), sans fusion ni modification des autres branches.

### Non modifié / limites

- **Calculs des pièces** et **Plans de vente V1.1** : fonctionnalités métier inchangées depuis la v1.3.0.
- Publication des seules feuilles modifiées, PDF en arrière-plan et moteur dynamique Stage 08 non raccordé : toujours hors périmètre de cette release.
- Les variantes F2/clic droit et chacun des quatre cas de dossiers ne disposent pas de procès-verbal utilisateur indépendant ; les scénarios métier principaux ont été validés et les combinaisons de chemins sont couvertes par tests hors Revit.

**Documentation de release :** [notes v1.4.0](docs/release/Notes_v1.4.0.md) · [recette](docs/release/Preparation_Export_v1.4.0.md) · [tutoriel Export](docs/release/Tutoriel_Export_v1.4.0.md).


## [1.3.0] — 2026-10-20

### Ajouté — Plans de vente V1.1 : fichiers Revit liés (PR #28 / issue #27)

- Option **Inclure les pièces des fichiers Revit liés** pour générer depuis `SITE.rvt` à partir des pièces des liens Revit directs chargés, avec colonne Source et identité interne par instance de lien.
- Transformation des coordonnées liées vers SITE pour le crop, le repérage, les étiquettes de pièces liées et les cotations natives.
- Création automatique des niveaux SITE manquants à l'altitude transformée, avec niveaux techniques `PDV_AUTO_...` et création d'une vue plan source lorsque nécessaire.
- Nomenclatures de pièces liées filtrées par fichier / instance sans perdre les filtres métier, totaux, regroupements et unités du modèle.
- Réutilisation des légendes de la feuille modèle sans duplication de la vue Legend.
- Les identifiants techniques d'instance de lien restent internes : aucun suffixe `-L<id>` n'est ajouté par défaut aux noms visibles.
- En cas de même numéro logement dans plusieurs sources, le module demande à l'utilisateur un libellé lisible pour différencier les sorties.

### Validation

- Workflow réel confirmé par l'utilisateur dans **Revit 2025.4 / pyRevit 5.x** le 20 octobre 2026 : génération depuis SITE avec bâtiments liés, niveaux automatiques, vues/crops, repérage, nomenclatures, cartouche et nommage.
- Étiquettes de pièces et cotations confirmées lorsque leurs **types existent dans le fichier hôte SITE**.
- CI de la branche et contrôles de packaging au vert avant préparation de la PR de release.
- Export et Calculs des pièces ne reçoivent aucun changement métier dans cette version.

### Limites connues

- Liens Revit directs chargés uniquement ; liens imbriqués et transformations verticalement inclinées / renversées hors périmètre.
- Le type d'étiquette de pièce et le type de cote sont encore déduits d'annotations appartenant au fichier hôte. Une annotation visible uniquement via une vue liée ne fournit pas ce type à la V1.1.
- Les nomenclatures de pièces modèles doivent être configurées pour inclure les éléments des fichiers liés.
- La mise à jour automatique des plans déjà générés reste hors périmètre.

## [1.2.0] — 2026-10-16

### Ajouté — Plans de vente V1 (PR #26)

- Génération automatique depuis une feuille modèle Revit et filtrage des logements par paramètre.
- Logements mono-niveau et multi-niveaux : une feuille par niveau avec un modèle à une vue ; deux vues sur une feuille avec un modèle à deux vues.
- Zones explicites de placement dessinées sur le modèle, choix du style de ligne, échelle commune et placement sans superposition.
- Vues logement, crop, étiquettes, cotations, repérage, nomenclatures du modèle et duplication de la mise en page.
- Paramètres logement / bâtiment / étage / typologie et surfaces habitables / annexes consolidées.
- Aperçu réel de la feuille modèle, rapport détaillé et progression par jalons réels.

### Conservé et harmonisé

- Export et Calculs des pièces : code métier identique à v1.1.0 ; seules les quatre icônes PNG changent.
- Livraison ZIP + installateur CMD utilisateur, incluant désormais Plans de vente et trois tutoriels ; aucun MSI.
- Compatibilité Autodesk Revit 2025.4 / pyRevit 5.x / Windows maintenue.

### Validation

- CI de la PR : Plans de vente **259 tests**, Export **323 tests**, Calculs **79 tests**, contrat ruban Export réussi.
- Recette finale Revit 2025.4 confirmée par l’utilisateur le 16 octobre 2026 : ouverture, mono-niveau, multi-niveaux, lot, progression et non-régression Export / Calculs / icônes.
- Publication conditionnée au succès des contrôles du commit fusionné sur `main` et du contrôle du ZIP.
- Hors périmètre : mise à jour automatique de plans existants, plus de deux vues principales sur une feuille et optimisation des très grands lots.

## [1.1.0] — 2026-10-13 — Export

Version publiée. Périmètre vérifié depuis v1.0.3 : évolutions Export
issues des PR #22 et #23, sans modification des modules Calculs ou Plans de vente.
Voir le [bilan de préparation](docs/archive/releases/v1.1.0/Preparation_v1.1.0.md).

- **PR #22** : dossiers et anciens carnets unifiés visuellement, sous-dossiers,
  glisser-déposer avant/dedans/après (15 % / 70 % / 15 %), dossiers ouverts ou
  fermés, déplacement multiple, hiérarchie persistante, protection contre les
  cycles, héritage et publication récursive ; migration automatique au schéma 8.
- **PR #23** : déplacement des mises en page vers les nouveaux dossiers et entre
  dossiers, conservation des dossiers devenus vides, des sous-dossiers, de leur
  position et de leurs paramètres.
- **PR #23** : nommage DWG visible en permanence, partagé avec le PDF et grisé
  par défaut, dissociable manuellement et automatiquement indépendant en PDF
  combiné ; héritage, persistance et compatibilité des anciennes configurations.
- Fonctionnement confirmé par l'utilisateur dans Revit 2025.4 / pyRevit 5.x.
  Vérification hors Revit du 13 octobre 2026 : **323 tests Export et 79 tests
  Calculs réussis**. Les deux PR ont leurs contrôles GitHub Actions réussis.
- Préparation de livraison : suppression de deux fichiers temporaires suivis,
  exclusion des caches et temporaires, contrôle de l'archive source en CI et
  déclenchement de la suite Export sur `main`.

Les entrées thématiques ci-dessous conservent l'historique de développement ;
leurs mentions de validation attendue sont historiques et ne constituent pas
les notes de version de v1.1.0. Le bilan ci-dessus concerne uniquement les
modifications vérifiées depuis v1.0.3 et la préparation documentaire associée.

## Historique de développement antérieur

Les entrées suivantes sont conservées pour traçabilité et ne constituent pas
la liste des nouveautés de v1.2.0.

### Added
- Export DWG : case « Fusionner les vues et les liens dans le DWG », indépendante
  du mode de sortie, persistante et héritable (`dwg_merge_views`, True par défaut).
- Export DWG : engrenage vers les configurations natives Revit après fermeture
  d'Export ; réouverture manuelle avec restauration des carnets temporaires et de
  la sélection, relecture automatique des presets et bouton Actualiser.
- Analyse DWG et recette TEST-DWG-SETUP-01 à 12. **Validation Revit 2025.4 attendue.**
- Export : suivi fractionnaire des appels natifs via `Application.ProgressChanged`
  lorsqu'une progression Revit est réellement disponible, puis compteur exact
  `X / Y mises en page` pendant les phases de livraison contrôlées.


### Changed
- Export Publisher : l'interface n'expose plus la distinction Dossier / Carnet.
  Les publications contenant des mises en page sont présentées comme des dossiers,
  avec icône dossier et double-clic d'ouverture/fermeture.
- Export drag/drop : comportement rapproché de l'Explorateur Windows avec vrai seuil
  de déplacement, insertion avant/après, dépôt dans un dossier, auto-scroll,
  auto-expansion au survol, maintien de la sélection/scroll et déplacement de mises
  en page entre dossiers.
- Export persistance : schéma 8 avec `tree_order` commun et parent générique,
  permettant d’intercaler et d’imbriquer dossiers d’organisation et dossiers
  contenant des mises en page, sans migration destructive des anciens PublicationSet.
- Calculs des pièces : ouverture optimisée en remplaçant trois parcours complets
  des pièces/paramètres par un seul scan, puis filtrage en mémoire des paramètres
  numériques et des destinations écrivable. Comportement métier inchangé ; validation
  de performance réelle à effectuer dans Revit 2025.4.
- Export DWG : suppression du choix technique « Par feuille / Lot Revit ». La
  stratégie est automatique : une feuille utilise un appel simple, plusieurs feuilles
  un lot natif Revit ; le résultat métier reste un DWG par feuille. Le champ
  historique `dwg_mode` reste lisible mais n'influence plus l'exécution.
- Export : « Créer un dossier au nom du carnet » produit désormais
  `NomCarnet/PDF/` et `NomCarnet/DWG/` quel que soit le mode PDF ou la stratégie
  DWG. Aperçu et publication partagent le même constructeur de chemins.
- Export UI : bloc DWG compacté et choix technique supprimé afin de conserver les
  réglages courants accessibles sans scroll vertical obligatoire sur la cible
  1920 × 1080. Le ScrollViewer reste uniquement un secours.
- Export DWG : preset natif conservé sauf MergedViews et True Color explicitement
  demandé. Les anciens réglages sans le champ fusion héritent de True. Une surcharge
  True Color impossible remonte une erreur.
- Plans de vente : ouverture de l'Étape 04 sur une branche dédiée ; la V1 s'appuiera sur deux nomenclatures modèles configurées par l'agence et préservera leurs filtres métier, en ajoutant uniquement le filtre du logement.
- Plans de vente : le paramètre partagé `N° Appartement` est désormais présélectionné comme identifiant logement lorsqu'il est disponible ; 04A Nomenclatures validé dans Revit 2025.4.
- Plans de vente : 04B utilise désormais une seule zone remplie globale issue du contour logement de l'Étape 03 à marge nulle, afin de surligner l'emprise continue et de passer sur les cloisons intérieures.
- Plans de vente : 04B Plan de repérage validé dans Revit 2025.4 avec une zone remplie globale continue couvrant le logement et ses cloisons intérieures.
- Plans de vente : Étape 04 validée V1 — nomenclatures, plan de repérage et contrat de placement/ancrages sont prêts pour l'assemblage futur sur feuille.
- Plans de vente : Étape 03 conservée comme validée V1 avec une dette de robustesse documentée (BUG-PDV-023) lorsque Revit rejette le contour final pour certaines marges ; consolidation reportée sans bloquer l'Étape 04.
- Plans de vente : Étape 03 validée dans Revit 2025.4 le 2026-10-05 : vues dépendantes, détourage V1, groupes de vues principales par échelle et préservation de la vue source confirmés.
- Plans de vente : détourage V1 considéré validé dans Revit 2025.4 ; les cas résiduels de gaines palières sont documentés comme limite connue afin de figer le moteur géométrique courant.
- Charte TAA appliquée aux cinq fenêtres Export : thème partagé, orange pastel,
  Segoe UI, pictogrammes vectoriels, tableaux et champs adaptables. Validation Revit 2025.4 confirmée le 2026-10-01.
- Calculs des pièces : migration fonctionnelle prête pour validation Revit 2025.4 ; collecte projet entière, workflow READ → DATA → CALCULATE → VALIDATE → WRITE et suppression définitive du choix de périmètre Vue active / Toutes les pièces.
- Calculs des pièces : le périmètre source est désormais défini comme toutes les pièces du projet ; les choix « vue active / toutes les pièces » ne font pas partie de la cible. Le filtre optionnel par paramètre reste distinct de ce périmètre.
- Publication de dossier : arborescence reproduite sur disque, sous-dossier par carnet
  pour les formats séparés et chemins partagés entre aperçu et export.
- Export V1 : retrait de « Publier uniquement les mises en page nouvelles ou modifiées ».
  Anciennes valeurs neutralisées, contrôle et handlers retirés. Retour éventuel reporté
  en V2 après finalisation/sortie V1 ; campagne de tests et feuille de route actualisées.

### Fixed
- Export Publisher : correction de la première simplification dossier/carnet :
  tout dossier visuel persistant peut maintenant réellement recevoir des
  sous-dossiers. La zone centrale « déposer dedans » occupe 70 % de la ligne,
  contre 15 % pour avant et 15 % pour après.
- Export PDF combiné : le nom est désormais résolu au niveau du carnet ; les
  variables propres à une feuille ne reprennent plus silencieusement la première
  mise en page.
- Export DWG en lot : les noms natifs Revit sont rapprochés puis renommés avec le
  modèle TAA ; les suffixes natifs tels que « Feuille » ne contaminent plus les
  DWG principaux. Les annexes restent regroupées dans le dossier DWG.
- Export progression : la barre peut avancer à l'intérieur d'une phase native à
  partir de données Revit réelles et progresse feuille par feuille pendant le
  renommage/livraison effectivement contrôlé par Outils TAA.
- Export : **301 tests hors Revit réussis** après ces correctifs ; validation
  Revit 2025.4 encore requise avant fusion de la PR #19.
- Plans de vente : BUG-PDV-024 corrige les libellés vides des types de zones remplies sous IronPython/pyRevit en utilisant `Element.Name.GetValue`.
- Export : publication Ctrl/Maj de plusieurs feuilles/carnets ; résumé, aperçu et export partagent le même périmètre, sans doublons parent/enfant. Désélection vide respectée, copies sans modification des carnets, destinations multiples dans le rapport. Fonctionnement confirmé par l’utilisateur dans Revit le 2026-10-05 (PR #11) ; recette détaillée distincte avant release.
- Ruban Export : le titre API `Export` reste non vide et le texte est masqué uniquement après création du contrôle via un smartbutton `__selfinit__` (`ShowText = False`) ; le panneau conserve « Export » et l’icône vectorielle agrandie. La tentative précédente avec un titre blanc a été retirée car Revit la refusait au rechargement. Validation finale Revit du ruban confirmée le 2026-10-01.
- Calculs des pièces : correction du masquage du package métier `calculation` par le dossier de tests et sécurisation de la syntaxe générée des fichiers WPF/workflow.
- Calculs des pièces : correction de la collision Python du module générique `models` et agrégation de l'état readonly avant filtrage des destinations écrivable.
- Sous-dossiers : bouton de retour à l’héritage du parent, origine des réglages
  nommée et libellé lisible dans la liste des dossiers.
- Héritage des sous-dossiers : résolution récursive et affichage des valeurs effectives.
- Mode séparé : dossier au nom du carnet également en publication directe carnet/feuille.
- TEST-15/16 : collection DWG explicitement typée `List[ElementId]` pour IronPython.
- TEST-22/23 : aperçu principal raccordé au service de nommage existant, avec
  contexte de feuille/dossier et erreurs visibles. Validation Revit à rejouer.
- PDF séparés : numéro de feuille contenant `*` ou un autre caractère interdit
  dans un nom Windows ; rapprochement contrôlé des fichiers natifs, sans
  modifier les numéros dans Revit. Validation réelle TEST-14 à poursuivre.
- Rapport Export : erreurs globales complètes et copiables, suppression du faux
  message de succès sur les lignes en échec, chemins et carnets issus des résultats.
  Diagnostic TEST-14 amélioré ; cause native de l'absence de PDF encore à déterminer.

### Added
- Plans de vente : prototype 04A des nomenclatures intérieure/extérieure, avec sélection de modèles compatibles, duplication, filtre logement stable et collision de noms bloquante.
- Plans de vente : prototype 04B du plan de repérage, avec vue source configurable, gabarit optionnel et surbrillance du logement par zones remplies.
- Plans de vente : contrat de placement 04C avec rôles explicites, UniqueId Revit et ancrages sémantiques pour préparer l'assemblage de feuille sans heuristique de nommage.
- Export : tutoriel utilisateur et recette ciblée de la sélection multiple avant release.
- Plans de vente : groupes de vues principales techniques par niveau/source/échelle ; la vue source reste inchangée, les logements sont dépendants d'un `PDV MASTER` réutilisable et l'échelle V1 est choisie explicitement.
- Nommage Export : recherche et insertion des paramètres des feuilles et des
  informations sur le projet, sources distinctes et gestion des homonymes.
  Anciens modèles `{parametre:...}` conservés ; sélecteur validé dans Revit 2025.4.
- Calculs des pièces : écriture contrôlée, transaction avec rollback, rapport d'exécution, persistance Outils TAA, migration des réglages RoomTools, interface WPF, thème TAA partagé, bouton pyRevit et CI dédiée ; 71 tests hors Revit réussis avant campagne réelle.
- Calculs des pièces : descripteurs de paramètres sérialisables, identités GUID / ForgeTypeId / définition avec fallback contrôlé par nom, validation source/destination et gestion commune des unités Revit.
- Calculs des pièces : premier moteur métier pur de regroupement/somme dans `lib/calculation`, indépendant de Revit et WPF, avec 6 tests unitaires exécutés hors Revit.
- Calculs des pièces : collecte du document entier sans filtre de vue, filtre métier optionnel, première lecture typée des paramètres et 14 tests unitaires cumulés exécutés hors Revit.
- Architecture explicite du repository.
- Contrat d'architecture entre UI, métier, API Revit et infrastructure commune.
- Structure initiale des modules `Export` et `Calculs`.
- Première infrastructure `lib/common`.
- Documentation dédiée à **Calculs des pièces**.
- Documentation de contribution, sécurité et roadmap.
- Moteur de création des carnets `Export` avec les modes `PARAMETER`, `MANUAL` et `TEMPORARY`.
- Identifiant stable des carnets et déduplication des éléments par `UniqueId`.
- Persistance JSON des carnets manuels.
- Tests unitaires du moteur de création et de persistance des carnets.
- Service PDF natif Revit avec publication combinée ou séparée.
- Service DWG natif Revit avec publication séparée ou combinée (couplage historique à `MergedViews`, corrigé dans Unreleased).
- Orchestrateur de publication avec validation des feuilles, contrôle `CanBePrinted` et rapport synthétique.
- Fenêtre WPF dédiée au rapport de publication avec une ligne par fichier produit.
- Détection des fichiers PDF/DWG produits pour alimenter le rapport de publication.
- Tests unitaires de l'orchestrateur de publication.
- Service de profils de publication persistants avec profils intégrés et profils personnalisés.
- Interface Export permettant d'appliquer, enregistrer et supprimer des profils de publication.
- Première infrastructure d'héritage des réglages `Profil → Dossier → Carnet` avec `SettingsResolver`.
- Persistance des réglages de publication au niveau des dossiers.
- Interface d'héritage affichant les réglages hérités du dossier et les réglages définis au niveau du carnet.
- Action `Revenir à l'héritage du dossier` pour supprimer les surcharges du carnet.
- Service de prévisualisation de publication sans export Revit.
- Fenêtre de confirmation listant les fichiers attendus, noms finaux, chemins, formats et modes.
- Détection préalable des feuilles introuvables, feuilles non imprimables, doublons, variables inconnues et collisions avec des fichiers existants.
- Service de publication multiple `PublicationBatchService` pour agréger l'exécution de plusieurs carnets.
- Publication d'un dossier avec prise en compte récursive des sous-dossiers.
- Prévisualisation globale avant publication d'un dossier, avec agrégation des livrables et collisions inter-carnets.
- Tests unitaires de l'orchestrateur de publication multiple.
- Réorganisation des carnets par glisser-déposer dans l'arborescence Export.
- Sélection multiple `Ctrl` / `Maj` des carnets persistants pour les déplacements groupés.
- Socle `PublicationHistoryService` pour persister le dernier état publié d'un carnet.
- Classification hors Revit `NEW` / `MODIFIED` / `UNCHANGED` / `UNKNOWN` pour préparer `MODIFIED_ONLY`.
- Persistance du réglage `modified_only` dans les paramètres de publication.
- Contrôle WPF `MODIFIED_ONLY` dans l'interface Export.
- Filtrage du périmètre avant prévisualisation et avant publication, en réutilisant le moteur PDF/DWG existant.
- Enregistrement de l'historique après publication réussie, y compris lors d'une publication multiple partiellement réussie.
- Affichage des états de publication dans la prévisualisation et résumé des états dans les avertissements du rapport.
- Tests unitaires hors Revit de conservation de l'historique lors d'une publication partielle.
- Architecture isolée Stage 08 pour les règles dynamiques : `DynamicRule`, `DynamicRuleGroup`, `DynamicRuleDefinition`, `DynamicRuleResolver`, `DynamicResolution` et diagnostics.
- Tests unitaires hors Revit du moteur de résolution des règles dynamiques.
- Documentation `docs/15_Export_Stage08_Dynamique.md` décrivant le contrat et les limites de l'architecture préparatoire.
- Persistance hors Revit des snapshots de résolution dynamique par projet et carnet.
- Pont `DynamicPublicationAdapter` transformant une résolution en sélection des `PublicationItem` existants, sans second moteur de publication.
- Tests unitaires hors Revit du pont dynamique vers `PublicationItem`.
- Moteur de prévisualisation dynamique hors Revit avec états de changement, éléments retirés, éléments publiables et diagnostics.
- Modèle complet hors Revit de `DynamicPublicationSet`, couvrant les types manuel/dynamique, règles, exclusions, paramètres, validation et snapshot.
- Sérialisation, désérialisation, versionnement et migration du modèle de carnet dynamique.
- `DynamicPublicationSetManager` pour créer, mettre à jour, dupliquer, supprimer, charger et sérialiser les carnets dynamiques.
- Tests unitaires hors Revit du modèle et du gestionnaire de carnets dynamiques.
- `DynamicPublicationSetStore` pour persister les configurations dynamiques par projet dans un JSON versionné, sans objets Revit.
- `DynamicPublicationSetLifecycle` pour encadrer création, chargement, mise à jour, duplication et suppression avec validation métier.
- Tests unitaires hors Revit de la persistance et du cycle de vie dynamique.

### Changed
- `Export` est désormais le nom fonctionnel officiel de l'ancien module PublisherAI.
- `Calculs des pièces` est désormais le nom fonctionnel officiel de l'ancien module RoomCalculator.
- Normalisation de la structure cible du dépôt pour pyRevit.
- `PublicationSet` porte désormais son identifiant, son état de persistance et ses options de sortie.
- Les services d'export isolent maintenant les appels directs à l'API Revit de l'orchestration métier.
- Le bouton de publication ouvre désormais un rapport détaillé au lieu d'afficher un simple message de fin.
- Les profils agissent uniquement sur les réglages techniques PDF/DWG ; la destination et le nommage restent propres au carnet afin de ne pas écraser les réglages persistants du carnet.
- Les réglages de publication acceptent désormais `None` comme état « hériter », tout en conservant la lecture des carnets existants.
- Le schéma de persistance des carnets/dossiers passe à la version 4 afin de conserver l'ordre manuel des carnets.
- Les modifications d'un réglage de carnet ne transforment plus les autres réglages hérités en surcharges locales.
- La publication et la prévisualisation utilisent désormais les réglages effectivement résolus par `SettingsResolver`.
- Le bouton `Publier` passe désormais obligatoirement par un aperçu et une confirmation avant de lancer l'export réel.
- La sélection d'un dossier active désormais l'action `Publier le dossier` lorsque le dossier contient au moins un carnet publiable.
- Une publication de dossier produit un rapport unique couvrant tous les carnets exécutés.
- L'aperçu fusionne désormais les destinations multiples au lieu d'en masquer une derrière une destination unique.
- Lors de la création de carnets depuis un dossier sélectionné, le `folder_id` du dossier courant est désormais appliqué avant persistance.
- Les carnets persistants peuvent être déplacés dans un autre dossier et réordonnés sans modifier leurs réglages de publication.
- Le drag-and-drop utilise désormais un `DataObject` WPF explicite et une opération repository dédiée au déplacement de plusieurs carnets en conservant leur ordre.
- Le réglage `modified_only` est désormais totalement intégré à l'interface, à la prévisualisation, à la publication simple et multiple et à l'historique ; la validation réelle dans Revit 2025.4 reste obligatoire.
- Stage 08 reste volontairement isolé : son résolveur ne dépend ni de Revit, ni de WPF, ni du moteur PDF/DWG, et n'est pas appelé par le workflow de publication actuel.

## [1.0.3] - 2026-10-08

### Added
- Export DWG : accès aux configurations natives Revit, réglage explicite de fusion
  des vues/liens et actualisation des presets depuis l'interface.
- Export : progression détaillée alimentée par les données natives Revit lorsqu'elles
  existent, puis compteur exact `X / Y mises en page` pendant les traitements
  réellement contrôlés par Outils TAA.

### Changed
- Export DWG : suppression du choix technique « Par feuille / Lot Revit ». Une feuille
  utilise un appel simple ; plusieurs feuilles utilisent automatiquement un lot natif
  Revit, tout en conservant un DWG final par feuille.
- Export : la case « Créer un dossier au nom du carnet » produit désormais
  `NomCarnet/PDF/` et `NomCarnet/DWG/` indépendamment du mode PDF/DWG.
- Export : fenêtre de progression stabilisée avec taille fixe et information utilisateur
  simplifiée ; les compteurs bruts Revit restent internes au calcul du pourcentage.
- Calculs des pièces : ouverture optimisée avec un seul scan des paramètres et un cache
  local des métadonnées invariantes pendant le chargement. Validation réelle autour de
  3 secondes sur le projet de test d'environ 80 logements.

### Fixed
- Export PDF combiné : le nom du fichier est désormais résolu au niveau du carnet et
  ne reprend plus automatiquement la première feuille.
- Export DWG en lot : les noms natifs Revit sont rapprochés des feuilles puis renommés
  selon la règle TAA ; les suffixes comme « Feuille » ne contaminent plus les noms finaux.
- Export : fichiers auxiliaires DWG regroupés dans le dossier DWG du carnet.
- Validation automatisée avant release : **301 tests Export** et **79 tests Calculs**
  réussis hors Revit.

### Unchanged
- La résolution interactive des divergences entre occurrences de groupes reste hors de
  cette release ; le comportement sécurisé de la v1.0.1 est conservé.

## [1.0.2] - 2026-10-07

### Added
- Export : fenêtre de progression globale de 0 à 100 %, fondée sur les opérations réellement traitées, avec carnet courant, phase et compteur d'unités.
- Export : progression commune aux publications simples, sélections multiples et dossiers, sans simuler de progression feuille par feuille pendant un appel natif Revit opaque.
- Export : fermeture de la fenêtre de progression avant l'ouverture du rapport final ; aucun temps restant artificiel, aucune annulation native non sûre.
- Validation automatisée Export : 257 tests réussis hors Revit, GitHub Actions au vert.

### Unchanged
- Calculs des pièces conserve le comportement validé de la v1.0.1, notamment l'écriture temporaire dans les paramètres alignés par type de groupe avec rollback de sécurité en cas de valeurs divergentes.
- La résolution interactive des divergences de groupes reste hors de cette release tant que TEST-CALC-22 n'est pas validé dans Revit 2025.4.

## [1.0.1] - 2026-10-06

### Fixed
- Calculs des pièces : prise en charge des pièces placées dans des groupes lorsque le paramètre destination est aligné par type de groupe. Outils TAA déverrouille temporairement l'écriture, restaure l'alignement dans la même transaction et annule l'opération si Revit doit réaligner des valeurs.
- Validation réelle confirmée dans Revit 2025.4 le 6 octobre 2026 ; 78 tests automatisés hors Revit réussis.

## [0.1.0] - 2026-07-21

### Added
- Initialisation du repository.

## Correctifs préparatoires TEST-14 — 2026-09-28

- Nommage réel des PDF séparés aligné sur le modèle TAA, avec contrôle des fichiers,
  collisions bloquantes et restauration sur échec de livraison.
- Transmission des réglages hérités sur une copie de publication.
- Suppression de deux abonnements redondants au glisser-déposer.
- Tests et documentation synchronisés ; validation Revit 2025.4 encore requise.

## 2026-10-01 — Compléments de la fenêtre Export

- Menu Dossier des réglages retiré ; déplacement conservé dans l'arborescence.
- Suppression multiple des carnets/dossiers avec confirmation et protections.
- Pictogrammes PDF/DWG hérités, résumé de périmètre et icône Export du ruban.
- Qualité PDF persistée/héritée (300 DPI par défaut), profils et deux modes raccordés.
- 173 tests hors Revit ; contrôles UI/Revit validés ensuite le 2026-10-01.

## 2026-10-01 — Interface compacte et paramètres PDF

- Réglages courants plus denses, héritage sur une ligne avec détails au survol,
  variables dans Options avancées, pied fixe avec aperçu de consultation.
- Dialogue Paramètres PDF, huit options héritables et enregistrées dans les profils,
  annulation sans effet et défauts rétablis uniquement après application.
- Arrière-plan explicitement désactivé en V1 : préserve le contrôle de livraison.
- Sous-dossier du carnet optionnel en séparé ; défaut et mode combiné conservés.
- Destination saisie au clavier sauvegardée à la perte de focus.
- Icônes PDF/DWG à libellé interne ; icône Export agrandie, source SVG et PNG multi-tailles.
- 205 tests Python réussis hors Revit après le sélecteur de paramètres ; rendu et workflow validés dans Revit 2025.4 le 2026-10-01. Détails : docs/19_Export_UI_Compacte_PDF.md.
