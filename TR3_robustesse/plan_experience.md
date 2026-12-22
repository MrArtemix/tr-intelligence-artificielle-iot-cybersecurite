# Plan d'expérience. TR3 : découpage et robustesse des modèles IoT

*Plan arrêté le 22 décembre 2026, après le gel des partitions (`data/partitions.csv`) et avant toute exécution de `TR3_robustesse/02_robustness.py`. Il n'a pas été modifié après la lecture des résultats.*

## 1. Question et hypothèses

**Question.** Quel protocole d'évaluation donne une image fidèle de la capacité d'un IDS IoT à généraliser, à de nouveaux équipements comme à des attaques qu'il n'a jamais vues ?

**H1.** Une validation croisée aléatoire stratifiée mélange, dans l'apprentissage et dans la validation, des flux issus de la même capture (même hôte, même logiciel malveillant, mêmes conditions). Elle doit donc donner un F1 macro plus élevé et moins dispersé qu'une validation croisée groupée par capture.

**H2.** Les performances se dégradent de l'environnement initial (validation) vers l'environnement inédit, puis vers la famille inconnue. Cette dégradation s'accompagne d'une dérive des variables, mesurée par le PSI.

## 2. Données et partitions (figées)

Source : IoT-23 (Stratosphere Laboratory, CTU Prague), licence CC-BY, journaux Zeek `conn.log.labeled`. Échantillonnage : au plus 20 000 flux par capture et par classe (graine 42). Chaque capture de développement est coupée dans l'ordre chronologique : 50 % train, 20 % validation, 15 % test TR2, 15 % test TR4.

| Rôle dans TR3 | Partition | Captures | Bénins | Malveillants |
|---|---|---|---:|---:|
| Développement (CV, réglage) | `train` | 1-1, 8-1, 20-1, 21-1, 42-1, Honeypot 4-1, Honeypot 5-1 | 17 458 | 14 123 |
| Environnement initial | `val` | mêmes captures, tranche suivante | 6 875 | 5 754 |
| Environnement inédit | `env` | 34-1 (Mirai), Honeypot 7-1 (Somfy) | 2 053 | 20 000 |
| Famille inconnue | `unknown` | 3-1 (Muhstik) | 4 536 | 20 000 |

*Source : `data/effectifs_partitions.csv`.* Les captures 20-1 et 21-1, prévues dans l'environnement inédit, ne comptent que 16 et 14 flux malveillants. Conformément à la règle du guide TR2, elles ont été échangées avec la capture 34-1 avant tout entraînement.

Variables d'entrée : 9 numériques (`duration`, `orig_bytes`, `resp_bytes`, `missed_bytes`, `orig_pkts`, `orig_ip_bytes`, `resp_pkts`, `resp_ip_bytes`, `id.resp_p`) et 4 catégorielles (`proto`, `service`, `conn_state`, `history`). Identifiants, adresses, horodatage, port source et étiquettes sont exclus.

## 3. Protocole

1. **Validation croisée sur `train` seulement** : `StratifiedKFold` (3 plis, mélange, graine 42) contre `StratifiedGroupKFold` (3 plis, groupe = capture). Chaque pli enregistre ses effectifs par classe et le nombre de captures communes, qui doit valoir 0 en mode groupé.
2. **Grille** : `max_depth` ∈ {6, 12, aucune} × `min_samples_leaf` ∈ {1, 10}, forêt de 100 arbres, poids de classes équilibrés.
3. **Critère** : F1 macro moyen sur les plis groupés valides. Un pli qui ne contient qu'une classe est écarté et signalé.
4. **Seuil** : minimisation de FP + FN (coûts égaux) sur les prédictions hors pli de la CV groupée.
5. **Gel** : hyperparamètres et seuil écrits dans `results/config_figee.json` avant toute évaluation.
6. **Évaluation unique** du modèle réentraîné sur tout `train` : environnement initial, inédit, inconnu. Mesures : F1 macro, rappel, précision, FPR, matrice de confusion, score de Brier ; courbes précision-rappel et de calibration ; PSI de chaque variable numérique par rapport à `train`.

Tout le prétraitement (imputation, RobustScaler, encodage one-hot) est appris dans `fit()`, donc sur la seule partie d'apprentissage de chaque pli.

## 4. Règles de lecture fixées à l'avance

- Chaque rappel est donné avec son effectif ; un rappel calculé sur moins de 30 flux est dit indicatif.
- Sur la famille inconnue, la lecture porte d'abord sur le rappel : ses flux bénins viennent d'un appareil infecté.
- Un mauvais résultat sur l'inédit ou l'inconnu est un résultat : le modèle et le seuil ne sont pas retouchés.
- La validation a déjà servi à comparer les variantes de TR2 : ce biais possible sera signalé.
- Plan B : si aucun pli groupé ne contient les deux classes, passer à 2 plis et le déclarer.
