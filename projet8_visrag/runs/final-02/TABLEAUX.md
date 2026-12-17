# Projet 8 · Tableaux de contrôle

Les phases A et B partent du premier résultat. La phase C impose la page originale annotée. Chaque phase porte sur les mêmes 30 questions. La colonne ±5 % est secondaire et conserve les contraintes d’unité.

| Phase | Système | R@1 | R@5 | R@10 | MRR@10 | Exacte | Appuyée | ±5 % | Refus | Erreurs techniques |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | Text-RAG | 18/30 (60,0 %) | 28/30 (93,3 %) | 28/30 (93,3 %) | 0,724 | 11/30 (36,7 %) | 7/30 (23,3 %) | 11/30 (36,7 %) | 2 | 0 |
| A | VisRAG | 14/30 (46,7 %) | 26/30 (86,7 %) | 29/30 (96,7 %) | 0,631 | 3/30 (10,0 %) | 3/30 (10,0 %) | 3/30 (10,0 %) | 0 | 0 |
| B | Text-RAG | 14/30 (46,7 %) | 28/30 (93,3 %) | 29/30 (96,7 %) | 0,671 | 8/30 (26,7 %) | 5/30 (16,7 %) | 9/30 (30,0 %) | 1 | 0 |
| B | VisRAG | 14/30 (46,7 %) | 25/30 (83,3 %) | 29/30 (96,7 %) | 0,621 | 4/30 (13,3 %) | 3/30 (10,0 %) | 4/30 (13,3 %) | 1 | 0 |
| C | Text-RAG | — | — | — | — | 10/30 (33,3 %) | 8/30 (26,7 %) | 10/30 (33,3 %) | 0 | 0 |
| C | VisRAG | — | — | — | — | 6/30 (20,0 %) | 6/30 (20,0 %) | 6/30 (20,0 %) | 0 | 0 |

## Comparaisons appariées

| Phase | Indicateur | Deux succès | Texte seul | Image seule | Deux échecs | Image − texte (points) | IC 95 % indicatif |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | Exactitude | 1 | 10 | 2 | 17 | -26,7 | -46,7 à -6,7 |
| A | R@1 | 11 | 7 | 3 | 9 | -13,3 | — |
| A | R@5 | 24 | 4 | 2 | 0 | -6,7 | — |
| A | Appuyée | 0 | 7 | 3 | 20 | -13,3 | — |
| B | Exactitude | 2 | 6 | 2 | 20 | -13,3 | -30,0 à 3,3 |
| B | R@1 | 8 | 6 | 6 | 10 | 0,0 | — |
| B | R@5 | 23 | 5 | 2 | 0 | -10,0 | — |
| B | Appuyée | 1 | 4 | 2 | 23 | -6,7 | — |
| C | Exactitude | 3 | 7 | 3 | 17 | -13,3 | -33,3 à 3,3 |
| C | Appuyée | 2 | 6 | 4 | 18 | -6,7 | — |

Pour l’exactitude stricte, 10 000 rééchantillonnages appariés par PDF, avec remise dans chaque profil, conservent les deux questions de chaque PDF. Graine 42. Les bornes sont les percentiles 2,5 et 97,5.

## Passage de A à B

| Système | Indicateur | Deux succès | Perdus | Gagnés | Deux échecs | B − A (points) |
| --- | --- | --- | --- | --- | --- | --- |
| Text-RAG | R@1 | 13 | 5 | 1 | 11 | -13,3 |
| Text-RAG | R@5 | 27 | 1 | 1 | 1 | 0,0 |
| Text-RAG | Exactitude | 8 | 3 | 0 | 19 | -10,0 |
| Text-RAG | Appuyée | 5 | 2 | 0 | 23 | -6,7 |
| VisRAG | R@1 | 14 | 0 | 0 | 16 | 0,0 |
| VisRAG | R@5 | 25 | 1 | 0 | 4 | -3,3 |
| VisRAG | Exactitude | 2 | 1 | 2 | 25 | 3,3 |
| VisRAG | Appuyée | 2 | 1 | 1 | 26 | 0,0 |

## Résultats exploratoires

