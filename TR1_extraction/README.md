# TR1 · Extraction de caractéristiques réseau

Cette étude transforme un PCAP IoT public en caractéristiques de paquets, de flux et de fenêtres temporelles. Elle compare deux méthodes de construction des flux et examine les limites d’une capture réseau réelle.

## Chaîne d’extraction

![Étapes de l’extraction, du PCAP aux caractéristiques](figures/chaine_extraction.png)

Les deux méthodes travaillent sur le même échantillon PCAP afin de comparer leurs résultats.

## Capture Wireshark

![Trame 19 affichée dans Wireshark](figures/wireshark_trame19.jpg)

La trame illustre le trafic entre l’appareil IoT et une adresse distante. Le rapport décrit les champs Ethernet, IP et TCP observés ainsi que le contexte des retransmissions.

Les fichiers du dépôt contiennent cette capture Wireshark. Deux vues complémentaires décrites dans le rapport, une trame SYN et une requête HTTP, ne sont pas incluses ici.

## Résultats complémentaires

### Ratio de SYN par fenêtre temporelle

![Ratio de SYN sans ACK par fenêtre de 10 et 60 secondes](figures/fenetres_syn.png)

Les fenêtres de 10 secondes distinguent plus nettement les épisodes d’inondation SYN que celles de 60 secondes.

### Nombre de paquets par flux

![Distribution du nombre de paquets par flux](figures/distribution_flux.png)

La distribution est très asymétrique : la plupart des flux sont courts et quelques-uns contiennent plusieurs milliers de paquets.

## Données et prérequis

Le protocole utilise le PCAP public de la capture 34-1 d’IoT-23. Le script de téléchargement documenté dans [`../outils/telecharger_donnees.sh`](../outils/telecharger_donnees.sh) prépare les journaux du projet; le PCAP de TR1 est téléchargé séparément depuis le dépôt public indiqué dans le rapport.

Installez TShark 4.2 ou plus récent et NFStream avant l’exécution. Le PCAP brut n’est pas inclus dans ce dépôt.

## Reproduire l’expérience

Lancez ces commandes depuis la racine du dépôt :

```bash
bash TR1_extraction/01_tshark.sh data/raw/2018-12-21-15-50-14-192.168.1.195.pcap
PYTHONPATH=. python TR1_extraction/02_features.py
PYTHONPATH=. python TR1_extraction/03_compare.py
```

Le premier script produit les fichiers intermédiaires utilisés par les étapes suivantes. Consultez `results/sha256.txt` pour les empreintes de référence.

## Fichiers produits

| Chemin | Contenu |
| --- | --- |
| `results/` | Paquets, flux, fenêtres temporelles et tableaux de comparaison |
| `figures/` | Schémas, distributions et capture Wireshark |
| `dictionnaire.md` | Description des colonnes des fichiers de résultats |
| `rapport_TR1.md` | Analyse, résultats détaillés et références |
| `STATUS.md` | État de l’étude et éléments de vérification |
