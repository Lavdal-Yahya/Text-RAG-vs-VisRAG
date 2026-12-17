# Projet 8 · Text-RAG et VisRAG sur 45 pages de recensement

**Essai final du 16 décembre 2026 · corpus v2 · exécution final-02**

Sur cette machine et avec les réglages du pilote, **Text-RAG obtient 11 réponses exactes sur 30, VisRAG 3 sur 30**. Après contrôle de la provenance et de la lisibilité, il reste 7 réponses appuyées pour le texte et 3 pour l’image. Je retiendrais Text-RAG pour interroger régulièrement ces documents, avec lien vers la page et vérification des cellules avant toute utilisation d’un chiffre. Les deux systèmes font trop d’erreurs pour publier automatiquement les réponses.

[Tableaux complets et 180 sorties](runs/final-02/TABLEAUX.md) · [Relecture du corpus](data/final/review.html) · [Règles de correction](data/final/ANNOTATION_AUDIT.md) · [Reproduction](REPRODUCTION_FINALE.md)

## 1. Résultat principal

| Pages originales | Text-RAG | VisRAG |
|---|---:|---:|
| Bonne page au premier rang | 18/30 (60,0 %) | 14/30 (46,7 %) |
| Bonne page dans les cinq premières | 28/30 (93,3 %) | 26/30 (86,7 %) |
| Bonne page dans les dix premières | 28/30 | 29/30 |
| MRR@10 | 0,724 | 0,631 |
| Réponse exacte | 11/30 (36,7 %) | 3/30 (10,0 %) |
| Réponse exacte et appuyée | 7/30 (23,3 %) | 3/30 (10,0 %) |
| Latence médiane estimée hors chargement | 245 ms | 807 ms |
| Indexation des 45 pages, rendu commun exclu | 127,30 s | 28,53 s |

La différence principale, **VisRAG moins Text-RAG**, vaut **−26,7 points**. L’intervalle indicatif à 95 % va de **−46,7 à −6,7 points**. Les deux méthodes réussissent ensemble une question, le texte seul dix, l’image seule deux et aucune des deux dix-sept. Le bootstrap apparié conserve les deux questions de chaque PDF et les deux méthodes. Il rééchantillonne cinq PDF par profil, 10 000 fois avec la graine 42. Il reste seulement 15 PDF, dont plusieurs publications apparentées.

Pour le premier rang, les deux systèmes retrouvent ensemble 11 pages. Sept sont trouvées par le texte seul, trois par l’image seule et neuf par aucun des deux. Sur les **11 questions où la page est correcte dans les deux branches**, le texte donne quatre réponses exactes et l’image une. La recherche explique donc une partie des difficultés. La lecture de la page sélectionnée mérite elle aussi un examen.

### Pourquoi distinguer exactitude et preuve

- En q028, le texte retrouve la publication de 2023 alors que la question porte sur 2022. Les deux années donnent 9,1 %. En q029, le rang demandé pour Lille est correct alors que la page fournie concerne le classement de 2022. Ces deux réponses conservent le point d’exactitude stricte.
- En q001 et q020, les nombres exacts figurent bien sur la bonne page. Dans l’OCR, la colonne des étrangers est datée de 1811 et celle de l’Aisne de 2022. La lecture ne permet pas d’établir sans contradiction les années demandées. Ces deux réponses perdent également le point d’appui.
- Le [verdict par contexte](runs/final-02/support.json) couvre les 25 couples question–représentation–qualité distincts éligibles sur les trois phases. Les phases et les réponses générées étaient masquées pendant l’examen des extraits. Le format rend la modalité reconnaissable. La relecture par Codex, après consultation du corrigé et sans second juge humain, est un diagnostic qualitatif. Les [critères détaillés](runs/final-02/criteres.md) ont été consignés pendant C, avant le calcul des scores.

### Effet du format

Le critère figé compare la réponse entière aux variantes admises. Il écarte des réponses factuellement pertinentes. Par exemple, en q003, Text-RAG restitue la bonne date dans une phrase. VisRAG restitue l’Orne en q007, 418 en q008 et le dixième rang en q023 dans des phrases. En q006, il fournit 53 sans le signe % explicitement demandé. Le texte donne aussi « 10° » en q023. **Les scores mesurent à la fois la lecture et le respect du format.** Aucune variante n’a été ajoutée après observation. Une étude ultérieure pourrait préenregistrer un jugement sémantique distinct ou contraindre le format de sortie des deux lecteurs.

## 2. Dégradation et lecture imposée