| Phase | Profil | Système | R@1 | R@5 | MRR@10 | Exacte | Appuyée |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | natif-fr | Text-RAG | 7/10 (70,0 %) | 10/10 (100,0 %) | 0,820 | 7/10 (70,0 %) | 4/10 (40,0 %) |
| A | natif-fr | VisRAG | 5/10 (50,0 %) | 7/10 (70,0 %) | 0,604 | 1/10 (10,0 %) | 1/10 (10,0 %) |
| A | natif-fr-ar | Text-RAG | 5/10 (50,0 %) | 9/10 (90,0 %) | 0,620 | 1/10 (10,0 %) | 1/10 (10,0 %) |
| A | natif-fr-ar | VisRAG | 3/10 (30,0 %) | 10/10 (100,0 %) | 0,567 | 0/10 (0,0 %) | 0/10 (0,0 %) |
| A | scan-fr | Text-RAG | 6/10 (60,0 %) | 9/10 (90,0 %) | 0,733 | 3/10 (30,0 %) | 2/10 (20,0 %) |
| A | scan-fr | VisRAG | 6/10 (60,0 %) | 9/10 (90,0 %) | 0,721 | 2/10 (20,0 %) | 2/10 (20,0 %) |
| B | natif-fr | Text-RAG | 6/10 (60,0 %) | 10/10 (100,0 %) | 0,775 | 6/10 (60,0 %) | 3/10 (30,0 %) |
| B | natif-fr | VisRAG | 5/10 (50,0 %) | 6/10 (60,0 %) | 0,579 | 2/10 (20,0 %) | 1/10 (10,0 %) |
| B | natif-fr-ar | Text-RAG | 3/10 (30,0 %) | 9/10 (90,0 %) | 0,550 | 0/10 (0,0 %) | 0/10 (0,0 %) |
| B | natif-fr-ar | VisRAG | 3/10 (30,0 %) | 10/10 (100,0 %) | 0,562 | 0/10 (0,0 %) | 0/10 (0,0 %) |
| B | scan-fr | Text-RAG | 5/10 (50,0 %) | 9/10 (90,0 %) | 0,688 | 2/10 (20,0 %) | 2/10 (20,0 %) |
| B | scan-fr | VisRAG | 6/10 (60,0 %) | 9/10 (90,0 %) | 0,721 | 2/10 (20,0 %) | 2/10 (20,0 %) |
| C | natif-fr | Text-RAG | — | — | — | 6/10 (60,0 %) | 5/10 (50,0 %) |
| C | natif-fr | VisRAG | — | — | — | 3/10 (30,0 %) | 3/10 (30,0 %) |
| C | natif-fr-ar | Text-RAG | — | — | — | 1/10 (10,0 %) | 1/10 (10,0 %) |
| C | natif-fr-ar | VisRAG | — | — | — | 0/10 (0,0 %) | 0/10 (0,0 %) |
| C | scan-fr | Text-RAG | — | — | — | 3/10 (30,0 %) | 2/10 (20,0 %) |
| C | scan-fr | VisRAG | — | — | — | 3/10 (30,0 %) | 3/10 (30,0 %) |

