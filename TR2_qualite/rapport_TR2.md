---
title: "Qualité des données et optimisation des caractéristiques"
subtitle: "Réduire la dimension sans dégrader la classe minoritaire"
serie: "Travail de recherche TR2"
author: "Goudi Bernard Gnazou"
encadrant: "Dr Marcelin SANDJE"
formation: "Master II Cybersécurité et Internet des objets"
etablissement: "Université virtuelle de Côte d'Ivoire (UVCI)"
depot: "https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR2_qualite"
date: "Décembre 2026"
version: "Version 1.0, rapport final"
---
# Résumé exécutif

Sur 31 581 flux d'apprentissage issus de sept captures IoT-23, nous avons diagnostiqué la qualité des données, comparé trois mises à l'échelle, trois méthodes de sélection de variables et une ACP à quatre seuils, puis évalué une seule fois le modèle retenu. Les données ne contiennent ni valeur infinie ni valeur négative, mais 64 % de durées et de volumes manquants (connexions sans réponse) et 54 % de doublons exacts, conservés car ils traduisent des balayages réels. Le RobustScaler donne le meilleur F1 macro avec la régression logistique (0,973). Avec 10 variables seulement, les méthodes Filter et Embedded atteignent le même F1 macro en validation que les 49 dimensions complètes (0,9995), tandis que la RFE perd 5 points. L'ACP, appliquée après RobustScaler, retient une seule composante à tous les seuils et dégrade fortement le résultat (F1 de 0,898, 18 % de faux positifs). Une analyse complémentaire montre que la cause est l'échelle : avec une transformation logarithmique, 4 à 11 composantes suffisent. Le modèle retenu atteint sur le test un F1 macro de 0,9994, avec un rappel de 1,000 sur la classe malveillante et de 0,999 sur la classe bénigne. **La réduction ne dégrade pas la classe minoritaire si elle passe par la sélection de variables ; l'ACP doit être précédée d'une transformation adaptée aux queues lourdes.**

**Mots-clés :** *qualité des données ; mise à l'échelle ; sélection de variables ; analyse en composantes principales ; classe minoritaire ; détection d'intrusion ; IoT-23.*

::: {custom-style="Encadré"}
**Message principal.** La réduction de dimension ne dégrade pas la classe minoritaire si elle passe par la sélection de variables : 10 variables choisies par information mutuelle ou par importance de forêt égalent les 49 dimensions du modèle complet. L'ACP échoue en revanche après RobustScaler, parce que les volumes à queue lourde gardent leur échelle d'origine ; après une transformation logarithmique, 4 à 11 composantes suffisent.
:::

**Chiffres clés**

| Indicateur | Valeur | Source |
|---|---|---|
| Flux d'apprentissage diagnostiqués | 31 581 | `results/qualite_resume.csv` |
| Durées et volumes manquants (connexions sans réponse) | 64,2 % | `results/qualite_avant.csv` |
| Doublons exacts, conservés | 17 089 (54 %) | `results/qualite_resume.csv` |
| F1 macro en validation : 10 variables (Filter ou Embedded) contre 49 dimensions | 0,9995 contre 0,9995 | `results/comparaison_selection.csv` |
| ACP après RobustScaler : composantes retenues ; taux de faux positifs | 1 ; 18,3 % | `results/comparaison_pca_val.csv` |
| Test unique : F1 macro ; rappel malveillant ; taux de faux positifs | 0,9994 ; 1,000 ; 0,11 % | `results/test_tr2.csv` |

*Toutes les valeurs proviennent des fichiers cités, produits par les scripts du dossier.*

# Abstract

On 31,581 training flows from seven IoT-23 captures, we diagnosed data quality, compared three scalers, three feature selection methods and a PCA at four variance thresholds, then evaluated the selected model once on the test set. The data contain no infinite or negative values, but 64% of durations and volumes are missing (unanswered connections) and 54% of rows are exact duplicates, kept because they reflect real scans. RobustScaler gives the best macro F1 with logistic regression (0.973). With only 10 variables, the Filter and Embedded methods reach the same validation macro F1 as the full 49 dimensions (0.9995), while RFE loses 5 points. PCA applied after RobustScaler keeps a single component at every threshold and degrades performance sharply (F1 0.898, 18% false positives); with a logarithmic transform, 4 to 11 components suffice. On the test set, the selected model reaches a macro F1 of 0.9994. Dimensionality reduction does not harm the minority class when it relies on feature selection; PCA must be preceded by a transform suited to heavy tails.

