# DARWIN - Rapport de mise en service et journal des changements

**16 décembre 2026 · Dernier relevé du 16/12/2026 à 16 h 48, heure de Paris · Firmware 1.4.0 · Audit révision 2**

Le laboratoire est installé sur le **Raspberry Pi Pico 2 W**. Il continue à chercher et à évaluer des programmes après la fermeture du PC. Les observations de cette étude s’arrêtent au relevé 430. Les chiffres ci-dessous décrivent cette expérience et ne sont pas un flux en direct.

[Dépôt](../README.md) · [Installation](installation.md) · [Manuel](administration.md) · [Programmes exportés](../examples/) · [Données](../data/README.md)

## Bilan au dernier contrôle

| Indicateur | Valeur constatée |
| --- | ---: |
| Durée cumulée enregistrée sur le Pico | 2 h 33 min 21 s |
| Durée continue du dernier démarrage | 1 h 06 min 16 s |
| Générations synchronisées | 2 813 268 |
| Évaluations de sélection et réévaluations | 45 532 380 |
| Débit moyen depuis la reprise de la version finale | 5 105 évaluations/s |
| Relevés physiques vérifiés en C et Python | 430 |
| Programmes examinés dans ces relevés, répétitions comprises | 6 880 |
| Cycles complets / premières rencontres retenues pour l’analyse | 85 / 79 |
| Découvertes conservées et alertes sonores terminées | 2 / 2 |
| Espace comptabilisé sur le Pi | 14,19 Mo sur 3 000 Mo |

**Portée du constat.** Ces résultats confirment le fonctionnement sur la période observée. La durée cumulée traverse des mises à jour et des redémarrages volontaires. Il n’y a pas eu de défaut moteur ni de trou dans les 430 relevés. Un délai de transfert USB dépassé pendant la mise au point a été corrigé. Les durées continues de plusieurs heures, 24 heures, 7 jours et 30 jours restent à vérifier.

## Ce qui a changé

| Élément | Installation réalisée | Conséquence pratique |
| --- | --- | --- |
| Pico 2 W | Remplacement de du programme MicroPython par un firmware C compilé pour le RP2350. Image d’origine de 4 Mio vérifiée et conservée séparément sur le Pi et le PC. | Les calculs sont autonomes. Le code ancien reste récupérable et ne s’exécute plus. |
| Moteur | Deux branches à budgets identiques de nouveaux candidats. Graphes booléens, automates, seuils et architectures hybrides. | Comparaison directe entre la conservation des acquis et le redémarrage à chaque cycle. |
| Diversification | 96 niches par branche, greffes de sous-graphes, immigration et relances locales. | Les lignées peuvent se spécialiser et réutiliser un fragment déjà sélectionné. |
| Épreuves | Sept épreuves avec apprentissage et tests séparés. Extension progressive du générateur après les 1 024 premiers cycles. | La nouveauté d’un défi est distinguée de la répétition d’un exercice. |
| Fiabilité | 24 emplacements de flash, sommes de contrôle, watchdog et copies vérifiées sur le Pi. | Le redémarrage et la restauration depuis le Pi sont testés. La perte d’un point récent reste possible après une coupure. |
| Pi 3 A+ | Compte isolé, service systemd à faible priorité, droits USB ciblés et historique local borné. | Aucun changement à la configuration ou aux données du chat. Pas de port public ajouté. |
| Interface | Refonte en noir et blanc, sans nom de produit, logo, cartes, ombres ou panneau latéral sur grand écran. Couleur réservée aux schémas de connexion. | Navigation épurée, lecture des génomes, généalogie, essais locaux, exports et commandes de contrôle. |
| LED | Pilotage continu du CYW43, avec vérification toutes les trente secondes. | Allumée pendant les calculs et les pauses. Une extinction brève est possible au redémarrage ou en mode ROM. |
| Buzzer | Contrôle du transistor sur GP18, broche 24. Profil fort à 2 700 Hz, 11 bips de 80 ms en 10 s. | Son désactivable et séquence interrompable dans Système. Aucune alerte sur une sauvegarde ordinaire. |

### Comment une alerte est décidée

1. En fin de cycle, les généralistes A et B passent quatre séries de contrôle sur six tâches fixes. La tâche variable n’est pas utilisée pour ce classement.
2. Le programme retenu doit obtenir au moins 75 % en moyenne, 72 % dans chaque série et 50 % sur chaque tâche. La première référence est enregistrée en silence.
3. Il faut ensuite gagner au moins un point de moyenne ou réduire le coût d’au moins trois unités sans baisse de score. Une structure ou une signature comportementale déjà retenue est écartée.
4. Le Pi valide l’écriture en base, relit par une seconde connexion et vérifie l’empreinte. La version finale écrit et vérifie aussi un fichier JSON indépendant. L’acquittement identifie le relevé, la branche et le génome.
5. Le Pico vérifie l’acquittement, puis le périphérique PIO exécute la séquence si le son est activé. Une livraison incertaine n’est pas rejouée automatiquement, pour éviter les doublons.

Sur les 61 contrôles de fin de cycle effectués depuis l’ajout de cette fonction, le journal compte **1 référence, 36 doublons, 21 progrès insuffisants, 1 résultat sous le seuil et 2 découvertes**. Les deux séquences automatiques sont confirmées. La première a duré 10,010 s et la seconde 10,009 s selon la télémétrie. Les essais de mise en service sont séparés de ces événements.

### Les deux programmes récupérables

- [Programme 113162754](../examples/programme-113162754.json) et [vérification exhaustive](../examples/programme-113162754-verification.json). Il prédit correctement la suite sur tous les états accessibles du modèle et utilise une stratégie de rappel imparfaite.
- [Programme 213732612](../examples/programme-213732612.json) et [vérification exhaustive](../examples/programme-213732612-verification.json). Il améliore le contrôle à six tâches en privilégiant le gain immédiat. Le résultat ne prouve pas une capacité supérieure de planification.

**Point de vigilance électrique.** La protection et les soudures ont été confirmées par le propriétaire, qui a aussi entendu le bip court. Le Pico a vérifié les états logiques de la commande. Les deux résistances, le courant réel, la tension de crête aux bornes du buzzer et le niveau en décibels n’ont pas pu être confirmés par mesure. Le profil fort augmente le rapport cyclique et la durée du bip, sans changer l’alimentation.

## Sommaire scientifique et technique

