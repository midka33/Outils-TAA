# Outils TAA – Developer Handbook

# Chapter 08 — Testing

## Recette ciblée — panneau Paramètres (ajout du 30/11/2026)

Les deux modules fusionnés dans `main` via PR #64 sont **distincts** de la release `v1.5.0`. Exécuter les contrats Python hors Revit, puis une recette manuelle sous Revit 2025.4 / pyRevit 5.x sur une **copie** du projet :

```bash
python -m pytest tests/test_room_parameter_engines.py tests/test_room_parameter_wpf_contract.py -q
```

- **Numéroter :** destination « N° Appartement » présélectionnée, saisies valeur initiale/pas, ordre de sélection, pièces déjà sélectionnées, aperçu/confirmation, répétitions et paramètres en lecture seule.
- **Renommer :** chaque catégorie (dont notes textuelles, portes et fenêtres), chacun des périmètres, paramètre d'instance **et de type**, sélection/désélection, retour à l'étape 1, quatre opérations, format par noms lisibles, paramètres homonymes et valeurs vides.
- **Sécurité :** visibilité des instances affectées par un même type, groupes, éléments liés ou non modifiables, collisions, changement de valeur entre aperçu et application, annulation et rollback, préservation des mises en forme locales des notes.
- **Non-régression :** démarrage des deux outils après redémarrage de Revit, Calculs des pièces, Export et Plans de vente.

**Statut au 30/11/2026 :** l'utilisateur déclare avoir **testé et validé l'ensemble de ces cas sous Revit** pour les deux commandes. Recette fonctionnelle enregistrée comme validée sur attestation utilisateur ; l'absence de matrice de tests signée ou de journaux individuels est signalée. Cette déclaration ne remplace ni une nouvelle exécution automatisée ni la vérification des artefacts d'une future release. Références : `docs/ETAT_PROJET.md` et `docs/29_Parametres_Pieces.md`.

**Version :** 1.1  
**Statut :** Référence  
**Cible :** Revit 2025.4 / pyRevit 5.x  
**Langue :** Français  
**Année :** 2026

---

## 1. Objectif

Ce document définit la stratégie de tests du projet **Outils TAA**.

L'objectif est de garantir que les outils restent fonctionnels, fiables, compatibles avec Revit 2025.4 / pyRevit 5.x et protégés contre les régressions.

Les tests font partie du développement et ne constituent pas une étape finale.

> **Un code qui fonctionne aujourd'hui mais dont le comportement ne peut pas être vérifié demain n'est pas suffisamment fiable.**

## 2. Philosophie

La stratégie Outils TAA repose sur plusieurs niveaux :

```text
Tests unitaires
      ↓
Tests de services
      ↓
Tests d'intégration
      ↓
Tests Revit
      ↓
Validation utilisateur
```

Le niveau de test doit être proportionnel au risque de la fonctionnalité.

## 3. Les quatre niveaux principaux

### 3.1 Tests unitaires

Ils vérifient une fonction ou une classe indépendamment du reste du système.

Exemples : conversion d'unités, calcul de surface, validation de paramètre, génération de nom, validation d'une réponse IA.

### 3.2 Tests d'intégration

Ils vérifient plusieurs composants ensemble :

```text
Collector
   ↓
Service métier
   ↓
Validation
   ↓
Writer
```

### 3.3 Tests Revit / pyRevit

Certains comportements ne peuvent être validés qu'à l'intérieur de Revit : transactions, collecte d'éléments, modification de paramètres, export PDF/DWG, comportement des vues et feuilles.

### 3.4 Tests fonctionnels

Ils reproduisent le workflow réel d'un utilisateur dans Revit et permettent de valider le résultat final et l'expérience utilisateur.

## 4. Structure des tests

```text
OutilsTAA/
├── tests/
│   ├── common/
│   ├── publication/
│   ├── calculation/
│   ├── quality/
│   ├── annotation/
│   └── ai/
├── docs/
└── OutilsTAA.extension/
```

Les tests doivent suivre autant que possible la structure du code testé.

## 5. Nommage

Le nom d'un test doit décrire le comportement vérifié.

```text
test_sanitize_filename_removes_invalid_characters
test_room_calculator_sums_selected_parameters
test_read_only_parameter_is_rejected
test_empty_booklet_is_not_exported
```

