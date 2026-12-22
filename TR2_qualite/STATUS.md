# STATUS. TR2 Qualité des données et optimisation des caractéristiques

**État : terminé.** Le test `test_tr2` a été lu une seule fois.

## Exécution

| Étape | Commande | Résultat |
|---|---|---|
| Partitions communes | `PYTHONPATH=. python TR3_robustesse/01_splits.py` | `data/dataset.csv.gz`, `data/partitions.csv` (109 739 flux) |
| Diagnostic et nettoyage | `PYTHONPATH=. python TR2_qualite/01_clean.py` | Ni infini ni négatif ; 64 % de durées et de volumes manquants ; 54 % de doublons exacts conservés |
| Mise à l'échelle et sélection | `PYTHONPATH=. python TR2_qualite/02_scaling_selection.py` | RobustScaler retenu ; Filter et Embedded à 10 variables égalent les 49 dimensions |
| ACP et test | `PYTHONPATH=. python TR2_qualite/03_pca_eval.py` | ACP à une composante (F1 0,898) ; test : F1 macro 0,9994, rappel 1,000, FPR 0,11 % |
| Compléments (validation) | `PYTHONPATH=. python TR2_qualite/04_complements.py` | ACP après log(1 + x) : 4 à 11 composantes ; coût des sélections |

## Points de méthode à connaître

- La partition de validation sert à la fois à TR2 et à TR4 : les choix y sont donc un peu optimistes.
- `04_complements.py` a été écrit et lancé après le test. Il n'utilise que la validation et ne change aucun choix ; ses conclusions sont présentées comme des pistes.
- L'ACP n'a gardé qu'une composante parce que le RobustScaler laisse à leur échelle d'origine les variables dont l'écart interquartile est nul : PC1 porte alors 99,994 % de la variance.

## Checklist du sujet

- [x] 1 Diagnostic complet : `results/qualite_avant.csv`, `results/qualite_resume.csv`, rapport §5.1
- [x] 2 Tableau avant/après, valeurs extrêmes conservées : `results/qualite_apres.csv`, `figures/distributions_log1p.png`
- [x] 3 Trois mises à l'échelle, encodage justifié : `results/comparaison_scalers.csv`, rapport §5.2
- [x] 4 Corrélations, Filter, RFE, Embedded : `results/correlations.csv`, `figures/correlation_spearman.png`, `results/scores_selection.csv`, `results/variables_retenues.json`, `results/comparaison_selection.csv`
- [x] 5 ACP à 80, 90, 95 et 99 % : `results/comparaison_pca_val.csv`, `figures/variance_cumulee.png`
- [x] 6 Validation puis test, rappel, F1 macro, ressources : `results/test_tr2.csv`, `results/rapport_par_classe_test.txt`, `results/ressources_selection_val.csv`
- [x] Livrables : rapport, scripts, matrice de corrélation, variables retenues, courbe de variance, comparatif, recommandations (rapport, chapitres 7 et 8)