- [Résumé exécutif](#section-01)
- [Origines et question de recherche](#section-02)
- [Répartition du travail](#section-03)
- [Pourquoi cette architecture](#section-04)
- [Comment une lignée évolue](#section-05)
- [Les programmes candidats](#section-06)
- [Les sept épreuves](#section-07)
- [Lire l’expérience physique](#section-08)
- [Le transfert vers une nouvelle règle](#section-09)
- [Compétences conservées et mémoire](#section-10)
- [Diversité et stagnation mesurées](#section-11)
- [Comparaisons indépendantes sur PC](#section-12)
- [Que changent les opérateurs ?](#section-13)
- [Débit et banc matériel](#section-14)
- [Mémoire, calcul et stockage](#section-15)
- [Impact observé sur le Pi](#section-16)
- [Confinement et accès](#section-17)
- [Reprise et conservation](#section-18)
- [LED et signal de découverte](#section-19)
- [Ce qui a été réellement découvert](#section-20)
- [Une stratégie peut gagner en oubliant](#section-21)
- [Hypothèses et force des preuves](#section-22)
- [Incidents, corrections et provenance](#section-23)
- [Limites et évolution du générateur](#section-24)
- [État du déploiement](#section-25)
- [Consulter et administrer](#section-26)
- [Perspectives et valeur scientifique](#section-27)
- [Références commentées](#section-28)
- [Pistes de vérification](#section-29)

<a id="section-01"></a>

## Résumé exécutif

Le Pico 2 W recherche des programmes capables de réutiliser une mémoire et des règles logiques. Le Pi 3 A+ enregistre les résultats et donne accès à l’expérience par SSH.

| Générations appariées | Évaluations de sélection | Cycles terminés |
| --- | --- | --- |
| **2 813 268** | **45 532 380** | **85** |

### Ce qui fonctionne sur le matériel

Le microcontrôleur exécute deux recherches parallèles, contrôle ses propres résultats et enregistre son état. Le PC peut être éteint. La version 1.4.0 fonctionne depuis 1 h 06 min sans interruption au dernier relevé. Le compteur cumule 2 h 33 min entre les pauses et redémarrages de mise en service.

Le tableau de bord privé est accessible avec **Observatoire.cmd**. La LED est commandée en continu. Le mode sonore fort est réglé sur onze bips en dix secondes. Le journal compte 2 découvertes confirmées au sens du protocole.

### Résultat scientifique

Sur 79 premières rencontres admissibles, le spécialiste qui hérite des générations précédentes obtient 51,90 % après 128 générations. Le témoin obtient 53,16 %. L’écart de -1,27 points donne aucun avantage net de l’héritage sur les fonctions inédites. L’intervalle descriptif à 95 % est [-7,28 / 4,91] points.

Sur les sept épreuves réunies, la différence en fin de cycle est de **+10,78 points** pour le généraliste avec héritage. Six tâches sur sept reviennent à chaque cycle. La conservation de savoir-faire déjà utiles explique une partie plausible du résultat.

> Conclusion de mise en service. Les calculs et les reprises sont vérifiés. La capacité à transférer une règle vers un problème réellement nouveau reste une hypothèse distincte. Les jalons de 24 heures, 7 jours et 30 jours ne sont pas déclarés acquis.

Les chiffres de synthèse concernent le Pico. Les essais indépendants sur PC, les simulations de panne et les estimations de durée sont identifiés séparément dans les sections suivantes.

<a id="section-02"></a>

## Origines et question de recherche

Le terme EAI désigne ici le programme de recherche proposé par le propriétaire. L’expérience en teste une version bornée et mesurable.

### Évolution de programmes

La [programmation génétique cartésienne](https://link.springer.com/article/10.1007/s10710-019-09360-6) représente les calculs par des nœuds indexés. Des gènes peuvent rester sans influence pendant plusieurs générations. DARWIN conserve ces gènes et évalue uniquement le sous-graphe nécessaire aux sorties et à la mémoire.

[AutoML-Zero](https://proceedings.mlr.press/v119/real20a.html) montre l’intérêt d’une recherche portant sur des opérations élémentaires. Ici, les primitives sont des fonctions binaires. Une solution peut réunir sélection logique, seuils et mémoire sans structure neuronale imposée.

### Diversité et évaluation

Le principe de [MAP-Elites](https://arxiv.org/abs/1504.04909) a motivé une archive qui retient plusieurs solutions sous des contraintes différentes. Les axes choisis sont la spécialité, la famille et le coût. La diversité des réponses est mesurée séparément. Elle ne sert pas au classement.

Les travaux sur [Procgen](https://proceedings.mlr.press/v119/cobbe20a.html) motivent le changement de problème et la séparation des exemples. Le risque de [réutilisation adaptative des tests](https://arxiv.org/abs/1506.02629) impose de distinguer les tests descriptifs des preuves indépendantes. Les contrôles utilisés pour annoncer une découverte sont récurrents.

### Question principale

> À nombre égal de nouvelles propositions, l’héritage améliore-t-il les premières réponses sur les huit configurations cachées d’une table encore jamais rencontrée ?

Le critère a été écrit avant le lancement de la série en flash, après une mise au point en SRAM. Les deux premiers cycles sont exclus du critère principal. Le protocole est local, sans dépôt institutionnel de préenregistrement.

La liste des références et les liens vers les documents techniques sont repris en fin de rapport. Le code et les données de provenance accompagnent le rapport.

<a id="section-03"></a>

## Répartition du travail

La recherche, sa mémoire à court terme et les décisions de sélection sont entièrement exécutées par le RP2350. Le collecteur peut disparaître sans bloquer la boucle.

**Pico 2 W** (calcul et sauvegarde) ↔ **USB** ↔ **Pi 3 A+** (archives et interface) ↔ **SSH** ↔ **PC** (consultation et rejeu).

| Lieu | Responsabilité | Si ce composant s’arrête |
| --- | --- | --- |
| Cœur 0 | Branche A, coordination, USB, contrôle des états et flash. | Le watchdog demande un redémarrage si le coordinateur cesse de répondre. |
| Cœur 1 | Branche B, avec un espace de travail et un flux de mutations dédiés. | Le blocage du rendez-vous empêche le rafraîchissement du watchdog. |
| Flash du Pico | Firmware, populations, graines, généalogies locales, derniers audits et drapeau de pause. | Un emplacement incomplet est ignoré lors du prochain chargement. |
| Pi 3 A+ | USB série, historique, validation des copies, notification et interface HTTP privée. | Le Pico continue s’il est alimenté. Douze relevés restent disponibles en mémoire. |
| PC associé | Tunnel SSH, navigateur, vérifications indépendantes et rédaction des rapports. | Aucun effet sur l’évolution ni sur la collecte du Pi. |

### Synchronisation

Le coordinateur envoie un nombre borné de générations au second cœur. Les deux calculent puis se rejoignent. Le prochain échange a lieu après quatre générations au maximum. Les écritures et les audits utilisent un état cohérent. Les compteurs de temps de travail sont distincts du temps écoulé.

### Sans dépendance à un serveur distant

Le pilote du contrôleur radio est utilisé pour la LED intégrée. Le firmware ne se connecte à aucun réseau et n’embarque pas de pile TCP/IP. Le service du Pi est seul à parler HTTP, sur 127.0.0.1. Le trafic d’administration passe dans SSH.

Le chargeur USB reste celui de la ROM. La mise à jour cible la carte enregistrée et n’utilise aucun périphérique bloc du Pi.

<a id="section-04"></a>

## Pourquoi cette architecture

Les contraintes les plus fortes sont la taille de l’état, l’absence d’interruption du chat et la possibilité de reproduire un programme plusieurs mois après sa naissance.

| Choix | Justification et vérification |
| --- | --- |
| C et entiers fixes | Une seule base de code pour le RP2350 et la référence native. Les résultats sont vérifiés à la graine et au programme près. |
| 32 voies parallèles | Un mot de 32 bits transporte 32 épisodes indépendants. Les fonctions logiques calculent toutes les voies à la fois. Une référence scalaire a contrôlé 640 000 pas. |
| Deux recherches appariées | Le témoin à redémarrage mesure ce qui se passerait sans conservation intercycle. Le coût inclut une part d’attente du cœur arrivé le premier. |
| Calcul en SRAM | Les boucles de recherche fréquentes résident en mémoire vive. Le débit du court contrôle de démarrage a augmenté après le déplacement et les autres modifications de la version 1.1. |
| Écritures espacées | Les sauvegardes périodiques et la rotation répartissent les effacements. La perte possible des calculs récents est explicitement acceptée. |
| Stockage local | SQLite et des fichiers indépendants gardent le Pi exploitable sans service externe. Les opérations du navigateur lisent les observations déjà collectées. |

### Ce que le budget matériel oblige à fixer

La taille maximale des graphes, la mémoire interne, les entrées, la règle de sélection et les mondes possibles ont été définis à l’avance. La recherche combine et transforme les mécanismes internes dans ces limites. Le programme hôte reste fixe.

> L’essai ne porte pas sur un modèle de langage, sur un agent capable d’agir sur un ordinateur ou sur l’émergence démontrée d’une intelligence générale. La propriété testable est le comportement d’un programme reproductible.

Les valeurs de débit et de mémoire utilisées pour retenir cette configuration figurent aux sections 9 à 11. Les changements simultanés de version empêchent une attribution causale à un seul réglage.

<a id="section-05"></a>

## Comment une lignée évolue

Chaque branche possède une archive de 96 niches. Un programme y entre en fonction de ce qu’il sait faire, de la famille à laquelle il appartient et du coût de son calcul actif.

| Objectifs par branche | Familles de graphes | Classes de coût |
| --- | --- | --- |
| **8** | **4** | **3** |

### Créer et sélectionner

Chaque cycle ajoute 32 fondateurs par branche. Huit propositions sont ensuite évaluées par génération. Pour chaque objectif, le parent peut venir du meilleur programme, d’un tournoi local ou d’une autre spécialité. L’immigration introduit aussi des programmes indépendants.

Le critère d’un spécialiste additionne huit fois son exactitude sur la tâche cible et sa moyenne. Le généraliste reçoit huit fois sa moyenne plus son pire score. En cas d’égalité, le coût actif puis le nombre total de portes départagent les candidats. Une proposition spécialiste peut également entrer dans la niche généraliste.

### Varier et réutiliser

La variation peut reconnecter un fil, changer une fonction, ajouter ou retirer une porte, modifier la sortie ou l’écriture d’un registre, ou changer de famille. La greffe extrait le sous-graphe actif d’un donneur, remappe ses dépendances et peut transporter une règle de mise à jour de la mémoire. L’enfant ne dépend plus du donneur pour s’exécuter.

### Réagir aux plateaux

Après 1 536 générations sans nouveau record sur un objectif, une fraction de ses niches est libérée en protégeant le meilleur individu. Le taux de nouvelles origines passe de 5 % à 18 %. Des séries de trois à sept mutations deviennent possibles. Tant que le plateau persiste, la relance locale peut se répéter par multiples de 1 536 générations.

Une admission ou une greffe n’est pas une découverte confirmée. L’archive compte les admissions de propositions une seule fois, même si plusieurs niches les reçoivent. Les parents directs conservés sont limités à cinq générations de filiation.

<a id="section-06"></a>

## Les programmes candidats

Une seule sortie binaire, jusqu’à 28 portes et quatre bits de mémoire synchrone. Chaque candidat tient dans 119 octets avant ajout des métadonnées.

| Famille | Calcul permis | Mémoire |
| --- | --- | --- |
| Combinatoire | Opérations booléennes, négation, sélection et combinaisons. Les entrées d’état restent nulles. | Aucune |
| Automate | Même grammaire de portes, avec possibilité de relire et d’écrire un état entre deux pas. | 0 à 4 bits |
| Seuils | Majorité de trois bits, entrées inhibitrices et portes réalisables par des seuils. | 0 à 4 bits |
| Hybride | Une porte peut représenter chacune des 256 tables de vérité à trois entrées, y compris les fonctions non séparables linéairement. | 0 à 4 bits |

### Lecture d’un programme

Les cinq entrées d’observation précèdent les trois bits du numéro de tâche. Suivent deux constantes et quatre registres. Les portes lisent uniquement ces sources ou des portes antérieures. Le bit d’indice a + 2b + 4c dans l’octet opérateur fournit la réponse de chaque porte.

Les registres sont réinitialisés à zéro à la frontière d’un épisode. Les quatre sources du prochain état sont lues avant la mise à jour simultanée. Le graphe interne d’un pas est acyclique. Le retour d’information passe par les registres entre deux pas.

### Complexité active et diversité

Le coût est le nombre de portes effectivement utiles plus le nombre de registres lus. Les trois classes regroupent les coûts de 0 à 4, de 5 à 11 et de 12 à 32. Cette approximation ne représente pas exactement les cycles CPU, car les opérateurs ont des coûts différents.

> La signature de réponse hache les sorties sur un lot commun. Deux graphes différents peuvent produire la même signature ou entrer en collision. Une absence de différence observée ne prouve pas l’équivalence mathématique.

<a id="section-07"></a>

## Les sept épreuves

Les problèmes ont été construits pour isoler des compétences simples et rendre les bonnes réponses vérifiables. Chaque score est une exactitude entre 0 et 100 %.

| Épreuve | Ce qui est demandé | Test réservé |
| --- | --- | --- |
| 0  Logique | Calculer la parité de la paire choisie par le cinquième bit. | 8 combinaisons masquées sur 32. |
| 1  Rappel | Écrire dans deux adresses puis rappeler la bonne valeur. Seules les lectures après initialisation sont notées. | Les écritures aléatoires passent de 1/4 à 1/16. |
| 2  Prédiction | Prévoir le prochain bit. Il vaut le bit précédent XOR le produit logique du bit courant et du signal de commande. | Commande active avec probabilité 3/4 au lieu de 1/2. |
| 3  Adaptation | Prédire une étiquette à polarité cachée. Le pas suivant révèle l’étiquette correcte précédente. | Probabilité d’inversion de 1/4 au lieu de 1/16. |
| 4  Itinéraire | Choisir entre deux trajets. La valeur additionne un gain immédiat et le double du gain futur, après un éventuel échange. Les égalités sont exclues. | Deux observations parasites entre aperçu et choix. |
| 5  Analogie | Conserver ou inverser une étiquette selon l’égalité des relations entre deux paires. C’est une parité à cinq bits. | 8 combinaisons masquées sur 32. |
| 6  Défi variable | Découvrir par sélection une nouvelle composition booléenne équilibrée. Chaque cycle remplace la table cible. | 8 combinaisons masquées de la fonction du cycle. |

Les épreuves temporelles s’allongent de 12 à 32 pas. Les épreuves statiques réservent quatre réponses positives et quatre négatives. Leur score de test progresse donc par pas de 12,5 points.

> L’itinéraire évalue un choix différé à horizon court. Il ne valide pas une planification ouverte. La tâche d’analogie a une définition algébrique étroite. Elle ne permet pas de déduire une capacité d’abstraction générale.

<a id="section-08"></a>

## Lire l’expérience physique

Chaque proposition est jugée sur les sept épreuves. La sélection, le test réservé et la confirmation des découvertes utilisent des flux de données distincts.

| Étape | Échantillonnage et usage |
| --- | --- |
| Apprentissage | Deux lots de 32 épisodes temporels, renouvelés toutes les 1 024 générations. Les 24 cas visibles des tables statiques sont fixes. Les occupants sont réexaminés quand le lot change. |
| Audit de même régime | Huit lots de 32 épisodes temporels indépendants du flux d’entraînement. Les tâches statiques réutilisent les mêmes 24 cas. |
| Test réservé | Huit autres lots temporels de 32 épisodes plus longs, et les 8 cas jamais soumis à la sélection dans chaque table. |
| Ablation | Le même génome est rejoué sur le test réservé avec les registres bloqués à zéro, sans réentraînement. |
| Confirmation | En fin de cycle seulement, quatre séries supplémentaires de 256 épisodes temporels pour les deux généralistes. Le défi variable est exclu du calcul de confirmation. |

### Population analysée

La série contient 430 audits archivés et 85 cycles complets du premier régime. Les cycles 0 et 1 et les tables déjà vues sont exclus du critère principal. Il reste **79 premières rencontres**. Les cycles inachevés sont exclus. Un nouveau relevé d’une même table ne donne pas une nouvelle fonction.

L’analyse mesure un écart apparié A moins B. Pour les intervalles descriptifs à 95 %, 10 000 rééchantillonnages de blocs circulaires de dix cycles ont été effectués, graine 20261216. Les différences sont rééchantillonnées ensemble. Les bits individuels ne sont jamais traités comme des répétitions indépendantes.

Un cycle contient 32 768 générations. Les audits interviennent après 1, 128, 1 024, 8 192 et 32 768 générations. Le tout premier relevé est pris à la génération zéro. Les mesures corrigées et les premières données brutes sont distinguées en section 16.

<a id="section-09"></a>

## Le transfert vers une nouvelle règle

Comparaison du spécialiste du défi variable. L’unité d’analyse est une fonction rencontrée pour la première fois au cours d’un cycle terminé.

| A avec héritage à 128 | B réinitialisé à 128 | Écart moyen a moins b |
| --- | --- | --- |
| **51,90 %** | **53,16 %** | **-1,27 pts** |

| Générations | Héritage A | Témoin B | Écart, pts | Intervalle à 95 %, pts |
| --- | ---: | ---: | ---: | ---: |
| 1 | 49,84 % | 47,94 % | +1,90 | [-2,22 / 6,01] |
| 128 | 51,90 % | 53,16 % | -1,27 | [-7,28 / 4,91] |
| 1 024 | 61,55 % | 60,76 % | +0,79 | [-4,11 / 6,01] |
| 8 192 | 68,67 % | 68,99 % | -0,32 | [-6,17 / 4,91] |
| 32 768 | 71,84 % | 73,26 % | -1,42 | [-7,59 / 4,43] |

Au jalon principal, A gagne 36 fois, perd 30 fois et obtient 13 égalités. La médiane des écarts est de 0,00 points. Les observations indiquent **aucun avantage net de l’héritage sur les fonctions inédites**. Les autres jalons sont exploratoires.

Analyse de sensibilité. Pour des blocs de cinq puis vingt cycles, les bornes deviennent [-6,96 / 4,43] et [-6,96 / 5,70] points. Une forte dépendance entre cycles ou une dérive de la population limite la portée de ces intervalles.

<a id="section-10"></a>

## Compétences conservées et mémoire

Les six premières épreuves gardent leur définition. Une meilleure moyenne générale peut donc résulter de compétences conservées, même si le transfert au défi changeant reste faible.

| Généraliste | Héritage A | Témoin B | Écart, pts | Intervalle à 95 %, pts |
| --- | ---: | ---: | ---: | ---: |
| 1 gén. | 77,29 % | 49,29 % | +28,00 | [26,13 / 29,64] |
| 128 gén. | 77,55 % | 49,90 % | +27,65 | [26,15 / 28,99] |
| 1 024 gén. | 78,62 % | 53,83 % | +24,79 | [22,42 / 27,01] |
| 8 192 gén. | 78,59 % | 61,76 % | +16,82 | [15,09 / 18,61] |
| 32 768 gén. | 78,96 % | 68,18 % | +10,78 | [9,17 / 12,48] |

| Épreuve | Généraliste A | Généraliste B | Spécialiste A | Spécialiste B |
| --- | ---: | ---: | ---: | ---: |
| Logique | 95,4 % | 67,2 % | 96,2 % | 80,7 % |
| Rappel sélectif | 70,6 % | 51,3 % | 74,9 % | 74,0 % |
| Prédiction | 99,1 % | 94,4 % | 100,0 % | 100,0 % |
| Adaptation | 74,8 % | 73,7 % | 75,0 % | 75,0 % |
| Itinéraire | 52,1 % | 53,6 % | 58,1 % | 55,9 % |
| Analogie | 100,0 % | 75,9 % | 100,0 % | 98,3 % |
| Défi variable | 60,6 % | 61,1 % | 71,8 % | 73,3 % |

Moyennes des tests réservés en fin de cycle. Les spécialistes de deux lignes peuvent être des programmes différents. Le généraliste d’une branche est le même pour les sept tâches du cycle.

La branche A atteint 90,37 % en entraînement, 90,33 % en audit de même régime et 78,96 % au test réservé. Bloquer ses registres fait passer son score moyen à 65,26 %. L’écart apparié vaut **+13,69 points**, intervalle [12,89 / 14,41].

> Cette ablation mesure la dépendance au mécanisme de mémoire pendant l’exécution. Elle ne dit pas ce qu’une nouvelle population entraînée sans registres pourrait réussir.

<a id="section-11"></a>

## Diversité et stagnation mesurées

Un meilleur programme peut coexister avec une population moins diverse. Le nombre de niches occupées et la variété des réponses sont donc suivis séparément.

### Généralistes au test réservé

| Dernier cycle du groupe | Héritage | Témoin |
| ---: | ---: | ---: |
| 4 | 75,40 % | 69,70 % |
| 7 | 75,04 % | 65,23 % |
| 10 | 75,52 % | 65,63 % |
| 13 | 76,38 % | 66,07 % |
| 16 | 79,61 % | 65,22 % |
| 19 | 76,98 % | 75,29 % |
| 22 | 77,95 % | 63,51 % |
| 25 | 79,05 % | 72,44 % |
| 28 | 76,89 % | 65,58 % |
| 31 | 78,39 % | 65,73 % |
| 34 | 78,50 % | 63,12 % |
| 37 | 80,05 % | 69,77 % |
| 41 | 82,15 % | 67,96 % |
| 44 | 81,60 % | 72,59 % |
| 47 | 79,66 % | 66,07 % |
| 51 | 76,30 % | 71,01 % |
| 54 | 78,58 % | 68,10 % |
| 57 | 77,28 % | 72,93 % |
| 60 | 82,03 % | 68,95 % |
| 63 | 77,48 % | 73,58 % |
| 66 | 78,49 % | 67,91 % |
| 69 | 81,76 % | 61,64 % |
| 74 | 81,28 % | 65,44 % |
| 77 | 83,25 % | 70,26 % |
| 80 | 82,08 % | 66,29 % |
| 83 | 81,50 % | 68,40 % |
| 84 | 77,98 % | 80,91 % |

Moyennes par groupes successifs de 3 cycles admissibles au plus. Les abscisses indiquent le dernier cycle de chaque groupe. La dernière moyenne peut porter sur moins de cycles.

| Mesure | A | B |
| --- | ---: | ---: |
| Niches occupées en fin de cycle, sur 96 | 94,9 | 94,6 |
| Signatures distinctes en fin de cycle | 67,1 | 74,4 |
| Coût actif moyen du généraliste | 20,39 | 19,61 |
| Durée médiane sans record généraliste, générations | 18 382 | 4 117 |
| Cycles terminés au seuil de relance ou au-delà | 75 | 57 |
| Greffes admises, cumul de la série | 11 999 | 14 895 |
| Relances locales, cumul de la série | 12 490 | 9 164 |

Les cinq premières lignes utilisent les mêmes premières rencontres que le critère principal. Les deux dernières additionnent tous les cycles, y compris les fonctions répétées et le cycle en cours. Une relance porte sur un objectif. Plusieurs objectifs peuvent être relancés pendant une seule génération.

> Un record est calculé sur l’apprentissage renouvelé. Les fluctuations du lot peuvent modifier ce critère sans nouvelle capacité. Les signatures dépendent elles aussi du lot. Elles ne comptent pas des espèces biologiques ou des algorithmes mathématiquement distincts.

<a id="section-12"></a>

## Comparaisons indépendantes sur PC

Soixante-quatre graines différentes de la trajectoire matérielle. Chaque comparaison évolution contre tirage aléatoire utilise les mêmes fondateurs et le même nombre de propositions.

| Modèle généraliste | Même régime | Test réservé |
| --- | ---: | ---: |
| Copie du premier bit | 49,14 % | 42,95 % |
| Perceptron | 51,38 % | 49,78 % |
| Arbre CART, 32 feuilles au plus | 71,03 % | 52,07 % |
| Forêt de 32 arbres | 93,07 % | 52,81 % |
| Table de 4 096 contextes | 93,08 % | 61,04 % |
| Recherche aléatoire | 59,95 % | 49,70 % |
| Évolution sans héritage préalable | 82,39 % | 68,56 % |

En fin de premier cycle, l’évolution gagne en moyenne +18,86 points sur la recherche aléatoire, avec 64 victoires sur 64. L’intervalle bootstrap par graines appariées est [16,85 / 20,89] points. Le choix aléatoire uniforme d’une réponse binaire vaut 50 % en espérance.

Les classifieurs ont accès aux 32 fenêtres d’apprentissage, aux cinq bits courants, au numéro de tâche et aux quatre premiers bits du pas précédent. Le nombre moyen d’exemples notés est 74 222. Les budgets d’opérations et de mémoire des classifieurs ne sont pas normalisés. Aucun d’eux ne tourne sur le Pi.

### Une référence spécialisée beaucoup plus forte

Un énumérateur connaissant la grammaire du défi conserve les fonctions compatibles avec les 24 exemples visibles, puis vote sur les huit autres. Il atteint **100,00 %** sur les 64 défis. Le spécialiste évolué atteint 75,59 %. Cet écart interdit de revendiquer une supériorité générale de la recherche évolutive.

Sur un second cycle indépendant, l’écart d’héritage à 128 générations vaut -0,39 point pour le spécialiste du défi, intervalle [-7,62 / 6,45]. Les paramètres sont fournis dans research/baselines.py et les données par graine dans data/controls/conventional.csv.

<a id="section-13"></a>

## Que changent les opérateurs ?

Ces ablations exploratoires ont été définies après les premiers résultats. Le firmware installé conserve son protocole. Les variantes sont construites uniquement pour le banc natif.

| Variante | Généraliste | Spécialistes | Écart, pts | Intervalle, pts |
| --- | ---: | ---: | ---: | ---: |
| Version complète | 68,56 % | 80,21 % | 0,00 | [0,00 / 0,00] |
| Sans greffe | 60,79 % | 76,63 % | +7,76 | [5,25 / 10,09] |
| Sans relance | 68,44 % | 79,64 % | +0,11 | [-1,79 / 2,06] |
| Un seul élu par objectif | 66,62 % | 78,22 % | +1,93 | [-0,12 / 4,00] |
| Trois restrictions réunies | 62,20 % | 76,06 % | +6,36 | [4,24 / 8,43] |

Fin du premier cycle sur 64 graines appariées. Écart signé de la version complète moins la variante, calculé sur le généraliste. Les intervalles descriptifs à 95 % rééchantillonnent les graines. Les colonnes de scores utilisent les tests réservés.

### Ce qui a été retiré

Sans greffe, un donneur éventuel ne fournit plus de fragment et une mutation ordinaire prend sa place. Sans relance, le franchissement du seuil ne provoque ni remplacement local, ni hausse des mutations ou de l’immigration. Avec un seul élu, les familles et les coûts partagent une place par objectif.

Chaque variante reçoit 262 176 propositions, fondateurs compris. Le nombre de réévaluations change avec la densité de l’archive. Les tirages divergent après la première décision différente. La référence a reproduit chaque programme de tête et tous les compteurs des 64 contrôles d’origine.

> Sur ce critère, la meilleure moyenne revient à « Version complète » avec 68,56 %. L’écart entre les variantes extrêmes est de 7,76 points. Ce classement exploratoire n’a pas servi à réajuster l’expérience physique.

La comparaison ne teste pas toutes les interactions entre opérateurs. Quantifier leur utilité après un grand nombre de changements de tâche demanderait une réplication multi-cycle indépendante.

<a id="section-14"></a>

## Débit et banc matériel

Le test court exécute la recherche sur les deux cœurs à 150 MHz. Le débit soutenu inclut aussi les rendez-vous, les audits, les commandes et les écritures de sauvegarde.

| Évaluations par seconde | Générations par seconde | Fenêtre soutenue |
| --- | --- | --- |
| **5 105** | **315,4** | **1 h 06 min** |

| Firmware | Durée, ms | Éval./s | Binaire, octets | RAM statique, octets |
| --- | ---: | ---: | ---: | ---: |
| 1.0.0 | 248,071 | 8 256 | 62 104 | 194 680 |
| 1.1.0 | 212,724 | 9 627 | 312 760 | 210 472 |
| 1.2.0 | 212,812 | 9 624 | 316 504 | 210 684 |
| 1.3.0 | 212,923 | 9 619 | 317 216 | 210 728 |
| 1.3.1 | 212,819 | 9 623 | 318 968 | 212 712 |
| 1.4.0 | 212,740 | 9 627 | 320 128 | 212 720 |

Un contrôle de démarrage par version, soit 128 générations et 2 048 propositions chronométrées hors fondateurs. Ces démarrages ne sont pas des répétitions indépendantes. Le débit soutenu est la différence des compteurs divisée par le temps de fonctionnement mesuré sur le Pico.

### Ce qui est compté

La recherche a soumis 45 017 792 nouvelles propositions et effectué 514 588 réévaluations de niches. Un passage complet évalue sept épreuves, indépendamment du nombre de bits justes. Les contrôles de démarrage, audits et confirmations ne sont pas ajoutés au compteur de sélection.

Les deux cœurs ont produit la même empreinte 538b155b, également obtenue sur PC. Le contrôle distinct de 320 problèmes initiaux et étendus a pris 9,554 ms et a donné fe3434a7, valeur identique en C et en Python.

> Le test court commence avec des graphes simples. Avec l’évolution, davantage de portes deviennent utiles et le coût par proposition augmente. Le débit de démarrage ne doit pas servir de projection annuelle.

<a id="section-15"></a>

## Mémoire, calcul et stockage

La majorité des opérations répétitives s’exécute sur le Pico. La mémoire des programmes et des archives est bornée avant le démarrage.

| Pico 2 W | Valeur | Lecture |
| --- | --- | --- |
| RAM statique | 207,7 Kio | 39,9 % des 520 Kio. Hors piles dédiées et allocations transitoires. |
| Piles A et B | 2,0 Kio / 1,4 Kio | Maximum observé par marquage. Réserve de 4 Kio par cœur. |
| Boucle A et B | 99,3 % / 69,6 % | Part de la dernière fenêtre passée à évoluer. Ce n’est pas un compteur matériel d’instructions. |
| Programme | 312,6 Kio | Premier Mio réservé. Le pilote de LED explique une grande partie de la taille. |
| État durable | 89 432 octets | Plus 256 octets d’en-tête, dans chaque emplacement de 128 Kio. |

### Sur le Pi 3 A+

| Mesure | Valeur |
| --- | ---: |
| Mémoire résidente de l’observatoire au relevé | 25,29 Mio |
| Maximum observé depuis son dernier lancement | 25,44 Mio |
| Mémoire disponible sur le Pi | 339,8 Mio |
| Données du service, journal et copies comprises | 4,67 Mo |
| Code, outils, copie initiale et configuration mesurés | 9,52 Mo |
| Total comptabilisé / budget de 3 000 Mo | 14,19 Mo / 0,47 % |
| Espace libre du volume | 48,30 Go |

Les données sont comptées en octets logiques et les fichiers d’installation par blocs alloués. L’estimation exclut les métadonnées générales du système et les archives du PC. Les unités Mo et Go sont décimales. Kio et Mio utilisent des puissances de deux.

<a id="section-16"></a>

## Impact observé sur le Pi

Les contrôles ont utilisé les interfaces locales déjà présentes. Aucun message, compte de discussion, secret applicatif ou fichier de base de données du chat n’a été consulté pour ces mesures.

| Fenêtre | N | Chat p50 | Chat p95 | Tunnel p50 | Tunnel p95 | CPU service |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Référence | 120 | 4,299 | 4,459 | 2,988 | 3,182 | 0,024 % |
| Collecte initiale | 120 | 4,331 | 4,444 | 3,007 | 3,234 | 0,286 % |
| Interface active | 120 | 4,343 | 4,434 | 3,009 | 3,213 | 0,327 % |
| Suivi prolongé | 14 | 4,401 | 6,429 | 2,934 | 3,154 | 0,356 % |

Latences locales en millisecondes jusqu’aux en-têtes. Le CPU est le temps du groupe de contrôle du service rapporté au temps écoulé sur un cœur. Les trois premières fenêtres comprennent un contrôle toutes les dix secondes pendant 19 min 50 s. Le suivi prolongé est espacé de cinq minutes.

### Méthode et résultats

Une requête GET sans authentification à la racine du chat doit renvoyer 404. La route de disponibilité du tunnel doit renvoyer 200. Le contenu des réponses est ignoré. La référence a été prise après la préparation des droits USB, pendant que le service attendait encore le logiciel.

Sur 374 observations, le chat a fourni 374 réponses attendues et le tunnel 374. Entre la référence et l’interface active, la variation de la médiane du chat est de +0,045 ms. Le maximum de mémoire résidente observé pour le service sur cette fenêtre est de 25,4 Mio.

Le suivi prolongé porte sur 14 points. Son 95e percentile est plus élevé et sensible à quelques observations. L’échantillon ne permet pas d’attribuer cet écart au laboratoire.

### Ce que le test ne permet pas de dire

> Ces sondes mesurent la réactivité du serveur HTTP et la disponibilité du tunnel. Elles ne couvrent ni l’envoi de messages authentifiés, ni le stockage des pièces jointes, ni la latence Internet des utilisateurs. Une perturbation rare ou dépendante de la charge reste possible.

Seules les mesures agrégées de la plateforme existante sont présentées ici. La configuration et les données de la plateforme de discussion n’ont pas été modifiées.

<a id="section-17"></a>

## Confinement et accès

Le seul travail d’un candidat est de transformer des bits d’observation en un bit de réponse et, éventuellement, un nouvel état interne.

### Frontière des programmes

Aucune instruction de la grammaire n’appelle un système d’exploitation, ne calcule une adresse mémoire arbitraire ou ne pilote une broche. Les connexions sont vérifiées avant lecture. La taille et l’ordre des portes bornent le temps d’un pas. Les étiquettes, compteurs, chemins du Pi et clés d’accès restent hors du programme.

### Frontière du collecteur

| Contrôle | État vérifié sur l’installation |
| --- | --- |
| Identité | Compte système darwin-lab, répertoire d’état privé et groupe dédié au port du Pico. Aucun privilège effectif remonté par le noyau. |
| Fichiers | Système en lecture seule pour le service, dossiers personnels masqués, répertoire temporaire privé et droits de création restrictifs. |
| Réseau | Écoute sur 127.0.0.1:18635. Accès par SSH avec vérification d’hôte, clé d’application et filtrage de l’origine. Aucun accès public ajouté. |
| Ressources | CPU limité à 7 ms par tranche de 100 ms, priorité nice 17 et E/S de classe idle. Espace d’adressage plafonné à 96 Mio. |
| Administration | Actions prédéfinies. Le navigateur ne reçoit aucune interface de console brute, de reprogrammation ou de déclenchement arbitraire du buzzer. |

Le noyau annonce les contrôleurs cpuset, cpu, io, pids. Le contrôleur mémoire n’est pas disponible. La cible MemoryMax de 52 Mio est configurée mais ne constitue pas un plafond effectif ici. La limite d’espace virtuel de 96 Mio, les tampons bornés et le suivi de mémoire disponible restent actifs.

La protection n’est pas une certification de sécurité. Le compte SSH peut déployer du code et administrer le périphérique. Le démarrage sécurisé du RP2350 n’a pas été activé. Les empreintes détectent des écarts et ne remplacent pas une signature de confiance.

<a id="section-18"></a>

## Reprise et conservation

Le Pico reprend sans attendre un ordinateur. Les copies du Pi permettent aussi à un administrateur de choisir et de réimporter un état antérieur.

| Épreuve | Résultat observé |
| --- | --- |
| Redémarrage contrôlé | À la génération 696, la pause, les deux branches, les compteurs et le CRC ont été retrouvés. |
| Perte du collecteur | Dans une fenêtre de 12,1 secondes sans collecteur, progression de 700 à 5 204 générations. Le Pico restait alimenté. |
| Sauvegarde automatique | La copie n° 15, à la génération 1 554 956, a été récupérée depuis le Pi et validée localement. |
| Retour du Pi au Pico | Image de la génération 1 560 924 importée dans l’emplacement 16 après l’emplacement 15. Population, graines et compteurs évolutifs identiques. Reprise confirmée. |
| Pannes simulées sur PC | 746 positions de coupure pendant les opérations de flash. Seuls un état complet précédent ou un état complet nouveau ont été retenus. Les en-têtes corrompus et erreurs d’interface ont été testés. |

### Rétention sur le Pi

La base est limitée à 384 Mio. Un essai accéléré sur PC avec 360 000 résumés et des tailles réelles de données compressées a culminé à 292,48 Mo. Le contrôle SQLite a réussi. Le service vise 30 000 relevés denses, jusqu’à 36 000 fins de cycle, 320 000 résumés et une rétention quotidienne réduite.

Au point de mesure, 19 images sont disponibles sur le Pi. Le service conserve 96 copies récentes puis des échantillons par jour et par mois. La rotation et la purge remplacent les données détaillées les plus anciennes. Les découvertes qualifiées ont leur propre copie.

> Une écriture toutes les trente minutes sur 24 emplacements donne environ deux effacements quotidiens par secteur employé, hors commandes manuelles. C’est une estimation de sollicitation. La durée de vie de la flash et du stockage du Pi reste inconnue.

<a id="section-19"></a>

## LED et signal de découverte

L’alerte par défaut est une série de onze bips à 2 700 Hz sur dix secondes. Elle peut être arrêtée ou désactivée depuis Système.

| Profil | Durée par bip | Part haute | Départ à départ | Cumul haut |
| --- | ---: | ---: | ---: | ---: |
| Discret | 40 ms | 25 % | 996 ms | 110 ms |
| Normal | 60 ms | 25 % | 994 ms | 165 ms |
| Fort | 80 ms | 50 % | 992 ms | 440 ms |

### Déclenchement et tests

Le Pi relit la transaction validée avec une connexion indépendante. Il contrôle l’empreinte du programme puis envoie un acquittement borné au Pico. La version finale exige aussi la relecture d’une copie JSON indépendante de la base. Les mutations courantes, les sauvegardes et les contrôles sans gain ne produisent pas de son.

Après confirmation de la protection par le propriétaire, deux essais courts de 54 périodes ont été vérifiés sur GP18. L’utilisateur a entendu le second. Le profil fort a ensuite terminé 11 bips de 216 périodes, observés en 10,019 s, sans erreur logique. Les relevés d’encadrement diffèrent de 3 252 générations.

Le périphérique PIO exécute chaque bip indépendamment des cœurs. Il lit le niveau haut et le niveau bas sur chaque période et termine à zéro. L’intervalle entre bips est piloté par des échéances absolues. La durée relevée inclut le délai de constatation logicielle de la fin.

### Limites électriques et acoustiques

Montage déclaré sur 3V3 OUT et GND, transistor commandé par GP18, broche 24. Le buzzer annoncé à 16 ohms, 1,5 à 3 V et 85 à 90 dB à 10 cm reste sans référence identifiée. Les soudures et la protection ont été confirmées par le propriétaire. Les photos ne permettent pas de vérifier les valeurs ni la topologie complète.

Le 3,3 V du rail dépasse la borne nominale annoncée de 3 V. Un modèle purement résistif de 16 ohms sans chute en série donnerait 206 mA. La recommandation de rester sous 300 mA sur la sortie 3V3 de la carte ne suffit pas à valider le transistor ou la bobine. La tension réelle, l’inductance et la résistance série ne sont pas établies.

> Une lecture de broche ne mesure ni la tension de la bobine ni son courant. Le niveau acoustique et le gain du mode fort ne sont pas étalonnés. Le rapport cyclique ne limite pas la tension de crête. Après toute modification du montage, garder le son coupé jusqu’à vérification.

<a id="section-20"></a>

## Ce qui a été réellement découvert

La première architecture retenue porte le numéro 113162754. Sa règle de prédiction peut être contrôlée sur tous les états accessibles, au-delà des séries aléatoires échantillonnées.

| Individu | Cycle | Coût | Contrôle 6 | Test 7 | Sans mémoire |
| --- | ---: | ---: | ---: | ---: | ---: |
| 113162754 | 26 | 17 | 83,50 % | 76,78 % | 63,12 % |
| 213732612 | 50 | 19 | 86,20 % | 79,00 % | 64,46 % |

Les 2 premiers programmes retenus sont représentés. Le contrôle utilise les six tâches fixes. Le test et son ablation incluent aussi la tâche variable. Les fichiers JSON donnent la structure et les graines.

### Premier individu et vérification exhaustive

La branche A l’a exporté à la génération 884 736. C’est un automate comportant 15 portes actives et deux registres actifs. La dernière variation est une greffe du programme 112707333. La racine enregistrée porte le numéro 111880071. Le rôle causal de cette greffe reste à isoler.

Sur les 32 entrées possibles, il résout exactement les fonctions de logique et d’analogie. L’exploration du produit des états de l’automate et du générateur de prédiction couvre 23 états et 352 transitions notées, sans contre-exemple. Cette vérification porte sur toutes les suites admises par cette définition.

En adaptation, 768 transitions notées reproduisent la règle qui estime la polarité précédente à partir du bit précédent et de son étiquette. Avec des inversions indépendantes et non annoncées de probabilité 1/4, cette stratégie est correcte en moyenne trois fois sur quatre. Le bruit futur reste imprévisible.

### Un contre-exemple reproductible

```powershell
python tools/replay.py examples/programme-113162754.json --task 1 --steps 00100 11100 00000
```

Commande à saisir sur une ligne. L’épreuve demande d’écrire 0 à la première adresse puis 1 à la seconde. Interrogé sur la première, il renvoie 1. L’exploration confirme qu’il se comporte comme un registre de dernière écriture sur les 576 lectures accessibles.

<a id="section-21"></a>

## Une stratégie peut gagner en oubliant

Le second programme progresse sur le test différé. Pour comprendre pourquoi, nous faisons varier uniquement l’aperçu du gain futur et observons si sa décision change.

| Contrôle du premier individu | Contrôle du deuxième | Gain de contrôle |
| --- | --- | --- |
| **83,50 %** | **86,20 %** | **+2,70 pts** |

| Groupe de situations | Premier programme | Deuxième programme |
| --- | ---: | ---: |
| Choix après l’aperçu, horizon court | 83,33 % | 66,67 % |
| Choix après deux distractions | 50,00 % | 66,67 % |
| Sensibilité à l’aperçu, horizon court | 96 / 96 groupes | 0 / 96 groupes |
| Sensibilité après distractions | 0 / 6 144 groupes | 0 / 6 144 groupes |
| Désaccords avec le meilleur gain immédiat après distractions | 6 144 / 12 288 | 0 / 12 288 |

Test exhaustif postérieur à la sélection. Chaque état initial accessible est pondéré également, puis les observations parasites et les indices immédiats sont énumérés. Un groupe se compose des quatre variantes possibles de l’aperçu. Les égalités de valeur sont exclues de l’exactitude.

Le premier programme dépend de l’aperçu quand le choix suit immédiatement. Les distractions détruisent cette dépendance. Le deuxième n’utilise plus l’aperçu, même à horizon court. Quand les deux gains immédiats sont différents, il préfère systématiquement le plus élevé.

> Le résultat qualifie une innovation selon le critère interne. Il ne valide pas un progrès en planification. Une stratégie myope plus robuste aux distractions a remplacé une stratégie sensible à l’information future.

Les deux programmes donnent aussi la réponse de dernière écriture dans tous les cas de rappel examinés. Le script research/interpret.py et le fichier data/controls/interpretation.json permettent de remettre ces explications à l’épreuve.

<a id="section-22"></a>

## Hypothèses et force des preuves

Les critères ont des portées différentes. La colonne de droite indique précisément ce que l’expérience permet d’affirmer.

| Hypothèse | Lecture | Justification |
| --- | --- | --- |
| L’évolution apporte un gain au-delà du tirage aléatoire. | Soutenue ici | 64 paires sur PC. Les généralistes évolués dépassent les tirages de référence après 32 768 générations sur chacune des 64 graines. |
| Des règles temporelles exactes émergent. | Vérifiée localement | Le premier programme satisfait la récurrence de prédiction sur tous les états accessibles du modèle testé. |
| Une mémoire efficace est conservée. | Partielle | L’ablation réduit les scores moyens. Le rappel à deux adresses reste imparfait. |
| Une nouvelle fonction est apprise plus vite grâce à l’héritage. | Non établi | Écart primaire -1,27 points. Intervalle par blocs [-7,28 / 4,91]. Cette estimation porte sur une trajectoire matérielle. |
| Le deuxième programme planifie mieux. | Réfutée sur ce test | La réponse ne dépend plus de l’information future, même quand elle est directement disponible. |
| La recherche est supérieure aux méthodes spécialisées. | Réfutée ici | Un énumérateur exploitant la grammaire des défis obtient 100 % sur les 64 problèmes du contrôle. |
| La tenue sur plusieurs mois est acquise. | À vérifier | Les réinitialisations contrôlées et simulations de panne ne fournissent aucune preuve d’endurance sur trente jours. |

> Les mesures les plus solides sont locales et réfutables. Une réponse exacte à une suite binaire ou un bon score à sept tâches ne permettent pas d’inférer l’existence d’une intelligence générale.

<a id="section-23"></a>

## Incidents, corrections et provenance

La phase initiale a révélé deux erreurs de reproductibilité différentes. Les fichiers de la première acquisition ont été conservés à des fins d’audit.

### Ordre des nombres pseudo-aléatoires

La première version en mémoire vive donnait des empreintes différentes sur ARM et x86. Une mutation tirait l’indice d’un registre et sa nouvelle source dans la même affectation. L’ordre d’évaluation n’était pas garanti. Les deux opérations ont été séparées avant l’installation permanente. Les empreintes des deux cœurs et du PC sont désormais identiques.

### Défaut d’indexation des lots de test

Une première comparaison avec le code natif ne pouvait pas détecter une erreur partagée. Le lecteur Python indépendant a révélé que le moteur remplissait huit fois le premier lot d’audit. Les sept autres restaient vides ou pouvaient contenir un contrôle antérieur. L’apprentissage et le contrôle de découverte utilisaient des zones correctement indexées.

À la génération 975 504, les 150 relevés ont été conservés puis les 2 400 programmes ont été réévalués sur le Pico. Chaque score corrigé a été comparé au rejeu natif et au lecteur Python. Les génomes et tous les champs de sélection ont été comparés avant migration. Les répétitions sur PC ont également été recalculées.

### Exploitation

| Problème | Réponse apportée |
| --- | --- |
| Accès USB restreint | Installation d’une règle précise et d’un service séparé après saisie locale du mot de passe par le propriétaire. |
| Ancien logiciel | Sauvegarde des 4 Mio avant remplacement, vérification sur la carte, le Pi et le PC. |
| Délai USB dépassé | Copie récupérée et vérifiée. Le délai de sortie a été porté à 400 ms et les blocs ont été réduits à 1 536 octets. |
| Vérificateur natif instrumenté | L’outil de diagnostic dépendait temporairement de la bibliothèque de test mémoire. Les constructions de production et de test ont été séparées avant la reprise. |

Le journal des versions figure dans docs/versions.md. Les données antérieures à la correction ne sont utilisées dans aucun résultat scientifique publié.

<a id="section-24"></a>

## Limites et évolution du générateur

Un espace de tâches borné finit par se répéter. Une trajectoire continue doit donc distinguer la réutilisation d’une fonction connue de la première rencontre d’une règle.

La grammaire initiale admet 3 239 tables distinctes après exclusion des deux cibles fixes. Pour 3 234 tables, les 24 exemples visibles identifient une seule fonction de cette grammaire. Cinq tables laissent deux possibilités. La difficulté dépend fortement de la connaissance préalable de cette structure.

### Extension 1.4.0

Les 1 024 premiers cycles restent inchangés. Ensuite, un cycle sur quatre reprend le générateur initial. Les autres construisent une permutation de cinq bits par inversions contrôlées. La colonne retenue comporte autant de zéros que de uns. Le nombre d’opérations augmente par paliers, sans garantie de difficulté croissante.

| Budget | Fonctions tirées | Distinctes | Hors grammaire initiale |
| --- | ---: | ---: | ---: |
| Référence | 25 768 | 3 169 | 0 |
| 8 opérations | 2 304 | 2 286 | 2 267 |
| 16 opérations | 9 216 | 9 211 | 9 200 |
| 24 opérations | 36 864 | 36 864 | 36 859 |
| 36 opérations | 25 848 | 25 847 | 25 847 |

Exercice du générateur sur PC, 100 000 numéros de cycle, sans évolution des populations. Les doublons sont comptés séparément dans chaque ligne. Les 1 568 contrôles indépendants en Python concordent. Les 320 contrôles de démarrage du Pico concordent également.

### Frontières de l’expérience

Les candidats savent quelle épreuve est demandée. Les entrées et les états sont binaires. Quatre bits limitent l’automate à seize états internes. Le signal de contrôle est supervisé, et les problèmes temporels obéissent à des lois fixes. Le projet n’évolue ni son code natif ni les règles de sélection.

> Les résultats de transfert de ce rapport se limitent à la grammaire initiale. La variété supplémentaire est mesurée sur les fonctions générées. Elle n’est pas assimilée à une aptitude générale des candidats.

<a id="section-25"></a>

## État du déploiement

Le calcul est embarqué et la consultation reste privée. L’expérience peut poursuivre sa recherche une fois le PC éteint.

| Composant | État au dernier relevé |
| --- | --- |
| Pico 2 W | RP2350, firmware 1.4.0, révision d’audit 2. Dernier démarrage vers le 16/12/2026 à 15 h 42, heure de Paris. |
| Évolution | Génération 2 813 268. 9 démarrages enregistrés et 0 défaut relevé par le moteur. Évolution active. Cumul de calcul synchronisé 2 h 28 min. |
| Alimentation et LED | USB du Pi. 133 lectures depuis le dernier démarrage, 0 erreur. La LED reste commandée en pause. L’initialisation et le mode ROM peuvent l’éteindre brièvement. |
| Pi 3 A+ | Debian 13 ARM64, Python 3.13. Compte darwin-lab. Service active, démarrage enabled. |
| Collecteur | 430 relevés analysés. Dernière image flash n° 20, 20 emplacements valides. |
| Interface | Accès par SSH. 0 trou de collecte signalé depuis le dernier lancement. Le journal complet reste disponible sur le Pi. |
| Signal | Réglage actif, durée 80 ms par bip. 2 séquences de découverte terminées dans les données exportées. |

### Empreinte du binaire installé

```powershell
594e3a284fd077513896453dfe626f7cef2fe396c0d6fbedf56d883ef8b580d6
```

Deux compilations réalisées dans des répertoires distincts donnent la même image binaire et le même UF2. Le chargement sur la carte a été vérifié avec picotool. La copie du Pi et le paquet local portent la même empreinte.

Le firmware initial MicroPython est conservé dans les deux copies privées contrôlées. Sa remise en place écraserait l’expérience sur le Pico. Aucune réinstallation du Pi n’a été effectuée.

<a id="section-26"></a>

## Consulter et administrer

Sur le PC associé, ouvrir Observatoire.cmd. Le lanceur crée le tunnel et ouvre l’onglet privé. Garder la fenêtre du tunnel ouverte pendant la consultation.

![Vue d’ensemble de l’observatoire en noir et blanc](images/overview.png)

Capture réelle de la version déployée. Les compteurs de l’image sont ceux de la séance de vérification du navigateur. Les chiffres de référence du rapport sont datés séparément.

| Besoin | Action dans l’interface |
| --- | --- |
| Examiner un calcul | Cliquer sur un cycle ou ouvrir Architectures. Sélectionner une porte, suivre les fils et essayer les cinq bits dans le banc local. |
| Exporter | Dans Archives, choisir Découvertes puis JSON. Les images complètes se téléchargent sous Sauvegardes. |
| Gérer le son | Ouvrir Système. Choisir Muet, Discret, Normal ou Fort. L’arrêt immédiat vise la séquence en cours. |
| Suspendre | Utiliser Suspendre, puis vérifier le numéro de sauvegarde. Attendre trente secondes entre deux écritures manuelles. |
| Quitter | Fermer le navigateur et le terminal du tunnel. Le calcul et les copies sur le Pi continuent tant que l’ensemble reste alimenté. |

La procédure de restauration, les contrôles d’identité et les commandes détaillées sont dans docs/administration.md.

<a id="section-27"></a>

## Perspectives et valeur scientifique

La contribution la plus tangible de ce laboratoire est de produire des programmes compacts dont les réussites et les erreurs peuvent être expliquées au niveau du bit.

### À court terme

Vérifier le fonctionnement ininterrompu à 24 heures puis à sept jours. Contrôler le débit, la température du Pi, les reprises, l’âge des sauvegardes et le journal sonore. Mesurer au banc la tension sur la bobine et le courant de crête avant d’envisager toute modification du profil électrique.

### À moyen terme

À trente jours, séparer les résultats du générateur initial et des transformations réversibles. Répliquer les ablations de greffe et de relance sur plusieurs cycles. Réserver une famille logique entièrement nouvelle pour un test terminal indépendant.

### À long terme

Étudier une plasticité locale, un budget de mémoire variable et des mécanismes de sélection eux-mêmes évolutifs. Toute extension devrait garder une borne de calcul vérifiable et une comparaison avec les méthodes conventionnelles. Une seconde carte indépendante permettrait de répliquer l’expérience sans interrompre la première.

### Évaluation critique

La différence générale de +10,78 points en fin de cycle est compatible avec la conservation des routines acquises. Le critère principal, -1,27 points sur les nouvelles tables, conduit à aucun avantage net de l’héritage sur les fonctions inédites. Les générateurs synthétiques et les répétitions d’une même structure de problème limitent toute extrapolation.

> DARWIN est un instrument fonctionnel pour étudier des mécanismes algorithmiques bornés. Son intérêt vient de la possibilité d’extraire une règle, de la rejouer et de chercher un contre-exemple. Le passage à une intelligence ouverte ou générale reste spéculatif.

Les expériences longues peuvent continuer après la remise du rapport. Le temps simulé, le nombre de candidats et les contrôles de démarrage ne sont jamais additionnés au temps physique continu.

<a id="section-28"></a>

## Références commentées

Les liens sont actifs. Ils documentent les choix de méthode et les spécifications. Les mesures de la carte proviennent exclusivement des fichiers d’acquisition.

1. Mouret et Clune, 2015. [Illuminating search spaces by mapping elites](https://arxiv.org/abs/1504.04909). Archive de qualité et diversité.

2. Miller, 2020. [Cartesian genetic programming, its status and future](https://link.springer.com/article/10.1007/s10710-019-09360-6). Représentation du graphe et génotype inactif.

3. Real et al., ICML 2020. [AutoML-Zero](https://proceedings.mlr.press/v119/real20a.html). Évolution de programmes élémentaires.

4. Cobbe et al., ICML 2020. [Leveraging Procedural Generation](https://proceedings.mlr.press/v119/cobbe20a.html). Changements de distribution.

5. Dwork et al., 2015. [Generalization in Adaptive Data Analysis and Holdout Reuse](https://arxiv.org/abs/1506.02629). Risques de consultation répétée des jeux réservés.

6. Shende et al., 2002. [Reversible Logic Circuit Synthesis](https://arxiv.org/abs/quant-ph/0207001). Permutations et portes contrôlées.

7. Politis et Romano, 1994. [The Stationary Bootstrap](https://doi.org/10.1080/01621459.1994.10476870). Dépendance des séries. Le présent rapport emploie des blocs de longueur fixe.

8. Scikit-learn. [Perceptron](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Perceptron.html), [arbre de décision](https://scikit-learn.org/stable/modules/generated/sklearn.tree.DecisionTreeClassifier.html) et [forêt aléatoire](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html). Classifieurs de référence.

9. Raspberry Pi. [Fiche de la carte Pico 2 W](https://datasheets.raspberrypi.com/picow/pico-2-w-datasheet.pdf), [RP2350](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) et [portail matériel](https://pip.raspberrypi.com/categories/1088-raspberry-pi-pico-2-w). Brochage et alimentation.

10. Raspberry Pi. [SDK 2.3.1](https://github.com/raspberrypi/pico-sdk/releases/tag/2.3.1), [API matérielles](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html), [multicœur et flash](https://www.raspberrypi.com/documentation/pico-sdk/high_level.html), [CYW43](https://www.raspberrypi.com/documentation/pico-sdk/networking.html) et [picotool](https://github.com/raspberrypi/picotool).

11. Same Sky. [Buzzer Basics](https://www.sameskydevices.com/blog/buzzer-basics-technologies-tones-and-driving-circuits). Commande et protection d’un transducteur magnétique. La référence du modèle installé reste inconnue.

12. SQLite. [Write-Ahead Logging](https://www.sqlite.org/wal.html) et [PRAGMA](https://www.sqlite.org/pragma.html). Intégrité et limitation des pages.

13. Debian 13. [systemd.resource-control](https://manpages.debian.org/trixie/systemd/systemd.resource-control.5.en.html) et [systemd.exec](https://manpages.debian.org/trixie/systemd/systemd.exec.5.en.html). Limites et cloisonnement.

14. OpenSSH. [ssh_config](https://man.openbsd.org/ssh_config). Vérification d’hôte et redirection locale.

Le dossier docs/licenses regroupe les notices des bibliothèques et des polices intégrées. Les références scientifiques n’impliquent aucune validation du présent dispositif par leurs auteurs.

<a id="section-29"></a>

## Pistes de vérification

Les [430 relevés du Pico](../data/physical/milestones/) ont été rejoués par le moteur C depuis la graine initiale. Un interpréteur Python indépendant a vérifié les scores de 6 880 programmes de tête, répétitions comprises. Le parcours du navigateur couvre 19 vues, de 320 à 1 440 pixels. Aucun débordement horizontal ou défaut JavaScript n’a été relevé pendant ce parcours.

Le suivi sur PC s’est arrêté après 2 353 cycles complets sur les 4 100 envisagés pour l’essai de longue durée. Le fragment final incomplet est exclu. Les 1 247 911 373 évaluations de cette simulation n’entrent pas dans les mesures du Pico.

### Vérification hors ligne

Depuis la racine du dépôt, ces commandes rejouent les deux programmes et recalculent leurs propriétés sans contacter le matériel.

```sh
python tools/replay.py examples/programme-113162754.json
python tools/replay.py examples/programme-213732612.json
python research/exhaustive.py --published
python research/interpret.py --published
```

### Fichiers fournis

- [Programmes et contre-exemples](../examples/) et [méthode de vérification](reproduction.md)
- [Série historique](../data/physical/series.json) et [cycles appariés](../data/controls/cycles.csv)
- [Répétitions sur PC](../data/controls/replicates.csv), [modèles classiques](../data/controls/conventional.csv) et [ablations](../data/controls/ablations.csv)
- [Journal des corrections](versions.md), [protocole initial](protocole.md) et [références](references.md)

Les clés, les photos privées, les journaux d’autres services, les images de reprise et le programme initial du Pico sont exclus du dépôt. Les résultats publiés concernent cette série de mesures uniquement.