| Phase | Question | Système | R@1 | R@5 | MRR@10 | Exacte | Appuyée |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | mise en page | Text-RAG | 4/10 (40,0 %) | 9/10 (90,0 %) | 0,573 | 2/10 (20,0 %) | 1/10 (10,0 %) |
| A | mise en page | VisRAG | 2/10 (20,0 %) | 8/10 (80,0 %) | 0,446 | 0/10 (0,0 %) | 0/10 (0,0 %) |
| A | tableau | Text-RAG | 6/10 (60,0 %) | 9/10 (90,0 %) | 0,717 | 4/10 (40,0 %) | 2/10 (20,0 %) |
| A | tableau | VisRAG | 5/10 (50,0 %) | 8/10 (80,0 %) | 0,662 | 2/10 (20,0 %) | 2/10 (20,0 %) |
| A | texte | Text-RAG | 8/10 (80,0 %) | 10/10 (100,0 %) | 0,883 | 5/10 (50,0 %) | 4/10 (40,0 %) |
| A | texte | VisRAG | 7/10 (70,0 %) | 10/10 (100,0 %) | 0,783 | 1/10 (10,0 %) | 1/10 (10,0 %) |
| B | mise en page | Text-RAG | 3/10 (30,0 %) | 9/10 (90,0 %) | 0,533 | 1/10 (10,0 %) | 0/10 (0,0 %) |
| B | mise en page | VisRAG | 2/10 (20,0 %) | 8/10 (80,0 %) | 0,420 | 1/10 (10,0 %) | 0/10 (0,0 %) |
| B | tableau | Text-RAG | 4/10 (40,0 %) | 9/10 (90,0 %) | 0,629 | 2/10 (20,0 %) | 1/10 (10,0 %) |
| B | tableau | VisRAG | 5/10 (50,0 %) | 8/10 (80,0 %) | 0,667 | 2/10 (20,0 %) | 2/10 (20,0 %) |
| B | texte | Text-RAG | 7/10 (70,0 %) | 10/10 (100,0 %) | 0,850 | 5/10 (50,0 %) | 4/10 (40,0 %) |
| B | texte | VisRAG | 7/10 (70,0 %) | 9/10 (90,0 %) | 0,775 | 1/10 (10,0 %) | 1/10 (10,0 %) |
| C | mise en page | Text-RAG | — | — | — | 1/10 (10,0 %) | 1/10 (10,0 %) |
| C | mise en page | VisRAG | — | — | — | 0/10 (0,0 %) | 0/10 (0,0 %) |
| C | tableau | Text-RAG | — | — | — | 4/10 (40,0 %) | 2/10 (20,0 %) |
| C | tableau | VisRAG | — | — | — | 4/10 (40,0 %) | 4/10 (40,0 %) |
| C | texte | Text-RAG | — | — | — | 5/10 (50,0 %) | 5/10 (50,0 %) |
| C | texte | VisRAG | — | — | — | 2/10 (20,0 %) | 2/10 (20,0 %) |

## Coûts hors ligne

Le rendu commun à 200 dpi prend 1,91 s. La dégradation prend 2,91 s. L’écriture des deux séries de PNG prend 6,32 s. Ces opérations communes sont isolées des deux index.

| Qualité | Système | Vecteurs | OCR (s) | Encodage (s) | Écriture (ms) | Total (s) | s/page | Vecteurs .npy (Kio) | OCR et index .json (Kio) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original | Text-RAG | 134 | 126,17 | 1,13 | 0,83 | 127,30 | 2,829 | 201,1 | 1497,4 |
| Original | VisRAG | 45 | 0,00 | 28,53 | 0,24 | 28,53 | 0,634 | 405,1 | 0,0 |
| Dégradé | Text-RAG | 130 | 137,55 | 1,06 | 0,86 | 138,61 | 3,080 | 195,1 | 1424,6 |
| Dégradé | VisRAG | 45 | 0,00 | 29,26 | 0,26 | 29,26 | 0,650 | 405,1 | 0,0 |

Le total inclut la préparation des pages pour l’encodeur, l’OCR et l’écriture des index, hors chargement, relecture et contrôles externes. Les fichiers de requêtes, journaux, poids et images communes sont exclus des tailles des index. Les mesures incluent les lectures de fichiers et, pour E5, la vérification des empreintes OCR.

## Latence estimée hors chargement

Chaque cellule donne la médiane et le 95ᵉ percentile en millisecondes. La dernière colonne est calculée après addition par requête. Les temps de génération incluent le décodage. Une seule passe par condition, avec synchronisation CUDA et échauffement hors test.

| Phase | Système | Question | Classement | Préparation | Génération | Total |
| --- | --- | --- | --- | --- | --- | --- |
| A | Text-RAG | 2,74 / 3,45 | 0,04 / 0,05 | 2,64 / 4,03 | 239,64 / 429,32 | 245,35 / 435,15 |
| A | VisRAG | 44,85 / 55,35 | 0,06 / 0,10 | 40,90 / 52,60 | 718,72 / 1153,40 | 806,76 / 1240,68 |
| B | Text-RAG | 2,71 / 3,62 | 0,05 / 0,06 | 2,64 / 4,10 | 261,80 / 740,09 | 267,92 / 746,12 |
| B | VisRAG | 45,39 / 53,92 | 0,07 / 0,09 | 57,85 / 75,07 | 705,88 / 1128,64 | 809,40 / 1239,52 |
| C | Text-RAG | — | — | 2,70 / 3,79 | 241,93 / 496,64 | 244,77 / 500,43 |
| C | VisRAG | — | — | 43,02 / 54,14 | 708,99 / 1019,67 | 753,01 / 1059,79 |

