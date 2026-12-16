# Administration de l’installation

## Usage ordinaire

Le lanceur Windows **Observatoire.cmd** établit un tunnel SSH privé, ouvre le navigateur et remet la clé à l’onglet sans l’imprimer dans le terminal. La clé reste dans le stockage de session de l’onglet. Le cadenas verrouille l’interface et efface cette copie. L’icône du haut-parleur ouvre les réglages. Pour quitter, fermer l’onglet et le terminal du tunnel. Le PC n’est pas requis pour la recherche.

Les exemples utilisent l’alias **darwin-pi**. Remplacez-le par celui de votre [configuration locale](installation.md). Le serveur HTTP écoute sur la boucle locale IPv4 du Pi, port 18635. Le tunnel essaie le même port sur la boucle locale du PC et choisit un port libre en cas de conflit. En dehors du réseau local, il faut une route privée existante vers le Pi. Aucun nom de domaine ni accès public n’a été ajouté.

Pour une consultation ponctuelle depuis un autre poste de confiance possédant déjà une identité SSH autorisée et une empreinte d’hôte vérifiée, une redirection locale classique suffit.

```sh
ssh -N -o StrictHostKeyChecking=yes -o ExitOnForwardFailure=yes -L 127.0.0.1:18635:127.0.0.1:18635 darwin-pi
```

