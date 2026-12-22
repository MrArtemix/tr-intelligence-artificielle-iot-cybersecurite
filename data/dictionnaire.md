# Dictionnaire des données communes (TR2, TR3, TR4)

Ce dossier contient les données partagées par TR2, TR3 et TR4. Elles sont produites une seule fois par `TR3_robustesse/01_splits.py` et ne sont plus modifiées ensuite.

## Fichiers

| Fichier | Contenu | Lignes |
|---|---|---:|
| `raw/iot23/*.conn.log.labeled` | Journaux Zeek étiquetés d'IoT-23, un par capture (10 captures) |, |
| `raw/iot23/SHA256SUMS.txt` | Empreintes SHA-256 des journaux téléchargés | 10 |
| `raw/iot23/TELECHARGEMENT.txt` | Adresses exactes de téléchargement, capture par capture |, |
| `raw/SMSSpamCollection` | Corpus SMS de TR5, tel que distribué par l'UCI | 5 574 |
| `dataset.csv.gz` | Flux échantillonnés de toutes les captures, avec étiquette, capture, rôle et partition | 109 739 |
| `partitions.csv` | Clé `(capture, uid)` et partition de chaque flux : la référence figée | 109 739 |
| `effectifs_bruts.csv` | Flux bénins et malveillants par capture, avant échantillonnage | 17 |
| `effectifs_partitions.csv` | Flux bénins (`0`) et malveillants (`1`) par partition | 6 |
| `effectifs_partitions_par_capture.csv` | Même chose, détaillé par capture | 31 |
| `sms.csv.gz` | Corpus SMS nettoyé, avec gabarit, pli et partition (TR5) | 5 574 |

Le PCAP de TR1 (`raw/2018-12-21-15-50-14-192.168.1.195.pcap`) n'est pas redistribué avec le livrable : voir `TR1_extraction/01_tshark.sh`.

## Colonnes de `dataset.csv.gz`

### Variables d'entrée des modèles

| Colonne | Type | Description |
|---|---|---|
| `duration` | réel (s) | Durée de la connexion selon Zeek ; vide pour certaines connexions sans réponse |
| `orig_bytes` | entier | Octets de charge utile envoyés par l'initiateur |
| `resp_bytes` | entier | Octets de charge utile envoyés par le répondeur |
| `missed_bytes` | entier | Octets perdus par le capteur (trous de séquence TCP) |
| `orig_pkts` | entier | Paquets envoyés par l'initiateur |
| `orig_ip_bytes` | entier | Octets IP (en-têtes compris) envoyés par l'initiateur |
| `resp_pkts` | entier | Paquets envoyés par le répondeur |
| `resp_ip_bytes` | entier | Octets IP envoyés par le répondeur |
| `id.resp_p` | entier | Port de destination. Traité comme un nombre ; c'est le principal raccourci du modèle (TR4, ablation) |
| `proto` | texte | Protocole de transport : `tcp`, `udp`, `icmp` |
| `service` | texte | Protocole applicatif reconnu par Zeek (`dns`, `http`, `ssh`…) ; `absent` si aucun |
| `conn_state` | texte | État final de la connexion selon Zeek (`S0` : tentative sans réponse ; `SF` : ouverture et fermeture normales ; `REJ` : refus…) |
| `history` | texte | Suite des événements TCP vus (`S` : SYN de l'initiateur, `h` : SYN-ACK du répondeur, `D`/`d` : données…) |

Les valeurs « - » de Zeek sont lues comme manquantes. Le prétraitement (imputation, mise à l'échelle, encodage) est appris dans le pipeline, sur la partition d'apprentissage seulement.

### Colonnes exclues des modèles

| Colonne | Raison |
|---|---|
| `ts` | Horodatage : il sert au découpage chronologique, pas à la décision |
| `uid` | Identifiant de connexion Zeek ; avec `capture`, il forme la clé de `partitions.csv` |
| `id.orig_h`, `id.resp_h` | Adresses IP : elles identifient la capture et le laboratoire, pas le comportement |
| `id.orig_p` | Port source, éphémère et sans signification |
| `local_orig`, `local_resp`, `tunnel_parents` | Vides ou constants dans IoT-23 |
| `label`, `detailed-label` | Étiquettes. `detailed-label` est le type d'attaque (multiclasse, TR4) ; la capture 34-1 l'appelle `det_label`, renommé à la lecture |
| `capture` | Nom de la capture d'origine ; sert de groupe en TR3 |
| `y` | Cible binaire : 1 si `label` commence par « Malicious », 0 sinon |
| `role` | `dev`, `env` (capture inédite) ou `unknown` (famille inconnue), d'après `config.yaml` |
| `split` | Partition, voir ci-dessous |

## Partitions

| Partition | Origine | Usage |
|---|---|---|
| `train` | 50 % les plus anciens de chaque capture de développement | Apprentissage (TR2, TR3, TR4) |
| `val` | 20 % suivants | Choix des modèles, des seuils, des variables |
| `test_tr2` | 15 % suivants | Test unique de TR2 |
| `test_tr4` | 15 % les plus récents | Test unique de TR4 |
| `env` | Captures 34-1 (Mirai) et Honeypot 7-1 (Somfy), entières après échantillonnage | Environnement inédit, TR3 |
| `unknown` | Capture 3-1 (Muhstik) | Famille inconnue, TR3 et TR4 |

Échantillonnage : au plus 20 000 flux par capture et par classe (graine 42). Une capture qui compte moins de 30 flux malveillants ne peut pas servir à évaluer les attaques ; c'est pourquoi 20-1 et 21-1 sont en développement et 34-1 en environnement inédit.