| Phase | Mesure | Text-RAG | VisRAG |
|---|---|---:|---:|
| B · Copies dégradées | Rang 1 | 14/30 | 14/30 |
| B | Cinq premiers | 28/30 | 25/30 |
| B | Exactes | 8/30 | 4/30 |
| B | Appuyées | 5/30 | 3/30 |
| C · Page correcte originale imposée | Exactes | 10/30 | 6/30 |
| C | Appuyées | 8/30 | 6/30 |

**B.** Sur les 60 zones, le CER de l’OCR passe de 105/483 (21,74 %) à 176/483 (36,44 %). Cinq zones sont vides sur les originaux et neuf sur les copies. Les extraits dégradés restent inspectables visuellement, avec une légende particulièrement petite en q018. Text-RAG perd cinq succès au premier rang et en gagne un. Son exactitude baisse de 10 points, avec trois pertes et aucun gain. VisRAG conserve exactement les mêmes 14 succès au premier rang. Il perd une réponse exacte et en gagne deux, dont q029 sur une mauvaise page. Son nombre de réponses appuyées reste à trois. La hausse brute d’une question ne suffit pas pour conclure à un bénéfice de la dégradation. La différence d’exactitude B entre systèmes est de −13,3 points, avec un intervalle indicatif de −30,0 à +3,3.

**C.** En fournissant la bonne page, VisRAG récupère q019, q020 et q026. Pour Text-RAG, la réponse exacte fortuite de q029 devient « 10° », hors variantes, et q028 devient correctement appuyée. Aucun échec strict de A dû à une page mal classée n’est corrigé en C côté texte. Pour les deux méthodes, toutes les sorties dont la page était déjà correcte en A sont reproduites à l’identique en C. La phase C réutilise les modèles avec un nouvel appel pour chaque question. Elle ne constitue ni un plafond mathématique de l’exactitude stricte, ni 60 observations indépendantes supplémentaires.

La tolérance secondaire de 5 % ne change aucune réponse de A ou de C. En B, elle accepte aussi 523 300 au lieu de 523 342 en q020 pour le texte. La page reste erronée. Seules les quantités compatibles sont comparées avec tolérance. Les rangs, dates et années conservent la règle stricte.

## 3. Sept erreurs à examiner

Chaque lien de question affiche l’énoncé et la preuve annotée. Les liens OCR et image ouvrent la représentation de la page cible. Quand la cible est mal classée en A, cette représentation n’est fournie au lecteur qu’en C. Les explications sont des hypothèses vérifiables. Les pistes de correction restent réservées à de futurs essais.

