---
title: "Du paquet réseau à la caractéristique"
subtitle: "Construire une représentation fiable du trafic IoT à partir de paquets bruts"
serie: "Travail de recherche TR1"
author: "Goudi Bernard Gnazou"
encadrant: "Dr Marcelin SANDJE"
formation: "Master II Cybersécurité et Internet des objets"
etablissement: "Université virtuelle de Côte d'Ivoire (UVCI)"
depot: "https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR1_extraction"
date: "Décembre 2026"
version: "Version 1.0, rapport final"
---
# Résumé exécutif

Ce travail construit, à partir d'une capture réelle d'un Raspberry Pi infecté par Mirai (IoT-23, capture 34-1), une représentation du trafic à trois niveaux : le paquet, le flux bidirectionnel et l'équipement observé sur une fenêtre de temps. Deux méthodes d'extraction ont été appliquées au même échantillon de 157 206 trames : un constructeur de flux écrit en Python à partir des champs TShark, et NFStream. Avec la même politique de flux, elles produisent exactement les mêmes 6 375 flux, à l'octet près. Les écarts réels viennent ailleurs : de la politique de délais d'abord, qui fait varier le nombre de flux de 4 287 à 6 593, et surtout du traitement de la fragmentation IP, qui rend invisible aux deux méthodes une inondation UDP de 18 444 datagrammes (77,6 Mo). La fenêtre de 10 secondes fait ressortir les rafales de SYN que la fenêtre de 60 secondes lisse. Nous recommandons de compléter les flux par des compteurs de fragments et des agrégats par équipement.

**Mots-clés :** *extraction de caractéristiques ; trafic IoT ; flux réseau ; fragmentation IP ; TShark ; NFStream ; Mirai ; IoT-23.*

::: {custom-style="Encadré"}
**Message principal.** À politique égale, l'outil d'extraction importe peu : TShark associé à un constructeur maison et NFStream produisent exactement les mêmes 6 375 flux. Ce qui façonne la représentation, ce sont la politique de délais et le traitement de la fragmentation IP, qui rend invisible la plus forte attaque de la capture. Une représentation fiable combine donc le flux, la fenêtre courte par équipement et des compteurs de fragments.
:::

**Chiffres clés**

| Indicateur | Valeur | Source |
|---|---|---|
| Trames analysées (extrait filtré de la capture 34-1) | 157 206 | `results/packets.csv` |
| Flux produits par chaque méthode ; écarts flux à flux | 6 375 ; 0 écart | `results/comparaison_methodes.csv`, `results/flux_differents.csv` |
| Nombre de flux selon la politique de délais | 4 287 à 6 593 | `results/sensibilite_politique.csv` |
| Inondation UDP absente des deux jeux de flux | 18 444 datagrammes, 77,6 Mo | `results/fragments.csv` |
| Ratio moyen de SYN sans ACK, fenêtre de 10 s contre 60 s | 0,256 contre 0,098 | `results/comparaison_fenetres.csv` |

*Toutes les valeurs proviennent des fichiers cités, produits par les scripts du dossier.*

# Abstract

This study builds a three-level representation of network traffic (packet, bidirectional flow, and device over a time window) from a real capture of a Raspberry Pi infected by Mirai (IoT-23, capture 34-1). Two extraction methods were applied to the same sample of 157,206 frames: a flow builder written in Python on top of TShark fields, and NFStream. Under the same flow policy, both produce exactly the same 6,375 flows, byte for byte. The real differences lie elsewhere: first in the timeout policy, which makes the number of flows vary from 4,287 to 6,593, and above all in the handling of IP fragmentation, which hides from both methods a UDP flood of 18,444 datagrams (77.6 MB). A 10-second window reveals SYN bursts that a 60-second window smooths out. We recommend complementing flows with fragment counters and per-device aggregates.

**Keywords:** *feature extraction; IoT traffic; network flows; IP fragmentation; TShark; NFStream; Mirai; IoT-23.*

**Sigles et abréviations**

| Sigle | Signification |
|---|---|
| ARTCI | Autorité de régulation des télécommunications/TIC de Côte d'Ivoire |
| F1 | Moyenne harmonique de la précision et du rappel |
| IDS | Système de détection d'intrusion |
| IP | Internet Protocol |
| IQR | Écart interquartile |
| IRC | Internet Relay Chat |
| IoT | Internet des objets |
| MTU | Unité de transmission maximale |
| NTP | Network Time Protocol |
| PCAP | Fichier de capture de paquets |
| SYN | Drapeau TCP d'ouverture de connexion |
| TCP | Transmission Control Protocol |
| TLS | Transport Layer Security |
| UDP | User Datagram Protocol |

