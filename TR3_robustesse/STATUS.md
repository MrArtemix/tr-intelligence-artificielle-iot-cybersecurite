# STATUS. TR3 Découpage et robustesse des modèles IoT

**État : terminé.** Les trois environnements ont été lus une seule fois.

## Exécution

| Étape | Commande | Résultat |
|---|---|---|
| Plan d'expérience | `plan_experience.md` | Écrit et figé avant toute exécution |
| Partitions | `PYTHONPATH=. python TR3_robustesse/01_splits.py` | 20-1 et 21-1 (moins de 30 flux malveillants) passent en développement, 34-1 en environnement inédit |
| Validation croisée et évaluation | `PYTHONPATH=. python TR3_robustesse/02_robustness.py` | F1 macro de 0,999 en validation aléatoire contre 0,687 en validation par capture ; rappel 1,000 sur la suite chronologique, 0,203 sur l'environnement inédit, 0,915 sur la famille inconnue |
| Ventilation (lecture seule) | `PYTHONPATH=. python TR3_robustesse/03_ventilation.py` | Erreurs par capture et par type d'attaque ; il reconstruit le modèle figé et vérifie par assertion qu'il retrouve les mêmes TP et FP |

Configuration figée : forêt aléatoire, profondeur libre, au moins 1 exemple par feuille, seuil 0,03 (`results/config_figee.json`).

## Points de méthode à connaître

- Le seuil de 0,03 est bas. Il vient des prédictions hors pli groupées, où le modèle sous-estime les attaques de captures inconnues. C'est une conséquence du protocole, signalée dans le rapport.
- `03_ventilation.py` a été ajouté après la lecture des environnements. Il ne recalcule aucun choix et ne fait que détailler les erreurs déjà mesurées.

## Checklist du sujet

- [x] 1 Métadonnées, dépendances, classes : `data/dictionnaire.md`, `data/effectifs_bruts.csv`, rapport §3
- [x] 2 Aléatoire et groupé, proportions : `results/cv.csv`, `results/composition_plis.csv`
- [x] 3 Absence de chevauchement, pipeline : colonne `captures_communes` de `results/cv.csv` ; prétraitement dans `src/ml.make_model`
- [x] 4 Validation croisée adaptée, réglage sur le développement : `results/config_figee.json`, rapport §4
- [x] 5 Famille inconnue : `results/environnements.csv` (ligne `inconnu`), `results/ventilation.csv`
- [x] 6 Environnement inédit, dérive, FP, calibration, surveillance : `results/derive_psi.csv`, `figures/calibration.png`, `figures/pr.png`, rapport §6
- [x] Livrables : plan, index (`data/partitions.csv`, `results/index_plis.csv`), code, métriques, courbes, discussion