## Ressources par processus

| Étape | Temps (s) | RAM RSS (Mio) | GPU allouée (Mio) | GPU réservée (Mio) |
| --- | --- | --- | --- | --- |
| Rendu | 11,273 | 337,3 | — | — |
| OCR Original | 126,175 | 463,5 | — | — |
| OCR Dégradé | 137,560 | 465,5 | — | — |
| Text-RAG · contrôle et chargement | 2,508 | 1289,7 | 448,8 | 470,0 |
| Text-RAG · Original · indexation | 1,131 | 1879,4 | 465,2 | 474,0 |
| Text-RAG · Original · relecture | 0,001 | 1879,5 | 457,9 | 474,0 |
| Text-RAG · Original · recherche | 0,087 | 1879,6 | 459,2 | 474,0 |
| Text-RAG · Dégradé · indexation | 1,061 | 1879,7 | 465,2 | 474,0 |
| Text-RAG · Dégradé · relecture | 0,001 | 1879,7 | 457,9 | 474,0 |
| Text-RAG · Dégradé · recherche | 0,087 | 1879,8 | 459,2 | 474,0 |
| VisRAG · contrôle et chargement | 5,661 | 5726,7 | 6092,3 | 6102,0 |
| VisRAG · Original · indexation | 28,528 | 3544,9 | 6408,6 | 6432,0 |
| VisRAG · Original · relecture | 0,000 | 3545,0 | 6101,4 | 6432,0 |
| VisRAG · Original · recherche | 1,334 | 3545,1 | 6148,7 | 6472,0 |
| VisRAG · Dégradé · indexation | 29,257 | 3556,8 | 6408,6 | 6472,0 |
| VisRAG · Dégradé · relecture | 0,000 | 3556,7 | 6101,4 | 6472,0 |
| VisRAG · Dégradé · recherche | 1,324 | 3556,8 | 6148,7 | 6472,0 |
| Qwen · contrôle et chargement | 3,548 | 4664,1 | 4213,3 | 4224,0 |
| Qwen · A | 33,815 | 2007,9 | 4471,2 | 4544,0 |
| Qwen · B | 34,632 | 2007,9 | 4491,8 | 4564,0 |
| Qwen · C | 33,318 | 2008,7 | 4471,2 | 4564,0 |

RSS du processus avec ses descendants échantillonnée toutes les 50 ms, avec possible double comptage de mémoire partagée. Pics CUDA selon l’allocateur PyTorch, réinitialisés par étape. Les processus se succèdent. Le lecteur est commun et les deux modalités alternent. La durée de campagne du début de la préparation à la fin de C est de 471,3 s, y compris les intervalles entre étapes. Les chargements incluent la vérification des poids, hors démarrage de Python et sans purge du cache disque.

## Lecture et dégradation

| Qualité | Modifications | Caractères | CER | Zones vides sur 60 |
| --- | --- | --- | --- | --- |
| Original | 105 | 483 | 21,74 % | 5 |
| Dégradé | 176 | 483 | 36,44 % | 9 |

Le CER agrège les distances de Levenshtein sur les zones et les divise par le nombre de caractères de référence. Les mots sont sélectionnés par le centre de leur rectangle et gardés dans l’ordre TSV, avec normalisation NFC, espaces uniformisés et retrait des caractères de formatage. Le CER ne mesure pas la conservation des relations entre lignes et colonnes.

| Phase | Système | Entrée min–max | Jetons visuels min–max | Sortie min–max | Sans fin explicite |
| --- | --- | --- | --- | --- | --- |
| A | Text-RAG | 154–2737 | 0–0 | 3–20 | 0 |
| A | VisRAG | 1330–1409 | 1232–1260 | 2–47 | 0 |
| B | Text-RAG | 178–2964 | 0–0 | 4–48 | 1 |
| B | VisRAG | 1330–1409 | 1232–1260 | 2–47 | 0 |
| C | Text-RAG | 154–2737 | 0–0 | 3–48 | 1 |
| C | VisRAG | 1333–1409 | 1232–1260 | 2–41 | 0 |