Éviter les noms génériques comme `test_01` ou `test_bug`.

## 6. Arrange / Act / Assert

Les tests peuvent suivre le modèle :

```text
ARRANGE → préparer les données
ACT     → exécuter le comportement
ASSERT  → vérifier le résultat
```

## 7. Cas à couvrir

Chaque fonctionnalité doit couvrir au minimum :

- cas nominal ;
- liste vide ;
- un seul élément ;
- valeurs nulles ou vides lorsque pertinentes ;
- valeurs invalides ;
- caractères spéciaux ;
- paramètres absents ;
- paramètres en lecture seule ;
- erreurs attendues ;
- annulation utilisateur lorsque pertinente.

Les cas limites sont aussi importants que les cas nominaux.

## 8. Tests de `lib/common`

Les composants communs sont prioritaires car plusieurs modules peuvent en dépendre.

À tester particulièrement :

```text
parameter_utils.py
unit_utils.py
settings.py
file_utils.py
collector_utils.py
selection_utils.py
transaction.py
```

Une régression dans `lib/common` peut affecter plusieurs outils simultanément.

## 9. Tests des paramètres Revit

Tester notamment :

- paramètre existant ;
- paramètre inexistant ;
- paramètre en lecture seule ;
- String ;
- Integer ;
- Double ;
- ElementId ;
- valeur vide ;
- valeur invalide ;
- identification par GUID lorsque pertinente.

## 10. Tests des unités

Tester les conversions dans les deux sens :

```text
unité utilisateur → unité interne Revit
unité interne Revit → unité utilisateur
```

Les conversions doivent utiliser `UnitUtils` et non des facteurs dispersés dans le code.

## 11. Tests des fichiers

Tester :

- nom valide ;
- caractères interdits ;
- nom long ;
- fichier existant / absent ;
- dossier existant / absent ;
- conflit de nom ;
- chemin invalide.

## 12. Tests des transactions

Vérifier :

- ouverture correcte ;
- validation correcte ;
- gestion d'une exception ;
- rollback lorsque nécessaire ;
- absence de transaction inutile ;
- absence de transaction imbriquée non maîtrisée.

## 13. Modèles Revit de test

Les tests Revit doivent utiliser des modèles dédiés et contrôlés lorsque possible.

Exemple :

```text
TestModels/
├── MinimalProject.rvt
├── Export_Test.rvt
├── RoomCalculator_Test.rvt
└── QualityControl_Test.rvt
```

Les modèles doivent rester petits et contenir uniquement les éléments nécessaires au scénario.

## 14. Tests Export

Le workflow principal est :

```text
Identification des carnets
        ↓
Regroupement des feuilles
        ↓
Nommage
        ↓
Export PDF
        ↓
Export DWG
        ↓
Organisation des dossiers
        ↓
Résultat de publication
```

### Regroupement

Tester :

```text
Sous-titre identique
Sous-titre différent
Sous-titre vide
Sous-titre avec espaces
Sous-titre avec caractères spéciaux
```

### PDF

Tester :

- un carnet ;
- plusieurs carnets ;
- carnet vide ;
- feuille unique ;
- plusieurs feuilles ;
- nom nécessitant un nettoyage ;
- dossier inexistant ;
- export interrompu ;
- PDF combiné ;
- PDF séparé ;
- conservation des réglages persistants du carnet.

### DWG

Tester :

- une feuille ;
- plusieurs feuilles ;
- plusieurs carnets ;
- création du dossier par carnet ;
- nommage ;
- caractères spéciaux ;
- fichier existant ;
- échec d'export ;
- DWG combiné ;
- DWG séparé ;
- configuration DWG sélectionnée ;
- Couleur vraie lorsque demandée.

### Arborescence et persistance

Tester :

- dossier contenant plusieurs carnets ;
- carnet contenant plusieurs mises en page ;
- sélection d'un carnet dans l'arborescence ;
- réglages PDF persistants ;
- réglages DWG persistants ;
- destination persistante ;
- modèle de nommage persistant ;
- réouverture de Revit et restauration des réglages ;
- suppression d'un carnet ;
- carnet contenant une feuille du document actif ;
- carnet ne contenant aucune feuille du document actif.

## 15. Tests RoomCalculator

Tester séparément :

