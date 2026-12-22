# STATUS. TR4 IDS supervisé pour un réseau IoT

**État : terminé.** Le test `test_tr4` a été lu une seule fois.

## Exécution

| Étape | Commande | Résultat |
|---|---|---|
| Comparaison (validation) | `PYTHONPATH=. python TR4_ids/01_compare.py` | DT et RF au-dessus de 0,999 de F1 macro ; SVM à 0,313 (tout classé malveillant) ; RF retenue, seuil 0,56 |
| Test final | `PYTHONPATH=. python TR4_ids/02_final.py` | F1 macro 0,9990, rappel 0,9998, FPR 0,15 %, 121 113 flux/s, 2 Mo ; famille inconnue : rappel 0,847 |
| Compléments (validation) | `PYTHONPATH=. python TR4_ids/03_complements.py` | Latence médiane de 14,5 ms sur un cœur, contre 44 à 46 ms sur tous ; SVM avec log(1 + x) et standardisation : F1 0,972 |

## Points de méthode à connaître

- Le SVM est entraîné sur 15 000 flux au lieu de 31 581 : la comparaison n'est pas à données égales.
- La classe « Autre malveillant » n'a qu'un exemple dans le test ; le F1 macro multiclasse (0,75) en dépend entièrement.
- La latence mesure le pipeline scikit-learn seul, sans la capture ni Zeek.
- `03_complements.py` a été lancé après le test, sur la validation seulement, sans changer le modèle retenu.

## Checklist du sujet

- [x] 1 Revue et jeu de données : rapport §2 et §3
- [x] 2 Binaire puis multiclasse, justifiés : rapport §3 ; `results/comparaison_binaire_val.csv`, `results/comparaison_multiclasse_val.csv`
- [x] 3 Pipeline sans fuite, 3 modèles : `src/ml.make_model`, `01_compare.py`
- [x] 4 Réglage, seuil, test, rappel, F1, FPR, latence : `results/best_params.json`, `results/test_final.csv`
- [x] 5 Permutation, ablation, limites : `results/importance_permutation_val.csv`, `results/ablation_val.csv`, rapport §6
- [x] 6 Architecture, blocage automatique : `figures/architecture_deploiement.png`, rapport §6
- [x] Livrables : rapport, diagramme, pipelines (`results/*.joblib`), paramètres, confusions, graphiques, coûts, recommandations
