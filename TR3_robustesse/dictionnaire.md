# Dictionnaire de données. TR3

Entrées : `data/dataset.csv.gz` et `data/partitions.csv`, produits par `01_splits.py` (voir `data/dictionnaire.md`). Le plan d'expérience, figé avant l'exécution, est dans `plan_experience.md`.

| Fichier | Produit par | Colonnes et contenu |
|---|---|---|
| `results/cv.csv` | `02_robustness.py` | Une ligne par protocole, pli et configuration : `protocole` (`stratified` : StratifiedKFold ; `group` : StratifiedGroupKFold par capture), `pli`, `max_depth`, `min_leaf`, `n_train`, `n_val`, `val_benins`, `val_malveillants`, `captures_communes` (captures présentes à la fois dans l'apprentissage et dans la validation du pli), `f1_macro` |
| `results/index_plis.csv` | `02_robustness.py` | Clé `(capture, uid)` de chaque flux de validation, par protocole et par pli : permet de reconstruire les plis exactement |
| `results/composition_plis.csv` | `03_ventilation.py` | Pour le protocole par groupe : `pli`, `capture` tenue à l'écart, `flux`, `malveillants` |
| `results/config_figee.json` | `02_robustness.py` | Configuration choisie par validation croisée par groupe (`max_depth`, `min_leaf`) et `seuil` fixé sur les prédictions hors pli |
| `results/environnements.csv` | `02_robustness.py` | Lecture unique des trois environnements (`initial` = validation, `inedit` = 34-1 + Honeypot 7-1, `inconnu` = 3-1) : `brier` (score de Brier), puis les métriques communes |
| `results/ventilation.csv` | `03_ventilation.py` | Pour chaque environnement, capture et type d'attaque (`type` = `detailed-label`, ou « Benign ») : `flux`, `predits_malveillants`, `part_predite_malveillante` |
| `results/derive_psi.csv` | `02_robustness.py` | Indice de stabilité de population (PSI) de chaque variable numérique entre le train et chaque environnement (`psi_inedit`, `psi_inconnu`). Lecture habituelle : < 0,1 stable, 0,1 à 0,25 dérive modérée, > 0,25 dérive forte |
| `results/environment.json`, `results/run.log` | scripts | Versions, machine, journal |
| `figures/pr.png`, `figures/calibration.png` | `02_robustness.py` | Courbes précision-rappel et de calibration par environnement |

Métriques communes : voir `TR2_qualite/dictionnaire.md`.
