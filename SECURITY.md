# Sécurité

## Signaler un problème

Utiliser le [signalement privé de GitHub](https://github.com/mertioz/DARWIN/security/advisories/new) pour les vulnérabilités. Préciser le composant, la version, les conditions d’observation et l’effet. Ne pas joindre de sauvegarde complète, de jeton, de clé privée, d’adresse réseau personnelle ou de photo permettant d’identifier une installation.

Le dépôt décrit la version 1.4.0. Les révisions antérieures à la correction d’audit 1.3.1 ne doivent pas servir de référence scientifique sans recalcul.

## Limites de confiance

- Les candidats sont des graphes de données. Leur exécution est limitée à des portes booléennes et quatre bits de mémoire. Aucun programme candidat ne reçoit un descripteur de fichier, une adresse de mémoire libre ou un accès à une broche.
- Le PC de déploiement, son compte SSH et le firmware font partie du périmètre de confiance. Lire les scripts avant de les lancer avec des privilèges. Un CRC ou une empreinte de fichier ne prouve pas l’identité de l’auteur.
- Le collecteur s’exécute sous un compte dédié et écoute sur la boucle locale. Ne pas publier le port 18635 sur Internet. Conserver la validation stricte de la clé SSH du Pi.
- La clé d’accès est privée. Le navigateur la conserve pour la session. Le cadenas efface la copie de l’onglet. Protéger les dossiers locaux par les droits du système et utiliser des sauvegardes chiffrées si elles quittent le poste.
- Les commandes de récupération, de programmation et d’essai du matériel sont réservées au compte SSH autorisé. L’interface web ne donne pas accès à une commande série arbitraire.

## Ce qui doit rester local

Les dossiers `private/`, `results/`, `output/`, les fichiers de configuration de cible, les données brutes de flash, les clés, les bases et les relevés d’infrastructure ne doivent pas être envoyés à GitHub. Examiner aussi l’historique, les captures et les métadonnées des nouvelles pièces jointes. Le jeu `data/` est un export scientifique volontairement sélectionné.

Le buzzer externe exige un étage de commande compatible et une protection adaptée. Ne pas le relier directement au GPIO. En cas de doute sur le montage, laisser la fonction désactivée.
