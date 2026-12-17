# Projet 8 — Lecture bilingue sur le portable

**Contrôle du 16 décembre 2026 · hors corpus.** La page est imposée à chaque question. Ce contrôle isole l’OCR et la génération. Il ne mesure ni le classement de VisRAG-Ret ou d’E5, ni l’écart final entre les deux chaînes RAG.

**Décision.** Le portable exécute Qwen dans les deux modalités et Tesseract dans les deux langues. La fiabilité sur les preuves en arabe reste à vérifier sur le pilote. Garder les processus de recherche et de génération séparés. Avant de figer la configuration, contrôler les chiffres arabes orientaux, les dates, les tableaux denses et les refus avec des pages inédites du pilote. Distinguer le respect du format court de la justesse de l’information et appliquer les mêmes règles de correction aux deux branches.

## Ressources et répétabilité

Les deux processus ont chargé tous les poids du modèle sans clé absente, inattendue ou incompatible. Les 2 208 985 600 paramètres sont sur la RTX 5060 Laptop, en BF16 avec attention SDPA. Python 3.12.16, PyTorch 2.11.0+cu128, CUDA 12.8 et Transformers 5.21.0. Les 66 générations de chaque processus se terminent par un jeton de fin. La plus longue atteint 21 tokens. Les deux séquences de 66 entrées et sorties sont identiques au niveau des empreintes des pages, des consignes et des tokens produits.

| Mesure | [Exécution 1](runs/qwen-01/run.json) | [Exécution 2](runs/qwen-02/run.json) |
|---|---:|---:|
| Mémoire libre avant chargement | 6 724 Mio | 6 744 Mio |
| Pic PyTorch alloué | 4 468,8 Mio | 4 468,8 Mio |
| Pic PyTorch réservé | 4 528 Mio | 4 528 Mio |
| Médiane par réponse sur texte OCR original | 0,071 s | 0,071 s |
| Médiane par réponse sur image originale | 0,667 s | 0,676 s |

Chaque image fournit 1 260 tokens visuels, grille de 1 × 84 × 60 avant fusion, sous le plafond de 1 280. Aucune troncature. Les entrées image ont 1 331 à 1 343 tokens au total, les entrées OCR 146 à 174. La mémoire PyTorch exclut les autres applications et une partie du pilote. Les durées incluent préparation, transfert, génération et décodage, hors OCR, recherche et chargement des poids. Ce sont des diagnostics sur pages courtes, sans alternance des modalités ni échauffement dédié. Transformers avertit que les réglages d’échantillonnage du modèle sont ignorés. La configuration enregistrée utilise bien `do_sample=false` et `num_beams=1`.

[Réponses brutes 1](runs/qwen-01/answers.jsonl) · [Scores 1](runs/qwen-01/scores.json) · [Réponses brutes 2](runs/qwen-02/answers.jsonl) · [Scores 2](runs/qwen-02/scores.json)

## Ce que contiennent les pages

Les trois premiers [rendus](runs/ocr-02/pages) sont les PNG à 200 dpi du [contrôle de recherche](runs/gpu-01/source/controle.pdf). Ils présentent des horaires et des précipitations sous forme de tableaux. L’horaire du bus figure dans les deux langues. Une réponse exacte en arabe peut donc provenir du tableau en français.

Deux affiches fictives ajoutent des preuves dans une seule langue. Entre [la première](runs/ocr-02/pages/p4.png) et [la seconde](runs/ocr-02/pages/p5.png), la salle indiquée en français passe de 36 à 82. Le jour de l’atelier, indiqué seulement en arabe, passe de dimanche à jeudi. Le nombre de places passe de ٢٥ à ٤٨. Le stationnement n’est jamais mentionné. Les mêmes questions sur les deux affiches permettent de détecter les réponses qui restent constantes malgré un changement de preuve.

Chaque page de 1 653 × 2 339 pixels a une seconde version réduite à 60 % (équivalent 120 dpi), compressée en JPEG de qualité 55 puis ramenée aux dimensions initiales avec Lanczos. Les deux versions restent appariées. Les affiches, les variantes et les traductions ne constituent pas des observations indépendantes.

## Reconnaissance du texte

