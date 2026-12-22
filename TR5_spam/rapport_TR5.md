---
title: "Conception d'un filtre intelligent de pourriels"
subtitle: "Classer les messages en limitant les faux positifs face aux campagnes nouvelles"
serie: "Travail de recherche TR5"
author: "Goudi Bernard Gnazou"
encadrant: "Dr Marcelin SANDJE"
formation: "Master II Cybersécurité et Internet des objets"
etablissement: "Université virtuelle de Côte d'Ivoire (UVCI)"
depot: "https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR5_spam"
date: "Décembre 2026"
version: "Version 1.0, rapport final"
---
# Résumé exécutif

Nous avons construit un filtre de pourriels sur le corpus SMS Spam Collection en comptant un message légitime bloqué dix fois plus cher qu'un pourriel qui passe. Douze combinaisons ont été comparées en validation : sacs de mots ou TF-IDF, unigrammes ou unigrammes et bigrammes, Naive Bayes, régression logistique ou SVM linéaire. Les messages d'une même campagne restent dans la même partition. Le SVM linéaire sur TF-IDF en unigrammes, avec un seuil de 0,805, donne le coût le plus bas. Au test, lancé une seule fois, il bloque 2 messages légitimes sur 965 (taux de faux positifs de 0,21 %) et laisse passer 15 pourriels sur 150 (rappel de 90 %). Les erreurs restantes sont surtout des pourriels qui imitent une notification d'opérateur, ainsi que quelques étiquettes discutables. **Le filtre convient comme dernière couche d'un dispositif qui authentifie d'abord l'expéditeur ; seul, il ne protège pas contre l'hameçonnage ciblé.**

**Mots-clés :** *filtrage de pourriels ; classification de textes ; TF-IDF ; SVM linéaire ; seuil de décision ; coût des erreurs ; SMS Spam Collection.*

::: {custom-style="Encadré"}
**Message principal.** Un SVM linéaire sur TF-IDF, avec un seuil fixé pour un coût de 10 par faux positif, bloque 90 % des pourriels de campagnes jamais vues et seulement 0,2 % des messages légitimes. Il doit rester la dernière couche d'un dispositif qui authentifie d'abord l'expéditeur, car il ne voit pas l'hameçonnage ciblé.
:::

**Chiffres clés**

| Indicateur | Valeur | Source |
|---|---|---|
| Corpus : messages ; pourriels ; gabarits de campagne | 5 574 ; 747 ; 5 097 | `results/corpus_stats.csv` |
| Gabarits présents dans plusieurs partitions | 0 | `results/etancheite_gabarits.csv` |
| Coût minimal en validation (10 × FP + FN) | 22 (1 FP, 12 FN) | `results/comparaison_val.csv` |
| Test : messages légitimes bloqués | 2 / 965 (0,21 %) | `results/test.csv` |
| Test : rappel sur les pourriels | 0,90 (135 / 150) | `results/test.csv` |
| Messages légitimes portant un artefact d'anonymisation de la source | 240 (aucun pourriel) | Section 3, `results/termes_influents.csv` |

*Toutes les valeurs proviennent des fichiers cités, produits par les scripts du dossier.*

# Abstract

We built a spam filter on the SMS Spam Collection corpus, counting a blocked legitimate message as ten times more costly than a spam message that gets through. Twelve combinations were compared in validation: bag of words or TF-IDF, unigrams or unigrams and bigrams, Naive Bayes, logistic regression or linear SVM. Messages from the same campaign are kept in the same partition. A linear SVM on unigram TF-IDF with a threshold of 0.805 gives the lowest cost. On the test set, run once, it blocks 2 of 965 legitimate messages (false positive rate 0.21%) and lets 15 of 150 spam messages through (recall 90%). Remaining errors are mostly spam imitating operator notifications, along with a few questionable labels. The filter is suitable as the last layer of a system that first authenticates the sender; on its own, it does not protect against spear phishing.

