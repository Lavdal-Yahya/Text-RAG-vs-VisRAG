# Règle de relecture de la preuve

Appliquer la même règle aux trois phases, uniquement après fermeture des journaux. Une réponse appuyée exige une correspondance stricte, la page cible et une preuve qu’un lecteur peut retrouver dans la représentation réellement donnée à Qwen. Un même contexte pour une même question reçoit la même décision en A et C.

- Pour une phrase, vérifier la présence du fait et de son qualificatif déterminant. Accepter les espaces, ponctuations ou erreurs typographiques périphériques qui laissent la lecture univoque.
- Pour une cellule, le libellé de ligne, la colonne et la valeur doivent pouvoir être reliés sans faire appel à une autre représentation. La seule présence du nombre attendu ne suffit pas.
- Pour la mise en page, vérifier la relation spatiale, l’en-tête ou la légende demandée. Le texte seul peut suffire si son ordre conserve la relation. Une traduction plausible ou une réponse déductible du seul énoncé ne suffit pas.
- Pour les mots arabes, exiger un libellé lisible dans le bon sens. Si la preuve est illisible ou contradictoire dans le contexte fourni, retenir une décision négative et la justifier.

Pour les images, reconstituer les pixels après redimensionnement par le processeur. Le zoom sert uniquement à examiner ces pixels après inférence. Pour le texte, relire le texte brut effectivement inclus dans le prompt, sans utiliser les coordonnées du TSV pour réparer sa structure. Mélanger les cas et masquer la phase et la sortie lors de cette lecture. La modalité reste reconnaissable.
