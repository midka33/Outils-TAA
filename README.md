# Outils TAA

Suite d'outils métier développée pour **Autodesk Revit 2025.4** avec **pyRevit 5.x**.

## Objectifs

- Automatiser les tâches répétitives.
- Standardiser les processus de production.
- Améliorer la qualité des livrables.
- Fournir une base logicielle modulaire et maintenable.

## Modules

| Module | Statut |
|---|---|
| **Export** | **v1.6.0** — arborescence compacte, surcharges des dossiers automatiques, révision en bleu, configuration collaborative et publication PDF/DWG ; recette fonctionnelle utilisateur validée |
| **Calculs des pièces** | Sommes par groupes et variantes avec revue WPF, protections de l'alignement des paramètres Revit ; cas complexes à vérifier sur copie de maquette |
| **Paramètres** | **v1.6.0 (PR #64 à #66)** — deux commandes autonomes : **Numéroter les pièces** (fenêtre WPF dédiée) et **Modifier le texte** (sélection puis éditeur WPF en trois colonnes). Aperçu avant/après et confirmation avant écriture. **Recette fonctionnelle Revit déclarée intégralement validée par l'utilisateur le 30/11/2026** ; aucun nouveau passage automatisé n'est attesté par cette déclaration. **Introduit dans la livraison v1.6.0 ; absent de v1.5.0.** [Guide et état des validations](docs/29_Parametres_Pieces.md) |
| **Plans de vente** | V1.1 fichiers liés — livrée avec Outils TAA v1.3.0 |
| **Carnets de menuiseries extérieures** | 🧩 Préparation — production automatisée des carnets de mise en page des menuiseries extérieures |
| **Plans de repérage** | 🧩 Préparation — génération automatisée des plans de repérage et de leurs mises en page |
| **Cotation automatique** | 📋 Planifié — cotation des vues sélectionnées, type de cote au choix, prévention des chevauchements et groupes de détails attachés |
| **Étiquetage automatique** | 📋 Planifié — étiquetage des pièces dans les vues sélectionnées, type d'étiquette au choix, prévention des chevauchements et groupes de détails attachés |
| **Légendes automatiques** | 📋 Planifié — génération de légendes depuis le gabarit d’une vue ou les couleurs des pièces, avec légende partagée entre plusieurs vues et échelle identique à la vue de référence |
| **Giration des véhicules** | 📋 Planifié — tracé manuel type Vehicle Tracking, limité par la cinématique du véhicule choisi ; enveloppes et trajectoires complètes dans Revit. [Spécification](docs/25_Giration_Vehicules.md) · [Suivi #40](https://github.com/midka33/Outils-TAA/issues/40) |
| **Contrôle** | 📋 Planifié |
| **Annotation** | 📋 Planifié |
| **Utilitaires** | 📋 Planifié |

## Version corrective v1.6.1 en préparation

Correctif Plans de vente issu de la PR #71, validé par l'utilisateur dans
Revit 2025.4 sur le parcours feuille, hachure, rôles, interface et aperçu.
La dernière version publiée est v1.6.0.

[Notes v1.6.1](docs/release/Notes_v1.6.1.md) · [Préparation](docs/release/Preparation_v1.6.1.md) · [Tutoriel Plans de vente](docs/release/Tutoriel_Plans_de_Vente_v1.6.1.md).

## Release v1.6.0 — Outils TAA

**[Release v1.6.0 publiée le 4 décembre 2026](https://github.com/midka33/Outils-TAA/releases/tag/v1.6.0)** sur le commit `1c10776` ; 999 tests réussis, ZIP et quatre tutoriels vérifiés après téléchargement. Version cumulative : PR #62 à #68. Deux nouvelles commandes Paramètres, correction de l'héritage des sous-dossiers automatiques, Export compact avec révision active en bleu et repères de glisser-déposer.

[Notes v1.6.0](docs/release/Notes_v1.6.0.md) · [Contrôles de livraison](docs/release/Preparation_v1.6.0.md).

## Historique — Release v1.5.0 — Outils TAA

**Tag `v1.5.0` créé et vérifié le 17 novembre 2026**, sur le commit `b14ec914cc27e47c13561c54a1f9a841cb07ff10`. La version antérieure est **v1.4.1**. La v1.5.0 regroupe les dossiers automatiques de publication par paramètres Revit, le gel individuel et sa réversibilité, la configuration collaborative par central, le bouton **À propos** donnant la version de la suite et des améliorations du calcul des pièces en groupes/variantes.

[Notes utilisateur v1.5.0](docs/release/Notes_v1.5.0.md) · [Préparation et contrôles](docs/release/Preparation_v1.5.0.md) · [Tutoriel Export v1.5.0](docs/release/Tutoriel_Export_v1.5.0.md).

**Attention :** une partie des traitements multi-postes SMB et des cas avancés de groupes Revit nécessite encore une recette spécifique en agence. La CI de préparation a réussi et le tag correspond au SHA de publication ; la présence des six actifs de la page Releases reste à contrôler explicitement avant diffusion large.

## Historique — Outils TAA v1.4.0

La **v1.4.0**, **publiée sur GitHub le 3 novembre 2026**, stabilise l'évolution du module **Export**, intégrée à `main` via la **PR #39** : explorateur de mises en page escamotable, filtres et sélection multiple, ajout et réorganisation des feuilles, renommage des dossiers, publication PDF/DWG par sous-dossier et classement des fichiers par format.

La recette fonctionnelle **EXPORT-01 à EXPORT-06** a été validée par l'utilisateur le **3 novembre 2026**, y compris **5 PDF combinés + 16 DWG**, héritage et persistance après redémarrage de Revit. Les **375 tests Export** étaient réussis sur la tête de la PR ; le workflow de release a ensuite validé **754 tests au total**, l'archive ZIP et ses sommes SHA-256 sur le commit exact publié.

Cette version ne modifie pas les fonctionnalités métier de **Calculs des pièces** ni de **Plans de vente V1.1**. Les autres branches de développement ne sont pas incluses.

- [Notes de version v1.4.0](docs/release/Notes_v1.4.0.md)
- [Recette et préparation Export](docs/release/Preparation_Export_v1.4.0.md)
- [Télécharger la release v1.4.0 — ZIP, installateur CMD, tutoriels](https://github.com/midka33/Outils-TAA/releases/tag/v1.4.0)

## Plans de vente V1.1 — fichiers Revit liés

La V1.1, livrée dans **Outils TAA v1.3.0**, permet de lancer Plans de vente
depuis un fichier hôte / SITE tout en utilisant les pièces des liens Revit
directs chargés.

Le workflow validé dans Revit 2025.4 couvre notamment la création automatique
des niveaux SITE manquants, les vues et crops, le repérage, les nomenclatures,
le cartouche, les étiquettes et les cotations lorsque leurs types existent dans
le fichier hôte.

Les identifiants techniques des liens restent internes. Un numéro logement
unique conserve son nom métier ; en cas de doublon réel entre plusieurs sources,
l'utilisateur choisit le libellé de différenciation.

Limites de la V1.1 : liens imbriqués hors périmètre ; types d'étiquette et de
cote disponibles dans SITE ; nomenclatures modèles configurées pour inclure les
éléments des fichiers liés.

Voir `docs/20_Plans_de_Vente.md` et la recette de release
`docs/archive/releases/v1.3.0/Preparation_Plans_de_Vente_V1.1_Liens.md`.

## Guide utilisateur

- [Export — tutoriel v1.6.0](docs/release/Tutoriel_Export_v1.6.0.md)
- [Calculs des pièces — tutoriel v1.6.0](docs/release/Tutoriel_Calculs_Pieces_v1.6.0.md)
- [Plans de vente — tutoriel v1.6.0](docs/release/Tutoriel_Plans_de_Vente_v1.6.0.md)
- [Paramètres — tutoriel v1.6.0](docs/release/Tutoriel_Parametres_v1.6.0.md)
- [Index de la documentation](docs/INDEX.md)

## Historique des noms

Pour conserver la traçabilité du projet :

- **Export** est le nom actuel du module historiquement appelé `PublisherAI`.
- **Calculs des pièces** est le nom actuel du module historiquement appelé `RoomCalculator`.

Les anciens noms ne doivent plus être utilisés pour désigner les modules dans le code, l'interface ou la documentation courante.

## Compatibilité

- Autodesk Revit 2025.4
- pyRevit 5.x

## Déploiement en agence — dossier réseau commun

**Depuis le 12 novembre 2026, le mode de déploiement de référence de l'agence est centralisé :** une seule copie du dossier `OutilsTAA.extension` est hébergée sur un serveur et chaque poste configure son chemin dans pyRevit. Les mises à jour se font sur le serveur, **sans installation locale de l'extension sur chaque ordinateur**. Redémarrer Revit après l'ajout du chemin ou une mise à jour ; le ruban ne se recharge pas nécessairement dans une session déjà ouverte.

L'installateur CMD proposé avec les releases reste une **alternative**, mais n'est pas employé pour le déploiement courant de l'agence. Préserver une copie de la version précédente et éviter toute mise à jour pendant l'exécution des outils. Les essais sous pyRevit 7.0.0 sont encourageants mais ne constituent pas encore une validation complète ; pyRevit 5.x reste la cible documentée.

Voir le [guide de déploiement réseau de l'agence](docs/26_Deploiement_Agence.md) pour l'architecture, la mise à jour, la recette et le retour arrière.

## Structure

```text
Outils-TAA/
├── docs/
├── OutilsTAA.extension/
├── AI_INSTRUCTIONS.md
└── README.md
```

## Documentation

La documentation courante est indexée dans [`docs/INDEX.md`](docs/INDEX.md). Les documents historiques sont conservés sous `docs/archive/`.

### Instructions pour les IA et agents de développement

Toute IA, tout agent de code ou assistant intervenant sur le repository doit commencer par consulter **`AI_INSTRUCTIONS.md`**.

Ce fichier définit notamment le workflow obligatoire avant modification et avant commit, ainsi que la procédure de capitalisation des bugs dans `docs/11_BUGS_Prevention_Registry.md`.

La spécification de référence du module **Export** est disponible dans `docs/09_Export.md`.

La spécification de référence du module **Plans de vente** est disponible dans `docs/20_Plans_de_Vente.md`.

## Règle obligatoire de synchronisation du projet

Toute modification du code ou du comportement du projet doit être accompagnée d'une vérification de la documentation et de la roadmap.

### Documentation

Lorsqu'une modification :

- ajoute une fonctionnalité ;
- supprime une fonctionnalité ;
- modifie un comportement ;
- modifie une règle métier ;
- modifie le parcours utilisateur ;
- modifie les paramètres, options, formats d'entrée ou de sortie ;
- modifie les règles de publication/export ;
- ou modifie une architecture ou un contrat technique important ;

l'IA ou le développeur doit mettre à jour la documentation de référence correspondante dans `docs/` dans le même travail.

### Roadmap

Après chaque modification significative, vérifier **`ROADMAP.md`** et la roadmap spécifique de l'outil concerné.

La roadmap doit être mise à jour lorsque la modification :

- réalise une fonctionnalité prévue ;
- transforme une fonctionnalité prévue en fonctionnalité réalisée ;
- change le périmètre d'une étape ;
- ajoute une nouvelle intention ou un besoin fonctionnel ;
- rend une étape obsolète ;
- fait apparaître une nouvelle étape ou une dépendance ;
- ou modifie significativement l'ordre ou la priorité des développements.

Il ne faut pas attendre la fin d'une phase complète : **l'état de la roadmap doit rester représentatif de l'état réel du repository**.

### Règle de synchronisation

```text
Modification
    ↓
Code
    ↓
Tests
    ↓
Documentation concernée
    ↓
Roadmap concernée
    ↓
Vérification de cohérence
    ↓
Commit
```

Une modification fonctionnelle n'est pas considérée comme terminée si le code, la documentation et la roadmap ne sont plus cohérents.

Pour les modifications purement internes sans impact fonctionnel, la documentation et la roadmap doivent néanmoins être vérifiées ; elles ne sont mises à jour que si l'architecture, le contrat, la maintenance ou l'état d'avancement du projet sont concernés.

Cette règle complète les consignes obligatoires de **`AI_INSTRUCTIONS.md`**.

## Licence

Le repository contient le fichier `LICENSE` qui définit les conditions d'utilisation du projet.
