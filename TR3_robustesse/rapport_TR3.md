---
title: "Découpage et robustesse des modèles IoT"
subtitle: "Estimer honnêtement la généralisation d'un modèle de détection"
serie: "Travail de recherche TR3"
author: "Goudi Bernard Gnazou"
encadrant: "Dr Marcelin SANDJE"
formation: "Master II Cybersécurité et Internet des objets"
etablissement: "Université virtuelle de Côte d'Ivoire (UVCI)"
depot: "https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR3_robustesse"
date: "Décembre 2026"
version: "Version 1.0, rapport final"
---
# Résumé exécutif

Un même modèle de détection, une forêt aléatoire entraînée sur sept captures IoT-23, a été évalué selon des protocoles de plus en plus exigeants. En validation croisée aléatoire, il obtient un F1 macro de 0,999 ; en validation croisée groupée par capture, 0,687 en moyenne, avec un pli à 0,382. Sur la tranche plus tardive des mêmes captures, il détecte 100 % des flux malveillants (5 754 sur 5 754). Sur un environnement inédit, une capture Mirai, il n'en détecte plus que 20,3 % (4 066 sur 20 000) : les 13 574 flux d'attaque par déni de service passent presque tous. Sur une famille inconnue (Muhstik), le rappel reste de 91,5 %, mais 57 % des flux bénins de l'appareil déclenchent une alerte. Les variables les plus discriminantes en développement, port de destination et volumes émis, sont aussi celles qui dérivent le plus (PSI de 4 à 8). **Seul un protocole qui sépare les captures, et donc les équipements, estime honnêtement la généralisation** ; le découpage aléatoire la surestime de plus de 30 points de F1.

**Mots-clés :** *généralisation ; validation croisée groupée ; fuite de données ; dérive des données ; PSI ; forêt aléatoire ; IoT-23.*

::: {custom-style="Encadré"}
**Message principal.** Le découpage aléatoire surestime la généralisation de 31 points de F1 macro. Seul un protocole qui sépare les captures, donc les équipements, donne une estimation honnête : le modèle, parfait sur la suite chronologique des captures connues, ne détecte plus que 20 % des attaques d'une capture Mirai inédite.
:::

**Chiffres clés**

| Indicateur | Valeur | Source |
|---|---|---|
| F1 macro : validation croisée aléatoire contre groupée par capture | 0,999 contre 0,687 | `results/cv.csv` |
| Rappel sur la suite chronologique des captures connues | 1,000 (5 754 / 5 754) | `results/environnements.csv` |
| Rappel sur une capture Mirai inédite | 0,203 (4 066 / 20 000) | `results/environnements.csv` |
| Famille inconnue (Muhstik) : rappel ; taux de faux positifs | 0,915 ; 57 % | `results/environnements.csv` |
| PSI le plus élevé (port de destination, famille inconnue) | 8,5 | `results/derive_psi.csv` |
| Seuil fixé sur les prédictions hors pli | 0,03 | `results/config_figee.json` |

*Toutes les valeurs proviennent des fichiers cités, produits par les scripts du dossier.*

# Abstract

A single detection model, a random forest trained on seven IoT-23 captures, was evaluated under increasingly demanding protocols. Random cross-validation yields a macro F1 of 0.999; cross-validation grouped by capture yields 0.687 on average, with one fold at 0.382. On the later slice of the same captures, the model detects 100% of malicious flows (5,754 of 5,754). On an unseen environment, a Mirai capture, it detects only 20.3% (4,066 of 20,000): almost all of the 13,574 denial-of-service flows go through. On an unknown family (Muhstik), recall remains at 91.5%, but 57% of the device's benign flows raise an alert. The most discriminative variables during development, destination port and sent volumes, are also those that drift the most (PSI from 4 to 8). Only a protocol that separates captures, and therefore devices, gives an honest estimate of generalisation; random splitting overestimates it by more than 30 F1 points.

**Keywords:** *generalisation; grouped cross-validation; data leakage; data drift; population stability index; random forest; IoT-23.*

**Sigles et abréviations**

