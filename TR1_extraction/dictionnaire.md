# Dictionnaire de données. TR1

Source : PCAP `2018-12-21-15-50-14-192.168.1.195.pcap` de la capture IoT-23 34-1 (Mirai), dans `data/raw/`, non redistribué. `editcap` garde les 200 000 premières trames (`results/head.pcap`, environ 20 heures de trafic) ; TShark y applique le filtre `ip && (tcp || udp) && !icmp`, ce qui donne les 157 206 trames de `results/sample.pcap`.

## Fichiers produits

| Fichier | Produit par | Contenu |
|---|---|---|
| `results/head.pcap`, `results/sample.pcap` | `01_tshark.sh` | Extraits du PCAP (200 000 trames, puis 157 206 après filtrage). Ils ne sont pas joints au livrable et se régénèrent avec le script |
| `results/sha256.txt` | `01_tshark.sh` | Empreintes du PCAP source et de l'extrait |
| `results/tshark_version.txt` | `01_tshark.sh` | Version de TShark (4.2.2) |
| `results/packets.csv` | `01_tshark.sh` | Une ligne par trame (157 206), champs ci-dessous |
| `results/flows_maison.csv` | `02_features.py` | Flux bidirectionnels de la méthode 2 (6 375) |
| `results/flows_nfstream.csv` | `02_features.py` | Flux NFStream, méthode 3 (6 375 ; 86 colonnes) |
| `results/fenetres_10s.csv`, `results/fenetres_60s.csv` | `02_features.py` | Agrégats par adresse source et fenêtre de temps |
| `results/comparaison_methodes.csv` | `02_features.py` | Temps, mémoire, nombre de flux et de paquets pour les méthodes 2 et 3 |
| `results/comparaison_fenetres.csv` | `02_features.py` | Statistiques descriptives des agrégats à 10 s et 60 s |
| `results/atypiques.csv` | `02_features.py` | Part de flux hors de [Q1 − 1,5 IQR ; Q3 + 1,5 IQR], par variable |
| `results/appariement_flux.csv` | `03_compare.py` | Appariement flux à flux entre méthodes 2 et 3 |
| `results/flux_differents.csv` | `03_compare.py` | Flux en désaccord entre les deux méthodes (vide : aucun) |
| `results/sensibilite_politique.csv` | `03_compare.py` | Nombre de flux selon les délais d'inactivité et de durée active |
| `results/fragments.csv` | `03_compare.py` | Fragments IP par destination et par rang |
| `results/cinq_flux.csv`, `results/cinq_flux_tshark.txt` | `03_compare.py` | Cinq flux suivis sous chaque méthode et chaque politique |
| `results/environment.json`, `results/run.log` | scripts | Versions et journal d'exécution |
| `figures/*.png` | `03_compare.py`, Graphviz | Figures du rapport ; `wireshark_trame19.jpg` est une capture d'écran faite dans Wireshark |

## `packets.csv` (méthode 1, TShark)

| Colonne | Description |
|---|---|
| `frame.number` | Numéro de trame dans l'extrait |
| `frame.time_epoch` | Horodatage (secondes depuis 1970, UTC) |
| `frame.len` | Longueur de la trame sur le fil (octets) |
| `ip.src`, `ip.dst` | Adresses IPv4 |
| `ip.len` | Longueur du datagramme IP |
| `ip.proto` | Protocole (6 : TCP, 17 : UDP, 1 : ICMP) |
| `tcp.srcport`, `tcp.dstport`, `udp.srcport`, `udp.dstport` | Ports TCP ou UDP. Pour un datagramme fragmenté, TShark réassemble par défaut et n'attache l'en-tête UDP qu'au dernier fragment (rapport, flux F1) |
| `tcp.flags.syn`, `tcp.flags.ack` | Drapeaux TCP |
| `tcp.len`, `udp.length` | Taille de la charge utile TCP, longueur UDP |

Une trame correspond à une ligne. L'extraction garde le réassemblage IP par défaut de TShark ; la variante sans réassemblage (`-o ip.defragment:FALSE`) n'est utilisée que dans `03_compare.py`, pour l'analyse de la fragmentation.

## `flows_maison.csv` (méthode 2)

Clé : 5-uplet non orienté (deux couples adresse:port triés, plus le protocole). Un flux se termine après 15 s sans paquet, ou après 120 s de durée active.

| Colonne | Description |
|---|---|
| `flow_id` | Numéro du flux |
| `key` | Clé « a:port\|b:port\|proto » |
| `start`, `end` | Horodatages du premier et du dernier paquet |
| `pkts`, `bytes` | Nombre de trames et somme de `frame.len` |
| `len_mean`, `len_std` | Moyenne et écart-type de la longueur des trames |
| `iat_mean`, `iat_std` | Moyenne et écart-type des délais entre paquets (s) ; vides pour un flux d'un seul paquet |
| `fwd_ratio` | Part des paquets envoyés par l'émetteur du premier paquet |
| `bwd_bytes` | Octets envoyés dans le sens retour |
| `duration_s` | `end − start` |
| `bytes_per_s` | Débit ; vide si la durée est nulle |

## `flows_nfstream.csv` (méthode 3)

Colonnes de NFStream 6.6.0, documentées sur https://www.nfstream.org/docs/api. Les principales : `src_ip`, `dst_ip`, `src_port`, `dst_port`, `protocol`, `bidirectional_packets`, `bidirectional_bytes`, `bidirectional_duration_ms`, `src2dst_*` et `dst2src_*` (par sens), `bidirectional_syn_packets` et autres compteurs de drapeaux, `application_name` (nDPI), `expiration_id` (0 : inactivité, 1 : durée active, −1 : fin de fichier). Paramètres : inactivité 15 s, durée active 120 s, `accounting_mode = 0` (octets de la trame), 20 paquets disséqués par nDPI.

## `fenetres_10s.csv` et `fenetres_60s.csv`

| Colonne | Description |
|---|---|
| `ip.src` | Équipement émetteur |
| `window` | Numéro de fenêtre : `floor(epoch / durée)` |
| `pkts`, `bytes` | Trames et octets émis dans la fenêtre |
| `n_dst` | Nombre de destinations distinctes |
| `n_dport` | Nombre de ports de destination distincts |
| `syn_ratio` | Part des trames qui sont des SYN sans ACK (ouvertures de connexion) |

## `appariement_flux.csv`

Chaque flux est apparié par sa clé et son rang d'apparition. On y trouve : `presence` (les deux méthodes ou une seule), `pkts_*`, `octets_*`, `duree_s_*` et `part_aller_*` pour chaque méthode, `emetteur_*`, `syn_nf`, `application_nf`, `fin_de_flux_nf`, les écarts (`ecart_pkts`, `ecart_octets`, `ecart_duree_ms`) et `sens_inverse` (les deux méthodes ne retiennent pas le même émetteur).

## `sensibilite_politique.csv` et `fragments.csv`

- `idle_s`, `active_s` : délais d'inactivité et de durée active (s) ; `flux`, `paquets` : effectifs obtenus avec NFStream ; `flux_1_paquet` : flux réduits à un paquet ; `duree_mediane_s` : durée médiane.
- `ip.dst`, `ip.proto` : destination et protocole des fragments ; `rang_fragment` : premier, intermédiaire ou dernier ; `fragments` : nombre ; `octets` : somme de `frame.len`.