Tesseract 5.5.5 sur CPU, modèles [tessdata_best](https://github.com/tesseract-ocr/tessdata_best/tree/e12c65a915945e4c28e237a9b52bc4a8f39a0cec), ordre `fra+ara`, moteur LSTM, segmentation automatique, paramètres `--oem 1 --psm 3 --dpi 200`. Deux exécutions donnent les mêmes fichiers TXT et TSV sur les dix images. La médiane par page est de 0,36 s dans les deux cas, lancement du processus et écriture compris.

| Zones évaluées par condition | Caractères | Original, zones exactes | CER original | Dégradé, zones exactes | CER dégradé |
|---|---:|---:|---:|---:|---:|
| Français | 439 | 22/22 | 0/439 = 0 % | 22/22 | 0/439 = 0 % |
| Arabe, chiffres inclus | 252 | 7/10 | 14/252 = 5,56 % | 8/10 | 12/252 = 4,76 % |
| Valeurs des tableaux | 58 | 6/9 | 6/58 = 10,34 % | 6/9 | 6/58 = 10,34 % |

Le taux d’erreur de caractères (CER) est la somme des distances de Levenshtein divisée par le nombre de caractères de référence. Le script retient les mots dont le centre tombe dans une [zone fixée avant OCR](runs/ocr-02/zones.json), dans l’ordre du TSV. Il applique NFC, retire les caractères de formatage directionnel et réduit les suites d’espaces. Un espace absent reste une erreur. Le calcul porte sur 41 zones par version, pas sur le texte intégral des pages. Le générateur reçoit le TXT intégral, y compris les en-têtes et erreurs hors zones.

- Dans les tableaux, les six erreurs sont les espaces supprimés dans trois horaires. Par exemple, « 18 h 00 » devient « 18h00 ». Les chiffres et unités sont intacts.
- Sur les deux affiches, Tesseract produit « Fo » et « EA » à la place de ٢٥ et ٤٨, et « sac » à la place de عدد. Les jours restent lisibles. Sur la première affiche, une partie du mot التصوير est mieux reconnue après dégradation. Cette seule correction explique la baisse du CER arabe.
- [Inverser les langues](runs/ocr-order/ocr_summary.json) laisse le CER arabe original inchangé et porte le CER dégradé à 6,75 %. [L’arabe seul](runs/ocr-arabic/ocr_summary.json) réduit le CER arabe original à 2,78 % mais perd les deux nombres et dégrade le français à 93,39 %. Garder `fra+ara` comme point de départ pour le pilote. Aucun choix de langue page par page d’après les réponses.

[Mesures par zone](runs/ocr-02/ocr_zones.json) · [Première exécution](runs/ocr-02/ocr_summary.json) · [Répétition](runs/ocr-03/ocr_summary.json). Les essais préliminaires sous `runs/exploratoire/` sont exclus des mesures ci-dessus. Les premières affiches utilisaient le même nombre de places.

## Méthode de génération

[Qwen2-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct/tree/1860c46f12b7449d0f5b426a7474ab715342bc65) utilise la consigne du [protocole](../Projet_08_Protocole.md), un lot de 1, le décodage glouton et 48 nouveaux tokens au maximum. L’entrée est soit l’image entière, soit le texte brut de Tesseract. Les 14 [questions](runs/ocr-02/questions.json) sont posées dans les deux modalités et les deux qualités. Dix contrôles supplémentaires donnent le texte source complet des deux affiches, sans erreur d’OCR. Ils aident à repérer les difficultés de compréhension du modèle. Ils sont exclus des scores des deux modalités.

Le script de génération ne lit ni les zones ni le [corrigé](runs/ocr-02/gold.json). Le script de vérification contrôle la couverture, les empreintes, les entrées, les tokens et leur décodage. Le score strict exige une réponse entière figurant dans les variantes prévues, après normalisation des chiffres décimaux, des espaces, de la casse, des marques de direction et du point final. Une phrase correcte peut donc échouer au critère de forme. Les deux questions sans preuve sont comptées séparément et exigent « INSUFFISANT ».

## Résultats des réponses

| Entrée | Exactitude stricte sur les questions avec réponse | Réponse juste après relecture du sens | Refus attendus |
|---|---:|---:|---:|
| Texte OCR original | 3/12 | 6/12 | 2/2 |
| Image originale | 5/12 | 7/12 | 2/2 |
| Texte OCR dégradé | 4/12 | 6/12 | 2/2 |
| Image dégradée | 4/12 | 6/12 | 2/2 |
| Transcription exacte des affiches uniquement | 4/8 | 4/8 | 2/2 |

La colonne de relecture est un diagnostic de Codex, sans modification du corrigé ni du score automatique. Elle accepte les horaires corrects formulés en phrases complètes. Les ajouts au score strict sont l’ouverture et le bus en français et en arabe pour le texte original, l’ouverture et le bus en arabe pour le texte dégradé, l’ouverture et le bus en français pour les deux entrées image. Les phrases qui indiquent une autre heure restent fausses.

| Preuve | Texte OCR original | Image originale | Transcription exacte des affiches |
|---|---|---|---|
| Salle 36 puis 82 | 36 puis 82 | 36 puis 82 | 36 puis 82 |
| Places ٢٥ puis ٤٨ | 36 puis 82 | 20 puis 48 | 25 puis 48 |
| Jour demandé en arabe, dimanche puis jeudi | vendredi puis vendredi | vendredi puis jeudi | vendredi puis vendredi |
| Jour demandé en français, dimanche puis jeudi | lundi puis 17 août | 1er septembre puis vendredi | lundi puis vendredi |

Le nombre de places illustre deux problèmes distincts. Le texte OCR perd les deux nombres et Qwen reprend les numéros de salle au lieu de s’abstenir. Les transcriptions correctes rétablissent les deux réponses. À l’inverse, même avec le texte exact, Qwen échoue aux quatre questions sur le jour de l’atelier. La qualité de l’OCR ne suffit donc pas à expliquer ces échecs. Sur l’image dégradée, la bonne réponse en arabe pour jeudi devient vendredi. Sur l’image originale du bus, la réponse en arabe indique 9 h 15 alors que la réponse en français indique correctement 9 h 40.

Les refus réussis concernent uniquement le stationnement, sujet complètement absent. Ils ne garantissent pas une abstention quand une valeur utile disparaît de l’OCR. La casse est neutralisée pour « Insuffisant ».

## Reproduire le contrôle

Utiliser Bash ou Zsh dans ce dossier. Le lanceur `reader.sh` sélectionne le Python de `~/miniforge3/envs/ds` ou celui indiqué par `READER_PYTHON`. Il écarte la surcouche Python de VisRAG-Ret et active le mode hors ligne de Transformers. Les [versions du lecteur](requirements-reader.txt) sont distinctes de celles du moteur de recherche. Tesseract doit être dans le PATH. La génération des affiches demande Pillow avec RAQM et les polices Noto Sans et Noto Sans Arabic dans `/usr/share/fonts/noto/`. Garder les trois PNG de `runs/gpu-01/index/`.

Les ressources sont déjà disponibles sur ce portable. Sur une installation vide, seule la récupération initiale nécessite Internet et curl. Elle se lance avec `./scripts/reader.sh scripts/reader_assets.py --fetch`. Les poids et les deux modèles de langue restent dans `.runtime/`. Le [manifeste](references/qwen_ocr.lock.json) fixe révisions et empreintes. Les fichiers volumineux sont contrôlés par SHA-256, les autres par identifiant de blob Git.

```bash
id_run="$(date -u +%Y%m%dT%H%M%SZ)"
for i in 1 2; do
  ./scripts/reader.sh scripts/ocr_check.py "runs/$id_run-ocr-$i" &&
  ./scripts/reader.sh scripts/reader_check.py "runs/$id_run-ocr-$i" "runs/$id_run-qwen-$i" || break
done
./scripts/reader.sh scripts/reader_eval.py "runs/$id_run-ocr-1" "runs/$id_run-qwen-1" \
  --repeat "runs/$id_run-ocr-2" "runs/$id_run-qwen-2"
```

Pour répéter les diagnostics de langue, lancer `ocr_check.py` dans deux nouveaux dossiers avec `--languages ara+fra` et `--languages ara`. Ces variantes n’alimentent pas les essais Qwen. Les scripts refusent de réutiliser un dossier de génération ou d’OCR. L’évaluation peut recalculer `scores.json` depuis les réponses brutes.

Codex a construit les tests fictifs, exécuté les scripts sur le portable et rédigé cette note. Les mesures proviennent des journaux locaux.
