# Projet 8 — Validation locale de Text-RAG

**16 décembre 2026 · Faisabilité confirmée sur la RTX 5060 Laptop.** La recherche E5 a placé la bonne page au premier rang pour les 11 questions répondables, sur les originaux comme sur les versions dégradées. Qwen a reçu le texte OCR intégral de la page choisie. Des erreurs de lecture et de compréhension subsistent. Les pages fictives ne font partie ni du pilote ni du corpus final.

## Résultats de bout en bout

| Mesure par exécution | Original | Dégradé |
|---|---:|---:|
| Questions répondables | 11 | 11 |
| Page attendue au rang 1 | 11/11 | 11/11 |
| Page attendue dans les 5 premières | 11/11 | 11/11 |
| MRR@10 | 1,00 | 1,00 |
| Réponse entière conforme au corrigé strict | 3/11 | 4/11 |
| Réponse juste après relecture du sens par Codex | 8/11 | 7/11 |
| Refus correct sur le stationnement, hors dénominateur | 1/1 | 1/1 |

Les deux exécutions reproduisent les mêmes résultats. Sept pages ont du texte, une est blanche. Certaines questions reformulent une même preuve. Les versions dégradées et les répétitions ne fournissent pas de nouveaux exemples indépendants. La taille réduite de l’index limite l’intérêt du rappel à 5 et rend le rappel à 10 trivial. Ces résultats ne permettent pas de classer Text-RAG et VisRAG.

Les [questions](references/text_check/questions.json) sont identifiées par des codes opaques. E5 reçoit uniquement le texte de la question. Le [corrigé séparé](references/text_check/gold.json) intervient dans l’audit après génération. Le score strict accepte les variantes prévues et normalise Unicode, casse, espaces, chiffres et point final. La relecture du sens est un diagnostic distinct, sans modification du barème.

| Cas | Ce que montre la relecture des sorties |
|---|---|
| q01 à q04, horaires et pluie | Les quatre informations sont justes dans les deux conditions. La pluie seule satisfait le format strict sur original. Sur la copie dégradée, l’heure du bus en français est aussi donnée seule. |
| q05 et q06, deux affiches presque identiques | Les numéros de salle présents dans les questions distinguent les affiches. E5 retrouve les bonnes. Qwen donne dimanche pour la salle 36 sur original puis lundi après dégradation. Pour la salle 82, il donne la date de clôture des inscriptions au lieu de jeudi dans les deux conditions. |
| q07 et q08, places disponibles | Tesseract a perdu les nombres ٢٥ et ٤٨. Qwen reprend les numéros de salle 36 et 82, présents dans la question et sur la page. La bonne page ne suffit pas à fournir la preuve. Voir le [diagnostic OCR et lecteur](VALIDATION_LECTEUR.md). |
| q09, page longue | Le prix de 75 MRU figure en fin de page. E5 choisit la troisième fenêtre. Qwen donne le bon montant et l’unité dans les deux conditions. |
| q10 et q11, page en arabe | L’OCR a conservé le fait que la municipalité a planté 63 arbres. Les questions arabe et française mènent toutes deux à cette page. La réponse française est une phrase complète, la réponse arabe est le nombre seul. |
| q12, information absente | E5 classe en tête la page du billet de train. Qwen répond « INSUFFISANT ». Cette question n’a aucune page de référence. |

L’augmentation d’une réponse strictement exacte après dégradation vient donc d’un changement de formulation de q03. La relecture détecte une perte sur q05. Pour le pilote, conserver séparément le rang, la disponibilité de la preuve dans l’OCR et la justesse de la réponse.

## Vérifications techniques