```text
Collecte
   ↓
Calcul
   ↓
Validation
   ↓
Écriture
```

Cas nominal :

```text
20 m² + 15 m² + 10 m² = 45 m²
```

Cas limites :

- aucune pièce ;
- une pièce ;
- pièce sans valeur ;
- paramètre inexistant ;
- paramètre cible en lecture seule ;
- valeur nulle ;
- valeur non numérique ;
- grand nombre de pièces.

## 16. Tests de l'interface WPF

Tester notamment :

- ouverture ;
- fermeture ;
- champs obligatoires ;
- valeurs invalides ;
- boutons correctement activés/désactivés ;
- progression ;
- annulation ;
- messages d'erreur ;
- conservation des paramètres utilisateur ;
- chargement XAML sans erreur ;
- bindings correspondant exactement aux propriétés du modèle ;
- absence de collision entre modules UI et services ;
- appels aux méthodes .NET/WPF avec leur nom réel.

La logique métier ne doit pas être testée uniquement via l'interface.

## 17. Tests IA

Les fonctionnalités IA doivent pouvoir être testées avec un provider simulé.

```python
class FakeAIProvider:

    def generate(self, prompt):
        return {
            "status": "success",
            "items": []
        }
```

Tester :

- réponse valide ;
- JSON invalide ;
- champ manquant ;
- type incorrect ;
- réponse vide ;
- timeout ;
- erreur réseau ;
- fournisseur indisponible ;
- action interdite ;
- élément Revit inexistant.

Une réponse IA incorrecte ne doit jamais provoquer directement une modification non contrôlée du modèle.

## 18. Tests de sécurité IA

Tester les entrées contenant des instructions parasites ou des données inattendues.

Le contenu provenant de Revit ou d'une source externe doit être considéré comme une donnée et non comme une instruction exécutable.

## 19. Tests de performance

Les opérations traitant beaucoup d'éléments doivent être mesurées :

- collecte de milliers d'éléments ;
- calcul de nombreuses pièces ;
- publication de nombreux carnets ;
- traitement de nombreuses feuilles ;
- appels IA groupés.

Principe :

```text
Mesurer
↓
Identifier le goulot
↓
Optimiser
↓
Mesurer à nouveau
```

## 20. Tests de compatibilité

La cible officielle est :

```text
Revit 2025.4
pyRevit 5.x
```

Une fonctionnalité non compatible avec cette cible n'est pas considérée comme validée.

## 21. Registre global des bugs et non-régression

Le registre **`11_BUGS_Prevention_Registry.md`** est une ressource transversale du projet Outils TAA. Il n'est pas spécifique à un outil.

Il capitalise les erreurs réellement rencontrées afin qu'elles deviennent des règles préventives et des contrôles de non-régression pour l'ensemble du projet.

La relation entre les tests et le registre est :

```text
Bug rencontré
      ↓
Reproduction
      ↓
Cause racine
      ↓
Correction
      ↓
Règle préventive
      ↓
Test / contrôle anti-régression
      ↓
Capitalisation dans 11_BUGS_Prevention_Registry.md
```

### Règle obligatoire avant toute modification de code

Avant de créer ou modifier du code, le développeur doit consulter le registre et identifier les règles susceptibles de concerner la modification.

Cela s'applique notamment à :

- Python / IronPython ;
- XAML / WPF ;
- imports et `sys.path` ;
- modèles et bindings ;
- persistance ;
- accès aux éléments Revit ;
- logique de publication ;
- tests ;
- scripts pyRevit.

### Règle obligatoire avant chaque commit de code

Avant chaque commit contenant une modification ou une création de code :

```text
1. Consulter 11_BUGS_Prevention_Registry.md
2. Identifier les bugs/règles pertinents
3. Relire le code modifié ou créé
4. Vérifier les contrôles anti-régression applicables
5. Corriger les éventuelles régressions
6. Tester
7. Commit
```

Checklist minimale :

- [ ] Registre global consulté.
- [ ] Bugs pertinents identifiés.
- [ ] Code vérifié contre les erreurs déjà capitalisées.
- [ ] Règles préventives respectées.
- [ ] Contrôles anti-régression réalisés.
- [ ] Nouveau bug ajouté au registre s'il a été découvert.

