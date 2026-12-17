# Projet 8 — Text-RAG et VisRAG

**Rapport académique en français** — [Version PDF illustrée](output/pdf/Rapport_Projet_08.pdf) et [document Word modifiable](rapport/Rapport_Projet_08.docx). La figure 2 compare les résultats principaux et les intervalles exploratoires. Pour les recalculer à partir des données gelées, exécuter `./scripts/reader.sh scripts/report_sensitivity.py`. Le script vérifie la concordance de l’intervalle principal avec la campagne initiale et ne change aucun score.

**[Résultats de la campagne finale](RESULTATS.md)** · Sur les 30 questions originales, Text-RAG obtient 11 réponses exactes dont 7 appuyées et VisRAG 3 réponses exactes toutes appuyées. Les 180 générations sont terminées. [Tableaux et sorties par question](runs/final-02/TABLEAUX.md) · [Vérifier ou reproduire la campagne](REPRODUCTION_FINALE.md)

Les mentions de travaux à venir dans le protocole et la documentation du corpus décrivent l’état au gel des entrées. Ces fichiers sont conservés avec leurs empreintes d’origine.

**[Corpus de test v2](data/final/README.md)** · 15 PDF de recensements et de démographie, 45 pages et 30 questions. [Audit des 30 réponses](data/final/ANNOTATION_AUDIT.md) · [Relire les preuves et les pages concurrentes](data/final/review.html).

**[Pilote sur trois PDF réels](PILOTE.md)** · Les deux systèmes retrouvent les 6 pages et donnent 2 réponses exactes sur 6. Les quatre échecs portent sur des tableaux. Les neuf pages du pilote sont exclues du test final. Le compte rendu contient les sources, les résultats appariés et les commandes de reproduction.

Le [contrôle de Text-RAG et Multilingual E5-small](VALIDATION_TEXT_RAG.md) couvre la chaîne depuis le rendu et l’OCR jusqu’au classement, à la réponse de Qwen et à la vérification des résultats. Les deux exécutions locales ont reproduit les mêmes classements et réponses sur les pages fictives.

Le [contrôle de Qwen2-VL-2B et de l’OCR français-arabe](VALIDATION_LECTEUR.md) décrit les essais de génération et les erreurs de lecture, avec les commandes de reproduction.

## VisRAG-Ret

Le dossier contient la [fiche de lecture en deux pages](rapport/fiche_lecture_VisRAG.pdf), les scripts de contrôle et les traces du test de faisabilité. Les trois pages de contrôle sont entièrement fictives. Aucune n’entre dans le corpus, le pilote ou le jeu de 30 questions. Les requêtes servent uniquement à vérifier la recherche de pages. Aucun générateur ne répond aux questions dans ce test.

## Résultats du 16 décembre 2026

**VisRAG-Ret fonctionne sur la RTX 5060 Laptop de 8 Gio.** Deux exécutions hors ligne dans des processus distincts ont produit des fichiers de vecteurs identiques octet par octet, pour les pages comme pour les questions. Aucun poids absent ou incompatible. Les deux fichiers de poids ont passé le contrôle SHA-256. Les scripts adaptés sont accompagnés de leurs différences avec le dépôt.

| Mesure | [Exécution 1](runs/gpu-01/run.json) | [Exécution 2](runs/gpu-02/run.json) |
|---|---:|---:|
| Score chien / chat | 0,33945 / 0,25783 | 0,33945 / 0,25783 |
| Construction et écriture de l’index de trois pages | 2,49 s | 1,82 s |
| Pic PyTorch alloué sur GPU | 6 408,3 Mio | 6 408,3 Mio |
| Pic PyTorch réservé sur GPU | 6 440 Mio | 6 440 Mio |
| Écart absolu maximal après réencodage | 0 | 0 |
| Pages attendues au premier rang | 4/4 | 4/4 |

Sur le [PDF de contrôle](runs/gpu-01/source/controle.pdf), les questions en français sur la bibliothèque, la pluie et le bus retrouvent respectivement les pages 1, 2 et 3. La question en arabe retrouve également la page 3. Ce résultat sur quatre cas simples ne permet pas de conclure à une performance bilingue générale. Le contrôle indépendant sur CPU a retrouvé les mêmes classements dans les deux exécutions.

**Décision pour la suite.** Garder le lot de taille 1 et séparer les processus de recherche et de génération. La marge en mémoire vidéo est faible. Le générateur est testé séparément sur les pages imposées. La comparaison sur documents réels reste à faire.

## Relancer sur le portable

Depuis ce dossier, avec les poids et les dépendances déjà présents dans `.runtime/`, exécuter dans Bash ou Zsh les commandes suivantes.

```bash
id_run="$(date -u +%Y%m%dT%H%M%SZ)"
./scripts/ret.sh scripts/feasibility.py --run "$id_run"
./scripts/ret.sh scripts/check_run.py "runs/$id_run"
```

Un identifiant existant provoque un refus d’écrasement. Chaque exécution crée son propre dossier sous `runs/`. Les commandes utilisent le Python de `~/miniforge3/envs/ds`. Définir `RET_PYTHON` pour utiliser un autre interpréteur compatible. Le lanceur local utilise les bibliothèques du projet en priorité et désactive les téléchargements de Transformers. Sur une machine sans CUDA, l’option `--device cpu` demande un calcul FP32 qui consomme davantage de RAM.

### Déroulement