1. **Modèle.** Les dix fichiers de [la copie du TP](../../TP/homework3/model) correspondent aux empreintes du [dépôt E5 figé](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3). Le [manifeste](references/e5.lock.json) conserve les SHA-256 et les identifiants des blobs Git. Les 117 653 760 paramètres sont chargés en FP32 sur CUDA sans clé manquante, inattendue ou incompatible. Aucun changement dans le TP.
2. **Entrées.** Les trois pages du [PDF de contrôle](runs/gpu-01/source/controle.pdf) sont rendues à nouveau à 200 dpi avec PyMuPDF, sans accès au texte natif. Les deux affiches reprennent les PNG du contrôle précédent. Les empreintes de ces cinq pages correspondent aux dix rendus déjà testés, originaux et dégradés. Trois images synthétiques complètent le contrôle, une page longue répétitive, une page arabe et une page blanche. La dégradation combine réduction à 60 %, JPEG de qualité 55 et retour au format initial. Tesseract 5.5.5 traite les 16 rendus avec `fra+ara`, OEM 1 et PSM 3. Les TXT et TSV sont conservés.
3. **Encodage.** Préfixes `query: ` et `passage: `, moyenne masquée, normalisation L2 et 384 dimensions. Un contrôle sur deux textes de longueurs différentes compare l’encodage unitaire à un lot avec remplissage. L’écart absolu maximal est de 5,22 × 10⁻⁸. Chaque vecteur est fini et de norme unitaire à 10⁻⁵ près.
4. **Index.** Pour chaque condition, neuf vecteurs sont enregistrés dans un fichier NumPy de 13 952 octets. La page longue fournit 978 tokens de contenu. Les fenêtres couvrent les intervalles [0, 448[, [384, 832[ et [768, 978[. Le plus grand appel E5 utilise 452 tokens, préfixe et marqueurs compris, sous la limite de 512. La page blanche reste dans le manifeste avec le statut `empty_ocr` et un score nul au sens JSON (`null`), triée après tous les scores numériques.
5. **Recherche.** Un nouveau processus recharge les fichiers et vérifie les empreintes. Il calcule les produits scalaires exhaustifs, retient le meilleur score par page puis départage les égalités par identifiant. Pour q09, les trois fenêtres obtiennent 0,78981, 0,79393 et 0,86257. La page du bus obtient 0,79594 sur original. La première fenêtre seule aurait perdu. L’audit NumPy sur CPU en double précision retrouve chaque classement avec un écart de cosinus maximal inférieur à 1,82 × 10⁻⁷.
6. **Génération.** Après la sortie d’E5, Qwen2-VL-2B-Instruct reçoit le texte entier du rang 1, sans image ni recadrage, avec la consigne du protocole et un maximum de 48 nouveaux tokens en décodage glouton. L’audit vérifie la provenance, la présence du texte brut dans le prompt et le décodage des identifiants de sortie. Pour q09, l’entrée de Qwen totalise 1 204 tokens. Les 24 réponses se terminent normalement.
7. **Répétition.** Les 51 fichiers contrôlés sont identiques octet par octet entre les exécutions, soit 16 PNG, 16 TXT, 16 TSV, deux matrices d’index et une matrice de questions. Les 24 classements, scores, prompts et séquences générées sont identiques. Les durées sont mesurées séparément.

## Contrôles d’échec

Le [test sur copies](runs/text-controls/controls.json) confirme le rejet d’un fichier de vecteurs modifié, d’un manifeste altéré et d’un texte OCR changé. Avec la seule page blanche, les douze recherches renvoient un échec explicite et aucune génération n’est lancée par question. Après retrait de la page du train, q09 récupère la page du bus et Qwen refuse de donner un prix. Les données des deux exécutions principales restent intactes.

L’audit vérifie aussi les seuils de rang 1, 5, 6, 10, 11 et absent, la déduplication des fenêtres, les égalités, les scores négatifs, les limites de découpage, les chiffres et les unités.

## Ressources sur le portable

| Mesure | Exécution 1 | Exécution 2 |
|---|---:|---:|
| OCR des huit originaux | 3,84 s | 3,99 s |
| OCR des huit copies dégradées | 4,38 s | 4,56 s |
| Préparation et encodage E5 des originaux, hors chargement et écriture | 41,7 ms | 41,9 ms |
| Encodage médian d’une question E5 | 2,17 ms | 2,21 ms |
| Pic GPU alloué E5, construction | 465,2 Mio | 465,2 Mio |
| Pic GPU alloué E5, recherche | 458,5 Mio | 458,5 Mio |
| Pic GPU alloué Qwen, texte | 4 331,9 Mio | 4 331,9 Mio |
| Latence médiane estimée hors chargement, originaux | 204 ms | 203 ms |

Le pic de mémoire est celui de PyTorch dans chaque processus. Les pics ne s’additionnent pas. La latence additionne l’encodage de la question, le classement, la préparation et la génération sur les douze requêtes. Les mesures sont descriptives, avec un ordre fixe et sans échauffement dédié du générateur. Le temps OCR domine ici l’indexation.

## Traces et reproduction

- [OCR](runs/text-01/ocr.json) · [construction](runs/text-01/build.json) · [rechargement et recherche](runs/text-01/search.json)
- [Index original](runs/text-01/original/index.json) · [classement original](runs/text-01/original/ranking.json) · [classement dégradé](runs/text-01/degraded/ranking.json)
- [Réponses et prompts](runs/text-01/answers.json) · [audit 1](runs/text-01/audit.json) · [audit 2](runs/text-02/audit.json) · [comparaison](runs/text-repeat.log)

Depuis ce dossier, sur le portable configuré, exécuter les commandes suivantes. Les lanceurs utilisent l’environnement `ds`, les ressources locales et des processus distincts. Garder les rendus de référence sous `runs/ocr-02/pages/` et le PDF sous `runs/gpu-01/source/`.

```bash
id_run="$(date -u +%Y%m%dT%H%M%SZ)"
./scripts/text_run.sh "$id_run-1"
./scripts/text_run.sh "$id_run-2"
./scripts/reader.sh scripts/text_audit.py "runs/$id_run-1" --repeat "runs/$id_run-2"
./scripts/reader.sh scripts/text_negative.py "runs/$id_run-1" "runs/$id_run-controls"
```

Le [lanceur](scripts/text_run.sh) refuse un répertoire existant. Il exécute le [rendu et l’OCR](scripts/text_fixture.py), [l’indexation et la recherche](scripts/text_search.py), la [génération](scripts/text_answer.py) et [l’audit](scripts/text_audit.py). Les [contrôles d’échec](scripts/text_negative.py) utilisent une destination séparée. Le lanceur et l’audit ciblent les cas fictifs. Le passage aux documents réels nécessitera un manifeste de pages et des annotations propres au pilote.

Codex a préparé les cas fictifs, écrit et lancé les scripts, relu les réponses et rédigé ce compte rendu. La relecture du sens est indicative et n’a pas été validée par un second évaluateur.