> **Un commit de code n'est pas considéré comme terminé tant que cette vérification n'a pas été effectuée.**

## 22. Tests de non-régression

Chaque bug important doit idéalement devenir un test :

```text
Bug détecté
    ↓
Test reproduisant le bug
    ↓
Correction
    ↓
Test réussi
    ↓
Règle ajoutée au registre global
```

Les tests correspondant à un bug corrigé ne doivent pas être supprimés sans justification documentée.

Lorsqu'un bug concerne un composant commun, les outils qui en dépendent doivent également être vérifiés.

## 23. Tests déterministes

Éviter les dépendances inutiles :

- heure système ;
- réseau ;
- fichiers temporaires persistants ;
- ordre aléatoire ;
- état précédent du modèle ;
- configuration personnelle.

Un test intermittent doit être traité comme un problème à corriger.

## 24. Tests automatisés

Les tests sans dépendance directe à Revit doivent être automatisés lorsque possible.

```text
git push
   ↓
Tests automatiques
   ↓
Validation
```

Les tests nécessitant Revit peuvent conserver un processus dédié si leur automatisation complète n'est pas réaliste.

## 25. CI future

À terme, une CI pourra contrôler automatiquement :

```text
Syntaxe Python
↓
Tests unitaires
↓
Imports
↓
Secrets
↓
Structure du dépôt
↓
Documentation
↓
Contrôles issus du registre des bugs
```

Les tests Revit pourront être exécutés dans un environnement contrôlé dédié si l'infrastructure le permet.

## 26. Couverture

La couverture de code est un indicateur et non un objectif absolu.

La priorité doit être donnée aux zones critiques :

```text
lib/common
Calculs
Validation
Export
Écriture Revit
Gestion des erreurs
```

100 % de couverture ne garantit pas l'absence de défaut.

## 27. Validation manuelle

Certains comportements doivent rester validés manuellement :

- rendu de l'interface ;
- lisibilité du PDF ;
- contenu du DWG ;
- expérience utilisateur ;
- workflow complet dans Revit.

Les tests automatisés complètent la validation humaine mais ne la remplacent pas complètement.

## 28. Tests avant Pull Request

```text
☐ Tests unitaires
☐ Tests d'intégration concernés
☐ Tests Revit concernés
☐ Scénario principal testé manuellement
☐ Cas limites vérifiés
☐ Aucun secret
☐ Documentation mise à jour
☐ 11_BUGS_Prevention_Registry.md consulté
☐ Contrôles anti-régression applicables réalisés
☐ Nouveaux bugs capitalisés
```

## 29. Tests avant Release

```text
☐ Tests unitaires complets
☐ Tests des modules modifiés
☐ Tests Revit
☐ Export testé si concerné
☐ RoomCalculator testé si concerné
☐ Exports vérifiés
☐ Installation vérifiée
☐ Documentation vérifiée
☐ CHANGELOG vérifié
☐ Registre global des bugs à jour
```

## 30. Rapport de test

Pour une fonctionnalité importante, conserver une trace simple :

```text
Fonctionnalité : Export – Publication DWG
Version : 1.2.0
Revit : 2025.4

Tests :
✓ 1 carnet
✓ 3 carnets
✓ 20 feuilles
✓ noms spéciaux
✓ dossier existant
✓ dossier inexistant
✓ erreur d'export

Résultat : VALIDÉ
```

## 31. Modification de `lib/common`

Après toute modification d'une API commune, il faut vérifier les modules qui en dépendent.

Exemple :

```text
parameter_utils.py modifié
        ↓
Export
RoomCalculator
Quality
Annotation
        ↓
Tests concernés
        ↓
Contrôle des bugs communs
```

Une modification commune ne doit pas être considérée comme validée par le seul test du fichier modifié.

## 32. Test fonctionnel Export complet

```text
Ouvrir modèle de test
        ↓
Lancer Export
        ↓
Sélectionner plusieurs carnets
        ↓
Vérifier l'arborescence
        ↓
Vérifier les réglages persistants
        ↓
Publier PDF + DWG
        ↓
Vérifier les dossiers
        ↓
Vérifier les PDF
        ↓
Vérifier les DWG
        ↓
Vérifier le rapport
```

## 33. Test fonctionnel RoomCalculator complet

