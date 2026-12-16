# Reproduire les résultats

L’étude publiée est figée dans [data/](../data/README.md). Les essais sur PC lisent le même format de programme que le Pico. Les sorties de travail sont écrites dans `build/`, `results/` ou `output/`, hors du suivi Git. Utiliser Python 3.12 en mode normal, sans l’option `-O`, pour garder les assertions des tests actives.

## 1. Contrôler les deux découvertes

Aucun matériel, clé SSH ou paquet Python supplémentaire n’est requis. Toutes les commandes partent de la racine du dépôt.

```sh
python tools/replay.py examples/programme-113162754.json
python tools/replay.py examples/programme-213732612.json
python research/exhaustive.py --published
python research/interpret.py --published
```

Le premier outil reconstruit les jeux de données à partir de la graine et de la génération. Il compare les exactitudes d’entraînement, de même régime et de test, puis bloque les quatre registres et vérifie le score d’ablation.

L’exploration exhaustive parcourt les états accessibles du produit entre le programme et la définition d’une tâche. Le contrôle d’interprétation fait varier l’aperçu d’une récompense future en gardant les autres entrées identiques. Les fichiers `results/exhaustive.json` et `results/interpretation.json` doivent correspondre aux résultats publiés dans [controls](../data/controls/).

## 2. Reconstruire la trajectoire sur PC

### Linux ou macOS

Avec un compilateur C11 et Python 3.12, remplacer `python3` par le nom local de Python si nécessaire.

```sh
python3 tools/native.py --cc cc --test
build/host/lab run 0x6d31ac47 128 > build/short.ndjson
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

### Windows PowerShell

```powershell
.\tools\bootstrap.ps1
.\tools\host-build.ps1
.\tools\test-storage.ps1
.\build\host\lab.exe run 0x6d31ac47 128 | Set-Content -Encoding utf8 build/short.ndjson
python -m unittest discover -s tests -p "test_*.py" -v
```

Le moteur doit retourner l’empreinte `538b155b` pour chaque branche après 128 générations. Le contrôle des 320 problèmes de démarrage donne `fe3434a7`. Les empreintes détectent une dérive de calcul. Elles ne constituent pas une signature d’authenticité.

Les essais C couvrent les 256 fonctions de trois entrées, 640 000 pas comparés à un modèle scalaire, les partages de données, la reprise et 746 positions de coupure simulées en flash. Les tests Python utilisent une trame de sauvegarde synthétique. Le test PIO compare les instructions compilées à une fixture lorsque l’en-tête du firmware est présent.

### Vérification complète des 430 relevés

```sh
python research/verify_native.py --published
python research/verify.py --published
```

Le premier programme rejoue le moteur compilé depuis la graine. Il compare chaque relevé, jusqu’à la génération 2 793 472. Le compteur physique de clôture est supérieur, car les audits ne surviennent qu’à cinq moments par cycle. Le second reconstitue indépendamment les jeux d’exemples et les scores de 6 880 programmes de tête. Prévoir plusieurs minutes selon le poste.

## 3. Recalculer les statistiques

Un environnement virtuel évite d’installer les dépendances d’analyse dans le Python global. L’analyse du jeu publié a seulement besoin de NumPy. Les classifieurs supplémentaires utilisent scikit-learn.

```sh
python -m venv .venv
```

Activer avec `source .venv/bin/activate` dans Bash ou `.\.venv\Scripts\Activate.ps1` dans PowerShell, puis exécuter les commandes suivantes.

```sh
python -m pip install -r research/requirements.txt
python research/analyse.py --published
```

Les résultats sont écrits dans `results/published-analysis.json` et `results/published-cycles.csv`. L’analyse principale porte sur les premières rencontres de fonctions à partir du cycle 2. Les données brutes utilisent des points de base. Le tableau des cycles utilise des pourcentages. La procédure statistique est décrite dans le [protocole](protocole.md).

### Recalcul des contrôles sur PC

```sh
python research/replicates.py
python research/baselines.py
python research/catalog.py
```

Les 64 graines sont les quatre premiers octets little-endian de l’empreinte SHA-256 de la chaîne ASCII `DARWIN/1/replicate/i`, avec `i` allant de 0 à 63. Chaque graine donne un couple évolution / tirage aléatoire sur le premier cycle et un couple héritage / redémarrage sur le deuxième. Les fichiers compressés servent de points de reprise. Pour un recalcul intégral, travailler dans une copie sans anciens fichiers `results/replicates/trial_*.json.gz`.

Les classifieurs voient les observations, les trois bits de tâche et quatre bits du pas précédent. La mémoire du pas précédent est remise à zéro au début de chaque épisode. Les 32 fenêtres d’apprentissage du premier cycle sont mises en commun, avec pondération à poids égal des épreuves pour les classifieurs. L’énumérateur connaît la grammaire des fonctions du défi initial.

Après les répétitions, `python research/ablations.py` construit cinq variantes dans `build/ablations/`. Chacune dispose de 32 fondateurs et 262 144 propositions ultérieures. L’essai facultatif `python research/long_native.py` lance 4 100 cycles avec une autre graine. Il peut demander plusieurs heures. Sa durée ne mesure pas l’endurance du Pico.

## 4. Lire le format d’un programme

| Octets | Signification |
| --- | --- |
| 0 | Famille, de 0 à 3. |
| 1 | Nombre de portes, de 1 à 28. |
| 2 | Source de sortie. |
| 3 à 6 | Sources du prochain état des quatre registres. |
| 7 et suivants | Quatre octets par porte, soit l’opérateur et les indices A, B et C. |

Les sources 0 à 4 sont les observations, 5 à 7 les bits de tâche, 8 et 9 les constantes, 10 à 13 les registres et 14 à 41 les portes. Le bit d’indice `a + 2*b + 4*c` dans l’opérateur fournit la réponse de chaque porte. Les connexions internes pointent uniquement vers des sources antérieures. Le temps passe par les quatre registres synchrones. Les exportations JSON omettent les octets inutilisés de la structure C de 119 octets.

## 5. Reconstruire et exploiter le firmware

Le [guide d’installation](installation.md) décrit les commandes, les droits et les conditions du flashage. Les versions de référence du SDK et de ses sous-modules sont les suivantes.

| Source | Révision |
| --- | --- |
| Raspberry Pi Pico SDK 2.3.1 | `079c6f39023649b154152db30f1d781e884879bc` |
| TinyUSB | `86ad6e56c1700e85f1c5678607a762cfe3aa2f47` |
| CYW43 | `055d64274b014dd7b1c2fc94d26e8a18face7124` |
| Arm GNU Toolchain | 14.3.Rel1 |
| picotool et pioasm | 2.3.1 |

Pour exporter une installation privée, `python research/collect.py` lit les relevés via SSH dans `results/physical/`. Sans `--published`, les outils de vérification et d’interprétation privilégient une collecte locale si elle existe. Le collecteur refuse une discontinuité de numérotation plutôt que de présenter un historique incomplet comme continu.

Les scripts de test du navigateur et d’accès demandent une installation de confiance. Ils sont exclus du CI. Ne pas utiliser l’option de test des commandes d’administration sur une expérience que l’on souhaite laisser intacte.

## 6. Comparer les conclusions

Le [rapport de l’étude](rapport.md) précise les critères, les résultats défavorables, les limites et les corrections apportées à la première révision. Les appareils, la charge du système et les journaux privés ne sont pas nécessaires pour reproduire les calculs des candidats. Ils seraient nécessaires pour mesurer à nouveau le débit de cette installation et l’effet sur les services déjà hébergés.