## Sorties par question

Les rangs sont ceux de la page attendue. Chaque réponse est précédée de la page fournie. ✓ indique une correspondance stricte et † une réponse également appuyée. Les journaux JSONL conservent les sorties brutes, y compris les sauts de ligne.

### Phase A

| ID | Cible | Attendu | Rang T | Text-RAG | Rang V | VisRAG |
| --- | --- | --- | --- | --- | --- | --- |
| [q001](../../data/final/review.html#q001) | p027 | 39 215 | 1 | p027 · 39.215 ✓ | 1 | p027 · 1.706 |
| [q002](../../data/final/review.html#q002) | p023 | 224 564 | 1 | p023 · 224 564 ✓ † | 3 | p032 · 10.287 |
| [q003](../../data/final/review.html#q003) | p044 | 3 novembre 1881 | 1 | p044 · Le décret a été pris le 3 novembre 1881. | 1 | p044 · 7 août 1882 |
| [q004](../../data/final/review.html#q004) | p010 | مجموع الوسطين | 5 | p024 · "الإحصائيات العامة للسكان والسكنى 2014" | 2 | p024 · أريانة |
| [q005](../../data/final/review.html#q005) | p034 | 19 | 3 | p005 · 186 | 2 | p005 · 31568 |
| [q006](../../data/final/review.html#q006) | p006 | 53 % | 1 | p006 · 53% ✓ † | 1 | p006 · 53 |
| [q007](../../data/final/review.html#q007) | p007 | Orne | 1 | p007 · Seine-Maritime | 1 | p007 · Le département est l'Orne. |
| [q008](../../data/final/review.html#q008) | p001 | 418 | 1 | p001 · 418 ✓ † | 1 | p001 · Il a augmenté de 418 entre 1876 et 1881. |
| [q009](../../data/final/review.html#q009) | p020 | 66 279 | 1 | p020 · 360,099 | 1 | p020 · 66,279 ✓ † |
| [q010](../../data/final/review.html#q010) | p021 | Portugal | 2 | p023 · INSUFFISANT | 1 | p021 · Russie d'Europe |
| [q011](../../data/final/review.html#q011) | p038 | +0,75 % | 5 | p036 · 100 | 6 | p006 · 0,75 |
| [q012](../../data/final/review.html#q012) | p029 | حسب الولاية | 1 | p029 · "الهجرة" و"الهجرة" | 1 | p029 · "الوفادون" et "العديد السكان" |
| [q013](../../data/final/review.html#q013) | p022 | Taux d’emploi (%) | 17 | p005 · "Population active en milieu communal" | 4 | p019 · "Les taux de chômage, d'activité et d'emploi dans les communautés de Tunisie" |
| [q014](../../data/final/review.html#q014) | p025 | التوزيع النسبي | 3 | p004 · "الجنس" و"الفئة العمرية" | 4 | p019 · "السكان الناشطون" |
| [q015](../../data/final/review.html#q015) | p014 | 4 560 | 12 | p040 · 352 | 1 | p014 · 4560 ✓ † |
| [q016](../../data/final/review.html#q016) | p011 | 1994 | 1 | p011 · 2014 | 3 | p024 · 2014 |
| [q017](../../data/final/review.html#q017) | p002 | 67 585 | 1 | p002 · 67 585 ✓ † | 1 | p002 · 87 013 |
| [q018](../../data/final/review.html#q018) | p031 | 40 | 1 | p031 · 205 | 8 | p001 · Le seuil inférieur de la classe représentée par un rectangle entièrement noir dans la légende est de 100 habitants. Il y a 202 communes qui répondent à ce critère. |
| [q019](../../data/final/review.html#q019) | p039 | 3 374 | 2 | p040 · 1886 à 1901 | 2 | p014 · 4560 |
| [q020](../../data/final/review.html#q020) | p018 | 523 342 | 1 | p018 · 523 342 ✓ | 8 | p014 · 350 416 |
| [q021](../../data/final/review.html#q021) | p040 | Toulon | 3 | p027 · Nantes | 4 | p027 · Rouen |
| [q022](../../data/final/review.html#q022) | p037 | بن عروس | 1 | p037 · بن عروس ✓ † | 3 | p019 · القفرسين |
| [q023](../../data/final/review.html#q023) | p009 | 10 | 1 | p009 · 10° | 1 | p009 · La Normandie se maintient au 10e rang métropolitain avec sa population de 3 339 000 habitants en 2022. |
| [q024](../../data/final/review.html#q024) | p013 | 40 893 | 3 | p029 · Insuffisant | 2 | p029 · 0 |
| [q025](../../data/final/review.html#q025) | p028 | 641 657 | 1 | p028 · 641 657 ✓ † | 14 | p014 · 321 062 |
| [q026](../../data/final/review.html#q026) | p043 | 56 % | 1 | p043 · 56% ✓ † | 4 | p040 · Inconnu |
| [q027](../../data/final/review.html#q027) | p004 | نسبة الأمية | 1 | p004 · "النسبة الأمية للسكان" | 1 | p004 · النسبة للأمياة للسكان 10 سنوات في فوق حسب الجنس والفئة العمرية على مستوى الولاية |
| [q028](../../data/final/review.html#q028) | p041 | 9,1 % | 2 | p018 · 9,1 % ✓ | 1 | p041 · 9,1 % ✓ † |
| [q029](../../data/final/review.html#q029) | p015 | 10 | 2 | p002 · 10e ✓ | 2 | p002 · Lille est le 10e des 20 communes les plus peuplées des Hauts-de-France en 2023. |
| [q030](../../data/final/review.html#q030) | p012 | 90,0 % | 1 | p012 · 90.8 | 1 | p012 · 90.8 |

### Phase B

| ID | Cible | Attendu | Rang T | Text-RAG | Rang V | VisRAG |
| --- | --- | --- | --- | --- | --- | --- |
| [q001](../../data/final/review.html#q001) | p027 | 39 215 | 1 | p027 · 142.940 | 1 | p027 · 2.644 |
| [q002](../../data/final/review.html#q002) | p023 | 224 564 | 1 | p023 · 224 564 ✓ † | 3 | p032 · 10.287 |
| [q003](../../data/final/review.html#q003) | p044 | 3 novembre 1881 | 1 | p044 · Le décret a été pris le 3 novembre 1881. | 1 | p044 · Le décret a été pris le 3 novembre 1881. |
| [q004](../../data/final/review.html#q004) | p010 | مجموع الوسطين | 3 | p011 · النابل | 2 | p024 · أريانة |
| [q005](../../data/final/review.html#q005) | p034 | 19 | 3 | p005 · 180 | 2 | p005 · 443 |
| [q006](../../data/final/review.html#q006) | p006 | 53 % | 1 | p006 · 53% ✓ † | 1 | p006 · 53% ✓ † |
| [q007](../../data/final/review.html#q007) | p007 | Orne | 1 | p007 · Seine-Maritime | 1 | p007 · Le département qui a le repère jaune du taux annuel moyen le plus bas est le Calvados. |
| [q008](../../data/final/review.html#q008) | p001 | 418 | 1 | p001 · 418 ✓ † | 1 | p001 · Le nombre a augmenté de 418 entre 1876 et 1881. |
| [q009](../../data/final/review.html#q009) | p020 | 66 279 | 2 | p027 · 142.940 | 1 | p020 · 66,279 ✓ † |
| [q010](../../data/final/review.html#q010) | p021 | Portugal | 2 | p023 · INSUFFISANT | 1 | p021 · Russie |
| [q011](../../data/final/review.html#q011) | p038 | +0,75 % | 4 | p036 · 1,2 | 8 | p006 · 0,75 |
| [q012](../../data/final/review.html#q012) | p029 | حسب الولاية | 2 | p033 · الخروج ونسبة الذكورة | 1 | p029 · "أوفيل 2014" |
| [q013](../../data/final/review.html#q013) | p022 | Taux d’emploi (%) | 24 | p004 · "Le taux d'analphabétisme par sexe, groupe d'âge et gouvernorat sur le niveau de la ville" | 5 | p019 · "Population active en milieu communal" |
| [q014](../../data/final/review.html#q014) | p025 | التوزيع النسبي | 1 | p025 · "العمرية" | 4 | p019 · "Population active 15 ans et plus selon le" |
| [q015](../../data/final/review.html#q015) | p014 | 4 560 | 2 | p040 · 49 325 | 1 | p014 · 4 560 ✓ † |
| [q016](../../data/final/review.html#q016) | p011 | 1994 | 1 | p011 · 2014 | 3 | p024 · 2004 |
| [q017](../../data/final/review.html#q017) | p002 | 67 585 | 1 | p002 · 67585 ✓ | 1 | p002 · La population exacte de Calais en 2022 dans le classement des vingt communes les plus peuplées des Hauts-de-France est de 67 585 habitants. |
| [q018](../../data/final/review.html#q018) | p031 | 40 | 1 | p031 · 205 | 8 | p001 · 100 |
| [q019](../../data/final/review.html#q019) | p039 | 3 374 | 8 | p040 · 48 878 | 2 | p014 · 4 560 |
| [q020](../../data/final/review.html#q020) | p018 | 523 342 | 2 | p015 · 523 300 | 6 | p014 · 350 416 |
| [q021](../../data/final/review.html#q021) | p040 | Toulon | 4 | p035 · La ville placée à droite, sur la même ligne que Le Havre, dans la liste en deux colonnes du troisième groupe des grandes villes françaises en 1906, est Rouen. | 4 | p027 · Nantes |
| [q022](../../data/final/review.html#q022) | p037 | بن عروس | 2 | p019 · النشاط (96) نسبة الأشتغال (96) تسبة البطالة‎ à النشاط (96) نسبة الأشتغال (96) تسبة البطالة‎ à النشاط (96) | 3 | p019 · القفرسين |
| [q023](../../data/final/review.html#q023) | p009 | 10 | 1 | p009 · 10° | 1 | p009 · La Normandie se maintient au 10e rang métropolitain avec sa population de 3 339 000 habitants au 1er janvier 2022. |
| [q024](../../data/final/review.html#q024) | p013 | 40 893 | 3 | p029 · 10982476 | 2 | p029 · 0 |
| [q025](../../data/final/review.html#q025) | p028 | 641 657 | 1 | p028 · 641657 ✓ † | 15 | p020 · 37,222 |
| [q026](../../data/final/review.html#q026) | p043 | 56 % | 1 | p043 · 56% ✓ † | 6 | p040 · Insuffisant |
| [q027](../../data/final/review.html#q027) | p004 | نسبة الأمية | 2 | p025 · "العمرية الوظيفية" | 1 | p004 · "النسبة" |
| [q028](../../data/final/review.html#q028) | p041 | 9,1 % | 2 | p018 · 9,1 % ✓ | 1 | p041 · 9,1 |
| [q029](../../data/final/review.html#q029) | p015 | 10 | 2 | p002 · 10e ✓ | 3 | p002 · 10e ✓ |
| [q030](../../data/final/review.html#q030) | p012 | 90,0 % | 1 | p012 · 90.8 | 1 | p012 · 90.8 |

### Phase C

| ID | Cible | Attendu | Rang T | Text-RAG | Rang V | VisRAG |
| --- | --- | --- | --- | --- | --- | --- |
| [q001](../../data/final/review.html#q001) | p027 | 39 215 | — | p027 · 39.215 ✓ | — | p027 · 1.706 |
| [q002](../../data/final/review.html#q002) | p023 | 224 564 | — | p023 · 224 564 ✓ † | — | p023 · L’auteur évaluerait l’immigration en provenance de l’étranger à 224 564 personnes. |
| [q003](../../data/final/review.html#q003) | p044 | 3 novembre 1881 | — | p044 · Le décret a été pris le 3 novembre 1881. | — | p044 · 7 août 1882 |
| [q004](../../data/final/review.html#q004) | p010 | مجموع الوسطين | — | p010 · النابل | — | p010 · أربانية |
| [q005](../../data/final/review.html#q005) | p034 | 19 | — | p034 · 1937 | — | p034 · 112 |
| [q006](../../data/final/review.html#q006) | p006 | 53 % | — | p006 · 53% ✓ † | — | p006 · 53 |
| [q007](../../data/final/review.html#q007) | p007 | Orne | — | p007 · Seine-Maritime | — | p007 · Le département est l'Orne. |
| [q008](../../data/final/review.html#q008) | p001 | 418 | — | p001 · 418 ✓ † | — | p001 · Il a augmenté de 418 entre 1876 et 1881. |
| [q009](../../data/final/review.html#q009) | p020 | 66 279 | — | p020 · 360,099 | — | p020 · 66,279 ✓ † |
| [q010](../../data/final/review.html#q010) | p021 | Portugal | — | p021 · Espagne | — | p021 · Russie d'Europe |
| [q011](../../data/final/review.html#q011) | p038 | +0,75 % | — | p038 · 100 | — | p038 · +0,75 |
| [q012](../../data/final/review.html#q012) | p029 | حسب الولاية | — | p029 · "الهجرة" و"الهجرة" | — | p029 · "الوفادون" et "العديد السكان" |
| [q013](../../data/final/review.html#q013) | p022 | Taux d’emploi (%) | — | p022 · "Niveau d'activité économique des habitants de l'Ariana" | — | p022 · Ariane |
| [q014](../../data/final/review.html#q014) | p025 | التوزيع النسبي | — | p025 · "العمرية الوظيفية" | — | p025 · "التوسع" |
| [q015](../../data/final/review.html#q015) | p014 | 4 560 | — | p014 · - 1 11110 Lits v82 074 4715  La diminution en nombre d'habitants pour le département de l'Ain est de 1 111 | — | p014 · 4560 ✓ † |
| [q016](../../data/final/review.html#q016) | p011 | 1994 | — | p011 · 2014 | — | p011 · 2004 |
| [q017](../../data/final/review.html#q017) | p002 | 67 585 | — | p002 · 67 585 ✓ † | — | p002 · 87 013 |
| [q018](../../data/final/review.html#q018) | p031 | 40 | — | p031 · 205 | — | p031 · 100 |
| [q019](../../data/final/review.html#q019) | p039 | 3 374 | — | p039 · 345.856 - 342.482 = 3.374 | — | p039 · 3.374 ✓ † |
| [q020](../../data/final/review.html#q020) | p018 | 523 342 | — | p018 · 523 342 ✓ | — | p018 · 523 342 ✓ † |
| [q021](../../data/final/review.html#q021) | p040 | Toulon | — | p040 · Roubaix | — | p040 · Rouen |
| [q022](../../data/final/review.html#q022) | p037 | بن عروس | — | p037 · بن عروس ✓ † | — | p037 · أريانة |
| [q023](../../data/final/review.html#q023) | p009 | 10 | — | p009 · 10° | — | p009 · La Normandie se maintient au 10e rang métropolitain avec sa population de 3 339 000 habitants en 2022. |
| [q024](../../data/final/review.html#q024) | p013 | 40 893 | — | p013 · 106,5 | — | p013 · 9-5 |
| [q025](../../data/final/review.html#q025) | p028 | 641 657 | — | p028 · 641 657 ✓ † | — | p028 · 706 340 personnes |
| [q026](../../data/final/review.html#q026) | p043 | 56 % | — | p043 · 56% ✓ † | — | p043 · 56 % ✓ † |
| [q027](../../data/final/review.html#q027) | p004 | نسبة الأمية | — | p004 · "النسبة الأمية للسكان" | — | p004 · النسبة للأمياة للسكان 10 سنوات في فوق حسب الجنس والفئة العمرية على مستوى الولاية |
| [q028](../../data/final/review.html#q028) | p041 | 9,1 % | — | p041 · 9,1% ✓ † | — | p041 · 9,1 % ✓ † |
| [q029](../../data/final/review.html#q029) | p015 | 10 | — | p015 · 10° | — | p015 · 2 |
| [q030](../../data/final/review.html#q030) | p012 | 90,0 % | — | p012 · 90.8 | — | p012 · 90.8 |
