# DARWIN

## Expérience cumulative V2

La [documentation V2](v2/README.md) décrit le moteur 2.0.0, les essais de conservation et de transfert, la séparation des états flash et le retour à l'expérience V1. Pour lancer les tests natifs de la V2, utiliser `python tools/native.py --cc clang --v2 --test`. Les commandes sans option de version ci-dessous reproduisent la V1.

## Expérience initiale V1.4.0

[![Tests et firmware](https://github.com/mertioz/DARWIN/actions/workflows/ci.yml/badge.svg)](https://github.com/mertioz/DARWIN/actions/workflows/ci.yml)
[![Licence Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-242424)](LICENSE)
[![Raspberry Pi Pico 2 W](https://img.shields.io/badge/Pico%202%20W-RP2350-242424)](docs/installation.md)

**Un Raspberry Pi Pico 2 W peut-il découvrir de petits programmes capables de réutiliser ce qu’ils ont appris ?** DARWIN explore cette question en faisant évoluer deux populations sur les deux cœurs du RP2350. Un Raspberry Pi sous Linux peut enregistrer les résultats et servir un observatoire privé.

Le premier programme conservé a trouvé une règle de prédiction exacte sur les **352 transitions notées** de l’épreuve. Il se trompe pourtant quand il doit retenir deux valeurs à deux adresses différentes. Les deux comportements sont reproductibles depuis ce dépôt.

[Essayer sans matériel](#essayer-sans-matériel) · [Installer sur le Pico](docs/installation.md) · [Lire le rapport](docs/rapport.md) · [Examiner les données](data/README.md) · [Administrer](docs/administration.md)

![L’observatoire pendant la recherche sur le Pico 2 W](docs/images/overview.png)

*Capture du dispositif physique en cours d’exécution. Les chiffres ci-dessous correspondent au relevé de clôture de la première étude.*

## Essayer sans matériel

Avec Python 3.12 et Git, les commandes suivantes ne nécessitent aucune bibliothèque Python supplémentaire. Sous Linux, remplacer `python` par `python3` si nécessaire.

```sh
git clone https://github.com/mertioz/DARWIN.git
cd DARWIN
python tools/replay.py examples/programme-113162754.json
python tools/replay.py examples/programme-113162754.json --task 1 --steps 00100 11100 00000
```

La première commande reconstruit les jeux d’exemples et compare les scores aux valeurs archivées. Le champ `verified` doit valoir `true`. Les scores bruts sont exprimés en points de base, donc `7678` représente 76,78 %.

La seconde commande donne trois observations au programme. À la fin, il devrait rappeler 0, mais il répond 1.

| Entrée X0 à X4 | Opération de l’épreuve de mémoire |
| --- | --- |
| `00100` | Écrire 0 à l’adresse 0. |
| `11100` | Écrire 1 à l’adresse 1. |
| `00000` | Relire l’adresse 0 sans écrire. |

Le [contre-exemple complet](examples/programme-113162754-verification.json) et le [deuxième programme](examples/programme-213732612.json) permettent d’examiner les limites des deux solutions. Le lecteur interprète des tables de vérité et des connexions bornées. Il n’exécute aucun code contenu dans le JSON.

## Comment fonctionne le laboratoire

```mermaid
flowchart LR
  subgraph Pico["Pico 2 W · RP2350"]
    A["Cœur 0 · héritage"] --> R["Sélection et audits"]
    B["Cœur 1 · témoin"] --> R
    R --> F["24 emplacements de reprise"]
  end
  R <-->|USB série| H["Pi Linux · collecteur et SQLite"]
  H <-->|Tunnel SSH| W["Navigateur"]
```

Une génération correspond à huit nouvelles propositions par branche. Un cycle compte **32 768 générations**. Au changement de problème, A réévalue ses programmes conservés. B repart des mêmes 32 fondateurs que ceux nouvellement ajoutés à A. Les deux branches reçoivent le même budget de nouvelles propositions. Leur temps de calcul peut différer.

### Ce qui évolue

Un génome de 119 octets décrit jusqu’à 28 portes, une sortie binaire et quatre registres d’un bit. Les quatre familles sont la logique combinatoire, les automates à mémoire, les réseaux de seuils et les graphes hybrides. Une porte peut représenter chacune des 256 fonctions de trois bits dans la famille hybride.

La recherche change les fonctions, les connexions, les sorties et les règles de mémoire. Elle peut aussi greffer sur un candidat une partie active d’un autre graphe. Chaque branche dispose de 96 niches, obtenues en croisant huit objectifs, quatre familles et trois classes de coût. Après 1 536 générations sans nouveau record sur un objectif, une relance locale conserve le meilleur programme et renouvelle une partie des autres.

Le Pico évalue 32 épisodes en parallèle sur les bits d’un mot de 32 bits. Les programmes n’ont accès qu’aux observations, à l’identifiant de tâche et à leurs registres. Ils ne pilotent ni le GPIO ni le port USB.

### Les sept épreuves

| N° | Compétence | Épreuve |
| ---: | --- | --- |
| 0 | Logique | Choisir entre deux calculs de parité. |
| 1 | Mémoire | Écrire et rappeler deux valeurs malgré des distractions. |
| 2 | Prédiction | Prédire le prochain bit d’une suite contrôlée. |
| 3 | Adaptation | Inférer une polarité cachée qui peut s’inverser. |
| 4 | Décision différée | Choisir une route après avoir aperçu les gains futurs. |
| 5 | Analogie | Transposer une relation d’égalité ou de différence. |
| 6 | Défi variable | Apprendre une fonction booléenne renouvelée à chaque cycle. |

Le huitième objectif est le **généraliste**, un seul programme évalué sur les sept épreuves. Les tâches statiques réservent huit des 32 combinaisons au test. Les tâches temporelles passent de 12 à 32 pas et changent de régime. Les scores réservés ne servent pas à choisir les parents. Voir le [protocole](docs/protocole.md) et le [journal des versions](docs/versions.md).

## Premiers résultats sur le matériel

L’étude du 16 décembre 2026 a produit **430 relevés**, dont 85 cycles complets. L’analyse principale porte sur les 79 premières rencontres de fonctions admissibles après exclusion du pilote et des répétitions.

| Mesure | Résultat |
| --- | ---: |
| Générations synchronisées | 2 813 268 |
| Évaluations de sélection et réévaluations | 45 532 380 |
| Débit soutenu après la dernière reprise | 5 105 évaluations/s |
| Programmes de tête rejoués, répétitions comprises | 6 880 |
| Temps cumulé, mises à jour comprises | 2 h 33 min 21 s |
| Durée continue du dernier démarrage | 1 h 06 min 16 s |

| Exactitude au test réservé | A · Héritage | B · Témoin | Écart A − B |
| --- | ---: | ---: | ---: |
| Spécialiste du défi inédit après 128 générations | 51,90 % | 53,16 % | −1,27 pt |
| Généraliste en fin de cycle | 78,96 % | 68,18 % | +10,78 pts |

**L’héritage aide à conserver les compétences récurrentes.** Sur les nouvelles fonctions, l’intervalle descriptif à 95 % du critère principal va de −7,28 à +4,91 points. Ces mesures n’établissent donc pas un gain de transfert rapide. Elles ne démontrent pas non plus une capacité générale de planification, ni une endurance de plusieurs mois.

Les contrôles sur PC sont séparés. Sur 64 graines appariées, les généralistes évolués obtiennent 68,56 % en moyenne, contre 49,70 % pour la recherche aléatoire. Un énumérateur connaissant la grammaire des défis obtient 100 % sur les 64 défis spécialisés. Le [rapport scientifique](docs/rapport.md) détaille les comparaisons, les corrections d’audit, les tests de panne et les explications des comportements découverts.

## Observer et administrer

L’observatoire fonctionne sur la boucle locale du Pi et s’ouvre par tunnel SSH. Il permet de comparer les branches, de parcourir les lignées, de modifier les entrées d’un programme dans un banc local et de télécharger ses paramètres. Les commandes de suspension et de reprise sont persistantes. Fermer le navigateur ou éteindre le PC laisse le Pico calculer tant qu’il reste alimenté.

<details>
<summary>Voir le graphe interactif d’une architecture</summary>

![Graphe des portes actives et des liaisons de mémoire](docs/images/architectures.png)

</details>

La LED intégrée reste allumée après initialisation, y compris en pause. Le buzzer externe sur GP18 est facultatif. Une installation neuve reste muette sans validation matérielle. Une alerte exige un contrôle supplémentaire du programme et la relecture d’une copie archivée. Le profil fort produit 11 bips sur dix secondes. Les sauvegardes courantes ne produisent aucun son.

## Compiler, tester et reproduire

Sur Linux ou macOS avec un compilateur C11 et Python 3.12, ces commandes exécutent le moteur natif sans accéder à un Pico.

```sh
python3 tools/native.py --test
build/host/lab run 0x6d31ac47 128 > build/short.ndjson
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Sous Windows PowerShell, les outils de compilation sont téléchargés dans `.tools` et leurs empreintes sont vérifiées.

```powershell
.\tools\bootstrap.ps1
.\tools\host-build.ps1
.\tools\test-storage.ps1
.\tools\build.ps1
```

Le firmware se trouve dans `build/pico/darwin.uf2`. La compilation seule ne touche à aucune carte. **Sauvegarder le contenu du Pico avant tout flash.** Le [guide d’installation](docs/installation.md) couvre Linux x86-64, Windows, la préparation du Pi et la vérification du périphérique.

### Guide du dépôt

| Chemin | Contenu |
| --- | --- |
| [core/](core) | Machine virtuelle, variation, sélection, épreuves et vérification des états. |
| [firmware/](firmware) | Deux cœurs, flash, LED, USB et machine PIO pour le son. |
| [host/](host) | Collecteur, base SQLite, contrôle des découvertes et observatoire web. |
| [ops/](ops) et [tools/](tools) | Installation, compilation, sauvegarde, administration et rejeu. |
| [examples/](examples) et [data/](data) | Deux programmes exportés, données de terrain et contrôles sur PC. || [research/](research) et [tests/](tests) | Reproduction, analyses, tests différentiels et simulation de coupures. |
| [docs/](docs) | [Installation](docs/installation.md), [administration](docs/administration.md), [reproduction](docs/reproduction.md), [références](docs/references.md). |

## Licence et contributions

Le code original, la documentation et les données de l’étude sont publiés sous [Apache License 2.0](LICENSE). Les polices et les dépendances tierces conservent leurs licences respectives. Voir [NOTICE](NOTICE), [THIRD_PARTY.md](THIRD_PARTY.md), le [guide de contribution](CONTRIBUTING.md) et les [consignes de sécurité](SECURITY.md).