**Keywords:** *spam filtering; text classification; TF-IDF; linear SVM; decision threshold; cost-sensitive learning; SMS Spam Collection.*

**Sigles et abréviations**

| Sigle | Signification |
|---|---|
| ARTCI | Autorité de régulation des télécommunications/TIC de Côte d'Ivoire |
| BoW | Sac de mots (bag of words) |
| DKIM | DomainKeys Identified Mail |
| DMARC | Domain-based Message Authentication, Reporting and Conformance |
| F1 | Moyenne harmonique de la précision et du rappel |
| FN | Faux négatif |
| FP | Faux positif |
| FPR | Taux de faux positifs (FP / (FP + VN)) |
| LR | Régression logistique |
| NB | Naive Bayes |
| SPF | Sender Policy Framework |
| SVM | Machine à vecteurs de support |
| TF-IDF | Fréquence du terme pondérée par la rareté dans le corpus |

# 1. Introduction

Bloquer un message légitime coûte souvent plus cher que laisser passer un pourriel. Un agent qui ne reçoit pas une convocation ou une confirmation de paiement subit un préjudice réel ; un pourriel non filtré se supprime en un geste. La question est donc : **comment classer les messages en limitant les faux positifs, tout en tenant compte des campagnes nouvelles ?** Nous traduisons cette asymétrie par un coût : un faux positif vaut 10, un faux négatif vaut 1. Le seuil de décision est choisi pour minimiser ce coût.

La suite du document est organisée comme suit. La section 2 situe le travail dans la littérature ; la section 3 décrit les données ; la section 4 présente la méthode ; la section 5 rapporte les résultats, que la section 6 discute avec leurs limites. La section 7 traduit ces résultats en enjeux et en recommandations, et la section 8 conclut. Les annexes réunissent les éléments de reproductibilité et la correspondance avec le sujet.

# 2. État de l'art

**Tableau 1. Sources mobilisées**

