# Dictionnaire de données. TR5

Source : SMS Spam Collection (UCI, CC BY 4.0, doi:10.24432/C5CC84), fichier `data/raw/SMSSpamCollection` : une ligne par message, l'étiquette (`ham` ou `spam`), une tabulation, puis le texte.

## `data/sms.csv.gz` (produit par `01_corpus.py`)

| Colonne | Description |
|---|---|
| `label` | `ham` (légitime) ou `spam` |
| `text` | Texte brut du SMS |
| `y` | 1 pour spam, 0 pour ham |
| `campagne` | Gabarit : texte nettoyé, réduit aux lettres et aux jetons, espaces normalisés (`src/tr5.campaign_key`). Deux messages d'une même campagne ont le même gabarit |
| `fold` | Pli de `StratifiedGroupKFold` (5 plis, groupe = gabarit) |
| `split` | `test` (pli 0), `val` (pli 1) ou `train` (plis 2 à 4) |

## Prétraitement (`src/tr5.clean`)

Passage en minuscules ; adresses web → `urltoken` ; nombres de 5 chiffres ou plus → `longnumtoken` ; autres nombres → `numtoken` ; £, $ et € → `moneytoken`. La tokenisation est celle de scikit-learn (mots de 2 caractères ou plus), avec `min_df = 2`.

## Fichiers de résultats

| Fichier | Produit par | Colonnes et contenu |
|---|---|---|
| `results/corpus_stats.csv` | `01_corpus.py` | `messages`, `ham`, `spam`, `doublons_exacts`, `gabarits_uniques`, `messages_dans_gabarit_repete` |
| `results/effectifs_partitions.csv` | `01_corpus.py` | `split`, `label`, `n` |
| `results/partitions_sms.csv` | `01_corpus.py` | `id` (numéro de ligne dans le corpus), `split` : partitions figées |
| `results/comparaison_val.csv` | `02_train.py` | `representation` (bow ou tfidf), `ngram`, `modele` (NB, LR, SVM), `seuil` (optimal en validation), `cout` (10 × FP + FN), `fp`, `fn`, `f1_macro_0.5` (F1 macro au seuil de 0,5, pour information), `vocabulaire` (nombre de termes) |
| `results/vocabulaire.csv` | `02_train.py` | `terme` : vocabulaire du modèle retenu (2 794 termes) |
| `results/modele.joblib` | `02_train.py` | Pipeline retenu, seuil et nom |
| `results/test.csv` | `03_test.py` | Test unique : `modele`, `seuil`, `accuracy`, `precision` et `recall` (classe spam), `f1_macro`, `fpr`, `tp`, `fp`, `fn`, `tn` |
| `results/rapport_test.txt` | `03_test.py` | Rapport scikit-learn par classe |
| `results/erreurs.csv` | `03_test.py` | Erreurs du test : `type` (faux_positif ou faux_negatif), `score` (probabilité de spam), `text` (adresses électroniques et nombres de 5 chiffres ou plus masqués) |
| `results/sensibilite_cout_val.csv` | `04_complements.py` | `cout_fp`, `seuil` optimal, `fp`, `fn`, `rappel`, `fpr`, `cout` : validation, modèle retenu |
| `results/etancheite_gabarits.csv` | `04_complements.py` | `gabarits`, `gabarits_dans_plusieurs_partitions` (0 attendu) |
| `results/termes_influents.csv` | `04_complements.py` | `sens` (spam ou ham), `terme`, `poids` (coefficient moyen du SVM linéaire sur les 3 plis de calibration) |
| `results/environment.json` | `03_test.py` | Versions et système de la machine du test |
| `figures/cout_seuil.png` | `04_complements.py` (validation) | Coût selon le seuil, pour cinq coûts de FP |
| `figures/confusion_test.png` | `outils/figures_fr.py`, d'après `results/test.csv` | Matrice de confusion du test, redessinée en français sans relire le test |
| `figures/dispositif_filtrage.png` | Graphviz (`outils/schemas/`) | Schéma du dispositif |
