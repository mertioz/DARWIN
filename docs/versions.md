# Journal méthodologique

## Identification

Le protocole de sélection et la disposition binaire portent la version 65537, graine 0x6d31ac47. La version du firmware, le numéro de cycle et la révision de l’audit sont des informations distinctes. Les moteurs de sélection partagent les mêmes fonctions sur le PC et les deux cœurs du Pico.

| Version | Modification | Conséquence pour les résultats |
| --- | --- | --- |
| Essai SRAM initial | Ordre de deux tirages aléatoires rendu explicite entre Clang et GCC | Le premier essai divergent a été écarté avant l’expérience permanente. |
| 1.0.0 | Première série en flash, sauvegarde tournante, reprise | Début du calcul physique. |
| 1.1.0 | LED permanente, fonctions critiques en RAM, blocs USB raccourcis | Le choix des candidats n’a pas changé. |
| 1.2.0 et 1.3.0 | Contrôle indépendant de fin de cycle, GP18, puis séquence de dix secondes | Le signal est déclenché par le Pi après confirmation. |
| 1.3.1 | Correction des huit lots d’audit, révision 2 et commande de recalcul sur le Pico | Les premiers 150 relevés ont été recalculés. |
| 1.4.0 | Générateur étendu après le cycle 1 023 et contrôle de 320 problèmes au démarrage | Les 1 024 premiers cycles et les audits corrigés restent identiques. |

## Correction de l’audit initial

Les versions antérieures à 1.3.1 remplissaient le premier emplacement de test huit fois. Avant les contrôles supplémentaires, les sept autres emplacements restaient vides. Après un contrôle de fin de cycle, ils pouvaient conserver une autre série de données. Le défaut touchait les tests de même régime, les tests réservés et l’ablation de la mémoire. L’entraînement utilisait une autre zone, correctement indexée. Le contrôle complémentaire de découverte remplissait lui aussi ses huit lots séparément.

À la génération 975 504, la recherche a été figée. Les 150 relevés initiaux ont été conservés en lecture seule dans les données de provenance. Le Pico a relu 300 groupes de huit génomes en pause, sans modifier la population, les compteurs évolutifs ni les générateurs de recherche. Les CRC des programmes, les graines d’audit et les résultats ont été vérifiés. Une reconstruction native depuis la graine a reproduit chaque relevé corrigé, et l’interpréteur Python indépendant a contrôlé les 2 400 programmes.

La migration de la base conserve les contenus et empreintes d’origine dans `original_v1` et, pour les découvertes concernées, dans `original_discoveries_v1`. Elle rejette toute modification autre que les scores d’audit. La révision antérieure et les essais en RAM ne doivent pas être agrégés aux mesures publiées. Les images historiques peuvent contenir la révision initiale. Lors de leur reprise, le firmware recalcule les audits en mémoire avant de les servir.

Les répétitions sur PC ont été reprises avec la correction. La [fixture de révision 1](../tests/fixtures/revision-1.ndjson.gz) et le [test de correction](../tests/test_correction.py) documentent le contrôle, y compris le rejet d’une modification simulée de la sélection.

## Extension du programme de recherche

Cette extension a été décidée après inspection de la taille finie du générateur initial. Les cycles 0 à 1 023 restent le bloc prévu pour l’analyse principale. À partir du cycle 1 024, les multiples de quatre reprennent le générateur initial. Les autres cycles composent des inversions contrôlées réversibles sur cinq fils. Le budget vaut 8 opérations avant 4 096, 16 avant 16 384, 24 avant 65 536, puis 36. Chaque opération inverse sa cible en fonction d’un ou deux autres fils. Une permutation des 32 combinaisons assure l’équilibre de la colonne lue.

Le générateur tente au plus 24 constructions utilisant les cinq entrées et distinctes des deux tables fixes. En cas d’échec il conserve le problème de référence. Le budget de construction ne prédit pas la difficulté ni le nombre minimal de portes. Le défi reste fini. Les cycles futurs seront analysés séparément des résultats initiaux. Le test du générateur sur PC et l’empreinte au démarrage du Pico ne constituent pas une expérience évolutive de plusieurs mois.