| Source | Apport | Usage ici |
|---|---|---|
| Sahami et al. [\[1\]](#ref-1) | Premier filtre bayésien du courrier ; le coût d'un faux positif y est explicitement plus élevé | Naive Bayes ; seuil asymétrique |
| Metsis, Androutsopoulos et Paliouras [\[2\]](#ref-2) | Les variantes de Naive Bayes ne se valent pas ; la représentation compte autant que le modèle | Comparaison BoW et TF-IDF |
| Almeida, Gómez Hidalgo et Yamakami [\[3\]](#ref-3) ; Almeida, Gómez Hidalgo et Silva [\[4\]](#ref-4) | Création du corpus ; le SVM linéaire y est la meilleure référence, avec peu de messages légitimes bloqués | Corpus et modèle candidat |
| Kaufman et al. [\[5\]](#ref-5) | Fuites entre apprentissage et évaluation | Partition par gabarit de campagne |
| RFC 7208 [\[6\]](#ref-6), RFC 6376 [\[7\]](#ref-7) et RFC 9989 [\[8\]](#ref-8) | SPF, DKIM et DMARC : authentification du domaine expéditeur | Dispositif de filtrage |

Les scores d'Almeida et al. ne sont pas directement comparables aux nôtres : leur découpage est aléatoire, alors que le nôtre sépare les campagnes, et leur seuil est symétrique.

# 3. Données

**Corpus.** SMS Spam Collection [\[3\]](#ref-3), dépôt UCI [\[9\]](#ref-9), licence CC BY 4.0, doi:10.24432/C5CC84. SMS en anglais, rassemblés depuis plusieurs sources : un forum britannique de signalement de pourriels pour les spams, un corpus universitaire singapourien et une thèse pour les messages légitimes.

**Tableau 2. Corpus**

| Mesure | Valeur |
|---|---:|
| Messages | 5 574 |
| Légitimes (ham) | 4 827 (86,6 %) |
| Pourriels (spam) | 747 (13,4 %) |
| Doublons exacts | 403 |
| Gabarits uniques | 5 097 |
| Messages appartenant à un gabarit répété | 799 |

*Source : `results/corpus_stats.csv`.*

Un **gabarit** est ce qui reste d'un message une fois retirés les chiffres, la ponctuation et la casse. Deux SMS d'une même campagne, qui ne diffèrent que par un numéro ou un montant, ont le même gabarit. 799 messages partagent leur gabarit avec au moins un autre : ce sont des envois en série.

**Prétraitement.** Passage en minuscules, puis remplacement des adresses web par `urltoken`, des nombres de cinq chiffres ou plus par `longnumtoken`, des autres nombres par `numtoken` et des symboles £, $ et € par `moneytoken`. Ces jetons gardent l'information utile (« il y a un numéro surtaxé ») sans multiplier les termes rares. La tokenisation est celle de scikit-learn : mots de deux caractères ou plus, ponctuation ignorée.

> Avant : `Free entry in 2 a wkly comp to win FA Cup final tkts 21st May 2005. Text FA to 87121 to receive entry question(std txt rate)T&C's apply 08452810075over18's`
>
> Après : `free entry in numtoken a wkly comp to win fa cup final tkts numtoken st may numtoken . text fa to longnumtoken to receive entry question(std txt rate)t&c's apply longnumtoken over numtoken 's`

**Limites.** Corpus ancien (2011), en anglais seulement, composé de SMS et non de courriels, sans horodatage ni métadonnées d'expéditeur. Surtout, les messages légitimes et les pourriels viennent de sources différentes. Nous en avons trouvé une trace : 240 messages légitimes, et aucun pourriel, contiennent la balise d'anonymisation `&lt;#&gt;` de leur corpus d'origine. Le modèle s'en sert, puisque `lt` et `gt` figurent parmi les termes qui tirent le plus vers « légitime » (`results/termes_influents.csv`). Cet indice est propre au corpus et n'existera pas dans une vraie messagerie.

# 4. Méthode

**Partitionnement par campagne.** Découpage 60/20/20 par `StratifiedGroupKFold` (5 plis), avec le gabarit comme groupe : les messages d'une même campagne restent ensemble. Les 5 097 gabarits ne se retrouvent chacun que dans une seule partition (`results/etancheite_gabarits.csv`). Le test contient donc des campagnes que le modèle n'a jamais vues.

**Tableau 3. Partitions**

| Partition | Ham | Spam |
|---|---:|---:|
| Apprentissage | 2 897 | 447 |
| Validation | 965 | 150 |
| Test | 965 | 150 |

*Source : `results/effectifs_partitions.csv`. Les partitions sont figées dans `results/partitions_sms.csv`.*

**Représentations.** Sac de mots (comptages) et TF-IDF, en unigrammes ou en unigrammes et bigrammes, avec `min_df = 2` : un terme absent d'au moins deux messages d'apprentissage est ignoré. Le vocabulaire est appris dans le pipeline, donc sur l'apprentissage seulement.

**Modèles.** Naive Bayes multinomial, régression logistique, SVM linéaire calibré par validation croisée interne (3 plis) pour obtenir des probabilités.

**Seuil et choix.** Pour chacune des 12 combinaisons, le seuil minimise `10 × FP + 1 × FN` sur la validation, parmi les 201 valeurs 0 ; 0,005 ; … ; 1. La combinaison au coût le plus bas est retenue et figée dans `results/modele.joblib`. Le kit fourni cherchait le seuil parmi les scores observés plutôt que sur une grille. Les deux méthodes donnent le même coût en validation pour le modèle retenu : 22, avec 1 FP et 12 FN, pour un seuil de 0,805 sur la grille contre 0,848 sur les scores observés. Le choix du modèle n'en dépend donc pas.

**Test.** Une seule exécution, après gel de tous les choix (`results/test.csv`).

# 5. Résultats

## 5.1 Validation

**Tableau 4. Validation : 12 combinaisons (965 ham, 150 spam)**

| Représentation + modèle | Seuil | FP | FN | Coût | Vocabulaire |
|---|---:|---:|---:|---:|---:|
| BoW (1,1) NB | 0,960 | 6 | 6 | 66 | 2 794 |
| BoW (1,1) LR | 0,995 | 0 | 52 | 52 | 2 794 |
| BoW (1,1) SVM | 0,970 | 0 | 40 | 40 | 2 794 |
| BoW (1,2) NB | 0,895 | 2 | 6 | 26 | 9 308 |
| BoW (1,2) LR | 0,995 | 0 | 56 | 56 | 9 308 |
| BoW (1,2) SVM | 0,920 | 0 | 32 | 32 | 9 308 |
| TF-IDF (1,1) NB | 0,465 | 0 | 23 | 23 | 2 794 |
| TF-IDF (1,1) LR | 0,780 | 0 | 49 | 49 | 2 794 |
| **TF-IDF (1,1) SVM** | **0,805** | **1** | **12** | **22** | **2 794** |
| TF-IDF (1,2) NB | 0,455 | 0 | 23 | 23 | 9 308 |
| TF-IDF (1,2) LR | 0,810 | 1 | 73 | 83 | 9 308 |
| TF-IDF (1,2) SVM | 0,775 | 2 | 11 | 31 | 9 308 |

*Source : `results/comparaison_val.csv`.*

Trois combinaisons se tiennent de près : le SVM TF-IDF en unigrammes (coût 22) et les deux Naive Bayes TF-IDF (coût 23). Le SVM ne l'emporte que d'un point, ce qui est mince sur 1 115 messages, mais il garde le meilleur rappel des trois (12 pourriels manqués contre 23). La régression logistique est la plus mauvaise : ses probabilités sont tassées, si bien qu'un seuil assez haut pour ne bloquer aucun ham laisse passer un tiers des spams. Les bigrammes ne servent à rien ici, puisqu'ils triplent le vocabulaire sans baisser le coût.

![Coût en validation selon le seuil](figures/cout_seuil.png)

**Figure 1. Coût en validation selon le seuil, pour cinq valeurs du coût d'un faux positif.** Le trait pointillé marque le seuil retenu.

**Tableau 5. Sensibilité du seuil au coût d'un faux positif (modèle retenu, validation)**

| Coût d'un FP | Seuil optimal | FP | FN | Rappel | FPR |
|---:|---:|---:|---:|---:|---:|
| 1 | 0,345 | 6 | 3 | 0,98 | 0,62 % |
| 5 | 0,805 | 1 | 12 | 0,92 | 0,10 % |
| **10 (retenu)** | **0,805** | **1** | **12** | **0,92** | **0,10 %** |
| 20 | 0,910 | 0 | 27 | 0,82 | 0 % |
| 50 | 0,910 | 0 | 27 | 0,82 | 0 % |

*Source : `results/sensibilite_cout_val.csv` (analyse menée après le test, sur la validation, sans changer le choix).*

Le choix est stable entre 5 et 10. Au-delà de 20, éviter le dernier faux positif coûte 15 pourriels de plus. L'hypothèse de coût n'est pas un détail technique : elle relève de la politique de messagerie, et c'est à l'organisation de la fixer.

## 5.2 Test final

**Tableau 6. Test (965 ham, 150 spam, lecture unique)**

| Modèle | Seuil | Précision (spam) | Rappel (spam) | F1 macro | FPR | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|
| SVM TF-IDF (1,1) | 0,805 | 0,985 | 0,900 | 0,966 | 0,21 % | 2 | 15 |

*Source : `results/test.csv`. L'exactitude vaut 0,985, mais elle dit peu de chose sur un corpus à 87 % légitime.*

![Matrice de confusion, test](figures/confusion_test.png)

**Figure 2. Matrice de confusion du test.** 963 messages légitimes livrés, 2 bloqués à tort ; 135 pourriels bloqués, 15 livrés.

Le test est un peu moins bon que la validation : 2 faux positifs au lieu de 1, et un rappel de 90 % au lieu de 92 %. L'écart reste dans ce qu'on attend d'échantillons de 150 pourriels, où un message pèse près d'un point de rappel.

**Ce que le modèle a appris.** Les termes qui poussent le plus vers « pourriel » sont les jetons `longnumtoken` (numéros surtaxés), `urltoken` et `moneytoken`, puis *reply*, *text*, *uk*, *ringtone*, *free* et *txt*. Côté légitime, on trouve des mots de conversation (*me*, *my*, *sorry*, *later*, *lunch*) et l'artefact `lt`/`gt` signalé plus haut (`results/termes_influents.csv`).

# 6. Discussion

## 6.1 Faux positifs (2 messages)

Les deux messages légitimes bloqués (`results/erreurs.csv`, numéros masqués) sont des conversations personnelles riches en chiffres :

- une indication d'itinéraire avec un numéro de téléphone et six numéros de bus (score 0,93) ;
- une discussion de prix immobiliers avec trois montants en dollars (score 0,83).

Le prétraitement transforme ces chiffres en `numtoken`, `longnumtoken` et `moneytoken`, les jetons les plus associés au pourriel. C'est le revers d'un choix utile. Pour corriger, il faudrait distinguer les numéros surtaxés courts des numéros ordinaires, ou tenir compte du fait que le message répond à une conversation en cours, ce que ce corpus ne permet pas.

## 6.2 Faux négatifs (15 messages)

Classés par score, ils forment trois groupes :

- **Score inférieur à 0,11 (4 messages).** Deux d'entre eux ne ressemblent pas à des pourriels : l'un met en garde contre une arnaque (« scammers getting smart… Beware! »), l'autre est une plaisanterie sur les adolescents. Les deux autres sont un message affectueux suivi d'un tarif à l'unité, et une fausse alerte de courriel. Le classement de ces quatre messages en pourriel est discutable pour les deux premiers. Le modèle ne peut pas s'y tromper « juste » : c'est une limite de l'étiquetage autant que du filtre.
- **Score entre 0,26 et 0,55 (6 messages).** Ce sont des appels à l'action sans vocabulaire marqué : horoscope, abonnement à une communauté, résiliation impossible, message tronqué (« brought to you by GMW Ltd. »). Plusieurs sont des fragments, découpés lors de la collecte.
- **Score entre 0,61 et 0,80 (5 messages).** Ce sont surtout des notifications d’opérateur (mot de passe WAP, bons d’achat, contenu mobile livré), plus un fragment de message. Elles dépassent 0,5 mais restent sous le seuil de 0,805. Elles seraient bloquées avec un seuil plus bas, au prix de faux positifs supplémentaires (tableau 5).

## 6.3 Nouvelles campagnes, langues et hameçonnage

**Nouvelles campagnes.** Le test ne contient aucune campagne vue à l'apprentissage, ce qui mesure déjà une forme de généralisation. Il ne mesure pas la dérive dans le temps : sans horodatage, impossible de savoir si le filtre résisterait aux campagnes de l'année suivante. En exploitation, il faudrait réentraîner à partir des signalements et suivre le rappel mois par mois.

**Autres langues.** Le corpus est en anglais : nous ne pouvons rien conclure pour le français, ni pour les messages mêlant français et langues locales, courants en Côte d'Ivoire. Il faudrait au minimum un corpus annoté localement.

**Pourriel et hameçonnage ciblé.** Le pourriel est massif et générique : mêmes formules, mêmes numéros, mêmes offres, d'où l'efficacité d'un modèle lexical. L'hameçonnage ciblé est rédigé pour une personne, imite un expéditeur connu (un supérieur, un service informatique, une banque) et peut ne contenir aucun mot suspect. Un filtre comme le nôtre ne le verrait pas. La défense repose alors sur l'authentification de l'expéditeur, l'analyse des liens et la vigilance des utilisateurs.

## 6.4 Dispositif de filtrage (transposition au courriel, non testée)

![Dispositif de filtrage proposé](figures/dispositif_filtrage.png)

**Figure 3. Dispositif proposé.** Le courriel entrant passe d'abord les contrôles SPF, DKIM et DMARC, puis la réputation de l'expéditeur, l'antivirus et l'analyse des liens, et enfin le classifieur. Selon le score, il va dans la boîte de réception ou en quarantaine. Les signalements des utilisateurs et la revue de la quarantaine alimentent le réentraînement.

- **SPF** (RFC 7208 [\[6\]](#ref-6)) : le domaine publie la liste des serveurs autorisés à envoyer en son nom ; le destinataire vérifie que le serveur émetteur en fait partie.
- **DKIM** (RFC 6376 [\[7\]](#ref-7)) : le serveur émetteur signe le message ; la clé publique du domaine permet de vérifier que le message n'a pas été modifié et qu'il vient bien de ce domaine.
- **DMARC** (RFC 9989 [\[8\]](#ref-8), qui remplace la RFC 7489) : il exige que SPF ou DKIM réussisse pour le domaine affiché dans le champ « De », celui que voit l'utilisateur. Le domaine y publie aussi la conduite à tenir en cas d'échec (rien, quarantaine, rejet) et reçoit des rapports.
- **Réputation** : listes de blocage d'adresses et de domaines, ancienneté du domaine, historique des signalements.
- **Antivirus et analyse des liens** : pièces jointes, adresses de destination réelles, domaines ressemblants.
- **Quarantaine plutôt que suppression** : un faux positif doit rester récupérable. C'est la traduction pratique de notre coût de 10.
- **Sensibilisation** : bouton de signalement, exercices réguliers, procédure claire en cas de doute.

Aucun de ces contrôles ne prouve que le contenu est sûr. SPF, DKIM et DMARC authentifient un domaine, pas une intention : un attaquant peut très bien envoyer depuis un domaine qu'il possède et qui passe les trois contrôles.

# 7. Enjeux et recommandations

Ce chapitre traduit les résultats en décisions pour une organisation qui voudrait s'en servir. Chaque enjeu part d'un constat chiffré du rapport ; chaque recommandation renvoie à la section qui la justifie.

## 7.1 Enjeux par dimension

**Tableau 7. Enjeux et conséquences pour l'organisation**

| Dimension | Constat | Conséquence |
|---|---|---|
| Technique | Le modèle est lexical et a appris un artefact propre au corpus. | Nettoyer les marques de source avant apprentissage ; ne pas transposer les scores tels quels. |
| Opérationnel | À 0,2 % de faux positifs, 10 000 messages par jour en placeraient environ 20 en quarantaine à tort (hypothèse de volume). | La quarantaine doit rester consultable et la récupération rapide. |
| Économique | Le coût de 10 pour un faux positif est une hypothèse de politique, pas une mesure. | C'est à l'organisation de le fixer ; le seuil est stable entre 5 et 10, il change au-delà de 20. |
| Juridique et éthique | Filtrer le contenu des messages revient à traiter des données personnelles. En Côte d'Ivoire, ces traitements relèvent de la loi n° 2013-450 du 19 juin 2013 relative à la protection des données à caractère personnel, dont l'ARTCI est l'autorité de contrôle ; la loi soumet ces traitements à une déclaration préalable. Les tentatives d'hameçonnage peuvent relever de la loi n° 2013-451 du 19 juin 2013 relative à la lutte contre la cybercriminalité. | Informer les utilisateurs, limiter l'accès à la quarantaine, définir la durée de conservation, vérifier les formalités auprès de l'ARTCI. |
| Humain et social | Les messages locaux mêlent français et langues nationales ; le corpus est en anglais. | Constituer un corpus local et former les utilisateurs au signalement. |
| Prospectif | Les outils de génération de texte rendent l'hameçonnage plus fluide et moins repérable par les mots. | L'authentification de l'expéditeur et la vigilance des utilisateurs prennent le pas sur le filtrage lexical. |

## 7.2 Recommandations

**Tableau 8. Recommandations priorisées**

| N° | Action | Fondement | Destinataire | Priorité | Indicateur de mise en œuvre |
|---|---|---|---|---|---|
| R1 | Publier SPF, DKIM et DMARC sur les domaines de l'organisation, en passant de la surveillance à la quarantaine puis au rejet | 6.4 | Administrateur de messagerie | Haute | Part des domaines avec une politique DMARC appliquée |
| R2 | Mettre en quarantaine récupérable plutôt que supprimer | 6.4, coût des faux positifs | Administrateur de messagerie | Haute | Délai de récupération d'un message légitime |
| R3 | Constituer un corpus local annoté, en français, horodaté | 6.3 | Équipe données et responsable sécurité | Moyenne | Taille du corpus et accord entre annotateurs |
| R4 | Réentraîner à partir des signalements et suivre le rappel chaque mois | 6.3 | Équipe données | Moyenne | Rappel mensuel sur les pourriels signalés |
| R5 | Installer un bouton de signalement et organiser des exercices de sensibilisation | 6.3 et 6.4 | Ressources humaines et responsable sécurité | Haute | Taux de signalement lors des exercices |
| R6 | Retirer les marques propres aux sources avant apprentissage | 3, limites | Équipe données | Moyenne | Absence de ces marques parmi les termes influents |

*La colonne « Fondement » renvoie à la section du rapport qui établit le constat. Les destinataires sont des fonctions types, à adapter à l'organigramme réel.*

# 8. Conclusion

Un filtre lexical simple, avec un seuil choisi selon le coût des erreurs, bloque 90 % des pourriels de campagnes inédites en ne bloquant que 0,2 % des messages légitimes. **Nous recommandons le SVM linéaire sur TF-IDF en unigrammes, avec quarantaine plutôt que suppression, comme dernière couche d'un dispositif** qui commence par l'authentification de l'expéditeur. La limite principale tient au corpus : ancien, anglais, sans métadonnées, avec des sources différentes pour les deux classes, et quelques étiquettes discutables. Les chiffres obtenus sont un ordre de grandeur et non une promesse pour une messagerie réelle. La suite logique serait de constituer un petit corpus local, en français, horodaté et annoté, et d'y suivre le rappel dans le temps.

# Références

[\[1\]]{#ref-1} Sahami, M., Dumais, S., Heckerman, D., & Horvitz, E. (1998). A Bayesian approach to filtering junk e-mail. *AAAI Workshop on Learning for Text Categorization*, Technical Report WS-98-05, 55–62. https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-009.pdf

[\[2\]]{#ref-2} Metsis, V., Androutsopoulos, I., & Paliouras, G. (2006). Spam filtering with Naive Bayes: Which Naive Bayes? *Third Conference on Email and Anti-Spam (CEAS)*. https://core.ac.uk/works/16760537

[\[3\]]{#ref-3} Almeida, T. A., Gómez Hidalgo, J. M., & Yamakami, A. (2011). Contributions to the study of SMS spam filtering: New collection and results. *Proceedings of the 11th ACM Symposium on Document Engineering*, 259–262. https://doi.org/10.1145/2034691.2034742

[\[4\]]{#ref-4} Almeida, T. A., Gómez Hidalgo, J. M., & Silva, T. P. (2013). Towards SMS spam filtering: Results under a new dataset. *International Journal of Information Security Science*, 2(1), 1–18. https://dergipark.org.tr/en/pub/ijiss/article/167834

[\[5\]]{#ref-5} Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data*, 6(4), 15. https://doi.org/10.1145/2382577.2382579

[\[6\]]{#ref-6} Kitterman, S. (2014). *Sender Policy Framework (SPF) for authorizing use of domains in email, version 1* (RFC 7208). RFC Editor. https://www.rfc-editor.org/rfc/rfc7208

[\[7\]]{#ref-7} Crocker, D., Hansen, T., & Kucherawy, M. (Éds.). (2011). *DomainKeys Identified Mail (DKIM) signatures* (RFC 6376). RFC Editor. https://www.rfc-editor.org/rfc/rfc6376

[\[8\]]{#ref-8} Herr, T., & Levine, J. (Éds.). (2026). *Domain-based Message Authentication, Reporting, and Conformance (DMARC)* (RFC 9989). RFC Editor. https://www.rfc-editor.org/rfc/rfc9989

[\[9\]]{#ref-9} Almeida, T. A., & Gómez Hidalgo, J. M. (2011). *SMS Spam Collection* [jeu de données]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CC84

[\[10\]]{#ref-10} Gnazou, G. B. (2026). *Travaux de recherche TR1 à TR5, Master II Cybersécurité et Internet des objets* [code source et résultats]. GitHub. https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR5_spam

# Annexe A. Reproductibilité et outils

**Dépôt du code.** Le code, les résultats et les figures de ce travail sont publiés sur GitHub : <https://github.com/MrArtemix/tr-intelligence-artificielle-iot-cybersecurite/tree/master/TR5_spam> [\[10\]](#ref-10). Les données brutes n'y figurent pas ; le script `outils/telecharger_donnees.sh` les télécharge depuis leurs sources et vérifie leur empreinte.

```bash
PYTHONPATH=. python TR5_spam/01_corpus.py        # corpus, gabarits, partitions figées
PYTHONPATH=. python TR5_spam/02_train.py         # 12 combinaisons, validation
PYTHONPATH=. python TR5_spam/03_test.py          # test, une seule fois
PYTHONPATH=. python TR5_spam/04_complements.py   # sensibilité, étanchéité, termes (validation)
```

Graine 42 ; coût FP = 10 et FN = 1 dans `config.yaml`. Le test a été exécuté sous macOS (Python 3.13.5, scikit-learn 1.10.0, `results/environment.json`). Les étapes 01 et 02 ont ensuite été relancées sous Linux avec scikit-learn 1.10.0 : les partitions, le vocabulaire et le tableau de validation sont identiques au caractère près. Les fonctions de seuil et de métriques propres à cette exécution sont isolées dans `src/tr5.py` (`best_threshold_grid`, `binary_metrics_tr5`). Le paramètre `max_iter = 5000` du SVM a été ajouté avant toute lecture du test, pour supprimer un avertissement de convergence. Les extraits de messages cités sont tirés d'un corpus public ; les numéros de téléphone y sont masqués.

Outils d'assistance : un assistant d'IA générative (Claude, Anthropic) a été utilisé pour écrire et corriger les scripts, exécuter les traitements et préparer la rédaction. L'auteur a défini le cadre de l'étude, vérifié les résultats et relu l'ensemble.

# Annexe B. Correspondance avec le sujet

**Tableau 9. Points du sujet et emplacement des preuves**

| Point du sujet | Statut | Preuve |
|---|---|---|
| 1 Corpus, classes, langue, doublons, campagnes | Traité | `results/corpus_stats.csv`, rapport section 3 |
| 2 Tokenisation, BoW, TF-IDF, n-grammes, traitements justifiés | Traité | `src/tr5.py`, rapport sections 3 et 4 |
| 3 Trois modèles, vocabulaire appris sur le train | Traité | `02_train.py`, `results/vocabulaire.csv` |
| 4 Validation, seuil selon les coûts | Traité | `results/comparaison_val.csv`, `results/sensibilite_cout_val.csv`, `figures/cout_seuil.png` |
| 5 Test, FP, FN, limites | Traité | `results/test.csv`, `results/erreurs.csv`, `figures/confusion_test.png`, rapport section 6 |
| 6 SPF, DKIM, DMARC, réputation, quarantaine, antivirus, sensibilisation, pourriel et hameçonnage | Traité | rapport sections 6.3 et 6.4, `figures/dispositif_filtrage.png` |
| Livrables | Traité | corpus référencé, code, vocabulaire, confusions, comparatif, erreurs, schéma |
