# STATUS. TR5 Filtre intelligent de pourriels

**État : terminé.** Le test a été lu une seule fois, sous macOS.

## Exécution

| Étape | Commande | Résultat |
|---|---|---|
| Corpus et partitions | `PYTHONPATH=. python TR5_spam/01_corpus.py` | 5 574 SMS, 5 097 gabarits ; aucun gabarit ne se trouve dans deux partitions |
| Comparaison (validation) | `PYTHONPATH=. python TR5_spam/02_train.py` | 12 combinaisons ; SVM TF-IDF (1,1), seuil 0,805, coût 22 |
| Test | `PYTHONPATH=. python TR5_spam/03_test.py` | 2 FP sur 965 (FPR 0,21 %), 15 FN sur 150 (rappel 0,90) |
| Compléments (validation) | `PYTHONPATH=. python TR5_spam/04_complements.py` | Sensibilité au coût, étanchéité des gabarits, termes influents |

Contrôle de reproductibilité : 01 et 02 ont été relancés sous Linux et redonnent des fichiers identiques au caractère près (partitions, vocabulaire, tableau de validation).

## Écarts au kit fourni

- **Seuil** : la recherche se fait sur une grille de 201 valeurs (`src/tr5.best_threshold_grid`), et non parmi les scores observés comme dans `src/ml.best_threshold`. Pour le modèle retenu, les deux donnent le même coût en validation (22 : 1 FP, 12 FN) ; le choix n'en dépend pas.
- **Métriques** : `src/tr5.binary_metrics_tr5` ajoute l'exactitude et nomme le rappel `recall`.
- **LinearSVC** : `max_iter = 5000`, ajouté avant le test pour supprimer un avertissement de convergence.

## Constat fait après le test

240 messages légitimes, et aucun pourriel, contiennent la balise d'anonymisation `&lt;#&gt;` de leur corpus source. Le modèle s'en sert (termes `lt` et `gt`). C'est un artefact du corpus, signalé comme limite dans le rapport ; le modèle n'a pas été modifié.

## Checklist du sujet

- [x] 1 Corpus, classes, langue, doublons, campagnes : `results/corpus_stats.csv`, rapport §3
- [x] 2 Tokenisation, BoW, TF-IDF, n-grammes, traitements justifiés : `src/tr5.py`, rapport §3 et §4
- [x] 3 Trois modèles, vocabulaire appris sur le train : `02_train.py`, `results/vocabulaire.csv`
- [x] 4 Validation, seuil selon les coûts : `results/comparaison_val.csv`, `results/sensibilite_cout_val.csv`, `figures/cout_seuil.png`
- [x] 5 Test, FP, FN, limites : `results/test.csv`, `results/erreurs.csv`, `figures/confusion_test.png`, rapport §6
- [x] 6 SPF, DKIM, DMARC, réputation, quarantaine, antivirus, sensibilisation, pourriel et hameçonnage : rapport §6.3 et §6.4, `figures/dispositif_filtrage.png`
- [x] Livrables : corpus référencé, code, vocabulaire, confusions, comparatif, erreurs, schéma