Ouvrir ensuite [l’interface locale](http://127.0.0.1:18635/) et saisir la clé depuis le coffre local. Ne pas la placer dans une URL partagée, un ticket ou une capture. Si la clé du PC est absente, le lanceur peut la lire via le compte SSH autorisé. En cas d’empreinte SSH différente, vérifier l’identité du Pi avant de remplacer une entrée de confiance.

## Observer et agir

La vue d’ensemble est actualisée environ toutes les huit secondes. Le compteur de générations est plus récent que le dernier audit complet. Celui-ci est identifié par son propre numéro de génération. Le lien vers les architectures fige un relevé pour rendre l’examen reproductible. **Lire le Pico** demande une évaluation ponctuelle de la population courante. Elle ne modifie ni la sélection ni la graine.

Les boutons de suspension, de reprise et de sauvegarde exigent une confirmation. Les changements de pause sont persistants. Attendre au moins trente secondes entre deux écritures manuelles. Les commandes de sauvegarde restent indisponibles pendant un signal sonore. Le bouton d’arrêt du son ne modifie pas l’expérience. Le test interactif d’une architecture fonctionne dans le navigateur, sans commande matérielle.

Exemples en PowerShell depuis la racine du dossier.

```powershell
python tools/admin.py status
python tools/admin.py record
python tools/admin.py record --serial 136
python tools/admin.py series --phase 128 --limit 40
python tools/admin.py events --limit 20
python tools/admin.py backups
python tools/admin.py backup
```

Les commandes suivantes modifient l’état du laboratoire. Les utiliser individuellement quand l’action est souhaitée.

```powershell
python tools/admin.py pause
python tools/admin.py resume
python tools/admin.py save
```

## LED et signal sonore

La LED reste allumée dès que le pilote du CYW43 est initialisé, y compris en pause, sans association Wi-Fi. Une lecture de sa broche a lieu toutes les trente secondes. La LED peut s’éteindre pendant une remise à zéro, le démarrage de la ROM ou un chargement de firmware. Son état ne signale pas une progression.

Le buzzer passif est relié au montage externe existant sur GP18, broche 24. Le GPIO pilote le transistor actif à l’état haut. Ne jamais brancher la charge de 16 Ω directement sur une sortie logique. Le profil de la première étude était **Fort**. Un déploiement neuf exige une [validation matérielle](son.md) avant activation. Onze bips à 2 700 Hz couvrent dix secondes, silences compris.

| Réglage | Durée d’un bip | Part haute | Intervalle entre départs | Durée haute cumulée |
| --- | ---: | ---: | ---: | ---: |
| Discret | 40 ms | 25 % | 996 ms | 110 ms |
| Normal | 60 ms | 25 % | 994 ms | 165 ms |
| Fort | 80 ms | 50 % | 992 ms | 440 ms |

**Muet** désactive les prochaines alertes et demande l’arrêt d’une séquence active. **Arrêter la séquence** conserve le réglage pour la prochaine découverte. Ces commandes passent par le Pi et nécessitent une liaison USB disponible. La séquence engagée est bornée localement et cesse seule si le Pi se déconnecte. Aucune alerte passée n’est rejouée à la réactivation.

Lors de la première étude, le propriétaire a confirmé la protection du montage et l’audibilité d’un essai. Les valeurs des résistances, le courant crête, la tension aux bornes de la bobine et le niveau acoustique n’ont pas été mesurés. Une lecture GPIO vérifie les niveaux logiques. Elle ne certifie pas ces caractéristiques. Garder le transducteur éloigné de l’oreille. Si le montage change, choisir **Muet** avant changement, mettre le circuit hors tension selon une procédure sûre et faire vérifier son alimentation, le courant de commande et la protection contre les surtensions de coupure avant toute réactivation.

## Où les données sont conservées

| Emplacement | Contenu et limites |
| --- | --- |
| Pico, début de flash | Firmware et espace réservé, dans le premier Mio |
| Pico, trois derniers Mio | 24 emplacements de 128 Kio, écrits en rotation. L’en-tête est programmé après le corps et son CRC. |
| /opt/darwin/current | Lien vers la version active du collecteur et du site |
| /opt/darwin/access.key | Secret de l’observatoire, lecture limitée au compte d’installation et au groupe du service |
| /var/lib/darwin-lab/science.sqlite | Historique, règles de signal et contrôles. Plafond de 384 Mio. |
| /var/lib/darwin-lab/snapshots | Images de reprise vérifiées, 96 récentes et rétention journalière et mensuelle |
| /var/lib/darwin-lab/programmes | Copies JSON des découvertes, relues avant acquittement |
| ~/darwin-install sur le Pi | Outils de maintenance privés et image originale du Pico |
| private/ sur le PC | Image MicroPython initiale, clé et sauvegardes récupérées. À protéger. |

Les 30 000 derniers audits détaillés sont visés, avec conservation sélective des fins de cycle sur les 36 000 derniers cycles. Les 320 000 derniers résumés, les 120 000 dernières mesures techniques, 4 000 événements et environ dix ans d’agrégats journaliers ont des limites séparées. La purge peut intervenir plus tôt au-delà du seuil de 304 Mio de pages actives. Les résumés ne contiennent pas l’intégralité des génomes. La conservation détaillée de toutes les naissances n’est pas prévue.

## Que faire après une interruption

1. Si le PC est coupé, laisser le Pi alimenter le Pico. Il n’y a rien à relancer côté PC avant la prochaine consultation.
2. Si la communication USB est interrompue sans perte d’alimentation du Pico, les calculs continuent. L’agent de collecte redemande les relevés manquants dès le retour du périphérique. Il ne peut récupérer que les douze derniers depuis le Pico. Les trous sont journalisés.
3. En cas de coupure générale, le Pico choisit l’image valide la plus récente. En fonctionnement normal la période cible est de trente minutes. Les calculs depuis le dernier enregistrement peuvent être rejoués. La génération visible peut reculer, et les éléments déjà archivés sont comparés à leur empreinte pour éviter les doublons.
4. Si le Pico est resté en pause, reprendre depuis l’interface. Si trois réinitialisations précoces par le watchdog se répètent, le mode de maintenance USB permet une récupération manuelle.
5. Le collecteur se met en retrait si le Pi manque de mémoire disponible, si sa charge sur une minute dépasse 3,5 ou si sa température atteint 76 °C. Il suspend les nouvelles données scientifiques sous 8 Gio libres sur le volume. Ne pas purger les autres services pour débloquer le laboratoire.

Pour examiner le service sans modifier les autres applications.

```powershell
ssh darwin-pi "systemctl status darwin-lab.service --no-pager"
ssh darwin-pi "ls -l /dev/darwin-pico"
python tools/pi.py board info
```

Pour redémarrer seulement le collecteur en cas de besoin, utiliser une session SSH interactive.

```powershell
ssh -t darwin-pi "sudo systemctl restart darwin-lab.service"
```

Cette commande ne redémarre ni le Pi ni le Pico. Pendant l’arrêt de la collecte, le Pico continue s’il est alimenté. Pour un arrêt propre de l’expérience, suspendre d’abord le Pico dans le tableau de bord, télécharger le point de reprise et vérifier la copie.

## Vérifier et restaurer une sauvegarde

Une copie téléchargée par **Archives → Sauvegardes** contient 89 688 octets. L’outil local inspecte le fichier, le CRC de l’en-tête, le CRC du corps et les structures du moteur. Il affiche également le SHA-256.

```powershell
python tools/restore.py CHEMIN_DU_FICHIER.dwn
```

Sans option d’application, cette commande reste locale. Pour revenir volontairement à un état connu, choisir sa copie et son empreinte exacte, puis utiliser le mode explicite suivant **uniquement si une restauration est voulue**.

```powershell
python tools/restore.py CHEMIN_DU_FICHIER --apply SHA256_DU_FICHIER
```

L’outil exige un Pico déjà reconnu et un observatoire fonctionnel. Il conserve une copie du point en cours sur le PC, écrit le fichier validé dans un emplacement différent du point actif, puis redémarre le Pico **en pause**. Les compteurs de démarrage et de version de sauvegarde sont adaptés. Vérifier la génération, le dernier contrôle et les deux branches avant de reprendre. Une restauration d’un ancien point ne supprime pas l’historique scientifique déjà présent sur le Pi.

Si la carte ne démarre plus, la restauration par cet outil n’est pas disponible. Réinstaller d’abord le firmware compatible sur ce Pico, via le chargeur ROM du RP2350. Ne pas charger une image d’effacement générale. La remise en place de l’ancien projet MicroPython remplace tout le contenu des quatre Mio, y compris les états DARWIN. Conserver l’image privée de départ séparément et vérifier le câblage avant de revenir à l’ancien firmware, dont la configuration du buzzer diffère.
