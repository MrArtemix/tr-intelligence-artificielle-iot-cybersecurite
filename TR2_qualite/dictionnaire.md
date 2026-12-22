# Dictionnaire de données. TR2

Entrées : `data/dataset.csv.gz` et `data/partitions.csv` (voir `data/dictionnaire.md`). Partitions utilisées : `train`, `val` et, une seule fois, `test_tr2`.

| Fichier | Produit par | Colonnes et contenu |
|---|---|---|
| `results/qualite_avant.csv`, `results/qualite_apres.csv` | `01_clean.py` | Une ligne par variable : `manquants_%`, `infinis`, `negatifs`, `modalites` (variables catégorielles), `min`, `mediane`, `max` ; avant et après nettoyage, sur le train |
| `results/qualite_resume.csv` | `01_clean.py` | `lignes`, `doublons_exacts_variables` (lignes identiques sur les 13 variables), `vecteurs_a_etiquettes_contradictoires` (vecteurs identiques portant les deux étiquettes), `benins`, `malveillants` |
| `results/correlations.csv` | `01_clean.py` | Matrice de corrélation de Spearman des 9 variables numériques (train) |
| `results/comparaison_scalers.csv` | `02_scaling_selection.py` | Une ligne par normalisation (StandardScaler, MinMaxScaler, RobustScaler) avec une régression logistique : `fit_s` (temps d'apprentissage), puis les métriques |
| `results/scores_selection.csv` | `02_scaling_selection.py` | Une ligne par colonne après encodage (49) : `MI` (information mutuelle), `RFE_rang` (1 = retenue ; RFE avec régression logistique), `RF_importance` (importance d'impureté) |
| `results/variables_retenues.json` | `02_scaling_selection.py` | Les 10 colonnes retenues par chaque méthode (`Filter_MI`, `Wrapper_RFE`, `Embedded_RF`) |
| `results/comparaison_selection.csv` | `02_scaling_selection.py` | Forêt aléatoire avec toutes les colonnes ou avec chaque sélection : `dimensions`, `fit_s`, métriques |
| `results/comparaison_pca_val.csv` | `03_pca_eval.py` | ACP à 80, 90, 95 et 99 % de variance, et sans ACP : `dimensions`, `fit_s`, `pred_s`, `taille_Ko`, métriques |
| `results/test_tr2.csv` | `03_pca_eval.py` | Test unique de la variante retenue |
| `results/rapport_par_classe_test.txt` | `03_pca_eval.py` | Rapport scikit-learn par classe, test |
| `results/pca_complement_val.csv` | `04_complements.py` | ACP après log(1 + x) et standardisation, validation seulement : `pretraitement`, `seuil_variance`, `dimensions`, métriques |
| `results/ressources_selection_val.csv` | `04_complements.py` | Coût des variantes de sélection : `pred_s_validation`, `taille_Ko`, `noeuds_total` (somme des nœuds des arbres), `f1_macro` |
| `results/environment.json` | `utils.dump_env` | Versions et machine |
| `figures/*.png` | scripts 01, 03 et 04 | Distributions après log(1 + x), corrélations de Spearman, variance cumulée de l'ACP |

**Métriques communes** (tous les fichiers qui en contiennent) : `n` (flux évalués), `positifs` (flux malveillants), `f1_macro`, `rappel` et `precision` (classe malveillante), `fpr` (FP / (FP + TN)), `tn`, `fp`, `fn` et `tp` (matrice de confusion).

**Noms de colonnes encodées** : `num__x` désigne la variable numérique x après imputation et mise à l'échelle ; `missingindicator_x`, l'indicateur de valeur manquante de x ; `cat__x_v`, l'indicatrice de la modalité v de la variable x ; `cat__x_infrequent_sklearn`, le regroupement des modalités vues moins de 10 fois.
