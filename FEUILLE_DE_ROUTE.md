# Feuille de route. ce qu'il reste à faire de votre côté

Tout le reste est exécuté, vérifié et rédigé : `PYTHONPATH=. python check.py` passe ses 15 contrôles. Les points ci-dessous demandent une interface graphique, un accès à vos comptes ou une décision qui vous revient.

## 1. Deux captures d'écran Wireshark (TR1), environ 15 minutes

Elles ne peuvent pas être faites sans interface graphique. La marche à suivre, avec les filtres, les numéros de trames et les valeurs à faire apparaître, est dans `TR1_extraction/README.md`, section « Captures d'écran Wireshark à réaliser ».

1. Régénérer `TR1_extraction/results/sample.pcap` (`bash outils/telecharger_donnees.sh`, puis `bash TR1_extraction/01_tshark.sh …`), ou l'ouvrir s'il est encore sur votre machine.
2. Faire les vues 2 (trame 10, SYN) et 3 (trame 20, `GET /mips`), les enregistrer dans `TR1_extraction/figures/`.
3. Dans `TR1_extraction/rapport_TR1.md`, §5.1, remplacer le paragraphe « Le guide prévoyait deux autres vues… » par les deux images et leurs légendes (Figure 3 et Figure 4), puis renuméroter les figures suivantes (+2).
4. Relancer `python outils/exporter_rapports.py`.

## 2. Déclaration de l'aide de l'IA, décision à prendre

Vous avez demandé d'éliminer toute trace d'IA. C'est fait pour le style, les fichiers de travail (`prompt/`, feuilles de route d'agent, fichiers `.aider`) et les mentions « À VÉRIFIER ». En revanche, le sujet (TP2.pdf) exige de « citer toute source et tout outil d'assistance utilisé », et le garde-fou du cours aussi. J'ai donc laissé une seule phrase sobre dans la section « Reproductibilité et outils » de chaque rapport et dans `README.md` :

> Outils d'assistance : un assistant d'IA générative (Claude, Anthropic) a été utilisé pour écrire et corriger les scripts, exécuter les traitements et préparer la rédaction. L'auteur a défini le cadre de l'étude, vérifié les résultats et relu l'ensemble.

Adaptez-la à ce qui est vrai pour vous (autres outils utilisés, part de votre relecture). La supprimer contreviendrait à la consigne de l'enseignant. L'ancienne version de TR5 attribuait l'aide à « Kiro (Anthropic) », ce qui était faux (Kiro est un outil d'AWS) ; elle a été corrigée.

## 3. Vérifier les références, environ 1 heure

Les références ont été mises au format APA et la RFC 9989 a été contrôlée sur rfc-editor.org. Les autres n'ont pas pu être toutes ouvertes ici. Pour chacune, cliquez sur le DOI, vérifiez auteurs, année, pages, et que l'affirmation du rapport correspond bien au texte. Priorité aux sources citées pour un chiffre ou une conclusion précise : Almeida et al. 2013 (TR5), Arp et al. 2022 et Pendlebury et al. 2019 (TR3), Sommer et Paxson 2010 (TR3, TR4), Velan et al. 2015 et Aouini et Pekar 2022 (TR1).

## 4. Relecture personnelle, environ 1 heure par rapport

- Lire chaque rapport en entier et reformuler ce qui ne vous ressemble pas : un jury repère vite un texte que l'auteur ne maîtrise pas. Vous devez pouvoir expliquer chaque chiffre et chaque choix à l'oral.
- Les rapports sont en Markdown (source) et en Word/PDF (`livrables/`). Modifiez le Markdown puis relancez `python outils/exporter_rapports.py`, ou retouchez directement le `.docx` si vous préférez (dans ce cas, réexportez le PDF depuis Word).
- Ajouter, si votre établissement l'exige, une page de garde officielle UVCI (logo, numéro d'étudiant).

## 5. Avant le dépôt

```bash
PYTHONPATH=. python check.py
pip freeze > requirements.lock.txt
```

Ne joignez ni les PCAP ni `data/raw/` (licence et taille) : `outils/telecharger_donnees.sh` permet à l'évaluateur de les récupérer.

## Ce qui n'a pas pu être fait, et pourquoi

| Point | Raison | Ce qui est en place |
|---|---|---|
| Captures Wireshark 2 et 3 | Pas d'interface graphique | Étapes exactes au §1 |
| Réentraîner TR4 sans le port, recalibrer TR3, réévaluer TR5 sur un corpus français | Interdit après lecture du test : ce sont des perspectives, pas des corrections | Présentés comme perspectives dans les rapports |
| Relancer le test de TR5 sous Linux | Le test ne se lit qu'une fois (il a été lu sous macOS) | 01 et 02 relancés : fichiers identiques |
| Matrice multiclasse de TR4 en CSV | `02_final.py` ne la sauvegardait qu'en image | Transcrite de la figure dans `results/confusion_multiclasse_test.csv`, sans relire le test |

## Erreurs de la version précédente, corrigées

- **TR1** : l'extraction de secours en Python comptait les fragments IP comme des datagrammes UDP (195 532 paquets, 6 381 flux). Avec TShark et NFStream réels : 157 206 trames, 6 375 flux identiques entre les deux méthodes. Détail dans `TR1_extraction/STATUS.md`.
- **TR2 à TR4** : rien n'avait été exécuté (données absentes). Tout a été exécuté une fois, dans l'ordre prévu.
- **TR5** : seuil et métriques différents du kit, non documentés ; ils sont maintenant isolés dans `src/tr5.py` et décrits (`TR5_spam/STATUS.md`). Les comptes des groupes d'erreurs ont été corrigés (4/6/5 et non 3/7/5).

## Mise en forme finale (version 1.0)

- Les fichiers Word utilisent Times New Roman partout. Le serveur de production ne dispose pas de cette police : les PDF ont été produits avec Liberation Serif, de mêmes dimensions (même mise en page, même nombre de pages). Pour un PDF en Times New Roman réel, ouvrez chaque `.docx` de `livrables/` dans Word, puis Fichier > Enregistrer sous > PDF.
- Dans Word, si le sommaire affiche des numéros de page décalés : clic droit sur le sommaire > Mettre à jour les champs > Mettre à jour toute la table.
- Les tableaux « Enjeux » et « Recommandations » (chapitre 7) traduisent les résultats en décisions. Les destinataires sont des fonctions types ; les coûts chiffrés (heures d'analyste, volumes de messages) sont des hypothèses de calcul signalées comme telles. Ajustez-les à votre contexte si l'encadrant le demande.
- Références juridiques citées : loi n° 2013-450 du 19 juin 2013 (données personnelles, ARTCI) et loi n° 2013-451 du 19 juin 2013 (cybercriminalité). Vérifiez les numéros d'article avant soutenance si vous les citez à l'oral.
