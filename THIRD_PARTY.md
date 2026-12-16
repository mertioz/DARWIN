# Composants tiers

Le code original de DARWIN, sa documentation et les données de l’expérience publiées ici sont proposés sous [Apache 2.0](LICENSE). Les composants tiers conservent leurs propres licences. Les marques et les noms de produits appartiennent à leurs titulaires.

## Éléments inclus

| Composant | Fichier | Licence et attribution |
| --- | --- | --- |
| [Manrope](https://github.com/googlefonts/manrope) | `host/web/manrope.woff2` | [SIL Open Font License 1.1](docs/licenses/manrope-OFL.txt), The Manrope Project Authors |
| [IBM Plex Mono](https://github.com/IBM/plex) | `host/web/mono.woff2` | [SIL Open Font License 1.1](docs/licenses/ibm-plex-mono-OFL.txt), IBM Corp. |

Les deux polices sont servies par l’observatoire lui-même. Le navigateur n’envoie pas de requête à un service de polices externe.

## Outils et dépendances téléchargés séparément

- Le [Pico SDK](https://github.com/raspberrypi/pico-sdk/tree/2.3.1) fournit les bibliothèques liées au firmware. Voir sa [notice BSD](docs/licenses/pico-sdk.txt) et les mentions propres aux fichiers du SDK.
- Le périphérique USB utilise [TinyUSB](https://github.com/hathach/tinyusb) sous [licence MIT](docs/licenses/tinyusb.txt).
- Le pilotage de la LED embarquée utilise le [pilote CYW43](https://github.com/georgerobotics/cyw43-driver). Ses [conditions Raspberry Pi](docs/licenses/cyw43-driver-RP.txt) s’appliquent aux composants matériels prévus par cette licence. Vérifier également les conditions des fichiers fournis par les fabricants avant de redistribuer un binaire.
- Les outils de compilation, [picotool](https://github.com/raspberrypi/picotool), Arm GNU Toolchain, LLVM-MinGW et les paquets Python sont installés séparément. Les notices [LLVM-MinGW](docs/licenses/llvm-mingw.txt) et [MinGW runtime](docs/licenses/mingw-runtime.txt) accompagnent la documentation.

Ce dépôt distribue les sources du laboratoire. Il ne contient ni SDK complet, ni compilateur, ni exécutable de maintenance, ni firmware précompilé.
