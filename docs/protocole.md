# Protocole DARWIN 1.0

Protocole local établi le 16 décembre 2026 après le pilote en SRAM et avant la série permanente. Les premiers cycles ont été observés pendant la mise au point. Ce document fixe les analyses principales, sans constituer un préenregistrement externe.

## Question principale

À budget égal de nouvelles propositions, conserver des programmes issus des problèmes antérieurs améliore-t-il les réponses à des entrées masquées d'une fonction nouvellement présentée ? Le cas principal est le spécialiste de la tâche 6, 128 générations après un changement, soit 1 024 propositions par branche, plus 32 fondateurs. La différence est A moins B en points de pourcentage sur les huit configurations cachées. Le score n'intervient dans aucune décision de mutation, de remplacement ou de redémarrage.

La branche A conserve son archive, la branche B est réinitialisée. Les fondateurs, conditions, tirages initiaux, opérateurs et budgets de nouveaux programmes sont appariés par cycle. Les graphes peuvent avoir des coûts différents. Les réévaluations des archives sont comptées et peuvent différer. Il ne s'agit pas d'une égalité de temps processeur. Les bras partagent l'horloge de génération et ne s'échangent pas de programmes. Le cycle 0 est un contrôle d'identité.

Analyser tous les cycles **terminés** à la coupure, à partir du cycle 2. Écarter du critère principal une table déjà vue depuis le cycle 0 et les cas sans audit 128. Rapporter l'effectif, les différences moyennes, médianes, gains, égalités et pertes. Utiliser un bootstrap descriptif par blocs chronologiques circulaires de 10 cycles, 10 000 réplications, graine 20261216. Ne pas traiter les trames successives, voies ou configurations d'une même table comme des réplications indépendantes. Les dépendances de long terme et le choix d'une seule trajectoire matérielle limitent l'inférence.

## Analyses secondaires

- Comparer au même horizon le généraliste sur sa moyenne de sept tâches. Puis étudier les horizons 1, 1 024, 8 192 et 32 768 générations. Décrire le coût du programme et le nombre de niches occupées.
- Comparer en fin de cycle les scores du généraliste en apprentissage, en audit de même régime et sous changement de distribution, puis neutraliser les quatre bits de mémoire sans resélectionner les programmes.
- Rejouer sur PC plusieurs graines indépendantes avec une recherche uniforme dans la même grammaire et le même budget de propositions. Comparer aux règles élémentaires et à un perceptron entraîné sur les données autorisées. Donner les dénominateurs et l'origine physique ou logicielle de chaque mesure.
- Distinguer une première rencontre de la table cible, de nouvelles configurations d'une table connue, une variation de longueur ou de bruit et une nouvelle famille de tâches. Le laboratoire ne teste pas cette dernière propriété en ligne.

## Règles d'évaluation

Les programmes reçoivent cinq bits d'observation et trois bits d'identification de tâche. Ils n'ont accès ni aux étiquettes courantes ni aux compteurs, à la graine, aux fichiers ou au périphérique. La tâche d'adaptation expose seulement l'étiquette précédente. Les quatre bits d'état sont nuls au début d'un épisode. Le score est une exactitude par tâche en points de base, arrondie au plus proche. La moyenne donne le même poids à chaque tâche.

Les tâches statiques 0, 5 et 6 utilisent 24 configurations pour la sélection et 8 autres pour le test, dont quatre positives. L'audit de même régime des tâches statiques répète les 24 configurations et ne mesure aucune généralisation. Les tâches temporelles utilisent deux lots de 32 épisodes de longueur 12 en sélection, renouvelés toutes les 1 024 générations. Les audits utilisent chacun huit lots indépendants du générateur de sélection, de longueur 12 puis 32. Les instants non notés ne contribuent pas au dénominateur.

Les graines d'audit sont partagées entre A et B. Les audits sont déterministes, calculés par le Pico sur des instantanés en lecture seule. La répétition du même test statique n'ajoute pas d'observations indépendantes. La procédure ne permet pas de revendiquer l'intelligence générale, une supériorité sur des méthodes de pointe ou une généralisation à des problèmes arbitraires.

## Exploitation et durée

Conserver les mesures de redémarrage hors des estimations de débit soutenu. Identifier les éventuels doublons après reprise par version, graine et numéro d'audit. Signaler les trous, divergences de rejeu et incidents. Une réinstallation, un test en SRAM ou une simulation accélérée ne valent pas une durée réelle de fonctionnement continu. Les fenêtres de 24 h, 7 jours et 30 jours ne sont acquises qu'après observation.
