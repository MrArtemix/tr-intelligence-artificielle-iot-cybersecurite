# Travaux de recherche TR1 à TR5. Sécurité des réseaux IoT et filtrage

Dépôt public : https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite

Goudi Bernard Gnazou · Master II Cybersécurité et Internet des objets (UVCI) · sous la direction du Dr Marcelin SANDJE · décembre 2026

## Contenu

| Dossier | Sujet | Question traitée | Rapport |
|---|---|---|---|
| `TR1_extraction/` | Du paquet réseau à la caractéristique | Comment construire une représentation pertinente du trafic IoT à partir de paquets bruts ? | `rapport_TR1.md` |
| `TR2_qualite/` | Qualité des données et optimisation des caractéristiques | Comment améliorer la qualité et réduire la dimension sans dégrader la classe minoritaire ? | `rapport_TR2.md` |
| `TR3_robustesse/` | Découpage et robustesse des modèles | Quel protocole estime la généralisation réelle d'un modèle ? | `rapport_TR3.md` |
| `TR4_ids/` | IDS supervisé pour un réseau IoT | Comment concevoir un IDS performant, interprétable et compatible avec l'IoT ? | `rapport_TR4.md` |
| `TR5_spam/` | Filtre intelligent de pourriels | Comment classer les messages en limitant les faux positifs ? | `rapport_TR5.md` |

Chaque dossier contient ses scripts numérotés, `results/` (tous les chiffres cités dans le rapport en viennent), `figures/`, `dictionnaire.md` (description des fichiers et des colonnes) et `STATUS.md` (état, écarts, checklist du sujet avec les fichiers de preuve). Les versions Word et PDF des rapports se trouvent dans `livrables/`.

Fichiers communs : `config.yaml` (graine, captures, partitions, coûts), `src/` (fonctions partagées), `data/` (jeu IoT-23 échantillonné et partitions figées, voir `data/dictionnaire.md`), `check.py` (contrôle avant dépôt), `requirements.lock.txt` (versions exactes).

## Données

- **IoT-23** : Garcia, Parmisano et Erquiaga (2020), Stratosphere Laboratory, CTU Prague, CC BY 4.0, doi:10.5281/zenodo.4743746. Journaux Zeek étiquetés de dix captures et PCAP de la capture 34-1.
- **SMS Spam Collection** : Almeida et Gómez Hidalgo (2011), UCI, CC BY 4.0, doi:10.24432/C5CC84.

Les données brutes et les extraits PCAP ne sont pas joints : `bash outils/telecharger_donnees.sh` les télécharge dans `data/raw/` et vérifie leurs empreintes SHA-256. Aucun binaire malveillant n'est téléchargé ni exécuté ; aucune capture n'a été faite sur un réseau réel.

## Reproduire

Environnement de référence : Linux x86_64, 4 cœurs, 16,9 Go de RAM, Python 3.13.18, TShark 4.2.2, NFStream 6.6.0, scikit-learn 1.10.0, pandas 3.0.5, numpy 2.5.3.

```bash
pip install -r requirements.lock.txt
bash outils/telecharger_donnees.sh
```

```bash
# TR1
bash TR1_extraction/01_tshark.sh data/raw/2018-12-21-15-50-14-192.168.1.195.pcap
PYTHONPATH=. python TR1_extraction/02_features.py
PYTHONPATH=. python TR1_extraction/03_compare.py
# Partitions communes à TR2, TR3 et TR4 (une seule fois)
PYTHONPATH=. python TR3_robustesse/01_splits.py
# TR2
PYTHONPATH=. python TR2_qualite/01_clean.py
PYTHONPATH=. python TR2_qualite/02_scaling_selection.py
PYTHONPATH=. python TR2_qualite/03_pca_eval.py
PYTHONPATH=. python TR2_qualite/04_complements.py
# TR3
PYTHONPATH=. python TR3_robustesse/02_robustness.py
PYTHONPATH=. python TR3_robustesse/03_ventilation.py
# TR4
PYTHONPATH=. python TR4_ids/01_compare.py
PYTHONPATH=. python TR4_ids/02_final.py
PYTHONPATH=. python TR4_ids/03_complements.py
# TR5
PYTHONPATH=. python TR5_spam/01_corpus.py
PYTHONPATH=. python TR5_spam/02_train.py
PYTHONPATH=. python TR5_spam/03_test.py
PYTHONPATH=. python TR5_spam/04_complements.py
# Contrôle final
PYTHONPATH=. python check.py
```

## Règles suivies

- Les partitions sont figées dans `data/partitions.csv` et `TR5_spam/results/partitions_sms.csv` avant tout apprentissage.
- Les choix (modèle, hyperparamètres, seuil, variables) se font sur la validation. Chaque jeu de test n'est lu qu'une fois : les scripts de test refusent de se relancer si leur fichier de résultats existe.
- Les scripts `*_complements.py` et `03_ventilation.py` ont été lancés après le test. Ils n'utilisent que la validation, ou ne font que détailler des erreurs déjà mesurées, et ne changent aucun choix.
- Un mauvais résultat est rapporté tel quel (SVM de TR4, environnement inédit de TR3).
- Les schémas d'architecture sont décrits en Graphviz dans `outils/schemas/` (`dot -Tpng`). `outils/figures_fr.py` redessine en français les matrices de confusion à partir des fichiers de résultats, sans relire les tests. `python outils/exporter_rapports.py` produit les versions Word et PDF dans `livrables/`.

## Outils d'assistance

Un assistant d'IA générative (Claude, Anthropic) a été utilisé pour écrire et corriger les scripts, exécuter les traitements et préparer la rédaction. L'auteur a défini le cadre de l'étude, vérifié les résultats et relu l'ensemble.
