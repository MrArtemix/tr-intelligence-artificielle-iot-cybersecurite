---
title: "Conception d'un IDS supervisé pour un réseau IoT"
subtitle: "Concilier performance, interprétabilité et contraintes des objets connectés"
serie: "Travail de recherche TR4"
author: "Goudi Bernard Gnazou"
encadrant: "Dr Marcelin SANDJE"
formation: "Master II Cybersécurité et Internet des objets"
etablissement: "Université virtuelle de Côte d'Ivoire (UVCI)"
depot: "https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR4_ids"
date: "Décembre 2026"
version: "Version 1.0, rapport final"
---
# Résumé exécutif

Nous avons comparé un arbre de décision, une forêt aléatoire et un SVM à noyau RBF pour détecter les connexions malveillantes dans des journaux Zeek issus d'IoT-23, en binaire puis en multiclasse. L'arbre et la forêt dépassent 0,999 de F1 macro en validation ; le SVM, avec le prétraitement commun, classe tout le trafic comme malveillant. La forêt aléatoire (100 arbres, profondeur libre, seuil 0,56) a été retenue puis testée une seule fois : F1 macro de 0,999, rappel de 0,9998 (4 191 flux malveillants sur 4 192) et taux de faux positifs de 0,15 % (8 sur 5 276). Elle analyse environ 120 000 flux par seconde en lot et occupe 2 Mo. Ces chiffres sont à prendre avec précaution : sans le port de destination, le taux de faux positifs passe de 0,06 % à 8,4 %, et le rappel sur une famille inconnue tombe à 0,85. **Le modèle convient comme composant d'un dispositif de détection supervisé par un analyste, pas comme outil de blocage automatique.**

**Mots-clés :** *système de détection d'intrusion ; apprentissage supervisé ; forêt aléatoire ; interprétabilité ; Internet des objets ; Zeek ; IoT-23.*

::: {custom-style="Encadré"}
**Message principal.** Une forêt aléatoire de 2 Mo détecte 99,98 % des connexions malveillantes du test avec 0,15 % de fausses alertes, et traite plus de 100 000 flux par seconde. Elle s'appuie toutefois largement sur le port de destination et ne vaut que pour les scénarios appris : elle doit alerter un analyste, jamais bloquer seule.
:::

**Chiffres clés**

| Indicateur | Valeur | Source |
|---|---|---|
| F1 macro, test unique | 0,9990 | `results/test_final.csv` |
| Rappel sur les connexions malveillantes | 0,9998 (4 191 / 4 192) | `results/test_final.csv` |
| Taux de faux positifs | 0,15 % (8 / 5 276) | `results/test_final.csv` |
| Débit en lot ; taille du modèle | 121 113 flux/s ; 1 996 Ko | `results/test_final.csv` |
| Latence médiane par flux : tous les cœurs contre un seul | 43,9 ms contre 14,5 ms | `results/test_final.csv`, `results/latence_complement_val.csv` |
| Taux de faux positifs sans le port de destination (validation) | 8,42 % | `results/ablation_val.csv` |
| Rappel sur une famille inconnue | 0,847 | `results/test_final.csv` |

*Toutes les valeurs proviennent des fichiers cités, produits par les scripts du dossier.*

# Abstract

We compared a decision tree, a random forest and an RBF-kernel SVM for detecting malicious connections in Zeek logs from IoT-23, first as a binary then as a multiclass task. The tree and the forest exceed 0.999 macro F1 in validation; with the shared preprocessing, the SVM labels all traffic as malicious. The random forest (100 trees, unrestricted depth, threshold 0.56) was selected and tested once: macro F1 of 0.999, recall of 0.9998 (4,191 of 4,192 malicious flows) and a false positive rate of 0.15% (8 of 5,276). It processes about 120,000 flows per second in batch mode and takes 2 MB. These figures call for caution: without the destination port, the false positive rate rises from 0.06% to 8.4%, and recall on an unknown family drops to 0.85. The model is suitable as one component of a detection system supervised by an analyst, not as an automatic blocking tool.