```text
Ouvrir modèle de test
        ↓
Sélectionner les pièces
        ↓
Choisir les paramètres
        ↓
Lancer le calcul
        ↓
Vérifier le résultat
        ↓
Écrire le résultat
        ↓
Vérifier le paramètre Revit
```

## 34. Processus lorsqu'un test échoue

```text
Test échoué
↓
Reproduire
↓
Identifier la cause
↓
Déterminer bug ou test incorrect
↓
Corriger
↓
Relancer le test
↓
Relancer les tests liés
↓
Capitaliser le bug si nécessaire
```

Si la cause correspond à une nouvelle erreur reproductible, elle doit être ajoutée à `11_BUGS_Prevention_Registry.md` avant la clôture de la correction.

## 35. Checklist développeur

### Code

- [ ] Cas nominal testé.
- [ ] Cas limites testés.
- [ ] Exceptions importantes testées.
- [ ] Dépendances contrôlées.
- [ ] Registre global des bugs consulté.

### Revit

- [ ] Transactions testées.
- [ ] Paramètres testés.
- [ ] Unités testées.
- [ ] Modèle de test utilisé.

### UI

- [ ] Ouverture testée.
- [ ] Validation des entrées testée.
- [ ] Erreurs testées.
- [ ] Annulation testée si pertinente.
- [ ] XAML chargé dans l'environnement cible.
- [ ] Bindings vérifiés.

### IA

- [ ] Provider simulé disponible.
- [ ] Réponse invalide testée.
- [ ] Timeout testé.
- [ ] Validation de sortie testée.

### Publication

- [ ] PDF vérifié.
- [ ] DWG vérifié.
- [ ] Nommage vérifié.
- [ ] Dossiers vérifiés.
- [ ] Réglages persistants vérifiés si concernés.

## 36. Règles fondamentales

1. **Tout comportement critique doit être testable.**
2. **Les calculs doivent être testés indépendamment de Revit lorsque possible.**
3. **Les API communes doivent être particulièrement bien testées.**
4. **Les cas limites sont aussi importants que les cas nominaux.**
5. **Tout bug significatif doit produire une protection contre sa réapparition.**
6. **Le registre `11_BUGS_Prevention_Registry.md` est transversal à tous les outils.**
7. **La consultation du registre est obligatoire avant toute modification de code et avant tout commit de code.**
8. **Une correction n'est terminée qu'après validation du scénario qui provoquait le bug.**


## Recette intégrée — Export Outils TAA v1.4.0 (3 novembre 2026)

**Périmètre :** Autodesk Revit 2025.4 / pyRevit 5.x ; code de la PR #39 fusionné à `main`. L'utilisateur a confirmé les six campagnes suivantes :

| Campagne | Scénarios principaux validés |
|---|---|
| EXPORT-01 | Publication réelle de 5 PDF combinés + 16 DWG, aperçu et chemins de sortie |
| EXPORT-02 | Renommage, contenu et réglages conservés, réouverture |
| EXPORT-03 | Suppressions ciblées de feuilles/dossiers et protections |
| EXPORT-04 | Glisser-déposer, multi-sélection, ordre et persistance |
| EXPORT-05 | Héritage des paramètres, surcharge, retour à l'héritage, aperçu |
| EXPORT-06 | Fermeture/reprise de Revit et indépendance entre projets |

**CI de la branche de PR :** 375 tests Export réussis, contrat ruban réussi. **CI de release :** le workflow `.github/workflows/release-v1.4.0.yml` relance les tests Export, le ruban, Calculs des pièces et Plans de vente, puis valide le ZIP de distribution sur le SHA exact à publier avant de créer le tag. Ne pas déclarer l'ensemble de ces tests de publication réussi avant l'exécution du workflow.

**Points complémentaires non revendiqués comme testés individuellement :** F2 et clic droit sur chaque type de dossier, ancienne variable `{carnet}` dans une installation migrée, exhaustivité manuelle des quatre combinaisons de sous-dossiers, installation Windows de l'installateur v1.4.0. Voir `docs/release/Preparation_Export_v1.4.0.md` pour la checklist et les limites précises.

## Recette Revit — rôles des vues Plans de vente

**Environnement :** Revit 2025.4, pyRevit 5.x, sur une copie de la maquette
et des liens utilisés. Charger l'extension issue de la branche du correctif
et recharger pyRevit. Relever le SHA testé et ouvrir **Plans de vente**.

