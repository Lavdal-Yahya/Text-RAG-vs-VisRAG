# Projet 8 — Premier essai sur des documents réels

**16 décembre 2026 · Trois PDF, neuf pages et six questions en français, exclus du test final.** Les deux moteurs ont retrouvé les six bonnes pages. Avec Qwen2-VL-2B, les deux chaînes ont donné deux réponses exactes sur six. Les quatre échecs portent sur des tableaux. Les résultats du pilote servent à vérifier le dispositif et à préparer le choix des documents. Ils ne permettent pas de départager les méthodes.

## Résultats appariés

| Mesure | Text-RAG original | VisRAG original | Text-RAG dégradé | VisRAG dégradé |
|---|---:|---:|---:|---:|
| Rappel au rang 1 | 6/6 | 6/6 | 6/6 | 6/6 |
| Rappel à 5 | 6/6 | 6/6 | 6/6 | 6/6 |
| MRR à 10 | 1,00 | 1,00 | 1,00 | 1,00 |
| Réponses exactes | 2/6 | 2/6 | 2/6 | 2/6 |
| Réponses exactes avec preuve lisible | 2/6 | 2/6 | 2/6 | 2/6 |
| Latence médiane estimée hors chargement | 0,223 s | 0,791 s | 0,216 s | 0,801 s |

Les deux réussites communes concernent le nombre de campings et la date du rapport. Les preuves sont lisibles sur chaque rendu et les deux transcriptions OCR les conservent intégralement. Après dégradation, aucun succès ne devient un échec et aucun échec ne devient un succès. Plusieurs réponses erronées changent. Le diagnostic C réexécute Qwen avec les pages de référence après gel des sorties A et B. Comme tous les rangs 1 sont justes, les douze entrées originales sont reproduites et les douze sorties sont identiques au token près. Les 36 générations se terminent normalement.

### Réponses sur les originaux

| Question abrégée | Référence | Text-RAG | VisRAG |
|---|---|---|---|
| q01 · Nombre de campings | 187 | 187 | 187 |
| q02 · Occupation des hôtels 4 étoiles et plus | 71,1 % | 48,0 | 19,2 |
| q03 · Date du rapport | 15 décembre 1897 | 15 décembre 1897 | 15 décembre 1897 |
| q04 · Divorces en 1893 | 6 184 | 7051 | 287294 |
| q05 · Libellé arabe de la ligne 40 813 | القصرين | Benzرت | ننصر |
| q06 · Réussite en Sport, juin 2022 | 86,5 % | 16.1.2 | 1140 |

### Lecture des erreurs

- **Confusion de catégorie, q02.** La valeur 48,0 correspond aux campings de 4 étoiles et plus. L’OCR conserve aussi la ligne des hôtels et la valeur 71,1. La répétition du même libellé dans deux sections rend le rattachement à la catégorie important.
- **Confusion d’indicateur, q02.** Sur l’image, 19,2 figure sur la ligne agrégée des hôtels, dans la colonne de variation des nuitées des non-résidents. Les valeurs choisies par les deux branches existent donc dans le tableau. Aucune ne répond à la question.
- **Confusion d’année, q04.** Dans le scan, 7 051 est le nombre de divorces de 1896. Le texte OCR contient aussi les chiffres attendus de 1893 sur une ligne où deux années sont juxtaposées. Un échec d’association est plausible.
- **Confusion de colonne, q04.** Les 287 294 lus par la branche image sont les mariages de 1893. La cellule adjacente donne les 6 184 divorces. La réponse erronée est stable à la dégradation.
- **Alignement bilingue, q05.** Sur original, Tesseract restitue le nom arabe et les chiffres de la ligne. Qwen échoue dans les deux modalités. Sur l’image dégradée, il donne « Kasserine », qui désigne bien le gouvernorat, mais la consigne demande explicitement le libellé en arabe. Le barème strict reste inchangé.
- **En-têtes manquants et mauvaise session, q06.** L’OCR reconnaît la section et le nombre 86.5 mais perd l’intitulé du taux et lit mal la session. Sur original, Qwen image renvoie le nombre d’admis de juin 2021. Sur dégradé, il donne 84.5, le taux de cette même session antérieure. Ces correspondances décrivent les sorties, sans démontrer le mécanisme interne du modèle.

Le CER agrégé sur les 15 zones annotées passe de **30/159 = 18,9 %** à **46/159 = 28,9 %**. Les segments sont pris dans l’ordre TSV, par centre du mot, avec normalisation NFC et traitement des espaces et marques directionnelles. Le chiffre inclut ponctuation et espaces. La perte de l’en-tête du taux d’occupation sur l’image dégradée explique une grande partie de l’écart. Cette mesure locale ne couvre pas les pages entières.

## Sources et séparation

