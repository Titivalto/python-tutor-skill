# Exporter des ressources

Utilise cette référence pour une demande d’export suivant les contrats Python Tutor. Pour un JSON ad hoc, respecte d’abord le format demandé. Les contrats `2.2.0` et `3.0.0` distinguent sujet public, relevé et registre indépendant. Le second lie aussi les [capacités évaluées](../docs/fondations.md). Les [modèles](../assets/templates/) illustrent les cinq enveloppes. Les journaux 2.0.0 et 2.1.0 permettent de relire des notes historiques. Un déblocage exige des pièces d’ouverture vérifiables.

| Enveloppe | Audience et contrat |
|---|---|
| Catalogue | Conception. [Compétences, exercices, barèmes publics et projets](../assets/schemas/catalogue.schema.json). Conserver le catalogue côté enseignant pendant une épreuve. |
| Examen | Vue étudiante limitée à l’évaluation et aux exercices autorisés. Même schéma que le catalogue, branche `examen`. |
| Privé | [Indices, corrections, alternatives, tests privés et critères réservés](../assets/schemas/prive.schema.json). |
| Ouvertures | [Registre du responsable de l’épreuve](../assets/schemas/ouvertures.schema.json). Conserver le reçu établi avant les copies sous le contrôle de l’émetteur. |
| Suivi | [Journal pseudonymisé, remises, preuves, révisions et consentement](../assets/schemas/suivi.schema.json). |

Garde les identifiants stables. Incrémente la version d’un exercice quand son contenu, son barème ou ses tests changent. Conserve le catalogue de la version correspondante avec l’historique. Une preuve documentée lie le passage, l’exercice, son empreinte, les objectifs, la remise et l’ordre des événements. Pour un score rapporté sans pièces suffisantes, utilise `insuffisante` et `score_declare`. L’attestation de nouveauté et la différence réelle de contexte relèvent du correcteur.

Avant diffusion, construis explicitement la projection étudiante et contrôle les octets sérialisés avec `scripts/verifier_liens.py` et les options `--examen`, `--prive`, `--diffusion`. Le script vérifie les schémas et compare le texte aux éléments privés connus. Retire aussi les indices de premier niveau du sujet remis à l’élève. Relis les champs libres pour les reformulations révélatrices, les extraits étudiants et les identifiants. Limite chaque distribution à son audience. Une plateforme doit appliquer ses propres autorisations, sa gestion de la remise et son isolation d’exécution.

Pour un profil portable ou un import, suis les [fondations](fondations.md). Les [contrats, commandes et règles de migration](../docs/schemas.md) précisent le score pondéré de l’épreuve, le score minimal de maîtrise, les dates et les limites des contrôles.

La règle normative figure dans `evaluation.regle_validation`. La vue élève reproduit cette règle et la liste ordonnée des tâches. Le résultat cite l’empreinte du reçu du même passage. Transmets le registre d’origine au vérificateur avec `--ouvertures` pour décider d’un déblocage. Range les indications générales de notation dans `evaluation.criteres`, où l’enseignant peut aussi les consulter. Réserve `criteres_prives` aux indications de correction confidentielles. Une indication classée privée doit être retirée des champs étudiants, y compris d’un barème public qui la répète.
