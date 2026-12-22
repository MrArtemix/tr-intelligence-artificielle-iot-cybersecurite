# Dictionnaire de données. TR4

Entrées : `data/dataset.csv.gz` (voir `data/dictionnaire.md`). Partitions : `train`, `val`, `test_tr4` (lu une seule fois) et `unknown` (rappel sur une famille inconnue).

| Fichier | Produit par | Colonnes et contenu |
|---|---|---|
| `results/comparaison_binaire_val.csv` | `01_compare.py` | Une ligne par modèle et configuration : `modele` (DT, RF, SVM), `params` (JSON), `n_train` (31 581, ou 15 000 pour le SVM), `fit_s`, puis les métriques au seuil optimisé |
| `results/comparaison_multiclasse_val.csv` | `01_compare.py` | `modele`, `f1_macro` multiclasse en validation (4 classes) |
| `results/best_params.json` | `01_compare.py` | Modèle, paramètres et seuil retenus, figés avant le test |
| `results/test_final.csv` | `02_final.py` | Test unique : métriques, `latence_p50_ms` et `latence_p95_ms` (prédiction flux par flux, 500 flux), `debit_lot_flux_s` (prédiction de tout le test d'un bloc), `taille_Ko` (modèle sérialisé), `rappel_famille_inconnue` (capture 3-1) |
| `results/rapport_multiclasse_test.txt` | `02_final.py` | Rapport scikit-learn par classe, test |
| `results/confusion_multiclasse_test.csv` | transcrit de la figure de `02_final.py` | Matrice de confusion multiclasse du test (lignes : classe réelle ; colonnes : classe prédite) |
| `results/modele_binaire.joblib`, `results/modele_multiclasse.joblib` | `02_final.py` | Pipelines entraînés (prétraitement et forêt) |
| `results/importance_permutation_val.csv` | `02_final.py` | `feature` (variable d'origine), `mean` et `std` de la baisse du F1 macro sur 5 permutations (validation) |
| `results/ablation_val.csv` | `02_final.py` | `variante` (`complet`, `sans_port`, `sans_history_state`), puis les métriques (validation) |
| `results/latence_complement_val.csv` | `03_complements.py` | `n_jobs` (−1 : tous les cœurs ; 1 : un seul), latences et débit, validation |
| `results/svm_diagnostic_val.csv` | `03_complements.py` | SVM RBF avec `log1p` et `StandardScaler`, `C` = 1 ou 10, validation |
| `figures/confusion_binaire.png`, `figures/confusion_multiclasse.png` | `outils/figures_fr.py` | Matrices du test redessinées en français à partir de `results/test_final.csv` et `results/confusion_multiclasse_test.csv`, sans relire le test |
| `figures/importance.png` | `02_final.py` | Importance par permutation |
| `figures/architecture_deploiement.png` | Graphviz (`outils/schemas/`) | Architecture de déploiement |

**Classes multiclasses** : `Benin` ; `PartOfAHorizontalPortScan` (balayage horizontal) ; `C&C` (canal de commande et contrôle) ; `Autre_malveillant` (types vus moins de 50 fois à l'apprentissage : C&C-Torii, C&C-FileDownload, FileDownload).

Métriques communes : voir `TR2_qualite/dictionnaire.md`.
