# TR5. Filtre intelligent de pourriels

Corpus : SMS Spam Collection (UCI, CC BY 4.0, doi:10.24432/C5CC84), à placer dans `data/raw/SMSSpamCollection` (page UCI, bouton « Download », puis décompresser).

## Reproduire

Depuis la racine du projet :

```bash
PYTHONPATH=. python TR5_spam/01_corpus.py        # gabarits, partitions 60/20/20 figées
PYTHONPATH=. python TR5_spam/02_train.py         # 12 combinaisons, seuil au coût minimal (validation)
PYTHONPATH=. python TR5_spam/03_test.py          # test : une seule fois, refuse de se relancer
PYTHONPATH=. python TR5_spam/04_complements.py   # sensibilité au coût, étanchéité, termes (validation)
```

`01_corpus.py` refuse de réécrire des partitions existantes, et `03_test.py` refuse de relire le test si `results/test.csv` existe déjà. Les coûts (FP = 10, FN = 1) et la graine (42) sont dans `config.yaml`.

## Résultat (test, lecture unique)

| Modèle | Seuil | Précision (spam) | Rappel (spam) | FPR | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| SVM linéaire, TF-IDF, unigrammes | 0,805 | 0,985 | 0,900 | 0,21 % | 2 | 15 |

Source : `results/test.csv`. Le rapport complet est dans `rapport_TR5.md`, le détail des fichiers dans `dictionnaire.md` et l'état d'avancement dans `STATUS.md`.
