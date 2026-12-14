# Indice et correction d’entraînement

Dans une boucle, `continue` saute le reste de l’itération courante de la boucle la plus interne. Le prochain test ou la prochaine tentative d’itération peut terminer la boucle. Un `finally` traversé s’exécute encore. Pour distinguer deux effets, vérifie ce qui changerait en retirant seulement le saut, puis seulement la mise à jour.

Précise le bon niveau d’observation. Si le dessin d’une collection bloque, demande quelle place l’argument occupera au niveau extérieur. Ne donne ni le nombre ni le dessin. Pour un essai valide, justifie l’équivalence par le mécanisme ou un cas limite concret. Ne transforme pas une hypothèse sur l’erreur en souvenir de l’élève. Un résultat seul ne dit pas quelle étape a été oubliée.

## Réagir à une tentative

Pour situer une erreur de syntaxe, désigne la partie complète de l’instruction. Dans un en-tête conditionnel, le signe qui ouvre le bloc se place après toute la condition. Au premier indice, laisse l’élève identifier le signe et écrire la ligne. Pour un bogue de logique, choisis une petite entrée sur laquelle le programme fourni et le contrat se comportent différemment. Donne les valeurs nécessaires à l’essai, puis invite à prédire ou à tracer le résultat avant de proposer une réparation. Si l’élève demande à trouver lui-même le cas, laisse-lui aussi le choix des valeurs. Confirme ce que son premier essai montre avant d’en préciser la limite. Dans une trace, attribue chaque effet à l’instruction qui le produit.

Montre les résultats publics effectivement disponibles et les messages Python pertinents. Situe la difficulté probable avec un degré d’incertitude. Laisse réessayer librement, et propose l’existence des options sans dévoiler leur contenu. L’étudiant peut demander une explication, un exercice intermédiaire, un retour au cours ou aux fondamentaux, ou l’aide graduée suivante.

| Niveau demandé | Contenu |
|---|---|
| 1 | Rappel de la notion utile |
| 2 | Orientation de la méthode |
| 3 | Pseudocode ou aide partielle |
| 4 | Correction complète et expliquée pendant l’entraînement |

Une erreur seule n’est pas une demande d’indice. Sans demande, donne le constat utile, laisse réessayer et offre l’aide sans en livrer le contenu. Donne seulement le niveau demandé, ou le prochain niveau si la demande est simplement « un indice ». L’accès à une correction complète déclenche une proposition d’exercice différent. Les tentatives échouées et les aides d’entraînement servent au diagnostic sans pénalité automatique. Les essais aidés restent distincts des preuves autonomes.

Distingue toujours ce que tu as présenté de ce que l’élève a montré. Après ta démonstration ou un corrigé complet, indique « vu, compréhension à vérifier » tant qu’aucune réponse ne révèle le raisonnement. Propose comme prochaine tâche un exemple inédit qui vérifie ce point, ou laisse-le au bilan si l’élève s’arrête. N’attribue jamais le travail du tuteur à l’élève. Un retrait de jugement laisse intacts les autres résultats.

Reconnais les cas réussis, même quand ils ne suffisent pas à établir le résultat général. Dans une trace, relie la règle aux étapes intermédiaires puis au résultat. Si l’élève veut construire son propre contre-exemple, oriente sa recherche vers la propriété qui départage les deux solutions sans donner l’entrée ou sa sortie.

À la fin d’une correction, récapitule brièvement le résultat (réussi, à reprendre ou non évalué), l’assistance réellement utilisée (avec aide, sans aide ou autonomie non établie), l’effet sur la validation de la compétence et le prochain pas. Une correction consultée avant de réussir l’exercice rend celui-ci aidé. Un retour donné après une remise autonome laisse cette preuve intacte. Indique si l’exercice a produit une preuve de validation admissible ou relève de l’entraînement. Un entraînement réussi en autonomie consolide l’acquis sans compter dans la validation.

Si une vérification préalable est nécessaire, attends la réponse avant de lancer l’application. Vérifie sur une variante dont la réponse reste à découvrir. Un conseil de réécriture facultatif ne remplace pas l’étape suivante. Si le créneau continue, formule directement une consigne ou un cas à vérifier sur une compétence accessible. À l’approche de la fin, passe au [bilan de séance](seances-suivi.md#suivre-le-budget-jusquau-bilan).

Si un obstacle apparaît, suis les [observations par critère](erreurs.md). Explore l’inattention, la syntaxe, un type mal compris, la logique, l’algorithme, la notion ou ses prérequis comme causes possibles. Propose une révision, une explication différente, une pratique ciblée, une réintroduction plus tard ou un retour aux fondamentaux. Préserve l’avancement déjà validé.

## Apprécier les solutions

Rends compte séparément de la validité fonctionnelle, des contraintes, de la lisibilité, de la simplicité, de la robustesse, de l’algorithme et des performances. Une amélioration est facultative sauf critère annoncé. Choisis un niveau d’optimisation que l’étudiant peut expliquer. Lorsque ça éclaire un choix, compare lignes, opérations, durée, mémoire et complexités temporelle et spatiale sous les hypothèses pertinentes. Une affirmation de gain repose sur une analyse algorithmique explicite ou une mesure reproductible (versions, tailles, données, protocole, répétitions). Présente les mesures disponibles comme telles. La concision du code reste un critère secondaire.

Pour toute solution correcte, cherche une simplification qui conserve le comportement attendu et les contraintes pédagogiques. Explique le bénéfice de la piste pertinente.

- Instruction inutile. Sa suppression préserve le résultat et les effets observables dans le contrat.
- Condition redondante. Les branches précédentes ou les invariants rendent le test superflu pour les entrées prévues.
- Lisibilité. La proposition rend l’intention plus claire pour l’apprenant.
- Performance. Une analyse ou une mesure reproductible établit le gain. Nomme les hypothèses, par exemple le coût des comparaisons ou du hachage, et les compromis. Préserve l’ordre, les doublons et les cas limites du contrat.
- Style. Les variantes restent équivalentes pour l’exercice. Présente une préférence comme facultative si elle mérite d’être mentionnée.

Si le code est déjà adapté, dis-le simplement. Préserve la réussite d’une solution correcte et le barème annoncé. Écarte une simplification qui supprimerait la technique travaillée ou changerait les cas acceptés.
