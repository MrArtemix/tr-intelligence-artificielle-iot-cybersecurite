# TR1. Reproduction et captures Wireshark

## Reproduire

Depuis la racine du projet, avec TShark (4.2 ou plus récent) et NFStream installés :

```bash
# 1. Télécharger le PCAP de la capture 34-1 (environ 120 Mo) dans data/raw/
#    https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/CTU-IoT-Malware-Capture-34-1/
bash TR1_extraction/01_tshark.sh data/raw/2018-12-21-15-50-14-192.168.1.195.pcap
PYTHONPATH=. python TR1_extraction/02_features.py
PYTHONPATH=. python TR1_extraction/03_compare.py
```

Vérifier les empreintes avec `results/sha256.txt` : le PCAP source doit commencer par `92ec7e2f…` et l'extrait `sample.pcap` par `de2d377d…`. Les fichiers PCAP ne sont pas joints au livrable (licence et taille) : ils se régénèrent avec ces commandes.

## Captures d'écran Wireshark à réaliser

La première vue (trame 19) figure déjà dans `figures/wireshark_trame19.jpg`. Les deux suivantes se font en quelques minutes dans Wireshark, en ouvrant `results/sample.pcap`.

**Vue 2, en-têtes IP et TCP d'un SYN.** Filtre `frame.number == 10`. Dérouler « Internet Protocol Version 4 » et « Transmission Control Protocol ». Valeurs à faire apparaître : trame de 74 octets ; IP 192.168.1.195 → 185.244.25.235, TTL 64, en-tête IP de 20 octets, longueur totale 60 ; TCP 41040 → 80, drapeau SYN seul, fenêtre 29 200, en-tête TCP de 40 octets (options), charge utile nulle. Enregistrer sous `figures/wireshark_syn_trame10.png`.

**Vue 3, charge utile.** Filtre `frame.number == 20`. Dérouler « Hypertext Transfer Protocol » et afficher le panneau des octets. Valeurs à faire apparaître : trame de 215 octets, paquet IP de 201 octets, charge TCP de 149 octets ; requête `GET /mips` avec l'agent `Wget/1.18 (linux-gnueabihf)`. Enregistrer sous `figures/wireshark_charge_trame20.png`.

Insérer ensuite les deux images dans `rapport_TR1.md`, §5.1, à la place de la phrase « Le guide prévoyait deux autres vues… », avec une légende du type de celle de la figure 2.
