# Contribuer à DARWIN

Une modification scientifique doit être reproductible à partir d’une graine, d’une version et d’un budget d’évaluation. Décrire le problème observé, les changements apportés et les limites de la comparaison dans la pull request.

## Vérification minimale

1. Cloner le dépôt et créer une branche dédiée.
2. Exécuter les tests du moteur et du stockage selon le [guide de reproduction](docs/reproduction.md).
3. Rejouer les [deux programmes publiés](examples). En cas de divergence, conserver la première entrée ou transition qui échoue.
4. Si le changement touche le Pico, compiler aussi le firmware. Signaler séparément ce qui a été exécuté sur PC et sur matériel.
5. Relire le diff et vérifier l’absence de secrets, de journaux privés ou de sauvegardes.

## Comment proposer un changement scientifique

- Ne pas renvoyer les scores réservés vers la sélection. Documenter les sources aléatoires et leur ordre d’utilisation.
- Comparer les variantes sur les mêmes problèmes et graines. Donner le nombre de nouveaux programmes, les réévaluations et le coût si celui-ci change.
- Si le format binaire, les tâches ou les conditions de sélection évoluent, identifier la nouvelle version. Prévoir un lecteur ou une procédure de migration et conserver l’étude d’origine.
- Tester la correction d’un défaut avec un cas qui échouait avant. Identifier les éventuels résultats historiques affectés.
- Garder les essais de matériel explicites. Le CI ne doit ni se connecter à une cible privée ni envoyer de signal sur une broche.

Les contributions au code original suivent la [licence Apache 2.0](LICENSE). Identifier toute dépendance supplémentaire et mettre à jour les [notices](THIRD_PARTY.md) si nécessaire.
