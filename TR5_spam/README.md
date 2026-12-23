# TR5 · Filtrage de SMS indésirables

TR5 entraîne un classifieur de SMS et choisit son seuil selon le coût des erreurs. Le protocole fige les partitions avant l’entraînement et réserve le test à une évaluation unique.

## Choix du seuil

![Coût de classification en validation selon le seuil](figures/cout_seuil.png)

Le seuil retenu minimise le coût attendu pour les rapports entre faux positifs et faux négatifs définis dans `config.yaml`.

## Résultat du test

| Modèle | Seuil | Précision spam | Rappel spam | Taux de faux positifs | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SVM linéaire avec TF-IDF et unigrammes | 0,805 | 0,985 | 0,900 | 0,21 % | 2 | 15 |

Source : [`results/test.csv`](results/test.csv). Le test compte 963 messages légitimes livrés, deux bloqués à tort, 135 pourriels bloqués et quinze pourriels livrés.

![Matrice de confusion du test final](figures/confusion_test.png)

## Chaîne de filtrage proposée

![Architecture proposée pour le filtrage de courriels](figures/dispositif_filtrage.png)

Le dispositif combine les contrôles de messagerie, l’analyse des liens et un classifieur. Les messages ambigus vont en quarantaine; les retours de revue alimentent une réévaluation contrôlée du modèle.

## Données et configuration

Le corpus est la SMS Spam Collection de l’UCI, sous licence CC BY 4.0, DOI [10.24432/C5CC84](https://doi.org/10.24432/C5CC84). Placez le fichier `SMSSpamCollection` dans `data/raw/` avant de lancer les scripts.

La graine (42) et les coûts (FP = 10, FN = 1) figurent dans [`config.yaml`](../config.yaml). Le script de corpus crée des partitions par gabarit pour éviter que des messages quasi identiques traversent plusieurs partitions.

## Reproduire l’expérience

Lancez les commandes depuis la racine du dépôt :

```bash
PYTHONPATH=. python TR5_spam/01_corpus.py
PYTHONPATH=. python TR5_spam/02_train.py
PYTHONPATH=. python TR5_spam/03_test.py
PYTHONPATH=. python TR5_spam/04_complements.py
```

`01_corpus.py` refuse de remplacer des partitions existantes. `03_test.py` refuse de relire le test lorsque `results/test.csv` existe déjà. Sauvegardez les résultats avant de régénérer une expérience.

## Fichiers du projet

| Chemin | Contenu |
| --- | --- |
| `results/` | Partitions, comparaisons, métriques et résultats de test |
| `figures/` | Seuil, matrice de confusion et schéma de filtrage |
| `dictionnaire.md` | Description des fichiers et des colonnes |
| `rapport_TR5.md` | Analyse détaillée, limites et références |
| `STATUS.md` | État de l’étude et éléments de vérification |