**Keywords:** *intrusion detection system; supervised learning; random forest; interpretability; Internet of Things; Zeek; IoT-23.*

**Sigles et abréviations**

| Sigle | Signification |
|---|---|
| ARTCI | Autorité de régulation des télécommunications/TIC de Côte d'Ivoire |
| C&C | Commande et contrôle (canal de pilotage d'un logiciel malveillant) |
| F1 | Moyenne harmonique de la précision et du rappel |
| FN | Faux négatif |
| FP | Faux positif |
| FPR | Taux de faux positifs (FP / (FP + VN)) |
| IDS | Système de détection d'intrusion |
| IP | Internet Protocol |
| IoT | Internet des objets |
| PCAP | Fichier de capture de paquets |
| RBF | Noyau gaussien (radial basis function) |
| SIEM | Gestion des informations et des événements de sécurité |
| SVM | Machine à vecteurs de support |

# 1. Introduction

Une administration veut renforcer la sécurité de ses équipements connectés par une détection automatique des comportements malveillants, avec une supervision humaine. Les contraintes sont fortes : peu de ressources sur les passerelles, un coût élevé des fausses alertes et l'obligation d'expliquer une alerte avant d'agir. La question est la suivante : **comment concevoir un IDS supervisé performant, interprétable et compatible avec les contraintes IoT ?**

La suite du document est organisée comme suit. La section 2 situe le travail dans la littérature ; la section 3 décrit les données ; la section 4 présente la méthode ; la section 5 rapporte les résultats, que la section 6 discute avec leurs limites. La section 7 traduit ces résultats en enjeux et en recommandations, et la section 8 conclut. Les annexes réunissent les éléments de reproductibilité et la correspondance avec le sujet.

# 2. État de l'art

**Tableau 1. Sources mobilisées**

| Source | Apport | Usage ici |
|---|---|---|
| Buczak et Guven [\[1\]](#ref-1) | Panorama des méthodes d'apprentissage et de fouille pour la détection d'intrusion ; les arbres et les forêts sont parmi les plus utilisés | Choix des familles de modèles |
| Sommer et Paxson [\[2\]](#ref-2) | Les fausses alertes coûtent cher, les alertes doivent pouvoir s'expliquer, et l'évaluation est difficile | Primauté du FPR, ablation, supervision humaine |
| Breiman [\[3\]](#ref-3) | Forêts aléatoires : agrégation d'arbres décorrélés, robustes, peu sensibles à l'échelle | Modèle candidat |
| Cortes et Vapnik [\[4\]](#ref-4) | SVM : marge maximale, noyaux ; sensible à l'échelle des variables | Modèle candidat |
| Scarfone et Mell [\[5\]](#ref-5), NIST SP 800-94 | Architecture d'un système de détection et de prévention : capteurs, console, réponse, combinaison signatures et anomalies | Architecture de déploiement |
| Koroniotis et al. [\[6\]](#ref-6) ; Moustafa [\[7\]](#ref-7) ; Neto et al. [\[8\]](#ref-8) | Jeux IoT publics : Bot-IoT, TON_IoT, CICIoT2023 | Choix du jeu |
| Garcia, Parmisano et Erquiaga [\[9\]](#ref-9) | IoT-23 : PCAP réels et journaux Zeek étiquetés par connexion | Jeu retenu |

**Choix du jeu.** CICIoT2023, TON_IoT et Bot-IoT offrent davantage d'attaques et de volume, mais leurs caractéristiques sont précalculées par les auteurs, et une partie de leur trafic est générée. IoT-23 a été retenu pour trois raisons : il fournit à la fois les PCAP et les journaux Zeek, ce qui assure la continuité avec TR1 ; ses étiquettes sont attachées à chaque connexion ; et ses captures correspondent à des appareils et des logiciels malveillants réels, ce qui permet de tester la généralisation (TR3).

# 3. Données

**Jeu.** IoT-23 [\[9\]](#ref-9), Stratosphere Laboratory, CTU Prague, licence CC BY 4.0 ; journaux Zeek `conn.log.labeled` de sept captures de développement (1-1, 8-1, 20-1, 21-1, 42-1 et deux captures saines) et d'une capture de famille inconnue (3-1, Muhstik). Les partitions sont communes à TR2 et TR3 et figées dans `data/partitions.csv`. Le test final de TR4 est formé des 15 % chronologiquement les plus tardifs de chaque capture de développement ; il n'a servi à rien d'autre.

**Tableau 2. Effectifs**

| Partition | Bénins | Malveillants |
|---|---:|---:|
| train | 17 458 | 14 123 |
| validation | 6 875 | 5 754 |
| test TR4 | 5 276 | 4 192 |
| famille inconnue (3-1) | 4 536 | 20 000 |

*Source : `data/effectifs_partitions.csv`.*

**Étiquettes.**

- **Binaire** : malveillant si l'étiquette commence par « Malicious ». C'est la décision utile en exploitation : alerter ou non.
- **Multiclasse** : type d'attaque (`detailed-label`). Les types vus moins de 50 fois en apprentissage sont regroupés dans « Autre malveillant » (C&C Torii, téléchargement de fichier). Restent quatre classes : bénin, balayage horizontal, commande et contrôle (C&C), autre malveillant. Le type aide l'analyste à prioriser.

**Caractéristiques.** 9 variables numériques (durée, octets et paquets dans chaque sens, octets manqués, port de destination) et 4 catégorielles (protocole, service, état et historique de connexion). Les adresses IP, le port source, l'horodatage et l'identifiant de connexion sont exclus, car ils identifient la capture et non le comportement.

**Limites et éthique.** Trafic de laboratoire de 2018–2019 ; classes équilibrées artificiellement ; une capture (1-1) fournit 63 % du train ; peu de types d'attaque. Données publiques, aucun système tiers testé, aucun binaire manipulé.

# 4. Méthode

**Pipeline sans fuite.** Imputation par la médiane avec indicateur de manque, RobustScaler pour les numériques, one-hot avec regroupement des modalités rares pour les catégorielles. Tout est appris dans `fit()`, donc sur le train seul, puis appliqué tel quel à la validation et au test.

**Modèles et grille** (poids de classes équilibrés) :

- arbre de décision : profondeur 8 ou 16, au moins 1 ou 10 exemples par feuille ;
- forêt aléatoire : profondeur 12 ou libre, 100 ou 200 arbres ;
- SVM RBF : C = 1 ou 10, gamma « scale ». Il est entraîné sur 15 000 flux tirés du train, car son coût croît avec le carré du nombre d'exemples. La comparaison n'est donc pas à données égales.

**Choix.** Meilleur F1 macro binaire en validation. Le seuil de décision minimise FP + FN sur la validation. Les modèles multiclasses reprennent les meilleurs paramètres binaires de chaque famille. Tout est figé dans `results/best_params.json` avant le test.

**Test final unique.** Rappel, F1 macro, FPR, matrices de confusion binaire et multiclasse, rappel sur la famille inconnue. Latence mesurée flux par flux sur 500 flux (pipeline scikit-learn seulement, sans capture ni Zeek), débit en lot, taille du modèle sérialisé.

**Explicabilité.** Importance par permutation (baisse du F1 macro quand on mélange une variable, 5 répétitions) et ablation (réentraînement sans le port, puis sans l'historique et l'état), toutes deux sur la validation.

# 5. Résultats

## 5.1 Comparaison en validation

**Tableau 3. Meilleure configuration de chaque famille, validation (12 629 flux, 5 754 malveillants)**

| Modèle | Paramètres | F1 macro binaire | Rappel | FPR | F1 macro multiclasse | Temps d'apprentissage |
|---|---|---:|---:|---:|---:|---:|
| Arbre de décision | profondeur 8, feuille 1 | 0,9994 | 0,9991 | 0,03 % | 0,977 | 0,21 s |
| **Forêt aléatoire** | **profondeur libre, 100 arbres** | **0,9995** | **0,9997** | **0,06 %** | **0,982** | **0,56 s** |
| SVM RBF (15 000 flux) | C = 1 | 0,3130 | 1,0000 | 100 % | 0,180 | 18,4 s |

*Sources : `results/comparaison_binaire_val.csv` (10 configurations), `results/comparaison_multiclasse_val.csv`.*

L'arbre et la forêt sont presque à égalité : 2 faux positifs et 5 faux négatifs pour l'arbre, 4 et 2 pour la forêt. La forêt l'emporte de peu en binaire et nettement en multiclasse. Le SVM classe les 12 629 flux comme malveillants, quel que soit C. Ce n'est pas une limite intrinsèque du modèle. Après RobustScaler, certaines variables gardent des valeurs de plusieurs centaines de millions (voir TR2), et le noyau RBF, qui repose sur des distances, devient constant. Un diagnostic mené après le test, sur la validation seulement, le confirme : avec log(1 + x) suivi d'une standardisation, le même SVM atteint un F1 macro de 0,972 (`results/svm_diagnostic_val.csv`). Il reste alors en dessous des arbres, avec 5 % de faux positifs.

## 5.2 Modèle retenu

**Forêt aléatoire, 100 arbres, profondeur libre, au moins 1 exemple par feuille, poids de classes équilibrés ; seuil de décision 0,56 sur la probabilité de la classe malveillante** (`results/best_params.json`).

## 5.3 Test final

**Tableau 4. Test final (9 468 flux, 4 192 malveillants, lecture unique)**

| Mesure | Valeur |
|---|---:|
| F1 macro | 0,9990 |
| Rappel (classe malveillante) | 0,9998 (4 191 / 4 192) |
| Précision | 0,9981 |
| FPR | 0,15 % (8 / 5 276) |
| Latence par flux, médiane | 43,9 ms |
| Latence par flux, 95e centile | 46,8 ms |
| Débit en lot | 121 113 flux/s |
| Taille du modèle | 1 996 Ko |
| Rappel sur la famille inconnue (Muhstik) | 0,847 (sur 20 000 flux) |

*Source : `results/test_final.csv`. Machine : 4 cœurs x86_64, 16,9 Go de RAM, Linux (`results/environment.json`).*

![Matrice de confusion binaire](figures/confusion_binaire.png)

**Figure 1. Matrice de confusion binaire (test).** 5 268 vrais négatifs, 8 faux positifs, 1 faux négatif, 4 191 vrais positifs.

![Matrice de confusion multiclasse](figures/confusion_multiclasse.png)

**Figure 2. Matrice de confusion multiclasse (test).** Le balayage horizontal et le C&C sont reconnus sans erreur. 14 flux bénins sur 5 276 sont mal classés, dont 12 comme balayage. La classe « Autre malveillant » ne compte qu'un flux dans le test (une connexion C&C Torii), classé à tort comme bénin.

**Tableau 5. Rappel par classe, multiclasse (test)**

| Classe | Effectif | Rappel |
|---|---:|---:|
| Bénin | 5 276 | 0,997 |
| Balayage horizontal | 2 928 | 1,00 |
| C&C | 1 263 | 1,00 |
| Autre malveillant | 1 | 0,00 |

*Sources : `results/rapport_multiclasse_test.txt`, `results/confusion_multiclasse_test.csv`. Le F1 macro multiclasse (0,75) est tiré vers le bas par cette seule connexion.*

**Latence.** La médiane de 44 ms par flux surprend pour un modèle de cette taille. Une mesure complémentaire sur la validation l'explique : la forêt est réglée pour répartir le calcul sur tous les cœurs, et lancer ces fils d'exécution pour un seul flux coûte plus cher que le calcul lui-même. Sur un seul cœur, la latence médiane tombe à 14,5 ms (95e centile : 16,6 ms) et le débit en lot monte à 141 800 flux/s (`results/latence_complement_val.csv`). Pour un traitement flux par flux, il faut donc désactiver le parallélisme ou regrouper les flux par petits lots.

## 5.4 Contribution des variables

![Importance par permutation](figures/importance.png)

**Figure 3. Importance par permutation (validation, baisse du F1 macro).** Trois variables portent presque toute la décision : le port de destination (0,230), le protocole (0,225) et l'historique de connexion (0,153). La durée vient loin derrière (0,003) ; les volumes ne comptent presque pas, pris un par un (`results/importance_permutation_val.csv`).

**Tableau 6. Ablation (validation)**

| Variante | F1 macro | Rappel | FPR | FP / FN |
|---|---:|---:|---:|---:|
| Modèle complet | 0,9995 | 0,9997 | 0,06 % | 4 / 2 |
| Sans le port de destination | 0,9457 | 0,9818 | 8,42 % | 579 / 105 |
| Sans l'historique ni l'état de connexion | 0,9996 | 0,9998 | 0,06 % | 4 / 1 |

*Source : `results/ablation_val.csv`.*

Retirer le port multiplie les faux positifs par 145. Retirer l'historique et l'état ne change rien : leur information est redondante avec celle des volumes et du protocole, que le modèle sait exploiter quand ils sont présents. L'importance par permutation et l'ablation se complètent donc. La première mesure ce que le modèle utilise ; la seconde, ce dont il a besoin.

# 6. Discussion

## 6.1 Lecture des résultats

**Compromis entre performance, coût et interprétabilité.** L'arbre de décision de profondeur 8 obtient presque le même score que la forêt (0,9994 contre 0,9995), s'apprend en 0,2 s et se lit comme une suite de règles qu'un analyste peut vérifier. La forêt est un peu meilleure, surtout en multiclasse, et plus stable. Elle reste petite (2 Mo) et rapide (plus de 100 000 flux/s), mais une décision y résulte de 100 arbres. Le SVM est le plus coûteux et, ici, le plus fragile au prétraitement. Pour une passerelle, l'arbre est un choix défendable ; pour un capteur central, la forêt.

**Ce que le score ne dit pas.** Un F1 macro de 0,999 vient d'un test tiré des mêmes captures que l'apprentissage, simplement plus tardif. L'ablation montre que le modèle s'appuie largement sur le port de destination : chaque logiciel malveillant de ces captures vise quelques ports précis. C'est un raccourci, efficace ici mais fragile, comme le montre TR3 : sur une capture Mirai inédite, le même type de forêt ne détecte que 20 % des flux malveillants.

**Limites de l'explicabilité.** L'importance par permutation est globale : elle ne dit pas pourquoi tel flux a déclenché une alerte. Elle se partage aussi entre variables corrélées (les trois volumes de réponse, par exemple), dont chacune paraît alors peu importante. Pour l'analyste, il faudrait une explication locale (chemin de décision dans l'arbre, ou contributions par flux) et, surtout, rattacher l'alerte au contexte : équipement, destination, historique récent.

**Attaques inconnues.** Un modèle supervisé ne donne aucune garantie sur ce qu'il n'a pas appris. Le rappel de 0,85 sur Muhstik tient au fait que cette famille pratique surtout le balayage, déjà connu ; le déni de service de Mirai, absent de l'apprentissage, passe presque entièrement (TR3). D'où la nécessité de combiner ce modèle avec une détection d'anomalies et des signatures.

**Détection différée.** Les variables de Zeek ne sont connues qu'à la fin de la connexion. Une inondation de 20 secondes ne sera signalée qu'après coup. Pour réagir plus vite, il faudrait des agrégats par fenêtre courte, comme proposé en TR1.

## 6.2 Architecture de déploiement

![Architecture de déploiement proposée](figures/architecture_deploiement.png)

**Figure 4. Architecture proposée.** Le trafic des objets est copié par un miroir de port et analysé par Zeek. Trois détecteurs travaillent en parallèle : des signatures pour les menaces connues (Suricata, indicateurs de compromission), l'IDS supervisé pour les comportements appris et une détection d'anomalies qui compare chaque équipement à son propre profil. Le SIEM corrèle leurs alertes, les dédoublonne et les priorise. L'analyste décide ; ses verdicts nourrissent un réentraînement contrôlé.

**Rôle de chaque brique.**

- **Signatures** : précises et explicables, elles ne voient que le connu.
- **IDS supervisé** : il généralise au-delà des signatures, dans la limite de ce qu'il a appris.
- **Détection d'anomalies** : elle est la seule à pouvoir signaler un déni de service jamais vu, au prix de fausses alertes.
- **SIEM** : il donne le contexte, car trois signaux faibles sur le même équipement valent plus qu'une alerte isolée.

**Risques du blocage automatique.**

1. **Couper un équipement critique sur un faux positif.** Avec un FPR de 0,15 %, un parc qui produit un million de connexions par jour génère environ 1 500 fausses alertes ; bloquer automatiquement reviendrait à couper des capteurs légitimes chaque jour.
2. **Être manipulé.** Un attaquant qui connaît la règle peut usurper l'adresse d'un équipement pour le faire bloquer : le blocage devient lui-même un déni de service.
3. **Perdre la trace.** Un blocage silencieux masque l'incident au lieu de l'expliquer.

**Règles proposées.**

- Validation humaine avant tout blocage ; confinement temporaire et réversible (VLAN de quarantaine plutôt que coupure).
- Liste d'équipements protégés (alarmes, équipements médicaux, contrôle d'accès), jamais bloqués d'office.
- Blocage automatique réservé aux cas où plusieurs détecteurs concordent et où l'équipement n'est pas protégé.
- Journalisation de chaque action, retour arrière documenté, revue hebdomadaire des faux positifs.

# 7. Enjeux et recommandations

Ce chapitre traduit les résultats en décisions pour une organisation qui voudrait s'en servir. Chaque enjeu part d'un constat chiffré du rapport ; chaque recommandation renvoie à la section qui la justifie.

## 7.1 Enjeux par dimension

**Tableau 7. Enjeux et conséquences pour l'organisation**

| Dimension | Constat | Conséquence |
|---|---|---|
| Technique | Le modèle dépend du port de destination ; les variables de Zeek ne sont connues qu'en fin de connexion. | Détection fragile hors des scénarios appris et différée pour les attaques longues. |
| Opérationnel | Avec 0,15 % de faux positifs, un parc d'un million de connexions par jour produirait environ 1 500 fausses alertes. | La corrélation dans un SIEM et la priorisation sont indispensables. |
| Économique | Hypothèse de calcul : 2 minutes d'examen par alerte, soit 50 heures d'analyste par jour pour 1 500 alertes. | Le coût humain des fausses alertes dépasse de loin celui du calcul ; c'est lui qu'il faut réduire en priorité. |
| Juridique et éthique | Les journaux de connexion sont des données personnelles ; en Côte d'Ivoire, ces traitements relèvent de la loi n° 2013-450 du 19 juin 2013 relative à la protection des données à caractère personnel, dont l'ARTCI est l'autorité de contrôle. Les journaux d'alerte peuvent aussi servir de preuve dans une procédure au titre de la loi n° 2013-451 du 19 juin 2013 relative à la lutte contre la cybercriminalité. | Garantir l'intégrité, l'horodatage et la durée de conservation des journaux ; tracer chaque décision de confinement. |
| Organisationnel | L'analyste reste le décideur ; ses verdicts nourrissent le réentraînement. | Définir les rôles (analyste, responsable sécurité, exploitation) et une revue hebdomadaire des faux positifs. |
| Ressources IoT | 2 Mo et 14,5 ms par flux sur un cœur, mesurés sur un poste de travail. | Compatibilité avec la passerelle cible à confirmer par une mesure sur l'équipement. |

## 7.2 Recommandations

**Tableau 8. Recommandations priorisées**

| N° | Action | Fondement | Destinataire | Priorité | Indicateur de mise en œuvre |
|---|---|---|---|---|---|
| R1 | Déployer en mode alerte seulement, intégré au SIEM | 6, risques du blocage | Responsable de la sécurité des systèmes d'information | Haute | Aucun blocage décidé par le modèle seul |
| R2 | Désactiver le parallélisme pour la prédiction flux par flux, ou regrouper les flux par petits lots | 5.3, latence | Équipe d'intégration | Haute | Latence au 95e centile mesurée sur la passerelle |
| R3 | Réentraîner sans le port de destination, avec les caractéristiques génériques de TR1 | 5.4, ablation | Équipe données | Haute | Taux de faux positifs en validation groupée |
| R4 | Ajouter en parallèle des signatures et une détection d'anomalies | 6, attaques inconnues | Équipe sécurité | Moyenne | Part du déni de service de la capture 34-1 détectée |
| R5 | Établir une liste d'équipements protégés et un confinement réversible (VLAN de quarantaine) | 6, règles proposées | Responsable sécurité et exploitation | Haute | Liste validée et revue chaque trimestre |
| R6 | Revoir chaque semaine les faux positifs et réentraîner de façon contrôlée | 6 | Analyste du centre de sécurité | Moyenne | Taux de faux positifs mensuel |

*La colonne « Fondement » renvoie à la section du rapport qui établit le constat. Les destinataires sont des fonctions types, à adapter à l'organigramme réel.*

# 8. Conclusion

Un IDS supervisé performant et léger est réalisable : la forêt retenue détecte 99,98 % des connexions malveillantes du test avec 0,15 % de faux positifs, tient en 2 Mo et traite plus de 100 000 flux par seconde. Il est interprétable dans une certaine mesure, puisque trois variables portent l'essentiel de la décision, et l'arbre de décision, presque aussi bon, l'est davantage. **Nous recommandons de le déployer comme un détecteur parmi d'autres**, en mode alerte, au sein d'une architecture qui associe signatures, détection d'anomalies, corrélation dans un SIEM et validation humaine, sans blocage automatique. La limite principale est la dépendance au port de destination et aux scénarios appris : les performances mesurées ne valent pas pour des équipements ou des attaques nouveaux (TR3). Il faudra ensuite réentraîner sans le port et avec des caractéristiques plus génériques (TR1), puis évaluer en laissant de côté des captures entières.

# Références

[\[1\]]{#ref-1} Buczak, A. L., & Guven, E. (2016). A survey of data mining and machine learning methods for cyber security intrusion detection. *IEEE Communications Surveys & Tutorials*, 18(2), 1153–1176. https://doi.org/10.1109/COMST.2015.2494502

[\[2\]]{#ref-2} Sommer, R., & Paxson, V. (2010). Outside the closed world: On using machine learning for network intrusion detection. *IEEE Symposium on Security and Privacy*, 305–316. https://doi.org/10.1109/SP.2010.25

[\[3\]]{#ref-3} Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5–32. https://doi.org/10.1023/A:1010933404324

[\[4\]]{#ref-4} Cortes, C., & Vapnik, V. (1995). Support-vector networks. *Machine Learning*, 20(3), 273–297. https://doi.org/10.1007/BF00994018

[\[5\]]{#ref-5} Scarfone, K., & Mell, P. (2007). *Guide to intrusion detection and prevention systems (IDPS)* (NIST Special Publication 800-94). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-94

[\[6\]]{#ref-6} Koroniotis, N., Moustafa, N., Sitnikova, E., & Turnbull, B. (2019). Towards the development of realistic botnet dataset in the Internet of Things for network forensic analytics: Bot-IoT dataset. *Future Generation Computer Systems*, 100, 779–796. https://doi.org/10.1016/j.future.2019.05.041

[\[7\]]{#ref-7} Moustafa, N. (2021). A new distributed architecture for evaluating AI-based security systems at the edge: Network TON_IoT datasets. *Sustainable Cities and Society*, 72, 102994. https://doi.org/10.1016/j.scs.2021.102994

[\[8\]]{#ref-8} Neto, E. C. P., Dadkhah, S., Ferreira, R., Zohourian, A., Lu, R., & Ghorbani, A. A. (2023). CICIoT2023: A real-time dataset and benchmark for large-scale attacks in IoT environment. *Sensors*, 23(13), 5941. https://doi.org/10.3390/s23135941

[\[9\]]{#ref-9} Garcia, S., Parmisano, A., & Erquiaga, M. J. (2020). *IoT-23: A labeled dataset with malicious and benign IoT network traffic* (version 1.0.0) [jeu de données]. Zenodo. https://doi.org/10.5281/zenodo.4743746

[\[10\]]{#ref-10} Gnazou, G. B. (2026). *Travaux de recherche TR1 à TR5, Master II Cybersécurité et Internet des objets* [code source et résultats]. GitHub. https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR4_ids

# Annexe A. Reproductibilité et outils

**Dépôt du code.** Le code, les résultats et les figures de ce travail sont publiés sur GitHub : <https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR4_ids> [\[10\]](#ref-10). Les données brutes n'y figurent pas ; le script `outils/telecharger_donnees.sh` les télécharge depuis leurs sources et vérifie leur empreinte.

```bash
PYTHONPATH=. python TR4_ids/01_compare.py       # validation uniquement
PYTHONPATH=. python TR4_ids/02_final.py         # test final, une seule fois
PYTHONPATH=. python TR4_ids/03_complements.py   # latence sur un cœur et diagnostic SVM, validation
```

Graine 42 ; paramètres retenus dans `results/best_params.json` ; modèles sérialisés `results/modele_binaire.joblib` et `results/modele_multiclasse.joblib` ; versions dans `results/environment.json`. Le test final a été lancé une seule fois, sur une machine sans autre calcul en cours, pour ne pas fausser la latence.

Outils d'assistance : un assistant d'IA générative (Claude, Anthropic) a été utilisé pour écrire et corriger les scripts, exécuter les traitements et préparer la rédaction. L'auteur a défini le cadre de l'étude, vérifié les résultats et relu l'ensemble.

# Annexe B. Correspondance avec le sujet

**Tableau 9. Points du sujet et emplacement des preuves**

| Point du sujet | Statut | Preuve |
|---|---|---|
| 1 Revue et jeu de données | Traité | rapport sections 2 et 3 |
| 2 Binaire puis multiclasse, justifiés | Traité | rapport section 3 ; `results/comparaison_binaire_val.csv`, `results/comparaison_multiclasse_val.csv` |
| 3 Pipeline sans fuite, 3 modèles | Traité | `src/ml.make_model`, `01_compare.py` |
| 4 Réglage, seuil, test, rappel, F1, FPR, latence | Traité | `results/best_params.json`, `results/test_final.csv` |
| 5 Permutation, ablation, limites | Traité | `results/importance_permutation_val.csv`, `results/ablation_val.csv`, rapport section 6 |
| 6 Architecture, blocage automatique | Traité | `figures/architecture_deploiement.png`, rapport section 6 |
| Livrables | Traité | rapport, diagramme, pipelines (`results/*.joblib`), paramètres, confusions, graphiques, coûts, recommandations |