| Contrôle | Manipulation et résultat attendu |
|---|---|
| Pochages | Placer `102` et `REP 102`, avec davantage de pochages sur `102` et au moins un autre type de zone dans `REP 102`. Sélectionner la feuille puis la vraie hachure. Seuls les types présents sur les plans sont proposés avec un nom lisible. Vérifier les rôles et les échelles. Confirmer puis vérifier le type exact et le cadrage du repérage généré. |
| Ambiguïté | Placer aussi la hachure choisie dans `102`. Vérifier l'avertissement et l'absence de choix imposé. Attribuer manuellement les rôles. Tenter de sélectionner une vue dans deux rôles et vérifier que la première attribution est retirée. La création s'active après confirmation uniquement. Vérifier les deux viewports utilisés. |
| Sans repérage | Tester une feuille avec une vue principale et sans plan de repérage, même si le plan contient des pochages. Choisir **Sans repérage**. L'aperçu et la génération fonctionnent et aucune vue de repérage n'est créée. Ajouter une légende et une coupe pour vérifier que seules les vues d'étage figurent dans les rôles. |
| Dépendances | Placer des vues principales et dépendantes. Préparer une région appartenant à la principale et visible dans la dépendante, une hors de son cadrage d'annotation et une provenant d'une dépendante sœur. Contrôler le catalogue et les propositions par rapport aux annotations réellement visibles dans la maquette. Vérifier qu'une ambiguïté reste corrigeable. |
| Duplex | Tester deux plans logement à la même échelle et un repérage. Vérifier les deux zones dans l'aperçu et l'ordre des niveaux pour les dispositions horizontale et verticale. Essayer un logement mono-niveau avec la même feuille puis un logement multi-niveaux avec une feuille à un seul plan. Changer l'échelle d'un plan du duplex et vérifier que la confirmation est bloquée. |
| Mémoire | Confirmer deux feuilles, fermer et rouvrir l'outil, puis les resélectionner. Renommer une vue et vérifier la reprise. Retirer un plan placé ou supprimer/remplacer le type mémorisé puis rouvrir la feuille. Une ancienne attribution devenue invalide ne doit pas activer la création. Vérifier aussi que les options avancées restent enregistrées. |
| Régression V1.1 | Générer des logements natifs et liés, avec des niveaux SITE et des zones de cartouche valides. Contrôler cadrages, étiquettes, cotations, nomenclatures, légendes, cartouche, échelle, repérage, rapport et absence de doublons. Sur un lot long, vérifier l'indicateur et le rapport, y compris si un logement échoue. Contrôler aussi le retour d'activité et la fermeture de l'indicateur lors d'une lecture ou d'un aperçu de feuille long ou en erreur. |

### Recette visuelle de l'étape 2

1. À 1920 × 1080, à 100 % puis à 125 % de mise à l'échelle Windows, ouvrir
   Plans de vente. Vérifier la visibilité initiale des trois étapes et la
   lisibilité des champs, à vide puis avec une feuille confirmée.
2. Confirmer une feuille avec des noms de vues et de types longs. Vérifier
   que le résumé et les avertissements reviennent à la ligne sur toute la
   largeur. Contrôler l'aperçu et le parcours au clavier.
3. Réduire la hauteur disponible ou augmenter le DPI. Faire défiler les
   étapes 1 et 2 et vérifier que le bouton de création reste visible et ne
   s'active qu'avec une configuration confirmée et un logement sélectionné.

**Contrôles automatisés de la branche :** 320 tests Plans de vente réussis
(`PYTHONPATH=OutilsTAA.extension/lib .venv/bin/python -m pytest -q tests/plans_vente`)
et 1 018 tests réussis au total (`.venv/bin/python -m pytest -q`).
La référence `326ade60` donnait 999 tests réussis. Les assertions Python,
les doubles d'API et l'analyse XAML s'exécutent hors Revit. L'utilisateur a validé le parcours feuille et hachure, les rôles, la
disposition, la visibilité des étapes et du bouton, ainsi que l'aperçu dans
Revit 2025.4. La recette complémentaire reste ouverte pour le duplex, les
vues dépendantes complexes et le DPI élevé.