**Keywords:** *data quality; feature scaling; feature selection; principal component analysis; minority class; intrusion detection; IoT-23.*

**Sigles et abréviations**

| Sigle | Signification |
|---|---|
| ACP | Analyse en composantes principales |
| ARTCI | Autorité de régulation des télécommunications/TIC de Côte d'Ivoire |
| F1 | Moyenne harmonique de la précision et du rappel |
| FN | Faux négatif |
| FP | Faux positif |
| FPR | Taux de faux positifs (FP / (FP + VN)) |
| IDS | Système de détection d'intrusion |
| IP | Internet Protocol |
| IoT | Internet des objets |
| RFE | Élimination récursive de variables |
| SYN | Drapeau TCP d'ouverture de connexion |
| TCP | Transmission Control Protocol |
| UDP | User Datagram Protocol |

# 1. Introduction

Une passerelle IoT dispose de peu de mémoire et de calcul. Un modèle de détection embarqué doit donc rester petit, sans perdre ce qui fait sa valeur : repérer la classe la moins représentée. La question est la suivante : **comment réduire la complexité du modèle sans détériorer la détection des classes minoritaires ?**

Les objectifs sont de mesurer la qualité du jeu avant et après nettoyage, de comparer les mises à l'échelle, les méthodes de sélection et l'ACP sur une validation indépendante, puis de tester une seule fois la variante choisie selon une règle fixée à l'avance.

La suite du document est organisée comme suit. La section 2 situe le travail dans la littérature ; la section 3 décrit les données ; la section 4 présente la méthode ; la section 5 rapporte les résultats, que la section 6 discute avec leurs limites. La section 7 traduit ces résultats en enjeux et en recommandations, et la section 8 conclut. Les annexes réunissent les éléments de reproductibilité et la correspondance avec le sujet.

# 2. État de l'art

**Tableau 1. Sources mobilisées**

