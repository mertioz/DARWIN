# Installation et première mise en service

Trois usages sont possibles. Le [rejeu sur PC](reproduction.md) fonctionne hors ligne avec Python. Le Pico peut poursuivre la recherche sans le Pi. Le Pi ajoute l’observatoire, l’historique long et les alertes après contrôle.

## 1. Identifier le matériel

Le firmware cible un **Raspberry Pi Pico 2 W de 4 Mio**, en mode ARM, avec un câble USB de données. Le code est prévu pour le RP2350. Le [brochage officiel](https://pip.raspberrypi.com/categories/1088-raspberry-pi-pico-2-w) indique les connexions de la carte.

La configuration de terrain utilisait un Pi 3 A+ sous Debian 13 ARM64 avec systemd, udev, Python 3.13, SQLite et une connexion SSH par clé. Le déploiement distant ci-dessous suppose Linux ARM64, Python 3.11 ou supérieur sur le Pi, un compte non privilégié pouvant utiliser sudo, libusb 1.0 et un poste de développement doté d’OpenSSH. Les essais du moteur et du navigateur ne requièrent pas tous cette installation. Voir les [prérequis par mode](reproduction.md).

**Le flash remplace le logiciel qui tourne déjà sur la carte.** Identifier le Pico, sauvegarder son contenu et conserver la copie hors de la carte avant de continuer. Utiliser une carte dédiée. Les trois derniers Mio sont réservés aux points de reprise. Une ancienne expérience compatible peut être rechargée au démarrage.

## 2. Compiler sur le poste de développement

### Windows x64

Installer Git, Python 3.12, PowerShell, curl et tar. À la racine du dépôt, exécuter les scripts suivants dans PowerShell.

```powershell
.\tools\bootstrap.ps1
.\tools\host-build.ps1
.\tools\build.ps1
```

Le premier script place la chaîne de compilation et le SDK sous `.tools/`. Le deuxième construit le vérificateur de sauvegarde. Le troisième compile le firmware. Les outils ne sont pas ajoutés au PATH global.

### Linux x86-64

Sur un poste Ubuntu 24.04, installer Git, curl, tar, xz, CMake, Ninja, un compilateur C/C++, Python 3 et libusb 1.0. Prévoir plusieurs gigaoctets temporaires sur le poste de compilation.

```sh
python3 tools/native.py --test
bash tools/build-linux.sh
```

Les deux procédures téléchargent les outils nécessaires en contrôlant les empreintes des archives. Le résultat est `build/pico/darwin.uf2` et le binaire brut est `build/pico/darwin.bin`. La limite de contrôle de construction est de 512 Kio.

## 3. Choisir le mode de chargement

### Pico seul

Après sauvegarde, utiliser la [procédure BOOTSEL de Raspberry Pi](https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html). Copier le fichier UF2 sur le volume ROM du **Pico 2 W** identifié, puis attendre son redémarrage. La LED s’allume et la recherche démarre ou reprend en respectant l’état de pause mémorisé. La détection physique d’une innovation sonore nécessite le collecteur.

### Pico déjà relié au Pi

Cette voie de maintenance s’adresse à une carte reconnue sous MicroPython, avec console série accessible et une seule cible par dossier de travail. Le script utilise le chargeur ROM du Pico et vérifie le fabricant, le mode USB, le numéro du composant et la taille de flash. Vérifier localement les informations du périphérique avant de les reporter dans la configuration.

Sur le Pi, lire le nom d’hôte et l’identité de la carte. Remplacer le port d’exemple par celui de la carte si nécessaire.

```sh
hostname
ls -l /dev/serial/by-id/
ls /sys/bus/usb/devices/
cat /sys/bus/usb/devices/1-1/{idVendor,idProduct,product,serial}
```

Sur le PC, définir un alias OpenSSH pour ce Pi, par exemple `darwin-pi`. Vérifier l’empreinte de l’hôte par un canal de confiance avant le premier accès. Le lanceur utilise une clé SSH déjà autorisée et refuse une identité d’hôte inconnue ou modifiée.

Créer la configuration **locale**, hors du suivi Git.

```powershell
New-Item -ItemType Directory -Force private | Out-Null
Copy-Item target.example.json private/target.json
```

Sous Linux, les commandes équivalentes sont `mkdir -p private` et `cp target.example.json private/target.json`. Ne pas remplacer un fichier de configuration existant sans en contrôler la cible.

| Champ | Valeur à saisir |
| --- | --- |
| `ssh` | Alias du poste dans le fichier de configuration OpenSSH. |
| `hostname` | Nom exact retourné par la commande hostname sur le Pi. |
| `usb` | Port physique Linux comme `1-1` ou `1-1.3`. |
| `serial` | Les seize chiffres hexadécimaux en minuscules de la carte. |

Sur le poste de développement, relire [le script privilégié](../ops/prepare-pi.sh). L’étape suivante crée un compte système dédié, une règle udev et un service DARWIN. Le compte SSH reste propriétaire du dossier de déploiement. Le mot de passe sudo éventuel se saisit dans le terminal du Pi.

```sh
python tools/pi.py authorize
python tools/pi.py stage
python tools/pi.py board info
```

Le premier appel possède aussi un lanceur Windows, [Autoriser-DARWIN.cmd](../Autoriser-DARWIN.cmd). Le service attend la livraison du collecteur. L’étape de préparation copie les outils de maintenance dans `~/darwin-install` sur le Pi. Elle ne charge encore aucun firmware.

Si la carte tourne sous MicroPython, sauvegarder les quatre Mio. Cette étape interrompt le programme MicroPython pendant la lecture et redémarre la carte.

```sh
python tools/pi.py backup
```

Vérifier la présence de `private/original.bin` et de `private/original.sha256`. Le script conserve aussi une copie sous le compte SSH du Pi. La procédure de chargement ci-dessous exige ces sauvegardes. Elle ne doit pas servir pour une carte déjà passée en UF2 par l’autre voie.

```sh
python tools/pi.py flash
```

Une carte placée manuellement sous DARWIN peut utiliser les commandes `authorize` et `stage` avec son numéro de série. Passer alors directement à l’observatoire. Les mises à jour à distance qui vérifient la copie MicroPython d’origine restent réservées aux installations ayant effectué la sauvegarde initiale.

## 4. Installer le collecteur et ouvrir le navigateur

```sh
python tools/deploy.py
python tools/admin.py status
python tools/observatory.py
```

Le lancement du service peut prendre quelques dizaines de secondes. Vérifier les champs `online`, `status.firmware`, `status.led` et `status.gen`. Le compteur augmente lorsque `paused` vaut zéro. Sous Windows, [Observatoire.cmd](../Observatoire.cmd) ouvre le tunnel et le navigateur.

Le collecteur crée une clé privée sur le Pi et en garde une copie sur le poste de déploiement. Il écoute sur la boucle locale IPv4 du Pi. Il n’y a aucun besoin de rediriger le port 18635 sur Internet. Pour utiliser un autre réseau, passer par une route SSH privée ou un VPN déjà configuré.

## 5. Buzzer facultatif

**Le dépôt ne fournit aucune attestation matérielle.** Un nouveau collecteur ne peut pas activer les alertes sans une validation locale propre à son montage. Le profil de l’étude ne prouve pas la compatibilité électrique d’un autre circuit.

Sur la carte testée, GP18, broche 24, commandait un transistor actif à l’état haut. Un buzzer passif externe était alimenté séparément depuis le rail de la carte. Ne jamais alimenter directement une bobine avec le GPIO. Vérifier les tensions nominales et de crête, le courant, les résistances, le transistor et sa protection de coupure avec les fiches des composants. Le rapport cyclique ne limite pas la tension de crête.

La [procédure sonore](son.md) décrit les contrôles d’installation et les événements qui autorisent l’alerte. Pour rester en mode silencieux, ne rien installer sur GP18.

## 6. Exploitation et secours

Voir le [manuel](administration.md) pour les commandes, les plafonds, la sauvegarde et la reprise. La première ouverture doit s’effectuer sur un appareil dédié. Les tests de compatibilité du dépôt n’autorisent aucune écriture à distance et ne remplacent pas une validation physique de l’équipement.