| Question et preuve | Rang et sortie en A | Diagnostic et piste à tester |
|---|---|---|
| [q009 · Population de Nice en 1881](data/final/review.html#q009) · L’[OCR](runs/final-02/original/p020.txt) donne « Nice. ....... 66,279 » et deux lignes plus bas « Marseille. .. . . . 360,099 ». | Les deux au rang 1. Texte « 360,099 », image « 66,279 ». | Le texte contient la bonne cellule, mais le lecteur choisit Marseille. Dans une nouvelle expérience, sérialiser chaque ligne avec son libellé et son année. |
| [q015 · Baisse dans l’Ain entre 1901 et 1906](data/final/review.html#q015) · La [première ligne](runs/final-02/review-pixels/original-p014.png) donne 4 560. L’[OCR](runs/final-02/original/p014.txt) perd le nom et produit « 560 4 ». | Texte au rang 12, « 352 ». Image au rang 1, « 4560 ». | L’échec du texte persiste en C. L’ordre des nombres et le nom du département sont touchés. Tester un OCR français seul sur une partition de développement francophone. |
| [q017 · Calais en 2022](data/final/review.html#q017) · Dans le [classement](runs/final-02/review-pixels/original-p002.png), Dunkerque (87 013) précède Calais (67 585). | Les deux au rang 1. Texte « 67 585 », image « 87 013 ». | L’image conduit au nombre de la ligne précédente. Tester une résolution visuelle plus élevée et en mesurer le coût, sans recadrage guidé par le corrigé. |
| [q018 · Seuil noir de la légende](data/final/review.html#q018) · La [carte](runs/final-02/review-pixels/original-p031.png) indique 40. L’[OCR](runs/final-02/original/p031.txt) conserve le numéro de page « 205 » et perd la légende. | Texte au rang 1, « 205 ». Image au rang 8, réponse évoquant 100 habitants. | Le texte reprend le folio. Avec la bonne image, C répond 100, le seuil de population du titre. Tester la détection automatique des légendes et une abstention si le seuil reste illisible. |
| [q019 · Baisse dans l’Ain entre 1906 et 1911](data/final/review.html#q019) · Le [tableau de 1911](runs/final-02/review-pixels/original-p039.png) donne 3 374. | Les deux au rang 2. Texte « 1886 à 1901 », image « 4560 ». | L’image classée première donne la variation de 1901–1906. Avec la page imposée, l’image lit 3.374 et le texte fournit une soustraction correcte hors format. Tester une vérification des deux millésimes parmi les premiers candidats. |
| [q022 · Nom arabe associé à trois taux](data/final/review.html#q022) · L’[OCR](runs/final-02/original/p037.txt) conserve « 13,1 18,2 10,4 » sur la ligne de « بن عروس ». | Texte au rang 1, « بن عروس ». Image au rang 3, « القفرسين ». | La première image concerne le milieu non communal. En C, l’image répond « أريانة », la ligne précédente. Tester une lecture guidée par les trois valeurs et le milieu figurant dans la question. |
| [q030 · Urbanisation de l’Ariana en 2004](data/final/review.html#q030) · La [ligne](runs/final-02/review-pixels/original-p012.png) donne 90.8, 90.0 puis 88,8 pour 1994, 2004 et 2014. | Les deux au rang 1, « 90.8 ». | Les deux donnent le taux de 1994 et omettent le signe %. L’ordre des années dans le texte bilingue est fragile. Tester une étape explicite de sélection de colonne avant restitution de la valeur. |

### Comparaison par profil et par question

Sur les pages natives françaises, le score strict de A est de 7/10 pour le texte et 1/10 pour l’image. Sur les scans, il est de 3/10 et 2/10, avec 2/10 appuyées pour chaque système. Sur les pages franco-arabes, il est de 1/10 et 0/10. Dans les cinq zones de réponse en arabe, le TSV original conserve les cinq expressions en ordre logique. La copie dégradée en conserve quatre, la zone de q022 est vide. La présence de ces mots dans le TSV ne garantit ni une bonne recherche ni leur sélection par le lecteur.

L’hypothèse d’un avantage général de l’image sur la mise en page ne se vérifie pas ici. Les questions de mise en page donnent 2/10 contre 0/10 en exactitude stricte, les tableaux 4/10 contre 2/10, et le texte 5/10 contre 1/10. Sur les tableaux, les deux systèmes obtiennent pourtant deux réponses appuyées chacun. La concentration des sources par pays, époque et éditeur, les groupes de dix et la taille différente des encodeurs limitent la généralisation.

## 4. Coût et vérification

La campagne a duré **7 min 51 s** entre le début de la préparation et la fin de C, sur la RTX 5060 Laptop de 8 Go. VisRAG indexe les originaux environ 4,5 fois plus vite, puisque l’OCR seul prend 126,17 s côté texte. En revanche, les requêtes de Text-RAG sont environ 3,3 fois plus rapides à la médiane. Les pics de mémoire GPU allouée à l’indexation sont de 465 Mio pour E5 et 6 409 Mio pour VisRAG-Ret. Le lecteur commun atteint 4 492 Mio en B. Les processus se succèdent. La latence estimée additionne les temps par question avant calcul des quantiles. Elle exclut le chargement et ne représente qu’une passe sur ce portable.

- Les 90 PNG recréés correspondent aux empreintes v2. Les deux index de chaque qualité couvrent les mêmes 45 pages. Les entrées proviennent des pixels, sans couche texte du PDF. L’OCR intégral utilise Tesseract 5.5.5 en français et arabe. E5 utilise des fenêtres de 448 tokens avec 64 de recouvrement et un maximum par page, soit 134 fenêtres en A et 130 en B. VisRAG-Ret utilise 45 vecteurs dans chaque condition.
- Même Qwen2-VL-2B-Instruct BF16, même consigne, lot de 1, décodage glouton et plafond de 48 nouveaux tokens. Les modalités alternent, l’ordre des questions est mélangé avec la graine 42. Les 120 sorties A et B ont été [figées](runs/final-02/AB.sha256) avant la lecture des pages de référence pour les 60 appels de [C](runs/final-02/C.sha256). Aucun échec technique ni entrée tronquée. Deux sorties texte ont atteint la limite de 48 tokens sans fin explicite, q022 en B et q015 en C. Elles restent comptées comme échecs.
- Les 120 classements complets sont reproduits sur CPU. Aucun changement de rang en double précision, écart maximal de cosinus inférieur à 2,12 × 10⁻⁷. Les 180 prompts, séquences de sortie, empreintes des entrées et routages concordent avec les journaux. La réexécution de l’évaluation le 17 décembre a reproduit les empreintes des synthèses, tableaux et images de contrôle, sans relancer les modèles.

[Classements texte](runs/final-02/text/search.json) · [Classements image](runs/final-02/vis/search.json) · [Journal A et B](runs/final-02/generations-AB.jsonl) · [Journal C](runs/final-02/generations-C.jsonl) · [Contrôles détaillés](runs/final-02/audit.json) · [Statistiques appariées](runs/final-02/summary.json)