| Source | Apport | Usage ici |
|---|---|---|
| Guyon et Elisseeff [\[1\]](#ref-1) | Typologie des méthodes de sélection : Filter (score indépendant du modèle), Wrapper (recherche guidée par un modèle), Embedded (sélection intégrée à l'apprentissage) | Choix d'une méthode de chaque famille |
| Guyon et al. [\[2\]](#ref-2) | Élimination récursive de variables (RFE) par un modèle linéaire | Méthode Wrapper |
| Jolliffe et Cadima [\[3\]](#ref-3) | L'ACP maximise la variance conservée, sans garantie de conserver ce qui distingue les classes ; elle est sensible à l'échelle | Lecture de l'échec de l'ACP |
| Kaufman et al. [\[4\]](#ref-4) | Définition et détection de la fuite d'information | Prétraitement appris dans le pipeline, identifiants exclus |
| Arp et al. [\[5\]](#ref-5) | Pièges de l'apprentissage en sécurité, dont les corrélations parasites liées à l'artefact de capture | Lecture critique des scores proches de 1 |
| Garcia, Parmisano et Erquiaga [\[6\]](#ref-6) | Jeu IoT-23 : captures réelles, journaux Zeek étiquetés par flux | Données |

La sélection de variables conserve des grandeurs interprétables : un analyste comprend « port de destination » ou « nombre d'octets émis ». Une composante principale mélange toutes les variables, ce qui la rend opaque. Il faut donc s'attendre à un arbitrage entre compacité et lisibilité, que nous mesurons.

# 3. Données

**Jeu.** IoT-23 [\[6\]](#ref-6), Stratosphere Laboratory, CTU Prague, licence CC BY 4.0. Les variables proviennent des journaux Zeek `conn.log.labeled`, une chaîne d'extraction distincte de celle de TR1. Chaque ligne est une connexion décrite par sa durée, ses volumes, son protocole, son service et son historique d'états.

**Captures.** Dix captures téléchargées le 22 décembre 2026 depuis le serveur du laboratoire (empreintes dans `data/raw/iot23/SHA256SUMS.txt`). Sept servent au développement : 1-1 (Hide and Seek), 8-1 (Hakai), 20-1 et 21-1 (Torii), 42-1 (Trojan) et deux captures saines (Philips HUE et Amazon Echo). Les trois autres sont réservées à TR3. Au plus 20 000 flux par capture et par classe sont tirés au hasard (graine 42), puis chaque capture est coupée dans l'ordre chronologique : 50 % train, 20 % validation, 15 % test TR2, 15 % test TR4.

**Tableau 2. Effectifs des partitions de développement**

| Partition | Bénins | Malveillants | Total |
|---|---:|---:|---:|
| train | 17 458 | 14 123 | 31 581 |
| validation | 6 875 | 5 754 | 12 629 |
| test TR2 | 5 283 | 4 189 | 9 472 |

*Source : `data/effectifs_partitions.csv`. La capture 1-1 fournit 20 001 flux du train sur 31 581 (`data/effectifs_partitions_par_capture.csv`).*

**Limites.** Le jeu est équilibré par construction (le plafond de 20 000 flux par classe et par capture) et ne reflète pas la proportion réelle d'attaques sur un réseau. Une capture domine le train. Le trafic date de 2018–2019 et a été recueilli en laboratoire. Les flux bénins des captures infectées viennent d'un appareil compromis.

**Éthique.** Données publiques ; aucun système tiers testé ; aucun binaire manipulé.

# 4. Méthode

**Variables.** Neuf numériques (`duration`, `orig_bytes`, `resp_bytes`, `missed_bytes`, `orig_pkts`, `orig_ip_bytes`, `resp_pkts`, `resp_ip_bytes`, `id.resp_p`) et quatre catégorielles (`proto`, `service`, `conn_state`, `history`). Sont exclus l'horodatage, l'identifiant de connexion, les adresses IP, le port source et les étiquettes : ce sont des identifiants, propres à une capture, qui permettraient au modèle de reconnaître la capture plutôt que le comportement.

**Diagnostic et nettoyage.** Le diagnostic porte sur le train seul. La règle de nettoyage est fixe et n'apprend aucune statistique : une valeur infinie ou négative devient manquante. Les manquants sont imputés par la médiane, avec un indicateur de manque, à l'intérieur du pipeline. Les doublons exacts sont comptés mais conservés : un balayage produit des milliers de connexions identiques, et les supprimer effacerait précisément le comportement à détecter. Les valeurs extrêmes sont conservées pour la même raison.

**Encodage.** One-hot pour les quatre variables catégorielles ; les modalités vues moins de 10 fois en apprentissage sont regroupées dans une modalité « rare », et une modalité inconnue au test y est rangée aussi. Ce choix évite l'explosion de `history` (72 modalités) et rend le modèle robuste aux nouvelles valeurs. On obtient 49 dimensions.

**Comparaisons.** Toutes ajustées sur le train et mesurées sur la validation :

- trois mises à l'échelle (MinMax, Standard, Robust) avec une régression logistique, sensible à l'échelle ;
- trois méthodes de sélection, 10 variables chacune : information mutuelle (Filter), RFE avec régression logistique (Wrapper), importance de forêt aléatoire (Embedded) ;
- ACP à 80, 90, 95 et 99 % de variance ;
- le modèle de référence est une forêt aléatoire de 100 arbres, avec des poids de classes équilibrés.

**Règle de choix fixée d'avance.** Meilleur F1 macro en validation parmi « toutes les variables » et les quatre ACP, puis, à égalité, le moins de dimensions. La variante choisie est évaluée une seule fois sur le test TR2.

# 5. Résultats

## 5.1 Qualité avant et après nettoyage

**Tableau 3. Indicateurs de qualité sur le train (31 581 flux)**

| Variable | Manquants avant | Manquants après | Infinis / négatifs | Min. / médiane / max. |
|---|---:|---:|---:|---|
| `duration` | 64,2 % | 64,2 % | 0 / 0 | 0,000003 / 3,0 / 78 840 s |
| `orig_bytes` | 64,2 % | 64,2 % | 0 / 0 | 0 / 29 / 2 886 842 |
| `resp_bytes` | 64,2 % | 64,2 % | 0 / 0 | 0 / 0 / 336 516 351 |
| `orig_ip_bytes` | 0 % | 0 % | 0 / 0 | 0 / 60 / 6 527 241 |
| `resp_ip_bytes` | 0 % | 0 % | 0 / 0 | 0 / 0 / 349 618 679 |
| `id.resp_p` | 0 % | 0 % | 0 / 0 | 0 / 123 / 65 535 |
| `service` | 91,5 % | 91,5 % | sans objet | 4 modalités |
| `history` | 1,8 % | 1,8 % | sans objet | 72 modalités |
| `conn_state` | 0 % | 0 % | sans objet | 13 modalités |

*Sources : `results/qualite_avant.csv`, `results/qualite_apres.csv`. Doublons exacts : 17 089 lignes (54,1 %) ; vecteurs identiques portant deux étiquettes différentes : 0 (`results/qualite_resume.csv`).*

Le nettoyage ne change rien, faute de valeurs aberrantes au sens strict : c'est un résultat, non un oubli. Les manquants ont une cause connue. Zeek écrit « - » quand une connexion n'a reçu aucune réponse (état `S0`), ce qui est le cas de la plupart des sondes d'un balayage. Le manque est donc informatif, d'où l'indicateur ajouté à l'imputation. `service` est manquant dans 91,5 % des cas, parce que Zeek n'identifie le protocole applicatif qu'après un échange. Les maxima très éloignés des médianes (349 millions d'octets contre 0) sont réels : transferts volumineux et connexions de plusieurs heures.

![Distributions des variables numériques après log(1+x)](figures/distributions_log1p.png)

**Figure 1. Distributions des variables numériques, en log(1+x).** Plusieurs variables sont concentrées en zéro avec une longue traîne, et `missed_bytes` est quasi constante.

## 5.2 Mise à l'échelle et encodage

**Tableau 4. Mise à l'échelle, régression logistique, validation (12 629 flux, 5 754 malveillants)**

| Scaler | F1 macro | Rappel | FPR | FP / FN | Temps d'ajustement |
|---|---:|---:|---:|---:|---:|
| MinMax | 0,966 | 0,993 | 5,6 % | 386 / 39 | 0,5 s |
| Standard | 0,968 | 0,994 | 5,5 % | 376 / 32 | 0,7 s |
| **Robust** | **0,973** | **0,998** | **4,8 %** | **329 / 13** | 46,9 s |

*Source : `results/comparaison_scalers.csv`.*

Le RobustScaler, qui centre sur la médiane et divise par l'écart interquartile, résiste mieux aux valeurs extrêmes : il réduit de moitié les faux négatifs. Son temps d'ajustement est trompeur : quand l'écart interquartile d'une variable est nul, le RobustScaler la laisse à son échelle d'origine, et la régression logistique converge lentement sur ces valeurs très grandes. Nous retenons RobustScaler pour la suite, ce qui était le réglage par défaut du protocole.

## 5.3 Corrélations

![Matrice de corrélation de Spearman](figures/correlation_spearman.png)

**Figure 2. Corrélations de Spearman entre variables numériques (train).** Trois paires dépassent 0,9 : `resp_pkts`–`resp_ip_bytes` (0,997), `resp_bytes`–`resp_ip_bytes` (0,955) et `resp_bytes`–`resp_pkts` (0,909). Ces trois variables décrivent la même chose, la réponse de l'hôte distant (`results/correlations.csv`).

## 5.4 Sélection de variables

**Tableau 5. Sélection et ACP, forêt aléatoire, validation**

| Variante | Dimensions | F1 macro | Rappel | FPR | FP / FN | Taille du modèle |
|---|---:|---:|---:|---:|---:|---:|
| Toutes les variables | 49 | 0,9995 | 0,9997 | 0,06 % | 4 / 2 | 1 983 Ko |
| Filter (information mutuelle) | 10 | 0,9995 | 0,9997 | 0,06 % | 4 / 2 | 1 795 Ko |
| Wrapper (RFE) | 10 | 0,9468 | 0,9884 | 8,77 % | 603 / 67 | 506 Ko |
| Embedded (forêt) | 10 | 0,9995 | 0,9997 | 0,06 % | 4 / 2 | 1 798 Ko |
| ACP 80 % | 1 | 0,8983 | 0,9960 | 18,3 % | 1 261 / 23 | 1 806 Ko |
| ACP 90 % | 1 | 0,8983 | 0,9960 | 18,3 % | 1 261 / 23 | 1 806 Ko |
| ACP 95 % | 1 | 0,8983 | 0,9960 | 18,3 % | 1 261 / 23 | 1 806 Ko |
| ACP 99 % | 1 | 0,8983 | 0,9960 | 18,3 % | 1 261 / 23 | 1 806 Ko |

*Sources : `results/comparaison_selection.csv`, `results/comparaison_pca_val.csv`, `results/ressources_selection_val.csv`. Tailles mesurées par sérialisation du modèle.*

**Variables retenues** (`results/variables_retenues.json`) :

- **Filter** : port de destination, `orig_ip_bytes`, historique `S`, protocoles TCP et UDP, historique `D`, `duration`, `orig_bytes`, `resp_ip_bytes`, `resp_bytes`.
- **Embedded** : les mêmes à une près (`conn_state` = `S0` remplace `resp_ip_bytes`).
- **Wrapper (RFE)** : uniquement des indicateurs catégoriels (protocoles, `conn_state` = `S3` et sept motifs de `history`), aucune variable numérique.

Filter et Embedded s'accordent sur l'essentiel : le port de destination, le protocole, l'historique réduit à un SYN sans réponse et les volumes émis. La RFE, guidée par un modèle linéaire, élimine les variables numériques dont l'effet n'est pas linéaire, et perd ainsi le port. Elle donne le modèle le plus petit (506 Ko) mais multiplie les faux positifs par 150.

## 5.5 Analyse en composantes principales

![Variance expliquée cumulée](figures/variance_cumulee.png)

**Figure 3. Variance expliquée cumulée après RobustScaler (protocole).** La première composante explique 99,994 % de la variance : tous les seuils retiennent une seule dimension.

Ce résultat s'explique par l'échelle. Le RobustScaler divise chaque variable par son écart interquartile ; pour les volumes de réponse, cet écart est nul (premier et troisième quartiles à 0), et scikit-learn laisse alors la variable à son échelle d'origine. `resp_ip_bytes` garde ainsi des valeurs allant jusqu'à 350 millions, quand les autres colonnes restent de l'ordre de l'unité. La première composante, presque confondue avec cette variable, explique 99,994 % de la variance et ne sépare pas les classes.

Pour le vérifier, nous avons refait l'ACP après le test, sur la validation seulement et sans revenir sur aucun choix, avec une transformation log(1 + x) suivie d'une standardisation (`04_complements.py`).

**Tableau 6. ACP après log(1 + x) et StandardScaler (analyse complémentaire, validation)**

| Seuil de variance | Dimensions | F1 macro | FP / FN |
|---|---:|---:|---:|
| 80 % | 4 | 0,9987 | 8 / 8 |
| 90 % | 5 | 0,9992 | 4 / 6 |
| 95 % | 6 | 0,9992 | 4 / 6 |
| 99 % | 11 | 0,9994 | 4 / 3 |

*Source : `results/pca_complement_val.csv` ; courbes comparées en `figures/variance_cumulee_comparee.png`.*

Avec une échelle adaptée, cinq composantes suffisent à retrouver presque toute la performance. L'ACP n'est donc pas en cause en elle-même ; c'est sa combinaison avec le RobustScaler sur des données à queue lourde qui l'est.

## 5.6 Test

La règle a désigné la variante « toutes les variables » : son F1 macro est le plus élevé parmi les candidats de l'étape ACP.

**Tableau 7. Test TR2 (9 472 flux, lecture unique)**

| Variante retenue | F1 macro | Rappel bénin | Rappel malveillant | FPR | FP / FN |
|---|---:|---:|---:|---:|---:|
| Toutes les variables (49 dimensions) | 0,9994 | 0,9989 (5 277 / 5 283) | 1,0000 (4 189 / 4 189) | 0,11 % | 6 / 0 |

*Sources : `results/test_tr2.csv`, `results/rapport_par_classe_test.txt`.*

Le test confirme la validation (F1 macro de 0,9995). Le modèle complet occupe 1,98 Mo et prédit les 12 629 flux de validation en 0,08 s sur un processeur de bureau à 4 cœurs.

# 6. Discussion

**La réduction dégrade-t-elle la classe minoritaire ?** Cela dépend de la méthode. Les sélections Filter et Embedded gardent, avec 10 variables, le même rappel malveillant que le modèle complet (2 faux négatifs sur 5 754). La RFE le dégrade un peu (67 faux négatifs) et surtout la classe bénigne (603 faux positifs). L'ACP mal mise à l'échelle conserve le rappel malveillant (0,996) mais classe 18 % des flux bénins comme malveillants, ce qui rendrait l'outil inutilisable : c'est la classe bénigne, minoritaire dans plusieurs captures, qui souffre. Il faut donc lire le rappel de chaque classe, pas seulement le F1 macro.

**Ressources.** Le gain de taille des variantes à 10 variables reste faible pour une forêt (1 795 Ko contre 1 983 Ko, soit −9 %), car la taille dépend surtout du nombre de nœuds, peu affecté ici. Le vrai gain est ailleurs : cinq variables numériques au lieu de neuf à calculer sur la passerelle, et un modèle plus lisible. Pour réduire réellement l'empreinte, il faudrait limiter la profondeur ou le nombre d'arbres, ce que TR4 explore.

**Interprétabilité.** Les variables sélectionnées se lisent directement : « une connexion TCP vers tel port, réduite à un SYN sans réponse, avec peu d'octets émis » décrit un balayage. Une composante principale, combinaison de 49 colonnes, ne se lit pas. Pour un IDS supervisé par un analyste, la sélection est préférable.

**Des scores trop beaux.** Un F1 macro de 0,9995 doit éveiller la méfiance [\[5\]](#ref-5). Le port de destination arrive en tête des trois méthodes : dans ces captures, chaque logiciel malveillant vise quelques ports précis, et le modèle peut reconnaître la capture plutôt que le comportement. TR3 montre que cette performance ne tient pas sur une capture inédite, et l'ablation de TR4 confirme le poids du port. La validation et le test sont tirés des mêmes captures que le train, dans des tranches de temps plus tardives : ils mesurent la stabilité dans le temps, pas la généralisation à un nouvel appareil.

**Limites.** Une seule validation, sans intervalle de confiance ; une capture qui fournit les deux tiers du train ; 10 variables imposées à toutes les méthodes, sans recherche du nombre optimal ; mesures de ressources faites sur une machine de bureau, pas sur une passerelle.

# 7. Enjeux et recommandations

Ce chapitre traduit les résultats en décisions pour une organisation qui voudrait s'en servir. Chaque enjeu part d'un constat chiffré du rapport ; chaque recommandation renvoie à la section qui la justifie.

## 7.1 Enjeux par dimension

**Tableau 8. Enjeux et conséquences pour l'organisation**

| Dimension | Constat | Conséquence |
|---|---|---|
| Technique | Les volumes ont des queues lourdes et certaines variables un écart interquartile nul. | Choisir la transformation avant toute méthode fondée sur la variance ou les distances. |
| Opérationnel | Avec 10 variables, la passerelle calcule 5 variables numériques au lieu de 9 ; le modèle passe de 1 983 à 1 795 Ko. | Gain de calcul réel, gain de mémoire modeste : la taille dépend surtout du nombre d'arbres et de leur profondeur. |
| Gouvernance des données | Doublons et valeurs manquantes portent du sens (balayages, connexions sans réponse). | Ne pas nettoyer à l'aveugle ; documenter chaque règle et garder un indicateur de manque. |
| Analytique | L'ACP mal mise à l'échelle garde 0,996 de rappel malveillant mais signale 18 % des flux bénins. | Lire le rappel de chaque classe, pas seulement le F1 macro. |
| Juridique et éthique | Aucune adresse IP ni aucun identifiant n'entre dans les modèles. En Côte d'Ivoire, ces traitements relèvent de la loi n° 2013-450 du 19 juin 2013 relative à la protection des données à caractère personnel, dont l'ARTCI est l'autorité de contrôle. | La sélection de variables réduit aussi l'exposition aux données personnelles, ce qui va dans le sens de la minimisation. |
| Prospectif | La variante à 10 variables n'a été évaluée qu'en validation, sur des captures connues. | L'évaluer sur des captures inédites (protocole de TR3) avant de la retenir pour un déploiement. |

## 7.2 Recommandations

**Tableau 9. Recommandations priorisées**

| N° | Action | Fondement | Destinataire | Priorité | Indicateur de mise en œuvre |
|---|---|---|---|---|---|
| R1 | Retenir la sélection Embedded à 10 variables pour le prototype | 5.4 | Équipe en charge de l'IDS | Haute | F1 macro et rappel par classe sur captures inédites |
| R2 | Appliquer log(1 + x) puis une standardisation avant toute ACP ou méthode fondée sur les distances | 5.5 | Équipe données | Haute | Plus d'une composante retenue à 95 % de variance |
| R3 | Conserver doublons et valeurs manquantes porteuses de sens, avec indicateur de manque | 5.1 | Responsable des données | Moyenne | Règles de nettoyage documentées et versionnées |
| R4 | Rapporter rappel et taux de faux positifs par classe dans chaque évaluation | 6 | Toutes les équipes d'analyse | Haute | Présence de ces mesures dans chaque rapport |
| R5 | Mesurer temps de calcul et mémoire sur la passerelle cible | 6, ressources | Équipe infrastructure | Moyenne | Latence au 95e centile mesurée sur l'équipement |

*La colonne « Fondement » renvoie à la section du rapport qui établit le constat. Les destinataires sont des fonctions types, à adapter à l'organigramme réel.*

# 8. Conclusion

Réduire la complexité sans perdre la classe minoritaire est possible, à condition de choisir la bonne méthode. **Nous recommandons la sélection Embedded (importance de forêt) à 10 variables** : en validation, elle égale le modèle complet (F1 macro de 0,9995, 2 faux négatifs, 4 faux positifs), elle garde des variables qu'un analyste comprend et elle réduit le calcul des caractéristiques sur la passerelle. Le RobustScaler convient aux modèles linéaires, mais il ne doit pas précéder une ACP sur des volumes à queue lourde ; si une ACP est nécessaire, il faut d'abord appliquer une transformation logarithmique. Cette recommandation repose sur la validation : la variante à 10 variables n'a pas été soumise au test, réservé par la règle à la variante complète. Principale limite : la performance est mesurée sur les mêmes captures que l'apprentissage et dépend fortement du port. Suite logique : évaluer la variante recommandée sur des captures inédites, puis réduire la taille de la forêt elle-même.

# Références

[\[1\]]{#ref-1} Guyon, I., & Elisseeff, A. (2003). An introduction to variable and feature selection. *Journal of Machine Learning Research*, 3, 1157–1182. https://jmlr.org/papers/v3/guyon03a.html

[\[2\]]{#ref-2} Guyon, I., Weston, J., Barnhill, S., & Vapnik, V. (2002). Gene selection for cancer classification using support vector machines. *Machine Learning*, 46, 389–422. https://doi.org/10.1023/A:1012487302797

[\[3\]]{#ref-3} Jolliffe, I. T., & Cadima, J. (2016). Principal component analysis: A review and recent developments. *Philosophical Transactions of the Royal Society A*, 374(2065), 20150202. https://doi.org/10.1098/rsta.2015.0202

[\[4\]]{#ref-4} Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data*, 6(4), 15. https://doi.org/10.1145/2382577.2382579

[\[5\]]{#ref-5} Arp, D., Quiring, E., Pendlebury, F., Warnecke, A., Pierazzi, F., Wressnegger, C., Cavallaro, L., & Rieck, K. (2022). Dos and don'ts of machine learning in computer security. *31st USENIX Security Symposium*, 3971–3988. https://www.usenix.org/conference/usenixsecurity22/presentation/arp

[\[6\]]{#ref-6} Garcia, S., Parmisano, A., & Erquiaga, M. J. (2020). *IoT-23: A labeled dataset with malicious and benign IoT network traffic* (version 1.0.0) [jeu de données]. Zenodo. https://doi.org/10.5281/zenodo.4743746

[\[7\]]{#ref-7} Gnazou, G. B. (2026). *Travaux de recherche TR1 à TR5, Master II Cybersécurité et Internet des objets* [code source et résultats]. GitHub. https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR2_qualite

# Annexe A. Reproductibilité et outils

**Dépôt du code.** Le code, les résultats et les figures de ce travail sont publiés sur GitHub : <https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR2_qualite> [\[7\]](#ref-7). Les données brutes n'y figurent pas ; le script `outils/telecharger_donnees.sh` les télécharge depuis leurs sources et vérifie leur empreinte.

```bash
PYTHONPATH=. python TR3_robustesse/01_splits.py     # une seule fois, partitions communes à TR2, TR3, TR4
PYTHONPATH=. python TR2_qualite/01_clean.py
PYTHONPATH=. python TR2_qualite/02_scaling_selection.py
PYTHONPATH=. python TR2_qualite/03_pca_eval.py      # lit le test TR2 une seule fois
PYTHONPATH=. python TR2_qualite/04_complements.py   # analyses complémentaires, validation seulement
```

Graine 42 ; paramètres dans `config.yaml` ; versions dans `results/environment.json` (Python 3.13, scikit-learn 1.10.0, pandas 3.0.5). La RFE a tourné sur le train complet ; l'étape `02_scaling_selection.py` prend environ 25 minutes sur 4 cœurs.

Outils d'assistance : un assistant d'IA générative (Claude, Anthropic) a été utilisé pour écrire et corriger les scripts, exécuter les traitements et préparer la rédaction. L'auteur a défini le cadre de l'étude, vérifié les résultats et relu l'ensemble.

# Annexe B. Correspondance avec le sujet

**Tableau 10. Points du sujet et emplacement des preuves**

| Point du sujet | Statut | Preuve |
|---|---|---|
| 1 Diagnostic complet | Traité | `results/qualite_avant.csv`, `results/qualite_resume.csv`, rapport section 5.1 |
| 2 Tableau avant/après, valeurs extrêmes conservées | Traité | `results/qualite_apres.csv`, `figures/distributions_log1p.png` |
| 3 Trois mises à l'échelle, encodage justifié | Traité | `results/comparaison_scalers.csv`, rapport section 5.2 |
| 4 Corrélations, Filter, RFE, Embedded | Traité | `results/correlations.csv`, `figures/correlation_spearman.png`, `results/scores_selection.csv`, `results/variables_retenues.json`, `results/comparaison_selection.csv` |
| 5 ACP à 80, 90, 95 et 99 % | Traité | `results/comparaison_pca_val.csv`, `figures/variance_cumulee.png` |
| 6 Validation puis test, rappel, F1 macro, ressources | Traité | `results/test_tr2.csv`, `results/rapport_par_classe_test.txt`, `results/ressources_selection_val.csv` |
| Livrables | Traité | rapport, scripts, matrice de corrélation, variables retenues, courbe de variance, comparatif, recommandations (rapport, chapitres 7 et 8) |
