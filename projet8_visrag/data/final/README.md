# Corpus de test · Population et recensements

**Version 2 du 16 décembre 2026 · 15 PDF, 45 pages sources et 30 questions.** Les deux systèmes devront chercher dans les 45 mêmes pages. Aucun classement ni aucune génération sur cet ensemble n’a servi à sa construction. Les trois PDF du pilote restent exclus.

[Ouvrir la relecture locale](review.html) · [Consulter les 30 questions](questions.jsonl) · [Examiner le corrigé](gold.jsonl) · [Lire les 30 décisions](ANNOTATION_AUDIT.md) · [Contrôler les images](audit.json)

La relecture affiche, dans l’ordre de leur identifiant, une page de référence et une page concurrente. Essayer d’abord de répondre sur les deux pages. Le bouton « Afficher le corrigé » indique ensuite la réponse, les zones et la différence à vérifier. Cliquer sur la page pour l’agrandir. Le sélecteur de qualité permet d’examiner la copie dégradée. Cette vue contient le corrigé et doit rester séparée de l’inférence.

## Choix des documents

Le pilote permettait souvent de reconnaître le document par le sujet seul. Ici, toutes les publications décrivent des populations ou leurs conditions de vie. Les mêmes lieux et indicateurs reviennent sur plusieurs pages. Deux questions ciblent deux pages distinctes de chaque PDF. La troisième page entre dans la recherche sans porter de question de référence. Les 30 associations à une page concurrente ont été choisies en lisant les documents, dont 12 dans le même PDF et 18 dans un autre PDF du même groupe. Elles servent à vérifier les ambiguïtés. Elles ne déterminent jamais la liste des candidats présentée au moteur de recherche.

| Profil | PDF | Pages | Texte | Tableau | Mise en page | Total |
|---|---:|---:|---:|---:|---:|---:|
| Natif français | 5 | 15 | 4 | 3 | 3 | 10 |
| Scan français | 5 | 15 | 3 | 4 | 3 | 10 |
| Natif français–arabe | 5 | 15 | 3 | 3 | 4 | 10 |
| Total | 15 | 45 | 10 | 10 | 10 | 30 |

Chaque question est rédigée en français. Cinq questions bilingues demandent de restituer de l’arabe, les cinq autres sont accessibles en français. Les titres et les libellés sont souvent parallèles. Les deux langues divergent sur le sens du titre en q005. Seule la cellule imprimée est demandée. Les trois questions de texte bilingue portent sur des termes d’intitulés, pas sur des paragraphes de prose. Une réponse correcte peut parfois être devinée par traduction. Conserver la vérification de la preuve transmise.

### Cas qui exigent une distinction précise

