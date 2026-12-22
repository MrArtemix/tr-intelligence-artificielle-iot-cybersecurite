# STATUS. TR1 Du paquet réseau à la caractéristique

**État : terminé.** Il reste deux captures d'écran Wireshark à faire sur un poste avec interface graphique (voir `README.md` de ce dossier).

## Exécution

| Étape | Commande | Résultat |
|---|---|---|
| Extraction des champs | `bash TR1_extraction/01_tshark.sh data/raw/2018-12-21-15-50-14-192.168.1.195.pcap` | 157 206 trames dans `results/packets.csv` (TShark 4.2.2) |
| Flux et fenêtres | `PYTHONPATH=. python TR1_extraction/02_features.py` | 6 375 flux, avec la méthode maison comme avec NFStream 6.6.0 ; fenêtres de 10 s et de 60 s |
| Comparaisons | `PYTHONPATH=. python TR1_extraction/03_compare.py` | 0 flux en désaccord ; sensibilité à la politique ; fragments ; cinq flux ; figures |

Empreintes SHA-256 du PCAP source et de l'extrait : `results/sha256.txt`.

## Erratum par rapport à la version précédente

Une première version de TR1 avait été produite sans TShark ni NFStream, avec une extraction de secours en Python. Celle-ci comptait les fragments IP comme des datagrammes UDP complets et lisait des « ports » dans leur charge utile : 195 532 paquets et 6 381 flux. Ces chiffres sont faux et ont été abandonnés. Tous les résultats actuels viennent de TShark et de NFStream.

## Corrections apportées au rapport

- L'inondation UDP commence à la trame 129 250 ; la fragmentation représente 80,6 Mo sur 57 489 trames.
- NFStream produit 86 colonnes.
- Le SYN initial est retransmis cinq fois ; NTP revient toutes les 66 à 69 s.
- La trame 20 (`GET /mips`) a pour longueurs 215, 201 et 149 octets (trame, IP, charge TCP).

## Checklist du sujet

- [x] 1 PCAP, topologie, provenance : rapport §3 ; `results/README_capture34.md` (fiche d'origine IoT-23) ; `results/sha256.txt`
- [~] 2 Wireshark, trame, paquet, charge utile : `figures/wireshark_trame19.jpg` et rapport §5.1. Deux vues restent à capturer (`README.md`)
- [x] 3 TShark et flux, politique documentée : `01_tshark.sh`, `02_features.py`, rapport §4 ; `results/sensibilite_politique.csv`
- [x] 4 Au moins 10 caractéristiques, 5 familles, 3 niveaux : rapport, tableau 3 ; `dictionnaire.md`
- [x] 5 Deux fenêtres et deux méthodes : `results/comparaison_methodes.csv`, `results/appariement_flux.csv`, `results/comparaison_fenetres.csv`
- [x] 6 Atypiques, coût, trafic chiffré, propositions : `results/atypiques.csv`, rapport §6
- [x] Livrables : lien du PCAP (rapport §3), CSV des champs, CSV des flux, dictionnaire, code, rapport, schéma (`figures/chaine_extraction.png`)