| Sigle | Signification |
|---|---|
| C&C | Commande et contrôle (canal de pilotage d'un logiciel malveillant) |
| F1 | Moyenne harmonique de la précision et du rappel |
| FN | Faux négatif |
| FP | Faux positif |
| FPR | Taux de faux positifs (FP / (FP + VN)) |
| IDS | Système de détection d'intrusion |
| IoT | Internet des objets |
| PSI | Indice de stabilité de population |

# 1. Introduction

L'organisation dispose d'un IDS qui affiche d'excellents résultats sur un test aléatoire. Avant de le déployer, elle veut savoir s'il tiendra sur d'autres équipements, à d'autres périodes et face à une attaque qu'il n'a jamais vue. La question est la suivante : **quel protocole permet d'estimer la généralisation réelle et les limites d'un modèle ?**

Nous comparons pour cela deux validations croisées, puis nous évaluons un modèle figé sur trois jeux de difficulté croissante : la suite chronologique des captures d'apprentissage, des captures inédites et une famille de logiciel malveillant absente du développement.

La suite du document est organisée comme suit. La section 2 situe le travail dans la littérature ; la section 3 décrit les données ; la section 4 présente la méthode ; la section 5 rapporte les résultats, que la section 6 discute avec leurs limites. La section 7 traduit ces résultats en enjeux et en recommandations, et la section 8 conclut. Les annexes réunissent les éléments de reproductibilité et la correspondance avec le sujet.

# 2. État de l'art

**Tableau 1. Sources mobilisées**

| Source | Apport | Usage ici |
|---|---|---|
| Arp et al. [\[1\]](#ref-1) | Revue de 30 articles de sécurité : biais d'échantillonnage, fuite, corrélations parasites et évaluation trop optimiste sont répandus | Hypothèse H1, lecture des scores proches de 1 |
| Pendlebury et al. [\[2\]](#ref-2) | TESSERACT : biais temporel et spatial, il faut entraîner sur le passé, tester sur le futur et respecter des proportions réalistes | Découpage chronologique, environnement inédit |
| Kaufman et al. [\[3\]](#ref-3) | Fuite : information indisponible au moment réel de la prédiction | Exclusion des identifiants, prétraitement dans le pipeline |
| Sommer et Paxson [\[4\]](#ref-4) | En détection d'intrusion, le trafic varie énormément d'un réseau à l'autre et les erreurs coûtent cher | Importance du FPR et du comportement hors du laboratoire |
| Garcia, Parmisano et Erquiaga [\[5\]](#ref-5) | IoT-23 : chaque capture correspond à un appareil, un logiciel malveillant et une période | Groupe naturel pour la validation |

Ces travaux convergent sur un point : en sécurité, la façon de découper les données décide en grande partie du score obtenu. Quand des exemples très proches (ici, des connexions d'une même capture) se retrouvent des deux côtés, le modèle peut apprendre à reconnaître la source plutôt que le comportement.

# 3. Données

**Jeu.** IoT-23 [\[5\]](#ref-5), Stratosphere Laboratory, CTU Prague, licence CC BY 4.0 ; journaux Zeek `conn.log.labeled`. Dix captures (empreintes dans `data/raw/iot23/SHA256SUMS.txt`).

**Dépendances.** Les flux d'une même capture partagent un appareil, un logiciel malveillant, un réseau et une période. Ils ne sont pas indépendants : un balayage produit des milliers de connexions presque identiques (54 % de doublons exacts dans le train, voir TR2). La capture est donc le groupe à respecter.

**Tableau 2. Partitions et rôles (effectifs après échantillonnage à 20 000 flux au plus par capture et par classe)**

| Jeu | Captures | Bénins | Malveillants | Types d'attaque |
|---|---|---:|---:|---|
| train (développement) | 1-1, 8-1, 20-1, 21-1, 42-1, Honeypot 4-1, Honeypot 5-1 | 17 458 | 14 123 | balayage horizontal, C&C, C&C Torii, téléchargement |
| validation = environnement initial | mêmes captures, tranche chronologique suivante | 6 875 | 5 754 | idem |
| environnement inédit | 34-1 (Mirai), Honeypot 7-1 (Somfy) | 2 053 | 20 000 | DDoS, C&C, balayage |
| famille inconnue | 3-1 (Muhstik) | 4 536 | 20 000 | balayage, attaque |

*Sources : `data/effectifs_partitions.csv`, `data/effectifs_bruts.csv`, `results/ventilation.csv`.*

Le guide prévoyait les captures 20-1 et 21-1 (Torii) comme environnement inédit. Elles ne comptent que 16 et 14 flux malveillants ; selon la règle fixée d'avance, elles ont été échangées avec la capture 34-1 avant tout entraînement. Conséquence à garder en tête : l'environnement inédit contient un type d'attaque (le DDoS) absent du développement. Il mesure donc à la fois un changement d'appareil et un changement d'attaque.

**Limites et éthique.** Peu de trafic sain (trois captures de leurres et la part bénigne des captures infectées) ; trafic de laboratoire de 2018–2019 ; proportions équilibrées artificiellement. Données publiques, aucun système tiers testé, aucun binaire manipulé.

# 4. Méthode

Le plan d'expérience (`plan_experience.md`) a été rédigé après le gel des partitions et avant l'exécution.

1. **Partitions.** Chaque capture de développement est coupée dans l'ordre chronologique (50 / 20 / 15 / 15 %). Les captures inédite et inconnue ne servent qu'à l'évaluation finale. Unicité vérifiée sur la clé capture + identifiant de connexion (`data/partitions.csv`).
2. **Validation croisée sur le train.** `StratifiedKFold` (3 plis, mélange) contre `StratifiedGroupKFold` (3 plis, groupe = capture), graine 42. Les index des plis sont conservés (`results/index_plis.csv`).
3. **Grille.** Profondeur maximale de 6, 12 ou sans limite ; au moins 1 ou 10 exemples par feuille ; forêt de 100 arbres à poids de classes équilibrés.
4. **Choix.** Meilleur F1 macro moyen en CV groupée. Seuil minimisant FP + FN sur les prédictions hors pli de la CV groupée. Les deux sont figés dans `results/config_figee.json` avant l'évaluation.
5. **Évaluation unique** du modèle réentraîné sur tout le train : F1 macro, rappel, précision, FPR, score de Brier, courbes précision-rappel et de calibration, PSI de chaque variable numérique par rapport au train.

Tout le prétraitement (imputation par la médiane avec indicateur, RobustScaler, one-hot avec regroupement des modalités rares) est appris dans le pipeline, donc sur la seule partie d'apprentissage de chaque pli. Identifiants, adresses, horodatage, port source et étiquettes sont exclus des entrées.

# 5. Résultats

## 5.1 Aléatoire contre groupé

**Tableau 3. Validation croisée sur le train (configuration retenue : profondeur libre, 1 exemple par feuille)**

| Protocole | F1 macro moyen | Écart-type | Min. à max. | Plis valides | Captures communes entre apprentissage et validation |
|---|---:|---:|---|---:|---:|
| aléatoire stratifié | 0,9991 | 0,0001 | 0,9990 à 0,9992 | 3 / 3 | 7 dans chaque pli |
| groupé par capture | 0,6867 | 0,2637 | 0,3825 à 0,8509 | 3 / 3 | 0 |

*Source : `results/cv.csv`. Sur les six configurations de la grille, les moyennes sont de 0,990 (aléatoire) et 0,677 (groupé).*

**Tableau 4. Composition des plis groupés**

| Pli | Captures en validation | Bénins | Malveillants | F1 macro |
|---|---|---:|---:|---:|
| 0 | 8-1, 20-1 | 2 737 | 4 070 | 0,851 |
| 1 | 42-1, Honeypot 4-1 | 2 435 | 6 | 0,382 |
| 2 | 1-1, 21-1, Honeypot 5-1 | 12 286 | 10 047 | 0,827 |

*Source : `results/composition_plis.csv`.*

L'hypothèse H1 est confirmée, et l'écart est massif : 31 points de F1 macro. En mode aléatoire, chaque pli de validation contient des connexions des sept captures, souvent des quasi-doublons de connexions vues en apprentissage. En mode groupé, le modèle doit reconnaître le comportement d'un appareil qu'il n'a jamais vu. Le pli 1 illustre la fragilité de l'estimation : avec 6 flux malveillants seulement, une poignée d'erreurs suffit à faire tomber le F1 macro à 0,38. Le pli 2 retire du train la capture 1-1, qui en fournit les deux tiers ; le modèle apprend alors sur 9 248 flux seulement.

Le choix des hyperparamètres compte peu (de 0,662 à 0,687 en CV groupée) : la profondeur libre avec une feuille minimale de 1 a été retenue. Le seuil calculé sur les prédictions hors pli vaut **0,03**. Il est très bas parce que, sur des captures inconnues, le modèle attribue des probabilités faibles à des flux malveillants : pour équilibrer FP et FN, le seuil descend.

## 5.2 Trois environnements

**Tableau 5. Évaluation unique du modèle figé**

| Jeu | n | Malveillants | F1 macro | Rappel | Précision | FPR | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
| initial | 12 629 | 5 754 | 0,997 | 1,000 (5 754 / 5 754) | 0,994 | 0,54 % (37 / 6 875) | 0,0006 |
| inédit | 22 053 | 20 000 | 0,266 | 0,203 (4 066 / 20 000) | 0,977 | 4,68 % (96 / 2 053) | 0,860 |
| inconnu | 24 536 | 20 000 | 0,685 | 0,915 (18 296 / 20 000) | 0,876 | 57,1 % (2 592 / 4 536) | 0,217 |

*Source : `results/environnements.csv`.*

**Tableau 6. Part des flux classés malveillants, par type de flux**

| Jeu | Capture | Type | Flux | Classés malveillants |
|---|---|---|---:|---:|
| initial | 1-1 | balayage horizontal | 4 052 | 100 % |
| initial | 8-1 | C&C | 1 687 | 100 % |
| initial | 20-1 et 21-1 | C&C Torii | 15 | 100 % (indicatif) |
| initial | toutes | bénin | 6 875 | 0,5 % |
| inédit | 34-1 | DDoS | 13 574 | **0,08 %** |
| inédit | 34-1 | C&C | 6 314 | 64,1 % |
| inédit | 34-1 | balayage horizontal | 112 | 7,1 % |
| inédit | 34-1 | bénin | 1 923 | 3,7 % |
| inédit | Honeypot 7-1 (Somfy) | bénin | 130 | 18,5 % |
| inconnu | 3-1 | attaque | 749 | 100 % |
| inconnu | 3-1 | balayage horizontal | 19 251 | 91,1 % |
| inconnu | 3-1 | bénin | 4 536 | 57,1 % |

*Source : `results/ventilation.csv`, obtenu en reconstruisant le modèle figé à l'identique ; les totaux reproduisent exactement le tableau 5.*

![Courbes précision-rappel](figures/pr.png)

**Figure 1. Courbes précision-rappel.** Sur l'environnement initial, la courbe est presque parfaite. Sur l'inédit, la précision reste élevée tant que le rappel est faible, puis aucun seuil ne permet de dépasser environ 0,9 de rappel sans perdre en précision. Sur l'inconnu, la précision chute vers 0,87 au-delà de 0,8 de rappel.

![Courbes de calibration](figures/calibration.png)

**Figure 2. Calibration.** Sur l'environnement initial, les probabilités sont bien calibrées (Brier de 0,0006). Sur l'inédit, les flux auxquels le modèle attribue une probabilité proche de 0 sont malveillants dans 90 % des cas : le modèle est sûr de lui et se trompe. Les courbes ne sont pas monotones, ce qui interdit d'interpréter le score comme une probabilité hors du domaine d'apprentissage.

## 5.3 Dérive

**Tableau 7. PSI des variables numériques par rapport au train**

| Variable | PSI inédit | PSI inconnu |
|---|---:|---:|
| `orig_ip_bytes` | 6,12 | 0,95 |
| `orig_pkts` | 5,68 | 0,29 |
| `id.resp_p` (port de destination) | 4,34 | 8,48 |
| `duration` | 3,16 | 3,06 |
| `resp_bytes` | 1,24 | 1,50 |
| `orig_bytes` | 0,74 | 1,39 |
| `resp_pkts` | 0,05 | 0,003 |
| `resp_ip_bytes` | 0,005 | 0,04 |
| `missed_bytes` | 0,00 | 0,00 |

*Source : `results/derive_psi.csv`. Il n'existe pas de seuil universel ; la pratique courante considère qu'au-delà de 0,25 la distribution a nettement changé.*

# 6. Discussion

**Écart aléatoire / groupé et cause probable.** Le découpage aléatoire mesure surtout la capacité du modèle à reconnaître des connexions qu'il a déjà vues, ou presque. Les signes en sont l'écart-type minuscule (0,0001), la présence des sept captures dans chaque pli et la dépendance au port de destination mise en évidence en TR2 et TR4. Le découpage groupé est plus pessimiste et plus instable, mais il pose la bonne question. Le découpage chronologique, utilisé pour la validation, se situe entre les deux : il dit que le modèle reste stable dans le temps sur un même appareil (F1 de 0,997), rien de plus.

**Pourquoi le DDoS passe.** Le développement ne contient aucune attaque par déni de service. Les flux DDoS de Mirai (paquets forgés, ports et volumes inhabituels, voir F3 et F4 en TR1) ne ressemblent ni aux balayages ni aux canaux de commande appris, et le modèle les range avec le trafic bénin, avec une forte confiance. À l'inverse, le canal de commande de Mirai est détecté à 64 %, parce qu'il ressemble à ceux de Hakai et de Hide and Seek. Un IDS supervisé reconnaît ce qu'il a appris, pas une attaque en général.

**Famille inconnue : bon rappel, alertes inexploitables.** Muhstik fait surtout du balayage horizontal, un comportement présent en développement : il est détecté à 91 %. Mais 57 % des flux bénins de l'appareil infecté sont aussi signalés. Deux causes probables se combinent : le seuil très bas (0,03) et le fait que ces flux « bénins » viennent d'un appareil compromis, dont le trafic ordinaire diffère de celui des appareils du train. Sur un réseau réel, ce taux de faux positifs noierait l'analyste [\[4\]](#ref-4).

**Calibration et faux positifs.** Un seuil choisi sur des prédictions hors pli groupées est plus honnête qu'un seuil choisi sur la validation, mais il hérite de la mauvaise calibration du modèle hors domaine. Sur l'environnement initial, il coûte peu (37 faux positifs sur 6 875) ; ailleurs, il amplifie les erreurs. Une calibration explicite (régression isotone sur des données de plusieurs captures) et un seuil propre à chaque type d'équipement seraient à étudier.

**Variables en dérive.** Le port de destination, les volumes émis et la durée dérivent le plus. Ce sont aussi les variables qui portent la décision en développement (TR2, TR4). Le modèle s'appuie donc sur des grandeurs propres à chaque scénario, ce qui explique sa fragilité hors domaine. Le PSI calculé ici mélange toutefois changement d'environnement et changement de classe, car les jeux inédit et inconnu sont malveillants à 91 % et 82 %, alors que le train l'est à 45 %. Pour la surveillance, il faudrait le calculer sur le trafic prédit bénin seulement.

**Surveillance proposée.**

- Suivre chaque semaine, par type d'équipement, le PSI des variables d'entrée calculé sur le trafic jugé bénin, avec une alerte au-delà de 0,25 et une revue au-delà de 1.
- Suivre le taux d'alertes par équipement et le comparer à sa moyenne mobile : une hausse brutale signale une attaque ou une dérive.
- Mesurer la part des alertes confirmées par l'analyste (précision réelle) et les faux négatifs remontés par d'autres sources (signatures, incidents).
- Conserver un jeu de référence figé, étiqueté et daté, pour mesurer chaque nouvelle version.

**Réentraînement contrôlé.** Réentraîner uniquement sur des données étiquetées et validées par un analyste. Comparer le nouveau modèle à l'ancien sur le jeu de référence et sur une capture tenue à l'écart. Le déployer d'abord en mode observation (alertes non transmises), puis progressivement. Garder la possibilité de revenir à la version précédente. Ne jamais réentraîner automatiquement sur les prédictions du modèle lui-même.

**Limites de validité.** Une seule famille inconnue, dont le comportement dominant est déjà connu ; un environnement inédit qui mélange nouvel appareil et nouvelle attaque ; trois plis groupés seulement, dont un très déséquilibré ; un train dominé par une capture. La validation a aussi servi à comparer les variantes de TR2 ; elle n'a joué ici aucun rôle dans les choix, puisque la sélection s'est faite en CV sur le train. Les écarts mesurés sont nets, mais leur valeur exacte dépend de cette sélection de captures.

# 7. Enjeux et recommandations

Ce chapitre traduit les résultats en décisions pour une organisation qui voudrait s'en servir. Chaque enjeu part d'un constat chiffré du rapport ; chaque recommandation renvoie à la section qui la justifie.

## 7.1 Enjeux par dimension

**Tableau 8. Enjeux et conséquences pour l'organisation**

| Dimension | Constat | Conséquence |
|---|---|---|
| Méthodologique | Le découpage aléatoire place des flux d'un même appareil des deux côtés de l'évaluation. | Tout score obtenu ainsi mesure la mémoire du contexte, pas la généralisation. |
| Sécurité | Le déni de service de Mirai, absent de l'apprentissage, passe presque entièrement. | Un attaquant qui change de technique trouve un angle mort ; d'autres détecteurs doivent le couvrir. |
| Opérationnel | Sur l'appareil infecté par Muhstik, 57 % des flux bénins déclenchent une alerte. | Un tel taux saturerait l'analyste et ferait ignorer les vraies alertes. |
| Gouvernance | Le plan d'expérience a été figé avant l'exécution. | Exiger ce plan figé et un protocole groupé dans tout dossier de décision de déploiement. |
| Économique | Un score de 0,999 peut conduire à sous-investir dans la surveillance. | Investir d'abord dans la diversité des données (équipements, familles) plutôt que dans le réglage fin. |
| Prospectif | Les variables les plus utiles en développement sont aussi celles qui dérivent le plus. | Surveiller la dérive en continu et prévoir un réentraînement contrôlé. |

## 7.2 Recommandations

**Tableau 9. Recommandations priorisées**

| N° | Action | Fondement | Destinataire | Priorité | Indicateur de mise en œuvre |
|---|---|---|---|---|---|
| R1 | Exiger une validation groupée par équipement ou par capture pour toute décision de déploiement | 5.1 | Direction de la sécurité | Haute | Protocole groupé présent dans chaque dossier |
| R2 | Utiliser le modèle comme signal dans un SIEM, jamais comme détecteur autonome | 5.2 | Responsable de la sécurité des systèmes d'information | Haute | Aucune action déclenchée par ce seul modèle |
| R3 | Suivre le PSI de chaque variable et déclencher une revue au-delà de 0,25 | 5.3 | Équipe d'exploitation | Haute | Tableau de bord mensuel de la dérive |
| R4 | Ajouter des captures saines et des familles variées ; évaluer en laissant une capture de côté sur tout IoT-23 | 6 | Équipe données | Moyenne | Nombre de captures et de familles couvertes ; F1 en validation groupée |
| R5 | Recalibrer les probabilités sur plusieurs captures et fixer un seuil par type d'équipement | 6 | Équipe données | Moyenne | Score de Brier par environnement |

*La colonne « Fondement » renvoie à la section du rapport qui établit le constat. Les destinataires sont des fonctions types, à adapter à l'organigramme réel.*

# 8. Conclusion

Le protocole qui estime le mieux la généralisation est celui qui **sépare les groupes de dépendance**, ici les captures, à toutes les étapes : validation croisée groupée pour le réglage, évaluation finale sur des captures et des familles jamais vues. Le découpage aléatoire, que l'organisation avait utilisé, surestime la performance de 31 points de F1 macro, et le découpage chronologique sur les mêmes appareils ne dit rien des nouveaux équipements. **Nous recommandons de ne pas déployer ce modèle comme détecteur autonome** : il manque 80 % des flux d'une capture Mirai inédite et produit 57 % de faux positifs sur un appareil infecté par une famille inconnue. Il peut servir de signal parmi d'autres, sous surveillance de la dérive, avec un réentraînement contrôlé. Prochaines étapes : ajouter des captures saines et des familles variées, évaluer en « laisser une capture de côté » sur l'ensemble d'IoT-23, et tester des caractéristiques moins liées au scénario (TR1 : fragments, incohérences de drapeaux, périodicité).

# Références

[\[1\]]{#ref-1} Arp, D., Quiring, E., Pendlebury, F., Warnecke, A., Pierazzi, F., Wressnegger, C., Cavallaro, L., & Rieck, K. (2022). Dos and don'ts of machine learning in computer security. *31st USENIX Security Symposium*, 3971–3988. https://www.usenix.org/conference/usenixsecurity22/presentation/arp

[\[2\]]{#ref-2} Pendlebury, F., Pierazzi, F., Jordaney, R., Kinder, J., & Cavallaro, L. (2019). TESSERACT: Eliminating experimental bias in malware classification across space and time. *28th USENIX Security Symposium*, 729–746. https://www.usenix.org/conference/usenixsecurity19/presentation/pendlebury

[\[3\]]{#ref-3} Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data*, 6(4), 15. https://doi.org/10.1145/2382577.2382579

[\[4\]]{#ref-4} Sommer, R., & Paxson, V. (2010). Outside the closed world: On using machine learning for network intrusion detection. *IEEE Symposium on Security and Privacy*, 305–316. https://doi.org/10.1109/SP.2010.25

[\[5\]]{#ref-5} Garcia, S., Parmisano, A., & Erquiaga, M. J. (2020). *IoT-23: A labeled dataset with malicious and benign IoT network traffic* (version 1.0.0) [jeu de données]. Zenodo. https://doi.org/10.5281/zenodo.4743746

[\[6\]]{#ref-6} Gnazou, G. B. (2026). *Travaux de recherche TR1 à TR5, Master II Cybersécurité et Internet des objets* [code source et résultats]. GitHub. https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR3_robustesse

# Annexe A. Reproductibilité et outils

**Dépôt du code.** Le code, les résultats et les figures de ce travail sont publiés sur GitHub : <https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR3_robustesse> [\[6\]](#ref-6). Les données brutes n'y figurent pas ; le script `outils/telecharger_donnees.sh` les télécharge depuis leurs sources et vérifie leur empreinte.

```bash
PYTHONPATH=. python TR3_robustesse/01_splits.py        # une seule fois, partitions figées
PYTHONPATH=. python TR3_robustesse/02_robustness.py    # une seule fois, évaluation finale
PYTHONPATH=. python TR3_robustesse/03_ventilation.py   # ventilation par capture et type, sans réglage
```

Graine 42 ; captures et proportions dans `config.yaml` ; index des partitions dans `data/partitions.csv` et des plis dans `results/index_plis.csv` ; versions dans `results/environment.json`.

Outils d'assistance : un assistant d'IA générative (Claude, Anthropic) a été utilisé pour écrire et corriger les scripts, exécuter les traitements et préparer la rédaction. L'auteur a défini le cadre de l'étude, vérifié les résultats et relu l'ensemble.

# Annexe B. Correspondance avec le sujet

**Tableau 10. Points du sujet et emplacement des preuves**

| Point du sujet | Statut | Preuve |
|---|---|---|
| 1 Métadonnées, dépendances, classes | Traité | `data/dictionnaire.md`, `data/effectifs_bruts.csv`, rapport section 3 |
| 2 Aléatoire et groupé, proportions | Traité | `results/cv.csv`, `results/composition_plis.csv` |
| 3 Absence de chevauchement, pipeline | Traité | colonne `captures_communes` de `results/cv.csv` ; prétraitement dans `src/ml.make_model` |
| 4 Validation croisée adaptée, réglage sur le développement | Traité | `results/config_figee.json`, rapport section 4 |
| 5 Famille inconnue | Traité | `results/environnements.csv` (ligne `inconnu`), `results/ventilation.csv` |
| 6 Environnement inédit, dérive, FP, calibration, surveillance | Traité | `results/derive_psi.csv`, `figures/calibration.png`, `figures/pr.png`, rapport section 6 |
| Livrables | Traité | plan, index (`data/partitions.csv`, `results/index_plis.csv`), code, métriques, courbes, discussion |