| ID | Source et pages du PDF, à partir de 1 | Profil et rôle |
|---|---|---|
| FR | [Insee Analyses Corse n° 54, décembre 2024](https://www.insee.fr/fr/statistiques/fichier/8307561/co_ina_54.pdf), p. 1–3 | Français natif. Carte, graphiques, colonnes et tableau. p01 sert de distracteur. |
| SC | [C. Moron, Journal de la Société de statistique de Paris, 1898](https://www.numdam.org/item/JSFS_1898__39__43_0/), p. 2–4 du fichier, soit les pages imprimées 43–45 | Français numérisé. Trois images pleine page de 4 016 × 6 260 pixels à 600 dpi, compression CCITT. p05 sert de distracteur. |
| TN | [INS Tunisie, Annuaire statistique 2018–2022, édition 2023](https://www.ins.tn/sites/default/files-ftp3/files/publication/pdf/annuaire_2022_1.pdf), p. 56–58 | Natif français–arabe à libellés parallèles. p08 sert de distracteur. q05 impose une réponse arabe, q06 est accessible en français. |

Les trois sujets sont distincts et les formulations indiquent souvent le domaine. Ce choix facilite vraisemblablement le classement. Un scan ancien et les deux publications récentes diffèrent aussi par la typographie et la période. Aucun effet causal du support ou de la langue ne peut être isolé ici.

Les [sources](data/pilot/sources.json) indiquent les URL, notices, numéros et SHA-256. Conserver les PDF complets dans le cache local, y compris la notice de la Société de statistique de Paris. Les sources, rendus, textes complets et prompts restent locaux. L’accès public ne suffit pas à établir un droit de redistribution. Les [questions](data/pilot/questions.jsonl) et [annotations](data/pilot/gold.jsonl) sont distinctes. Les rectangles utilisent les pixels du rendu à 200 dpi, origine en haut à gauche, dans l’ordre gauche, haut, droite, bas. Un premier examen des pages puis une lecture des zones originales et dégradées ont précédé le classement. Ces vérifications ont été faites par Codex, sans second annotateur humain.

## Exécution et coûts

Les deux méthodes reçoivent les mêmes pages RGB. Un seul index de neuf pages par branche et par condition est utilisé. Aucune sélection par PDF. La réduction à 60 % suivie d’un JPEG de qualité 55 et d’un retour aux dimensions initiales produit les variantes. La couche native ne sert pas aux modèles. L’index E5 agrège par maximum les fenêtres de 448 tokens avec chevauchement de 64. VisRAG-Ret utilise la fonction officielle et un vecteur par image. Les scores sont recalculés sur CPU en double précision, sans inversion de rang, avec un écart maximal inférieur à 1,8 × 10⁻⁷.

| Étape sur les neuf pages | Original | Dégradé |
|---|---:|---:|
| Tesseract fra+ara | 19,75 s | 22,22 s |
| Encodage E5, 23 puis 22 fenêtres | 0,196 s | 0,185 s |
| Encodage VisRAG-Ret, 9 vecteurs | 5,87 s | 5,76 s |

Les pics GPU alloués sont de 465,2 Mio pour E5, 6 408,6 Mio pour VisRAG-Ret et 4 468,8 Mio pour Qwen. Les processus sont successifs. Le lot unitaire tient sur la RTX 5060 Laptop. La latence additionne l’encodage de la question, le classement, la préparation et la génération. Les questions sont mélangées avec la graine 42 et les modes alternés après échauffement. Ces temps descriptifs excluent chargement, vérification des poids et indexation. Chaque médiane repose sur six appels.

**Configuration à maintenir pour le test.** Utiliser le même Qwen2-VL-2B-Instruct dans les deux branches, en BF16, décodage glouton limité à 48 tokens, avec les pages entières. Les entrées texte observées ont 758 à 2 043 tokens et les entrées image 1 325 à 1 379 tokens au total. Le budget visuel cible de 1 280 tokens a suffi. Aucune troncature observée. Contrôler aussi les pages plus longues avant de figer le test.

**Décision pour la constitution du test.** Préférer des PDF distincts où des indicateurs, régions ou périodes proches se répètent. Prévoir des distracteurs réellement concurrents sans dupliquer la preuve demandée. Écarter ces trois documents, leurs reproductions et les éditions presque identiques. Conserver les quotas et le découpage du [protocole](../Projet_08_Protocole.md). Faire valider les questions et les références avant tout score, sans choisir les pages d’après les échecs d’un modèle. Le pilote ne justifie ni un avantage général d’une branche ni un changement de consigne propre à une méthode.

## Reproduction sur le portable

Le [lanceur](scripts/pilot_run.sh) utilise les environnements déjà configurés, les [poids vérifiés de VisRAG-Ret](README.md), le [lecteur Qwen et Tesseract](VALIDATION_LECTEUR.md) et la [copie locale d’E5](VALIDATION_TEXT_RAG.md). Les fichiers téléchargés restent sous `.runtime/pilot/`. Pour une première récupération depuis les sources publiques, ajouter `--fetch` après le nom de l’exécution. Une empreinte différente interrompt le traitement. Pour relancer depuis ce dossier avec le cache existant, utiliser les commandes suivantes.

```bash
run="pilot-$(date -u +%Y%m%dT%H%M%SZ)"
./scripts/pilot_run.sh "$run"
./scripts/reader.sh scripts/pilot_compare.py runs/pilot-01 "runs/$run"
```

L’[audit indépendant](scripts/pilot_audit.py) peut être rejoué seul avec `./scripts/reader.sh scripts/pilot_audit.py runs/pilot-01`. Il vérifie les empreintes et recalcule les scores depuis les vecteurs et les sorties. Les temps du tableau sont ceux du premier passage. La [seconde exécution](runs/pilot-02/audit.json) a reproduit à l’identique les 54 fichiers PNG, TXT et TSV, les six matrices de vecteurs, les classements et les 36 générations hors chronométrage. Le [journal de comparaison](runs/pilot-repeat.log) consigne cette vérification.

[Audit détaillé](runs/pilot-01/audit.json) · [Classements E5](runs/pilot-01/text/search.json) · [Classements VisRAG-Ret](runs/pilot-01/vis/search.json) · [Paramètres Qwen](runs/pilot-01/reader.json) · [Empreintes des entrées](runs/pilot-01/input.sha256) · [Empreintes du code](runs/pilot-01/code.sha256)

Codex a recherché les documents, sélectionné les pages, rédigé et vérifié les questions, écrit les scripts, exécuté le pilote local et analysé les sorties. Les annotations et l’interprétation des erreurs restent à relire par l’équipe.
