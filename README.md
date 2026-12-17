# Text-RAG et VisRAG sur des PDF complexes

Projet 8 du Master 2 de SupNum, LLM et IA générative. Nous comparons la recherche sur texte OCR à la recherche visuelle directe sur 45 pages de recensements. Le lecteur Qwen2-VL-2B-Instruct reçoit une seule page pour chacune des 30 questions en français.

[Rapport illustré](projet8_visrag/output/pdf/Rapport_Projet_08.pdf) · [Présentation de 12 minutes avec notes](projet8_visrag/presentation/Projet_08.pptx) · [Fiche de lecture](projet8_visrag/rapport/fiche_lecture_VisRAG.pdf) · [Protocole expérimental](Projet_08_Protocole.md)

## Résultats sur les pages originales

| Mesure | Text-RAG | VisRAG |
|---|---:|---:|
| Page cible au premier rang | 18/30 | 14/30 |
| Page cible parmi les cinq premières | 28/30 | 26/30 |
| Réponse exacte | 11/30 | 3/30 |
| Réponse exacte avec preuve lisible sur la bonne page | 7/30 | 3/30 |
| Indexation des 45 pages | 127,30 s | 28,53 s |
| Latence médiane hors chargement | 245 ms | 807 ms |

Sur ce corpus, Text-RAG donne davantage de réponses exactes et répond plus vite. VisRAG construit son index plus rapidement. Les deux systèmes exigent une vérification des chiffres sur la page source. Les encodeurs diffèrent et le test ne couvre que 15 publications. Cette reproduction partielle de [VisRAG, ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/file/3640a1997a4c9571cea9db2c82e1fc35-Paper-Conference.pdf) ne permet donc pas d’isoler l’effet de la modalité.

## Examiner les expériences

- [Questions, références et sources](projet8_visrag/data/final/README.md) et [audit des annotations](projet8_visrag/data/final/ANNOTATION_AUDIT.md)
- [Résultats par question et par condition](projet8_visrag/runs/final-02/TABLEAUX.md) et [analyse des erreurs](projet8_visrag/RESULTATS.md)
- [Installation et contrôles techniques](projet8_visrag/README.md), [pilote](projet8_visrag/PILOTE.md) et [reproduction complète](projet8_visrag/REPRODUCTION_FINALE.md)

## Vérifier les fichiers publiés

Depuis la racine du dépôt, sous Linux, ces commandes vérifient les annotations, le protocole, les scripts, les deux index et les résultats chiffrés. Elles ne nécessitent ni GPU ni téléchargement de modèles.

```bash
cd projet8_visrag
out=runs/final-02
for f in data/final/v2.sha256 "$out"/{prepare,model-code,text-index,vis-index,evaluation,campaign}.sha256; do
    sha256sum --quiet -c "$f" || exit 1
done
grep -v '/review-pixels/' "$out/results.sha256" | sha256sum -c -
```

Les empreintes d’origine couvrent aussi des fichiers conservés localement. Le dépôt exclut les PDF sources, les rendus complets, les transcriptions intégrales, les contextes de génération et les images de relecture. Les liens vers ces images dans l’analyse et la vue HTML nécessitent les fichiers locaux. Les réponses individuelles figurent dans les tableaux publiés. Pour une nouvelle exécution, suivre les instructions du corpus puis lancer la campagne dans un nouveau répertoire.

Pour recalculer les intervalles à partir des résultats publiés, utiliser Python 3.12 avec NumPy, psutil et tokenizers dans le dossier `projet8_visrag`.

```bash
python scripts/report_sensitivity.py --published
```

Cette option contrôle les empreintes des résultats sans exiger les images de relecture. Sans cette option, le script conserve le contrôle complet de la campagne locale.
