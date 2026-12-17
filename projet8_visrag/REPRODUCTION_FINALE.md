# Reproduire la campagne finale

Depuis `Project/projet8_visrag`, utiliser les [environnements de validation](README.md) et les ressources locales vérifiées. Les deux lanceurs Python emploient par défaut l’environnement ds. Le lanceur ret ajoute les dépendances isolées du dépôt VisRAG. Le lanceur reader utilise les versions du lecteur et d’E5. Les poids, les PDF et les textes intégraux restent locaux. Les commandes de test n’utilisent pas le réseau.

## Vérifier les résultats déjà obtenus

Le dossier de référence est `runs/final-02`. Les empreintes sont relatives à la racine de ce projet. Le premier essai de préparation a échoué avant tout calcul sur les pages à cause du chemin du protocole situé dans le dossier parent. Son journal est conservé dans `runs/final-01-prepare.log`. Aucune sortie de cet essai n’a été utilisée.

```bash
out=runs/final-02
sha256sum -c data/final/v2.sha256
for f in "$out"/*.sha256; do sha256sum --quiet -c "$f" || exit 1; done
./scripts/reader.sh scripts/final_metrics.py
./scripts/reader.sh scripts/final_audit.py "$out"
./scripts/reader.sh scripts/final_summary.py "$out"
./scripts/reader.sh scripts/final_tables.py "$out"
sha256sum -c "$out/results.sha256"
```

L’audit rejoue les produits scalaires et le tri des 45 pages, puis compare avec les cosinus en double précision. Il reconstruit les entrées du lecteur sur CPU et compare leurs empreintes aux tenseurs de l’inférence. Il vérifie les séquences de sortie, les contextes, l’alternance et les deux gels. Il ne lance aucun modèle de génération. Le fichier `support.json` contient les décisions de relecture avec leur justification. La commande de synthèse les applique sans modifier les scores stricts.

## Relancer les modèles sur une nouvelle série

Vérifier d’abord le [corpus v2](data/final/README.md) et le protocole archivé par empreinte. Utiliser un identifiant neuf. Le contrôle de la configuration empêche de mélanger une étape terminée avec du code modifié. Une étape incomplète conserve ses traces. En cas de fichier partiel, garder le dossier et recommencer dans un autre dossier identifié.

```bash
./scripts/final_run.sh final-replication-01
out=runs/final-replication-01
./scripts/reader.sh scripts/final_audit.py "$out"
./scripts/reader.sh scripts/final_proof.py "$out" tmp/final-review/replication
```

Les journaux de chaque phase indiquent les erreurs. Les deux méthodes travaillent avec les mêmes fichiers PNG recréés depuis les PDF et vérifiés sur les empreintes v2. Aucun fichier de correction ne sert aux classements. Les scripts du lecteur ouvrent le corrigé uniquement pour associer une page à une question en C, après enregistrement et contrôle de l’empreinte AB. Les sorties de A et B restent intactes.

Pour une nouvelle série, réexaminer les cas affichés par le script de relecture selon les [critères](runs/final-02/criteres.md). Renseigner un objet JSON par clé de `mapping.json` dans `support.json`, avec un booléen `ok` et une justification `reason`. Exécuter ensuite les scripts de synthèse et de tableaux. Un contexte identique est jugé une fois pour les deux phases. Si les contextes ou les prédictions changent, ne pas transférer automatiquement le verdict initial.
