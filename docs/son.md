# Alertes de découverte

Le buzzer est facultatif. La recherche, le contrôle des programmes et la sauvegarde restent utilisables sans lui. Le Raspberry Pi ne commande jamais directement le transistor. Le Pico produit un signal borné via son périphérique PIO.

## Déclenchement

1. Un cycle se termine. Le Pi demande au Pico de réévaluer les deux généralistes sur quatre séries de contrôle. Les six tâches fixes comptent dans la moyenne.
2. Le meilleur programme doit atteindre 75 % en moyenne, au moins 72 % dans chaque série et 50 % par épreuve. La première référence est silencieuse.
3. Il doit améliorer la moyenne d’au moins un point ou économiser au moins trois unités de coût sans perdre de score. La structure active et la signature des réponses sont comparées aux découvertes déjà acceptées.
4. Le collecteur valide la transaction SQLite puis relit le programme par une seconde connexion. Il contrôle l’empreinte et relit aussi un export JSON indépendant.
5. Le Pico reçoit l’acquittement du relevé et vérifie la branche, le CRC et le contrôle en mémoire. Les commandes série arbitraires ne sont pas exposées par l’interface web.

Les mutations intermédiaires, les points de reprise et les copies répétées ne déclenchent pas de signal. Un envoi interrompu reste incertain et ne provoque pas de nouvelle diffusion automatique. Ce protocole privilégie l’absence de doublons.

## Matériel et validation

Le profil du firmware suppose un étage externe **actif à l’état haut** sur GP18, broche 24 du Pico 2 W. Le montage doit accepter une commande à 2 700 Hz. Les trois profils émettent onze bips sur dix secondes. La lecture numérique du niveau haut et du niveau bas contrôle le GPIO, sans mesurer la tension du transducteur, le courant ou le niveau acoustique.

Avant tout signal, faire confirmer la compatibilité du transducteur, de son alimentation, du transistor, de sa commande, de sa protection de coupure et des résistances. Vérifier le [brochage du Pico 2 W](https://pip.raspberrypi.com/categories/1088-raspberry-pi-pico-2-w) et la [documentation du type de transducteur](https://www.sameskydevices.com/blog/buzzer-basics-technologies-tones-and-driving-circuits). Les valeurs d’un autre montage ne permettent pas de conclure à la sécurité du vôtre. Garder la source sonore éloignée de l’oreille.

Après validation électrique uniquement, le technicien peut réserver temporairement le port série sur le Pi. L’alias SSH est un exemple. La maintenance expire au bout de trois minutes et le Pico continue ses calculs.

```sh
ssh darwin-pi "touch /opt/darwin/maintenance"
python tools/admin.py status
```

Attendre que la raison de déconnexion du collecteur soit `maintenance`. Le firmware limite la commande de mise en service à un essai par démarrage. La commande suivante produit le **profil fort pendant dix secondes**. Elle ne s’exécute jamais lors des tests logiciels.

```sh
python tools/pi.py usb STATUS "COMMISSION GP18 SERIES" WAIT=11 STATUS
```

Rendre le port à l’observatoire, même si le contrôle échoue.

```sh
ssh darwin-pi "unlink /opt/darwin/maintenance"
```

La commande doit être acceptée. Vérifier une incrémentation de `audio.done`, onze tonalités terminées, aucune erreur et une durée proche de dix secondes. Confirmer l’audibilité à distance raisonnable. En cas de doute, garder le son désactivé.

## Attestation locale

Le [collecteur](../host/collector.py) lit au démarrage une attestation privée `/opt/darwin/gp18.json`. Le fichier est à créer par l’administrateur du montage validé, en utilisant les valeurs réellement obtenues. Il doit être lisible par le groupe `darwin-lab` et inaccessible aux autres comptes.

| Champ JSON | Preuve correspondante |
| --- | --- |
| `firmware` | Version du firmware qui a produit le signal. |
| `pin` | Numéro du GPIO effectivement connecté. |
| `tones`, `errors` | Compteurs réellement lus après l’essai. |
| `user_protection` | Booléen attestant la vérification humaine de la protection du circuit. |
| `heard_short` | Booléen attestant l’écoute des bips brefs. |

Ne pas recopier une attestation d’une autre carte. Redémarrer uniquement le service DARWIN, puis contrôler le champ `sound.commissioned`. Les réglages de l’interface deviennent alors accessibles dans **Système**. Le mode **Muet** persiste. Le bouton **Arrêter la séquence** conserve le réglage pour la prochaine découverte.

Avant de modifier le câblage, désactiver le son, retirer l’attestation de l’installation et mettre le montage hors tension selon une procédure sûre.
