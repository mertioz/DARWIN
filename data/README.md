# Données de l’étude du 16 décembre 2026

Le jeu public est figé au dernier relevé de l’étude. Il contient les programmes observés, leurs performances et les données de comparaison. Les fichiers de reprise, la base du Pi, ses identifiants, les journaux d’autres services et les secrets restent hors du dépôt.

## Mesures physiques

| Fichier | Sens |
| --- | --- |
| [physical/status.json](physical/status.json) | Compteurs et caractéristiques du dernier état observé. |
| [physical/series.json](physical/series.json) | 430 résumés ordonnés par numéro de relevé et génération. Les horodatages de collecte ont été retirés. |
| [physical/milestones](physical/milestones/) | Les 430 relevés complets en NDJSON compressé, deux branches et huit programmes de tête par branche. |
| [physical/discoveries.json](physical/discoveries.json) | Deux programmes ayant passé la procédure de confirmation et les preuves associées. |

Le champ `serial` désigne le **numéro du relevé scientifique**. Le numéro matériel de la carte n’est pas publié. L’index 0 de `arms` est la branche qui hérite, l’index 1 le témoin. Les indices 0 à 6 de `leaders` sont les spécialistes. L’index 7 est le généraliste.

Les tableaux `train`, `iid` et `ood` contiennent les sept scores puis la moyenne arrondie en points de base. La valeur `no_memory` mesure la même architecture avec registres neutralisés sur l’objectif associé. Les tests statiques à huit exemples ont une résolution de 1 250 points de base.

Les relevés 1 à 150 ont fait l’objet d’une correction documentée de l’audit. Les résultats publiés utilisent la révision 2. La [fixture initiale](../tests/fixtures/revision-1.ndjson.gz) sert uniquement à tester la migration. Voir le [journal méthodologique](../docs/versions.md).

## Contrôles et données dérivées

| Fichier | Unité d’observation |
| --- | --- |
| [cycles.csv](controls/cycles.csv) | Cycle physique achevé, indicateur d’admissibilité et performances en pourcentage aux cinq horizons. |
| [replicates.csv](controls/replicates.csv) | Graine indépendante sur PC, condition et horizon. Les exactitudes sont en points de base. |
| [conventional.csv](controls/conventional.csv) | Graine, modèle classique et régime de test. |
| [ablations.csv](controls/ablations.csv) | Graine et variante du moteur sur le premier cycle. |
| [catalog.json](controls/catalog.json) | Diversité du générateur sur 100 000 problèmes, sans imputation de temps physique. |
| [exhaustive.json](controls/exhaustive.json) | États accessibles, transitions et contre-exemples des deux solutions. |
| [interpretation.json](controls/interpretation.json) | Tests de comportement du rappel et du choix d’itinéraire. |
| [retention.json](controls/retention.json) | Exercice de capacité SQLite avec des données synthétiques sur PC. |

## Lecture minimale

Depuis la racine du dépôt, avec Python standard.

```python
import gzip
import json
from pathlib import Path

for path in sorted(Path("data/physical/milestones").glob("*.ndjson.gz")):
    with gzip.open(path, "rt", encoding="ascii") as stream:
        for line in stream:
            observation = json.loads(line)
            a, b = observation["arms"]
            if a["gen"] and a["gen"] % 32768 == 0:
                print(a["epoch"], a["leaders"][7]["ood"][7] / 100,
                      b["leaders"][7]["ood"][7] / 100)
```

Le [guide de reproduction](../docs/reproduction.md) explique comment contrôler tous les relevés et recalculer les résultats sans accès à la carte.