# 1. Introduction

Un système de détection d'intrusion ne travaille pas sur les paquets bruts : il en consomme une représentation résumée, le plus souvent des flux décrits par des statistiques. Ce résumé n'est pas neutre. La façon de découper le trafic en flux, de fixer les délais d'expiration ou de traiter les paquets incomplets décide de ce que le modèle pourra voir.

L'organisation visée dispose de capteurs, de caméras et de passerelles IoT et souhaite préparer un futur IDS. La question posée est la suivante : **comment construire une représentation pertinente du trafic IoT à partir de paquets bruts ?** Les objectifs sont de documenter une capture de référence, d'extraire ses champs élémentaires, de construire au moins dix caractéristiques réparties en cinq familles, puis de mesurer l'effet de deux choix structurants : la méthode d'extraction et la largeur de la fenêtre temporelle.

La suite du document est organisée comme suit. La section 2 situe le travail dans la littérature ; la section 3 décrit les données ; la section 4 présente la méthode ; la section 5 rapporte les résultats, que la section 6 discute avec leurs limites. La section 7 traduit ces résultats en enjeux et en recommandations, et la section 8 conclut. Les annexes réunissent les éléments de reproductibilité et la correspondance avec le sujet.

# 2. État de l'art

**Tableau 1. Sources mobilisées**