| Questions | Ce qui se ressemble | Ce qui détermine la réponse |
|---|---|---|
| [q006](review.html#q006) et [q026](review.html#q026) | Synthèses sur les communes des Pays de la Loire | La période glisse de 2016–2022 à 2017–2023. La proportion passe de 53 % à 56 %. |
| [q015](review.html#q015) et [q019](review.html#q019) | Département de l’Ain et colonne « En moins » | Les tableaux de 1906 et de 1911 donnent respectivement 4 560 et 3 374 habitants de moins. |
| [q005](review.html#q005) | Mêmes gouvernorat, sexe et classe d’âge dans deux tableaux d’effectifs | Le sous-titre du milieu non communal distingue la grille utile. |
| [q024](review.html#q024) | Mêmes âges, dates et titres de colonnes en Tunisie | Le changement de résidence a lieu au sein du gouvernorat ou entre gouvernorats. |
| [q022](review.html#q022) | Trois grilles de taux d’activité, d’emploi et de chômage | Il faut suivre la ligne des trois taux et lire le nom arabe à droite pour l’ensemble des milieux. |

### Inventaire des sources

Les liens pointent vers les PDF complets. Les pages sont comptées à partir de 1 dans les fichiers, couverture et notice comprises. Le [registre](sources.json) contient les URL, les dates, les tailles, les empreintes SHA-256 et les indications d’usage. L’accès public ne garantit pas un droit de redistribution. Garder les originaux et les rendus locaux, conserver les mentions de Numdam et citer les éditeurs.

| ID | Publication | Pages du PDF | Questions |
|---|---|---|---|
| F1 | [Insee Analyses Hauts-de-France n° 183](https://www.insee.fr/fr/statistiques/fichier/version-html/8312050/np_ina_183.pdf) | 1, 2, 4 | q017, q028 |
| F2 | [Insee Analyses Hauts-de-France n° 205](https://www.insee.fr/fr/statistiques/fichier/8683871/np_ina_205.pdf) | 1, 2, 3 | q020, q029 |
| F3 | [Insee Analyses Normandie n° 135](https://www.insee.fr/fr/statistiques/fichier/version-html/8311618/nr_ina_135.pdf) | 1, 2, 3 | q007, q023 |
| F4 | [Insee Analyses Pays de la Loire n° 138](https://www.insee.fr/fr/statistiques/fichier/version-html/8312568/pa_ina_138.pdf) | 1, 2, 3 | q006, q025 |
| F5 | [Insee Analyses Pays de la Loire n° 152](https://www.insee.fr/fr/statistiques/fichier/8684348/pa_ina_152.pdf) | 1, 2, 3 | q011, q026 |
| S1 | [La population de la France en 1876 et en 1881 · JSFS 1882](https://www.numdam.org/item/JSFS_1882__23__232_0.pdf) | 2, 4, 6 | q003, q009 |
| S2 | [E. Cheysson, Les premiers résultats du dénombrement de 1886 et les communes de moins de 100 habitants · JSFS 1887](https://www.numdam.org/item/JSFS_1887__28__196_0.pdf) | 8, 10, 11 | q008, q018 |
| S3 | [E. Levasseur, Résultats statistiques du recensement de la population effectué le 24 mars 1901 · JSFS 1905](https://www.numdam.org/item/JSFS_1905__46__326_0.pdf) | 4, 5, 7 | q002, q010 |
| S4 | [Ministère de l’intérieur, Rapport au président de la République française · JSFS 1907](https://www.numdam.org/item/JSFS_1907__48__20_0.pdf) | 4, 6, 7 | q015, q021 |
| S5 | [M. Huber, Le recensement de la population française en 1911 · JSFS 1912](https://www.numdam.org/item/JSFS_1912__53__141_0.pdf) | 4, 6, 7 | q001, q019 |
| B1 | [INS Tunisie, RGPH 2014, vol. 3 · Démographie et fécondité](https://ins.tn/sites/default/files/publication/pdf/RGPH%202014-V3.pdf) | 44, 53, 54 | q014, q030 |
| B2 | [INS Tunisie, RGPH 2014, vol. 4 · Éducation](https://www.ins.tn/sites/default/files-ftp3/files/publication/pdf/RGPH%202014-V4.pdf) | 38, 40, 42 | q005, q027 |
| B3 | [INS Tunisie, RGPH 2014, vol. 5 · Migrations](https://www.ins.tn/sites/default/files-ftp3/files/publication/pdf/RGPH%202014-V5.pdf) | 33, 39, 42 | q012, q024 |
| B4 | [INS Tunisie, RGPH 2014, vol. 6 · Logements et ménages](https://www.ins.tn/sites/default/files-ftp3/files/publication/pdf/RGPH%202014-V6.pdf) | 63, 64, 65 | q004, q016 |
| B5 | [INS Tunisie, RGPH 2014, vol. 9 · Activité économique](https://ins.tn/sites/default/files/publication/pdf/RGPH%202014-V9.pdf) | 136, 137, 138 | q013, q022 |

## Contrôles avant inférence

- **Séparation.** Les identifiants des pages et des questions sont opaques. Le fichier de requêtes ne contient que les champs `id` et `question`. Seul l’évaluateur utilise le corrigé, la page concurrente et les 60 zones. Ne transmettre ni les identifiants, ni le groupe, ni les noms des fichiers aux modèles.
- **Authenticité.** Chaque page de scan provient d’une publication numérisée de la Société de statistique de Paris. Une image pleine page couvre plus de 96 % de chaque page. Les fichiers peuvent avoir une couche OCR. Les pages natives présentent du texte numérique et chaque page bilingue contient les deux écritures. Les couches existantes ont servi à contrôler les sources et à chercher des ambiguïtés. La comparaison part des pixels.
- **Géométrie.** Les rectangles de `zones` sont suivis de leur transcription. Les coordonnées indiquent gauche, haut, droite et bas en pixels depuis l’angle supérieur gauche. Le champ `context` désigne la zone plus large utile à la vérification humaine. Seules les petites zones entrent dans le CER. Pour les mots verticaux, conserver le même ordre TSV dans les deux conditions et documenter les manques.
- **Images.** Les originaux sont rendus en RGB à 200 dpi avec PyMuPDF. Chaque variante est réduite à 60 %, compressée en JPEG de qualité 55 puis réagrandie avec Lanczos. Les 90 PNG sont différents et leurs empreintes ont été reproduites. Une seule qualité par index. Les deux versions d’une question restent appariées.
- **Similarité.** L’audit compare la densité d’encre de chaque page originale après réduction en niveaux de gris à 192 × 256. Le cosinus est un indicateur de ressemblance graphique, indépendant des deux moteurs. Les 990 paires internes et les 405 paires avec le pilote ont été comparées. Le maximum interne de 0,987 relie les pages 136 et 138 du volume sur l’activité en Tunisie. Elles portent sur des milieux différents et les valeurs changent. Le maximum avec le pilote est de 0,738. Aucun seuil de cet indicateur ne prouve à lui seul l’absence de doublon sémantique.
- **Notation.** Les variantes acceptées sont renseignées par question, avec unités et séparateurs propres à l’impression d’origine. Pour les dénombrements historiques, un point ou une virgule peut séparer les milliers. Ne pas appliquer ce remplacement à tous les nombres. Maintenir les exigences de pourcentage, de date et d’écriture arabe. Conserver les sorties brutes.

## Limites et version

Les cohortes diffèrent aussi par pays, époque, famille éditoriale et densité. Les observations d’une même série sont liées. L’écart global sur les mêmes questions est prioritaire. Présenter les résultats par groupe à titre descriptif et compléter l’analyse par retrait d’une famille à la fois. Une différence entre groupes ne permet pas d’attribuer un effet à la seule langue ou à la numérisation.

Le [compte rendu de la seconde lecture](ANNOTATION_AUDIT.md) justifie les corrections et les 30 associations. Le conflit entre texte et tableau en q008 a conduit à changer l’intervalle étudié. La formulation de q005 évite un désaccord entre les deux langues. Aucune autre page suffisante n’a été repérée. Cette relecture par Codex ne constitue pas un arbitrage humain indépendant. Toute correction ultérieure doit être datée et son motif consigné sans ajustement aux scores.

Le [manifeste de la v2](v2.sha256) fixe les données, les contrôles et la relecture. L’[archive de la v1](../versions/v1.zip) contient tous les fichiers de son manifeste et le manifeste lui-même. Pour la vérifier, extraire l’archive dans un dossier distinct et y lancer `sha256sum -c data/final/v1.sha256`.

## Reproduction

Depuis le dossier `Project/projet8_visrag`, avec les dépendances du pilote et Poppler (pdftotext 26.11.0 lors de l’audit), vérifier la version enregistrée, reconstruire les rendus et répéter l’audit. Utiliser `--fetch` après `scripts/corpus.py` uniquement si les PDF manquent. Le téléchargement vérifie les empreintes. Le contrôle de séparation utilise les neuf PNG locaux de `runs/pilot-01/original/`.

```bash
sha256sum -c data/final/v2.sha256
./scripts/ret.sh scripts/corpus.py
./scripts/ret.sh scripts/corpus_check.py
./scripts/ret.sh scripts/annotation_audit.py
./scripts/ret.sh scripts/corpus_review.py
sha256sum -c data/final/v2.sha256
```

Les PDF sont dans `.runtime/final/`. Les répertoires `render/original/` et `render/degraded/` suivent le [manifeste des pages](pages.json). La relecture HTML utilise ces fichiers locaux. La campagne comparative, ses index et ses résultats n’ont pas encore été produits.