1. Vérification du commit et de l’intégrité de la copie du dépôt, puis de chaque fichier de modèle à partir de [la liste verrouillée](references/VisRAG-Ret.lock.json). Les poids sont au format Safetensors. Les fichiers LFS utilisent SHA-256 et les autres utilisent l’identifiant du blob Git.
2. Chargement local du modèle officiel et du tokenizer, sans entraînement. Le modèle utilise le code personnalisé fourni à la révision indiquée. La fonction de récupération n’installe aucun modèle dans l’environnement Python.
3. Exécution adaptée du script officiel `visrag_scripts/demo/retriever/demo.py` sur ses images du chat et du chien. Le score de la requête sur le chien doit être supérieur au score sur le chat.
4. Production d’un PDF fictif de trois pages, puis exécution de `visrag_scripts/demo/visrag_pipeline/build_index.py`. Ce code rend les pages à 200 dpi et enregistre les vecteurs et la correspondance vers les images.
5. Relecture de l’index, contrôle de la dimension 2 304, des normes, des valeurs finies et de l’ordre des pages. Réencodage des PNG par la fonction de démonstration du dépôt. Comparaison avec les vecteurs du constructeur, à une tolérance absolue de 0,00001.
6. Classement complet pour trois questions françaises et une question arabe. La quatrième reprend le thème de la troisième. La page attendue sert uniquement à la vérification après calcul des scores. Un mauvais rang est conservé dans les traces.
7. Contrôle indépendant des résultats par `check_run.py`. Ce script recalcule les scores en double précision avec NumPy à partir des vecteurs enregistrés et vérifie les classements sans recharger le modèle.

### Adaptations au matériel

Le modèle et le tokenizer sont chargés une seule fois et partagés entre les deux points d’entrée du dépôt. Les fichiers `demo.diff` et `build_index.diff` de chaque exécution donnent les modifications exactes et les copies Python associées sont conservées. Le dépôt d’origine reste propre.

Le nom historique `openbmb/VisRAG` du petit exemple est remplacé par le chemin du modèle publié `openbmb/VisRAG-Ret`. Les deux images sont encodées successivement. Le constructeur d’index reçoit directement les chemins locaux au lieu des invites interactives. Le code d’encodage, la pondération par position, la normalisation L2 et la découpe visuelle sont ceux du dépôt et du modèle.

Le mode CUDA utilise BF16 et l’attention SDPA. La projection finale `llm.lm_head`, qui produirait des logits de génération, reste sur le CPU pour économiser environ 539 Mio de VRAM. Le calcul de recherche appelle directement `llm.model` et ne traverse pas cette projection. L’encodeur visuel, le rééchantillonneur et les couches de langage actives sont sur le GPU. Le script vérifie cette répartition des paramètres. Aucune quantification supplémentaire.

### Traces et limites

- `run.json` conserve les versions, les empreintes, les temps, les pics de mémoire, les scores, les rangs et, le cas échéant, l’erreur rencontrée.
- `source/controle.pdf` est généré par `scripts/fixture.py`. L’index de trois pages et ses images résident dans `index/`. Les quatre vecteurs de requête sont dans `queries.npy`.
- Les temps de contrôle incluent, selon l’étape, les appels Python, les vérifications et les écritures. Les temps par question intègrent aussi le contrôle du classement. Ce sont des mesures de diagnostic, sans protocole de latence comparative. Les pics PyTorch alloués et réservés ne comprennent pas tous les processus graphiques ni toute la mémoire du pilote. Le pic RSS concerne le processus Python sous Linux.
- La réussite technique vérifie le chargement, le test chien/chat et le fonctionnement numérique de l’index. Le résultat des quatre requêtes fictives est indiqué séparément. Ce test ne valide ni l’exactitude sur des documents réels ni la génération ni la comparaison avec Text-RAG.

## Reconstitution si les ressources locales manquent

Les fichiers volumineux sous `.runtime/` sont exclus du suivi Git. Le projet utilise la copie de `timm_modified` du dépôt. Pour recréer les dépendances sur un environnement Linux Python 3.12 vierge, prévoir PyTorch 2.11.0+cu128 et torchvision 0.26.0+cu128, puis les versions de `requirements-base.txt`. Sur le portable actuel, ces dépendances sont déjà fournies par `ds`. Inutile de les réinstaller.

```bash
export RET_PYTHON="$HOME/miniforge3/envs/ds/bin/python"
uv pip install --python "$RET_PYTHON" --no-cache --no-deps --target .runtime/lib -r requirements-ret.txt
"$RET_PYTHON" scripts/assets.py --fetch
```

La récupération demande Git, curl et Internet. Elle télécharge environ 6,4 Gio pour les seuls poids du modèle. Vérifier l’espace disponible avant l’installation. La commande utilise les références publiques figées et accepte la reprise des fichiers partiels. Garder le dépôt sous `.runtime/VisRAG/` intact. Les copies adaptées et leurs différences sont générées dans le répertoire de chaque exécution.

Pour recréer la fiche en PDF, utiliser `./scripts/ret.sh scripts/fiche.py` avec ReportLab, fontconfig et les polices Noto Sans et Noto Serif. Le PDF source est conservé dans `references/`.

## Sources et intégrité scientifique

- [Yu et al., VisRAG, ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/file/3640a1997a4c9571cea9db2c82e1fc35-Paper-Conference.pdf).
- [OpenBMB/VisRAG, révision 56f9785](https://github.com/OpenBMB/VisRAG/tree/56f9785bf8385bce0c220f19ba7c82ddddc89ba0).
- [OpenBMB/VisRAG-Ret, révision 95ef596](https://huggingface.co/openbmb/VisRAG-Ret/tree/95ef596df871b606167cb7e4b7215caf1bfdf761).

Codex a assisté la lecture, la rédaction de la fiche, sa mise en page, la création des cas fictifs, l’adaptation des scripts et les vérifications. Les résultats scientifiques de la fiche sont ceux de l’article. Les journaux de faisabilité proviennent des calculs locaux.
