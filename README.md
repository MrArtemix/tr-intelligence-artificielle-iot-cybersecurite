# Travaux de recherche en IA, IoT et cybersécurité

[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![scikit-learn 1.10](https://img.shields.io/badge/scikit--learn-1.10-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![IoT security](https://img.shields.io/badge/IoT-Security-176B87?style=flat-square)](https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/topics/iot-security)
[![Intrusion detection](https://img.shields.io/badge/Intrusion-Detection-5941A9?style=flat-square)](https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/topics/intrusion-detection)
[![Spam detection](https://img.shields.io/badge/Spam-Detection-5B6F29?style=flat-square)](https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/topics/spam-detection)

Ce dépôt rassemble cinq études conduites dans le cadre du Master II Intelligence artificielle, IoT et cybersécurité à l’UVCI. Le travail couvre l’analyse du trafic réseau, la préparation des données, l’évaluation de la robustesse, la détection d’intrusions IoT et le filtrage de SMS indésirables.

| | |
| --- | --- |
| Auteur | Goudi Bernard Gnazou |
| Encadrement | Dr Marcelin Sandje |
| Période | décembre 2026 |

## Études

| Travail | Sujet | Rapport |
| --- | --- | --- |
| TR1 | Extraction de caractéristiques à partir du trafic réseau | [Rapport](TR1_extraction/rapport_TR1.md) |
| TR2 | Qualité des données et sélection de caractéristiques | [Rapport](TR2_qualite/rapport_TR2.md) |
| TR3 | Découpage expérimental et robustesse des modèles | [Rapport](TR3_robustesse/rapport_TR3.md) |
| TR4 | Détection supervisée d’intrusions dans les réseaux IoT | [Rapport](TR4_ids/rapport_TR4.md) |
| TR5 | Filtrage de SMS indésirables avec maîtrise des faux positifs | [Rapport](TR5_spam/rapport_TR5.md) |

Chaque étude comprend ses scripts, résultats, figures, dictionnaire de données et rapport. Les versions Word et PDF sont disponibles dans [`livrables/`](livrables/).

## Aperçu des résultats

Les images ci-dessous proviennent des expériences et rapports du dépôt.

### TR1 · Extraction du trafic

![Chaîne d’extraction, du PCAP aux caractéristiques](TR1_extraction/figures/chaine_extraction.png)

La chaîne compare l’extraction des flux par NFStream et par les champs de paquets, puis calcule les fenêtres temporelles.

### TR2 · Qualité et caractéristiques

![Corrélations de Spearman entre variables numériques](TR2_qualite/figures/correlation_spearman.png)

La matrice met en évidence les variables numériques fortement corrélées dans les données d’apprentissage.

### TR3 · Évaluation de la robustesse

![Courbes précision-rappel selon l’environnement](TR3_robustesse/figures/pr.png)

Les performances changent entre les environnements de développement, les captures inédites et les familles d’attaque inconnues.

### TR4 · Détection d’intrusions

![Matrice de confusion multiclasse du test](TR4_ids/figures/confusion_multiclasse.png)

La matrice détaille les prédictions du modèle final par classe.

### TR5 · Filtrage des SMS

![Matrice de confusion du filtre SMS sur le test](TR5_spam/figures/confusion_test.png)

Le test final compte deux faux positifs et quinze faux négatifs.

## Méthode

Les expériences s’appuient sur deux corpus publics : IoT-23 pour l’analyse du trafic réseau et SMS Spam Collection pour la classification de messages. Les partitions d’apprentissage, de validation et de test sont fixées avant l’entraînement. Les décisions de modèle sont prises sur la validation; chaque jeu de test est réservé à l’évaluation finale prévue.

Les données de capture brutes ne sont pas incluses. Le script de téléchargement les place dans `data/raw/` et vérifie leurs empreintes. Les modèles sérialisés sont régénérables à partir des scripts. Les traitements portent sur des corpus publics et aucune capture n’a été réalisée sur un réseau réel.

## Environnement

L’environnement de référence est Linux x86_64 avec Python 3.13.18. Les versions Python sont verrouillées dans [`requirements.lock.txt`](requirements.lock.txt). TR1 utilise également TShark et NFStream; les scripts indiquent les entrées attendues.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.lock.txt
bash outils/telecharger_donnees.sh
```

Le script de téléchargement utilise `curl`, `unzip` et `sha256sum`. Installez ces outils sur le système avant de préparer les données.

## Reproduire les expériences

Lancez les scripts depuis la racine du dépôt. Les partitions communes à TR2, TR3 et TR4 doivent être créées avant ces trois études.

```bash
# TR1 : extraction et comparaison des caractéristiques
bash TR1_extraction/01_tshark.sh data/raw/2018-12-21-15-50-14-192.168.1.195.pcap
PYTHONPATH=. python TR1_extraction/02_features.py
PYTHONPATH=. python TR1_extraction/03_compare.py

# Partitions communes à TR2, TR3 et TR4
PYTHONPATH=. python TR3_robustesse/01_splits.py

# TR2 : qualité, sélection et réduction de dimension
PYTHONPATH=. python TR2_qualite/01_clean.py
PYTHONPATH=. python TR2_qualite/02_scaling_selection.py
PYTHONPATH=. python TR2_qualite/03_pca_eval.py
PYTHONPATH=. python TR2_qualite/04_complements.py

# TR3 : robustesse et ventilation des résultats
PYTHONPATH=. python TR3_robustesse/02_robustness.py
PYTHONPATH=. python TR3_robustesse/03_ventilation.py

# TR4 : comparaison et évaluation de l’IDS
PYTHONPATH=. python TR4_ids/01_compare.py
PYTHONPATH=. python TR4_ids/02_final.py
PYTHONPATH=. python TR4_ids/03_complements.py

# TR5 : apprentissage et évaluation du filtre SMS
PYTHONPATH=. python TR5_spam/01_corpus.py
PYTHONPATH=. python TR5_spam/02_train.py
PYTHONPATH=. python TR5_spam/03_test.py
PYTHONPATH=. python TR5_spam/04_complements.py

# Contrôle du livrable
PYTHONPATH=. python check.py
```

Les scripts de test refusent de remplacer des résultats de test déjà présents. Pour préserver le protocole, ne supprimez pas ces fichiers avant d’avoir sauvegardé les résultats existants.

## Configuration et fichiers de données

[`config.yaml`](config.yaml) définit la graine aléatoire, les captures, les partitions et les coûts d’erreur du filtre SMS. [`data/dictionnaire.md`](data/dictionnaire.md) décrit les colonnes et les partitions des données communes. Les fichiers de résultats sont documentés dans le dictionnaire de leur étude.

Pour reconstruire les rapports Word et PDF après modification des rapports Markdown, exécutez :

```bash
python outils/exporter_rapports.py
```

La conversion requiert Pandoc et LibreOffice avec son interface Python UNO.

## Sources des données

- **IoT-23** : Stratosphere Laboratory, CTU Prague, Garcia, Parmisano et Erquiaga (2020), [doi:10.5281/zenodo.4743746](https://doi.org/10.5281/zenodo.4743746), licence CC BY 4.0.
- **SMS Spam Collection** : Almeida et Gómez Hidalgo (2011), UCI, [doi:10.24432/C5CC84](https://doi.org/10.24432/C5CC84), licence CC BY 4.0.

Consultez les rapports et les fichiers de dictionnaire pour les détails sur les jeux utilisés, les traitements et leurs limites.

## Outils d’assistance

Un assistant d’IA générative (Claude, Anthropic) a été utilisé pour écrire et corriger les scripts, exécuter les traitements et préparer la rédaction. L’auteur a défini le cadre de l’étude, vérifié les résultats et relu l’ensemble.