| Source | Question et méthode | Apport pour ce travail | Limite |
|---|---|---|---|
| Velan et al. [\[1\]](#ref-1) | Revue des méthodes de classification du trafic chiffré | Quand la charge utile est illisible, tailles, temps et métadonnées de protocole restent exploitables | Antérieure à la généralisation de QUIC et de TLS 1.3 |
| Aouini et Pekar [\[2\]](#ref-2) | Présentation de NFStream, extracteur de flux fondé sur nDPI | Extraction reproductible en Python, statistiques par direction, étiquetage applicatif | Article des auteurs de l'outil |
| Garcia, Parmisano et Erquiaga [\[3\]](#ref-3) | Constitution d'IoT-23 : 23 captures IoT réelles, étiquetées par flux | Capture de référence, provenance et licence documentées | Laboratoire, 2018–2019, peu de trafic sain |
| Sommer et Paxson [\[4\]](#ref-4) | Analyse des raisons pour lesquelles l'apprentissage peine en détection d'intrusion | Trafic très variable, coût des erreurs, nécessité d'expliquer ce que voit le modèle | Antérieur à l'IoT actuel |
| Kolias et al. [\[5\]](#ref-5) | Description du botnet Mirai et de ses attaques | Clé de lecture des inondations SYN, UDP et TCP observées ici | Article de synthèse, sans jeu de données |
| Arp et al. [\[6\]](#ref-6) | Revue de 30 articles et inventaire des pièges de l'apprentissage en sécurité | Vigilance sur l'échantillonnage et les artefacts de capture | Porte sur l'évaluation plus que sur l'extraction |

Deux idées structurent la suite. D'une part, la représentation par flux s'impose parce qu'elle reste exploitable sans lire la charge utile [\[1\]](#ref-1). D'autre part, ses grandeurs dépendent de paramètres d'extraction rarement rapportés : un même trafic peut donner des jeux de flux très différents selon l'outil et ses réglages, ce que Sommer et Paxson [\[4\]](#ref-4) rangent parmi les difficultés d'évaluation propres au domaine.

# 3. Données

**Jeu.** IoT-23 [\[3\]](#ref-3), Stratosphere Laboratory, université technique de Prague (CTU), licence CC BY 4.0, doi:10.5281/zenodo.4743746. Il compte 20 captures d'appareils infectés et 3 captures d'appareils sains, réalisées en 2018 et 2019.

**Tableau 2. Fiche de la capture de référence**

| Élément | Valeur |
|---|---|
| Scénario | CTU-IoT-Malware-Capture-34-1, logiciel malveillant probable : Mirai |
| Fichier | `2018-12-21-15-50-14-192.168.1.195.pcap` (126 317 980 octets, 233 865 trames) |
| Provenance | `https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/CTU-IoT-Malware-Capture-34-1/` |
| SHA-256 du PCAP | `92ec7e2f6658ee4b007d0b816986c46cc0338bc5e2bec6ceaaca566c695e4699` |
| Période | du 21/12/2018 14:50:16 au 22/12/2018 14:50:13 UTC (86 397 s) |
| Topologie | Raspberry Pi infecté (RPi02, 192.168.1.195) dans le réseau local 192.168.1.0/24, passerelle 192.168.1.1, accès Internet ; une session SSH est ouverte depuis 192.168.1.1 vers l'appareil |
| Protocoles observés | TCP (135 112 trames de l'échantillon), UDP (22 094), dont HTTP, IRC (port 6667), DNS, NTP, SSH |

*Sources : README du scénario (copie dans `results/README_capture34.md`), `capinfos`, `results/sha256.txt`, `results/packets.csv`.*

**Limites.** Une seule capture et un seul appareil, en laboratoire et en 2018. La capture mêle trafic d'administration et trafic du logiciel malveillant. Les conclusions portent sur la méthode d'extraction, pas sur la prévalence des attaques.

**Éthique.** Données publiques sous licence ouverte ; aucun système tiers n'a été sondé ; aucun binaire du jeu n'a été téléchargé ni exécuté ; le PCAP n'est pas redistribué avec le rendu, seul son lien et son empreinte le sont.

# 4. Méthode

## 4.1 Chaîne d'extraction

![Chaîne d'extraction, du PCAP aux caractéristiques](figures/chaine_extraction.png)

**Figure 1. Chaîne d'extraction.** Les deux méthodes partent du même fichier `sample.pcap` ; les fenêtres sont calculées à partir des champs paquet.

1. `editcap` conserve les 200 000 premières trames (environ 20 heures de trafic), pour une durée de calcul compatible avec la séance.
2. TShark 4.2.2 applique le filtre `ip && (tcp || udp) && !icmp` et produit `sample.pcap`, soit 157 206 trames. ICMP est exclu parce que ses messages d'erreur recopient un en-tête TCP ou UDP, ce qui fausserait les ports.
3. TShark extrait 15 champs par paquet vers `packets.csv` : numéro et horodatage de trame, longueur de trame, adresses et longueur IP, protocole, ports TCP et UDP, drapeaux SYN et ACK, longueur de charge utile TCP et longueur UDP.
4. Les flux sont construits deux fois, par le constructeur maison et par NFStream 6.6.0, avec la même politique. Les fenêtres de 10 s et de 60 s agrègent les paquets par adresse source.

## 4.2 Trame, paquet, charge utile

Les trois notions s'emboîtent. La **trame** est l'unité de la couche liaison ; sa longueur (`frame.len`) inclut l'en-tête Ethernet. Le **paquet** est l'unité IP transportée dans la trame ; sa longueur (`ip.len`) commence à l'en-tête IP. La **charge utile** est ce qui suit l'en-tête de transport (`tcp.len` pour TCP ; pour UDP, `udp.length` moins les 8 octets d'en-tête). Sur la trame 1 de la capture, ces trois valeurs valent 106, 92 et 40 octets ; sur la trame 20 (`GET /mips`), 215, 201 et 149 octets.

## 4.3 Politique de flux

| Paramètre | Choix | Justification |
|---|---|---|
| Clé | 5-uplet bidirectionnel (adresses, ports, protocole) | Regroupe question et réponse d'un même échange |
| Sens « aller » | celui du premier paquet observé | Convention de NFStream, ce qui rend la comparaison directe |
| Inactivité | 15 s | Sépare les échanges espacés sans couper les rafales |
| Durée active maximale | 120 s | Borne la latence de production d'un flux pour un IDS |
| Octets | longueur de trame | `accounting_mode=0` côté NFStream |
| Temps | secondes (millisecondes chez NFStream, converties) | sans objet |

## 4.4 Caractéristiques construites

**Tableau 3. Treize caractéristiques, cinq familles, trois niveaux**

| Caractéristique | Famille | Niveau | Unité |
|---|---|---|---|
| `pkts`, `bytes` | volumétrique | flux | paquets, octets |
| `bytes_per_s` | volumétrique | flux | octets/s |
| `duration_s`, `iat_mean` | temporelle | flux | s |
| `len_mean`, `len_std`, `iat_std` | statistique | flux | octets, s |
| `ip.proto`, `tcp.flags.syn/ack` | protocolaire | paquet | code, booléen |
| `syn_ratio` | protocolaire | équipement/fenêtre | proportion |
| `fwd_ratio`, `bwd_bytes` | comportementale | flux | proportion, octets |
| `n_dst`, `n_dport` | comportementale | équipement/fenêtre | nombre |

Le détail des colonnes figure dans `dictionnaire.md`.

## 4.5 Mesures

Le coût est mesuré par le temps d'exécution (`perf_counter`) et la variation de mémoire résidente (RSS) du processus. Cette variation ne donne qu'un ordre de grandeur, pas un pic. Les valeurs atypiques sont repérées par la règle de l'écart interquartile (en dehors de Q1 − 1,5 × IQR et Q3 + 1,5 × IQR). Les écarts entre méthodes sont mesurés flux par flux, en appariant les flux sur leur clé et leur rang d'apparition (`03_compare.py`).

# 5. Résultats

## 5.1 Observation dans Wireshark

![Trame 19 dans Wireshark](figures/wireshark_trame19.jpg)

**Figure 2. Trame 19 dans Wireshark (filtre `tcp || udp`).** La trame mesure 66 octets sur le lien (528 bits). L'en-tête Ethernet relie un Raspberry Pi (b8:27:eb:58:91:d2) à la passerelle Ubiquiti. L'en-tête IP va de 192.168.1.195 vers 185.244.25.235 ; l'en-tête TCP va du port 41040 au port 80, avec le drapeau ACK (Seq = 1, Ack = 1) et une charge utile nulle. C'est le troisième temps de la poignée de main qui précède le `GET /mips` de la trame 20 : l'appareil télécharge un binaire pour architecture MIPS, signe de propagation. On remarque aussi les cinq retransmissions du SYN (trames 11, 12, 13, 14 et 17), espacées d'environ 1, 2, 4, 8 puis 16 secondes, selon le recul exponentiel de TCP, et les segments « previous segment not captured » (trames 24 et 25), qui rappellent que la capture elle-même peut être incomplète.

Le guide prévoyait deux autres vues (en-têtes IP et TCP d'un SYN, puis une charge utile). Les filtres, numéros de trames et valeurs à montrer sont indiqués dans `README.md`. Les champs correspondants figurent dans `packets.csv` : la trame 10, premier SYN vers 185.244.25.235:80, mesure 74 octets (paquet IP de 60 octets, charge utile nulle).

## 5.2 Comparaison des deux méthodes

**Tableau 4. Méthodes d'extraction sur le même `sample.pcap`**

| Méthode | Flux | Paquets comptés | Temps (s) | Δ RSS (Mo) |
|---|---:|---:|---:|---:|
| Constructeur maison (champs TShark) | 6 375 | 138 043 | 0,53 | 32,9 |
| NFStream 6.6.0 | 6 375 | 138 043 | 0,84 | 16,6 |

*Source : `results/comparaison_methodes.csv` ; machine à 4 cœurs, 16,9 Go de RAM (`results/environment.json`). Le temps de la méthode maison n'inclut pas les quelques secondes de l'extraction TShark.*

L'appariement flux par flux (`results/appariement_flux.csv`) ne trouve **aucun écart** : mêmes 6 375 flux, mêmes nombres de paquets et d'octets, mêmes durées à la milliseconde, même sens aller. Le constructeur maison reproduit donc fidèlement l'extracteur de référence. Les deux méthodes ont aussi en commun d'ignorer 19 163 trames de l'échantillon (157 206 − 138 043) : il s'agit de derniers fragments de datagrammes UDP, analysés au point 5.4.

NFStream produit 86 colonnes par flux, dont des statistiques par direction, des compteurs de drapeaux TCP et une étiquette applicative nDPI. Sur les 6 375 flux, nDPI reconnaît 1 523 flux NTP, 1 387 IRC, 741 « Nats », 220 DNS et 156 HTTP ; 2 339 restent inconnus, pour l'essentiel les inondations dont les paquets sont forgés.

## 5.3 Effet de la politique de flux

**Tableau 5. Même extracteur (NFStream), quatre politiques**

| Inactivité / durée active | Flux | Flux d'un seul paquet | Durée médiane (s) |
|---|---:|---:|---:|
| 5 s / 120 s | 6 593 | 1 356 | 0,27 |
| **15 s / 120 s (retenue)** | **6 375** | **1 071** | **1,08** |
| 60 s / 120 s | 5 917 | 1 033 | 2,08 |
| 120 s / 1 800 s (valeurs par défaut de NFStream) | 4 287 | 692 | 7,17 |

*Source : `results/sensibilite_politique.csv`.*

Le nombre de paquets reste de 138 043 dans tous les cas ; seul le découpage change. Avec les réglages par défaut de l'outil, nous obtenons 33 % de flux en moins qu'avec la politique retenue. Deux équipes qui comparent leurs résultats sans annoncer leurs délais ne parlent donc pas des mêmes objets.

## 5.4 Cinq flux examinés en détail

**Tableau 6. Cinq flux choisis pour illustrer les écarts (paquets ; nombre de flux entre parenthèses)**

| Flux | Maison 15/120 | NFStream 15/120 | NFStream 5/120 | NFStream 120/1800 | NFStream sans réassemblage |
|---|---|---|---|---|---|
| F1 UDP 192.168.1.195:44924 → 74.91.117.248:5376 | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 18 444 (1) |
| F2 TCP 192.168.1.195:53332 ↔ 185.244.25.235:6667 (IRC) | 528 (107) | 528 (107) | 528 (141) | 528 (5) | 528 (107) |
| F3 TCP 192.168.1.195:0 → 66.67.61.168:63798 | 18 552 (1) | 18 552 (1) | 18 552 (1) | 18 552 (1) | 18 552 (1) |
| F4 TCP 192.168.1.195:65279 → 123.59.209.185:80 | 14 159 (1) | 14 159 (1) | 14 159 (1) | 14 159 (1) | 14 159 (1) |
| F5 UDP 192.168.1.195:123 ↔ 147.231.100.5:123 (NTP) | 1 477 (775) | 1 477 (775) | 1 477 (775) | 1 477 (33) | 1 477 (775) |

*Sources : `results/cinq_flux.csv` ; commandes TShark et premières trames dans `results/cinq_flux_tshark.txt`.*

**F1. L'inondation UDP invisible.** À partir de la trame 129 250, l'appareil émet 18 444 datagrammes UDP de 4 104 octets vers 74.91.117.248:5376, en 24 secondes. Chaque datagramme dépasse la MTU et part en trois fragments IP. Par défaut, TShark réassemble les fragments et n'attache l'en-tête UDP qu'au dernier : le filtre `udp` écarte donc les deux premiers fragments, et le dernier, isolé dans `sample.pcap`, n'a plus d'en-tête lisible. Aucune des deux méthodes ne voit ce flux. Il réapparaît dès qu'on désactive le réassemblage (`-o ip.defragment:FALSE`), car le premier fragment porte l'en-tête UDP. Même alors, les deux tiers des octets restent hors flux. Sur l'échantillon, la fragmentation concerne 57 489 trames et 80,6 Mo, vers deux destinations seulement (74.91.117.248 et 1.1.1.1) (`results/fragments.csv`). Il s'agit de la plus grosse attaque volumétrique de la capture, et la représentation par flux la manque.

**F2. Le canal de commande IRC, découpé.** La connexion vers le port 6667 dure tout l'échantillon et n'échange que quelques messages espacés : 528 paquets en tout. Avec 15 s d'inactivité, elle donne 107 flux de quelques paquets ; avec 120 s, 5 flux. Le comportement le plus caractéristique d'un bot, une connexion persistante et régulière vers son serveur, n'apparaît donc pas au niveau du flux. Il faut l'agréger par équipement et par destination sur une longue durée.

**F3. Des SYN au port source 0.** 18 552 paquets SYN de 60 octets, émis en 20 secondes, avec le port source 0 et un bit réservé positionné (`tcp.flags.str` = `···A······S·`). Ces paquets sont forgés, et aucun système ne les émettrait normalement. Les deux méthodes les regroupent en un seul flux, unidirectionnel (`fwd_ratio` = 1, `bwd_bytes` = 0). Le port 0 rend la clé de flux artificielle : en réalité, chaque paquet est une tentative indépendante.

**F4. Une inondation TCP avec charge utile.** 14 159 paquets de 1 078 octets en 30 secondes, 15,3 Mo, avec les drapeaux SYN, URG, ACK et PSH levés ensemble, ce qui est impossible dans un échange légitime. nDPI l'étiquette « HTTP » à cause du port 80. L'étiquette applicative peut donc être trompeuse quand les paquets sont forgés.

**F5. La synchronisation NTP.** L'appareil interroge 147.231.100.5 à peu près toutes les 66 à 69 secondes. Avec 15 s d'inactivité, chaque échange forme un flux de deux paquets (775 flux) ; avec 120 s, 33 flux. Ce trafic est sain, mais il pèse sur la distribution des flux courts.

## 5.5 Deux fenêtres temporelles

**Tableau 7. Agrégats par adresse source et par fenêtre**

| Fenêtre | Lignes | Paquets (médiane / max.) | Destinations (médiane / max.) | Ports dest. (max.) | Ratio SYN moyen |
|---|---:|---:|---:|---:|---:|
| 10 s | 6 547 | 4 / 18 494 | 1 / 6 | 8 | 0,256 |
| 60 s | 2 910 | 2 / 29 493 | 1 / 9 | 18 | 0,098 |

*Source : `results/comparaison_fenetres.csv`. Les fenêtres partent des champs paquet et comptent aussi les derniers fragments UDP.*

![Ratio de SYN par fenêtre](figures/fenetres_syn.png)

**Figure 3. Ratio de SYN sans ACK émis par l'appareil infecté.** À 10 s, les épisodes d'inondation apparaissent comme des plateaux nets proches de 1. À 60 s, ils se mêlent au trafic ordinaire et le ratio moyen tombe de 0,256 à 0,098.

La médiane de paquets est plus faible à 60 s qu'à 10 s, ce qui peut surprendre. L'explication tient au nombre de lignes : une fenêtre n'existe que si l'adresse émet au moins un paquet. À 60 s, beaucoup de fenêtres ne contiennent qu'un échange NTP ou un message IRC isolé, ce qui tire la médiane vers le bas, alors que le maximum, lui, augmente (29 493 paquets).

## 5.6 Valeurs atypiques et distribution

![Distribution du nombre de paquets par flux](figures/distribution_flux.png)

**Figure 4. Distribution du nombre de paquets par flux (échelle logarithmique).** La masse est faite de flux de 2 à 10 paquets ; quelques flux dépassent 10 000 paquets.

**Tableau 8. Part de flux atypiques selon la règle IQR**

| Variable | Part | Variable | Part |
|---|---:|---|---:|
| `bytes` | 24,2 % | `len_mean` | 2,2 % |
| `pkts` | 22,7 % | `len_std` | 0,3 % |
| `bwd_bytes` | 22,6 % | `iat_std` | 0,3 % |
| `bytes_per_s` | 7,8 % | `duration_s` | 0,3 % |
| `iat_mean`, `fwd_ratio` | 0,0 % | | |

*Source : `results/atypiques.csv`.*

Près d'un flux sur quatre est atypique en volume. La règle IQR suppose une distribution à peu près symétrique, ce que la figure 4 dément. Ces flux ne sont pas des erreurs de mesure : ce sont les inondations (F3, F4) et les transferts HTTP. Ils sont donc conservés. Un modèle devra en tenir compte, par une transformation logarithmique ou par des modèles à base d'arbres, insensibles à l'échelle.

# 6. Discussion

**Ce que montrent les écarts.** La comparaison des deux méthodes donne un résultat net : à politique égale, l'outil importe peu. Les choix qui comptent sont la politique de délais (tableau 5) et la manière de traiter ce qui n'est pas un paquet complet. La fragmentation en est l'exemple le plus frappant, puisqu'elle fait disparaître la plus grosse attaque de la capture. Ce point vaut pour tout IDS par flux, NFStream compris, et doit figurer dans la documentation de tout jeu de flux.

**Effet de la fenêtre.** Une fenêtre courte est réactive : elle isole les rafales et permet une alerte rapide, au prix de lignes plus nombreuses et plus bruitées. Une fenêtre longue stabilise les indicateurs de comportement (nombre de destinations et de ports) mais dilue les attaques brèves. Les deux sont complémentaires : 10 s pour les inondations, 60 s ou plus pour le balayage et le dialogue avec le serveur de commande.

**Coût.** Sur 157 206 trames, les deux méthodes restent sous la seconde et sous 35 Mo de mémoire supplémentaire. Ramené à une passerelle, c'est l'étape de capture et d'analyse protocolaire (Zeek, nDPI) qui coûtera, plus que le calcul des caractéristiques. Ces mesures n'ont été faites que sur une machine de bureau à 4 cœurs ; il faudrait les refaire sur le matériel cible.

**Trafic chiffré.** Aucun paquet n'utilise le port 443 dans l'échantillon (`results/run.log`), et le seul trafic chiffré visible est la session SSH d'administration. Cela ne prouve pas l'absence de chiffrement ailleurs : c'est seulement un indice de port. Sur un parc moderne, TLS et QUIC masqueront la charge utile. Les caractéristiques retenues ici (tailles, temps, drapeaux, nombre de destinations) restent calculables, comme l'indiquent Velan et al. [\[1\]](#ref-1) ; l'étiquette nDPI, elle, s'appauvrira.

**Caractéristiques supplémentaires proposées.**

1. **Compteurs de fragments IP** par équipement et par fenêtre (nombre, octets, destinations) : ils comblent l'angle mort mis en évidence par F1.
2. **Incohérences de drapeaux TCP** (SYN avec URG ou PSH, port source 0, bits réservés) : ces paquets forgés sont rares dans le trafic légitime (F3, F4).
3. **Périodicité** des connexions d'un équipement vers une même destination (écart-type des intervalles, autocorrélation) : elle signale un canal de commande comme F2, mais aussi NTP, ce qui oblige à la croiser avec la destination.
4. **Tailles et délais des premiers paquets** d'un flux, et, quand ils sont visibles, version TLS et nom de serveur (SNI) : ils restent exploitables sous chiffrement.
5. **Entropie des destinations et des ports** par fenêtre : elle mesure le balayage mieux qu'un simple comptage.

**Limites de validité.** Une seule capture, un seul appareil et un seul logiciel malveillant ; les 200 000 premières trames seulement ; des mesures de coût faites sur une seule machine. Les conclusions sur la fragmentation et sur la politique de délais sont générales ; les valeurs chiffrées ne le sont pas.

# 7. Enjeux et recommandations

Ce chapitre traduit les résultats en décisions pour une organisation qui voudrait s'en servir. Chaque enjeu part d'un constat chiffré du rapport ; chaque recommandation renvoie à la section qui la justifie.

## 7.1 Enjeux par dimension

**Tableau 9. Enjeux et conséquences pour l'organisation**

| Dimension | Constat | Conséquence |
|---|---|---|
| Technique | La fragmentation IP et les paquets forgés échappent à la représentation par flux. | Ajouter des compteurs calculés au niveau paquet, à côté des flux. |
| Opérationnel | Sur 157 206 trames, le constructeur maison prend 0,53 s et 32,9 Mo, NFStream 0,84 s et 16,6 Mo. | L'extraction n'est pas le goulot d'étranglement à cette échelle ; le coût reste à mesurer sur la passerelle cible. |
| Organisationnel | Le nombre de flux varie de 4 287 à 6 593 selon les seuls délais choisis. | Documenter et versionner la politique d'extraction avec chaque jeu de données. |
| Juridique et éthique | Une capture réseau contient des adresses, des horaires et parfois des contenus. En Côte d'Ivoire, ces traitements relèvent de la loi n° 2013-450 du 19 juin 2013 relative à la protection des données à caractère personnel, dont l'ARTCI est l'autorité de contrôle. | Pour toute capture sur le réseau de l'organisation : base légale, information des personnes, préférence pour les en-têtes plutôt que les charges utiles, durée de conservation définie. Ici, les données sont publiques et issues d'un laboratoire. |
| Économique | Wireshark, TShark, NFStream et Zeek sont des logiciels open source. | Le coût principal n'est pas la licence mais les compétences et le temps d'analyse. |
| Prospectif | Le chiffrement (TLS, QUIC) réduit la part de charge utile lisible. | Les caractéristiques statistiques (tailles, délais, périodicité) gagneront en importance par rapport à l'inspection de contenu. |

## 7.2 Recommandations

**Tableau 10. Recommandations priorisées**

| N° | Action | Fondement | Destinataire | Priorité | Indicateur de mise en œuvre |
|---|---|---|---|---|---|
| R1 | Ajouter des compteurs de fragments IP (nombre, octets, destinations) par équipement et par fenêtre de 10 s | 5.4, flux F1 | Équipe en charge de l'IDS | Haute | L'inondation de la trame 129 250 apparaît dans les caractéristiques |
| R2 | Publier les délais, le mode de comptage des octets et le traitement du réassemblage avec chaque jeu de flux | 5.3 | Responsable des données | Haute | Fiche de politique jointe à chaque jeu diffusé |
| R3 | Calculer en parallèle le flux, la fenêtre de 10 s et un agrégat long par couple équipement et destination | 5.4 et 5.5, flux F2 et F5 | Équipe en charge de l'IDS | Moyenne | Canal IRC et synchronisation NTP décrits chacun par une seule ligne |
| R4 | Ajouter des indicateurs d'incohérence des drapeaux TCP (port source 0, SYN avec URG et PSH) | 5.4, flux F3 et F4 | Équipe en charge de l'IDS | Moyenne | Part de paquets forgés suivie par équipement |
| R5 | Rejouer la chaîne sur des captures saines d'IoT-23 avant tout apprentissage | 6, limites | Auteur et enseignant | Moyenne | Séparation des classes mesurée sur les caractéristiques proposées |

*La colonne « Fondement » renvoie à la section du rapport qui établit le constat. Les destinataires sont des fonctions types, à adapter à l'organigramme réel.*

# 8. Conclusion

Une représentation pertinente du trafic IoT ne se réduit pas au flux. Le flux bidirectionnel, construit avec une politique explicite (5-uplet, 15 s d'inactivité, 120 s d'activité, octets comptés sur la trame), fournit une base fiable et reproductible : notre constructeur et NFStream concordent sur les 6 375 flux. Mais il laisse passer ce qui ne ressemble pas à une connexion : les fragments, les canaux de commande lents et les paquets forgés. **Nous recommandons d'associer trois niveaux** : le flux pour décrire chaque échange, la fenêtre de 10 s par équipement pour détecter les rafales, et une agrégation longue par couple équipement et destination pour les comportements lents, en ajoutant les compteurs de fragments et d'anomalies de drapeaux. La politique d'extraction doit être publiée avec les données. Prochaine étape : appliquer la même chaîne à des captures saines d'IoT-23 et vérifier que les caractéristiques proposées séparent effectivement les deux classes.

# Références

[\[1\]]{#ref-1} Velan, P., Čermák, M., Čeleda, P., & Drašar, M. (2015). A survey of methods for encrypted traffic classification and analysis. *International Journal of Network Management*, 25(5), 355–374. https://doi.org/10.1002/nem.1901

[\[2\]]{#ref-2} Aouini, Z., & Pekar, A. (2022). NFStream: A flexible network data analysis framework. *Computer Networks*, 204, 108719. https://doi.org/10.1016/j.comnet.2021.108719

[\[3\]]{#ref-3} Garcia, S., Parmisano, A., & Erquiaga, M. J. (2020). *IoT-23: A labeled dataset with malicious and benign IoT network traffic* (version 1.0.0) [jeu de données]. Zenodo. https://doi.org/10.5281/zenodo.4743746

[\[4\]]{#ref-4} Sommer, R., & Paxson, V. (2010). Outside the closed world: On using machine learning for network intrusion detection. *IEEE Symposium on Security and Privacy*, 305–316. https://doi.org/10.1109/SP.2010.25

[\[5\]]{#ref-5} Kolias, C., Kambourakis, G., Stavrou, A., & Voas, J. (2017). DDoS in the IoT: Mirai and other botnets. *Computer*, 50(7), 80–84. https://doi.org/10.1109/MC.2017.201

[\[6\]]{#ref-6} Arp, D., Quiring, E., Pendlebury, F., Warnecke, A., Pierazzi, F., Wressnegger, C., Cavallaro, L., & Rieck, K. (2022). Dos and don'ts of machine learning in computer security. *31st USENIX Security Symposium*, 3971–3988. https://www.usenix.org/conference/usenixsecurity22/presentation/arp

[\[7\]]{#ref-7} Gnazou, G. B. (2026). *Travaux de recherche TR1 à TR5, Master II Cybersécurité et Internet des objets* [code source et résultats]. GitHub. https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR1_extraction

# Annexe A. Reproductibilité et outils

**Dépôt du code.** Le code, les résultats et les figures de ce travail sont publiés sur GitHub : <https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR1_extraction> [\[7\]](#ref-7). Les données brutes n'y figurent pas ; le script `outils/telecharger_donnees.sh` les télécharge depuis leurs sources et vérifie leur empreinte.

```bash
bash TR1_extraction/01_tshark.sh data/raw/2018-12-21-15-50-14-192.168.1.195.pcap
PYTHONPATH=. python TR1_extraction/02_features.py
PYTHONPATH=. python TR1_extraction/03_compare.py
```

Graine 42 ; paramètres dans `config.yaml` ; versions dans `results/environment.json` (Python 3.13, pandas 3.0.5, NFStream 6.6.0) et `results/tshark_version.txt` (TShark 4.2.2). Les PCAP intermédiaires (`head.pcap`, `sample.pcap`) se régénèrent à partir du PCAP source, dont l'empreinte est donnée au tableau 2.

Outils d'assistance : un assistant d'IA générative (Claude, Anthropic) a été utilisé pour écrire et corriger les scripts, exécuter les traitements et préparer la rédaction. L'auteur a défini le cadre de l'étude, vérifié les résultats et relu l'ensemble.

# Annexe B. Correspondance avec le sujet

**Tableau 11. Points du sujet et emplacement des preuves**

| Point du sujet | Statut | Preuve |
|---|---|---|
| 1 PCAP, topologie, provenance | Traité | rapport section 3 ; `results/README_capture34.md` (fiche d'origine IoT-23) ; `results/sha256.txt` |
| 2 Wireshark, trame, paquet, charge utile | Partiel | `figures/wireshark_trame19.jpg` et rapport section 5.1. Deux vues restent à capturer (`README.md`) |
| 3 TShark et flux, politique documentée | Traité | `01_tshark.sh`, `02_features.py`, rapport section 4 ; `results/sensibilite_politique.csv` |
| 4 Au moins 10 caractéristiques, 5 familles, 3 niveaux | Traité | rapport, tableau 3 ; `dictionnaire.md` |
| 5 Deux fenêtres et deux méthodes | Traité | `results/comparaison_methodes.csv`, `results/appariement_flux.csv`, `results/comparaison_fenetres.csv` |
| 6 Atypiques, coût, trafic chiffré, propositions | Traité | `results/atypiques.csv`, rapport section 6 |
| Livrables | Traité | lien du PCAP (rapport section 3), CSV des champs, CSV des flux, dictionnaire, code, rapport, schéma (`figures/chaine_extraction.png`) |
