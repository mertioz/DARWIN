# DARWIN V2

Le Pico exécute deux recherches autonomes. A conserve un répertoire de spécialistes, induit des structures de fonctions et compile des assemblages. B reproduit la politique héritante A de la version 1.4.0. Les deux branches partagent les mêmes fondateurs, les mêmes défis et huit propositions par génération. Le protocole est dans [protocole.md](protocole.md).

Le contenu de la V1 reste disponible dans le dépôt initial, révision b5daa15defac787ab9e357d902bc5ecdd72498fa. La construction de référence reste accessible sans l'option V2. Dans cette installation, le Pico est déjà en V2. La recherche se poursuit après la fermeture du PC si le Pi maintient l'alimentation USB.

## Observer et sauvegarder

Ouvrir `Observatoire.cmd` depuis la racine du projet sur le PC configuré. L'onglet Expériences indique les contrôles de la réserve, le nombre de structures mémorisées, les appels aux spécialistes et les sources d'un assemblage direct. Le graphique des défis garde une fenêtre descriptive où une table peut réapparaître. Le rapport sépare les premières rencontres.

Les commandes ci-dessous interrogent le seul laboratoire configuré. La dernière copie la dernière image durable dans private/backups sur le PC.

```powershell
python tools/admin.py status
python tools/admin.py backups
python tools/admin.py backup
```

La commande `python tools/admin.py save` demande une nouvelle sauvegarde. Les commandes `pause` et `resume` écrivent également l'état et respectent un délai de 30 secondes entre opérations. Un redémarrage en pause reste en pause. Le firmware tente une écriture automatique après 30 minutes depuis la dernière sauvegarde, hors alerte sonore. Une coupure peut perdre les progrès ultérieurs à la dernière image valide. Hors collecte, seuls les douze derniers relevés et les images durables restent directement disponibles.

## Vérifier hors ligne

Dans le paquet d'expérience, lancer d'abord `python verify.py`. Le manifeste détecte des écarts accidentels, sans authentifier la provenance. Les expériences s'exécutent depuis la racine avec Python 3.12 en mode normal et un compilateur C11. Sous Windows, placer le compilateur de l'installation dans le PATH de cette session si nécessaire.

```powershell
$env:PATH="$PWD\.tools\llvm\llvm-mingw-20261215-ucrt-x86_64\bin;$env:PATH"
python tools/native.py --cc clang --v2 --test
python v2/confirm.py --deep --cut
python v2/analyse.py
python v2/effects.py
```

Pour recalculer les simulations, travailler sur une seconde copie décompressée. Les données recalculées remplacent les sorties correspondantes. Les jeux d'audit n'interviennent jamais dans la sélection. Les temps d'exécution de l'hôte ne sont pas déterministes.

```powershell
python v2/replicate.py
python v2/replicate.py --extra
python v2/analyse.py
python v2/effects.py
```

Le rendu du rapport utilise ReportLab, FontTools et Brotli dans les versions de tools/requirements-windows.txt. Lancer `python v2/report.py`. Le corpus se trouve dans results/v2. Les séries compressées enregistrent des scores en points de base. Les CSV cycles, long et transfer expriment les exactitudes en pourcentage. Les scripts de recherche et les fichiers de mesures ne requièrent aucun accès Internet.

- Les fichiers `replicates/0-*.ndjson.gz` contiennent les 24 trajectoires de référence. Les variantes 1, 2, 4 et 8 neutralisent respectivement la préférence historique, l'assemblage, l'opérateur d'écriture conditionnelle et la protection temporelle. La variante 8 actualise encore la référence avec le champion courant.
- Les fichiers `long-*.ndjson.gz` reprennent exactement le préfixe des huit premières graines. Les intervalles bootstrap sont calculés sur les graines.
- Les lignes S de stress-*.csv contiennent la graine, le type (0 initial, 1 réversible 8, 2 réversible 36, 3 aléatoire), le numéro du test, la table, le masque puis les scores sans historique, V2 et V1. Les lignes D indiquent la graine, le côté, le succès du lien, les portes, les registres et le nombre de lectures. Suivent les scores du circuit réuni, sans mémoire, de chaque argument seul face à la relation, du rappel, de la polarité et de la polarité sans retour fiable. Lorsque le lien échoue, ses deux scores ne sont pas utilisés.
- L'instantané physique est dans physical/cut. La coupure intervient au début du neuvième cycle. Les trois relevés en cours sont vérifiés et exclus des moyennes des huit fins de cycle. Les deux images de contrôle dans physical sont prises en pause et à la reprise de la même génération.

## Construction du programme embarqué

La commande `.\tools\build.ps1 -V2` utilise le SDK Pico de cette installation, produit build/pico-v2/darwin.bin et laisse les binaires V1 dans build/pico. Le programme V2 est limité aux 512 premiers Kio. Les quatre images de reprise V2 occupent la plage de 512 Kio à 1 Mio, les 24 images V1 la plage de 1 à 4 Mio. Ce découpage est testé par tests/test_storage.c. La version d'état V2 vaut 131072, avec un laboratoire de 100200 octets et un en-tête de 256 octets.

Sur le Pi, le service darwin-lab conserve son adresse locale, son utilisateur, sa clé, son quota de 7 % d'un cœur et sa limite de 52 Mio. Le marqueur cumulative.py du paquet actif sélectionne le protocole V2 et le sous-répertoire v2 du répertoire d'état. Le collecteur de la V2 ignore les fichiers d'amorçage V1 et sa correction historique. Pour remettre en place uniquement l'observateur V2 sur une carte déjà en version 2.0.0, la commande est `python tools/deploy.py --v2`. Un déploiement sans ce paramètre sert à la V1. Le module temporaire d'export de la V1 ne fait pas partie du paquet actif.

## Sauvegarde privée et retour à la V1

La migration de cette installation a déjà été réalisée. Le dossier private/v1-frozen contient une image complète vérifiée de la flash, le binaire 1.4.0, le dépôt Git autonome, la copie de l'observateur précédent, l'archive SQLite fermée, les programmes exportés et les 57 images disponibles. Le point de reprise exact est `58-2e8917a5.dwn`. Le manifeste SHA256SUMS permet de vérifier les copies sans toucher au matériel. Le programme `private/v1-frozen/lab.exe verify private/v1-frozen/58-2e8917a5.dwn` contrôle directement l'état V1.

Si un retour à la V1 est décidé, `python v2/migrate.py restore-v1-paused` depuis ce PC sauvegarde d'abord la V2, contrôle l'identité de la carte, remet le programme V1 déjà vérifié, compare la pause aux compteurs d'origine et réactive l'ancienne version de l'observateur. Il laisse le laboratoire en pause. La commande exige la sauvegarde et les versions encore présentes sur le Pi d'origine. Le contrôle `python tools/admin.py status` doit retrouver la version 1.4.0 et la génération 22 892 368. La reprise explicite se fait avec `python tools/admin.py resume`.

Cette procédure de retour ne remplace ni la base ni les emplacements de la V2. Ne pas utiliser la restauration MicroPython ou un effacement intégral pour changer d'expérience. Le test réalisé le 17 décembre a vérifié la reprise de la V1 avant migration et celle de la V2 après migration. Le changement inverse complet a été laissé disponible pour ne pas interrompre la V2.
