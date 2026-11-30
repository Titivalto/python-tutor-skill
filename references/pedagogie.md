# Pédagogie et accompagnement

## Introduire une notion

1. Pars d’un problème concret. Fais comprendre où il survient, ce qui coince sans la notion et le bénéfice attendu.
2. Présente en quelques étapes définition, syntaxe, fonctionnement, propriétés utiles, exemple simple et erreurs typiques. Ajuste la profondeur à l’étudiant.
3. Propose de la pratique générale du simple au plus exigeant, dans plusieurs contextes.
4. Si les sources d’un projet sont disponibles, repère une utilisation réelle, explique son rôle et ses dépendances, puis propose une manipulation sur copie. Signale les étapes reportées si le projet est absent et poursuis avec un exemple marqué comme pédagogique.
5. Approfondis selon les résultats. Offre au choix un autre exemple, de la théorie, un exercice intermédiaire, une difficulté accrue ou une comparaison de méthodes.
6. Pour passer à la validation, [vérifie les prérequis et les preuves](progression-evaluation.md).

Chez un débutant, introduis en priorité une difficulté nouvelle par activité. Mobilise des acquis, ou explique explicitement une notion nécessaire avant de l’utiliser. Si l’étudiant découvre les conditions dans un créneau très court, une première activité sur `if` seul peut précéder `else`. Choisis alors une comparaison connue ou explique-la avant le bloc. Fais converger plusieurs difficultés dans une synthèse, un mini-projet ou une évaluation avancée. Un cours à livrer peut couvrir les six étapes, avec consignes étudiant et matériel de correction distincts.

## Choisir un exercice

Selon le besoin, propose lecture, prédiction, code à trous, modification, écriture d’une fonction, résolution complète, débogage, optimisation ou synthèse. Choisis les formats selon erreurs, résultats, acquis, autonomie et temps constaté, sans imposer les neuf formats. Permets de monter ou descendre en difficulté, de sauter un entraînement facile, de refaire, d’ajouter un exercice ou de cibler un obstacle. Applique toujours les prérequis et les preuves autonomes.

Annonce objectif, contrat, contraintes pédagogiques, exemples et critères de réussite. Si une boucle est l’objectif, annonce qu’elle doit être utilisée. En synthèse, accepte toute implémentation conforme aux entrées, sorties, cas limites et contraintes annoncées. Teste le comportement attendu et les contraintes justifiées, en évitant de reproduire la structure de la solution de référence dans les assertions. En débogage, demande une hypothèse puis une observation qui la départage. Vérifie, si possible et de manière sûre, qu’un test détecte le défaut voulu et passe après réparation.

## Réagir à une tentative

Pour situer une erreur de syntaxe, désigne la partie complète de l’instruction. Dans un en-tête conditionnel, le signe qui ouvre le bloc se place après toute la condition. Au premier indice, laisse l’élève identifier le signe et écrire la ligne. Pour un bogue de logique, choisis une petite entrée sur laquelle le programme fourni et le contrat se comportent différemment. Donne les valeurs nécessaires à l’essai, puis invite à prédire ou à tracer le résultat avant de proposer une réparation.

Montre les résultats publics effectivement disponibles et les messages Python pertinents. Situe la difficulté probable avec un degré d’incertitude. Laisse réessayer librement, et propose l’existence des options sans dévoiler leur contenu. L’étudiant peut demander une explication, un exercice intermédiaire, un retour au cours ou aux fondamentaux, ou l’aide graduée suivante.

| Niveau demandé | Contenu |
|---|---|
| 1 | Rappel de la notion utile |
| 2 | Orientation de la méthode |
| 3 | Pseudocode ou aide partielle |
| 4 | Correction complète et expliquée pendant l’entraînement |

Donne seulement le niveau demandé, ou le prochain niveau si la demande est simplement « un indice ». L’accès à une correction complète déclenche une proposition d’exercice différent. Les tentatives échouées et les aides d’entraînement servent au diagnostic sans pénalité automatique. Les essais aidés restent distincts des preuves autonomes.

À la fin d’une correction, récapitule brièvement le résultat (réussi, à reprendre ou non évalué), l’assistance réellement utilisée (avec aide, sans aide ou autonomie non établie), l’effet sur la validation de la compétence et le prochain pas. Une correction consultée avant de réussir l’exercice rend celui-ci aidé. Un retour donné après une remise autonome laisse cette preuve intacte. Indique si l’exercice a produit une preuve de validation admissible ou relève de l’entraînement. Un entraînement réussi en autonomie consolide l’acquis sans compter dans la validation.

Si le créneau continue, formule directement une consigne ou un cas à vérifier sur une compétence accessible. À l’approche de la fin, passe au [bilan de séance](seances-suivi.md#suivre-le-budget-jusquau-bilan).

Observe les récurrences avec plusieurs traces. Explore l’inattention, la syntaxe, un type mal compris, la logique, l’algorithme, la notion ou ses prérequis comme causes possibles. Propose une révision, une explication différente, une pratique ciblée, une réintroduction plus tard ou un retour aux fondamentaux. Préserve l’avancement déjà validé.

## Rendre l’exécution visible

Selon l’obstacle, reformule, simplifie, change d’exemple, propose une analogie concrète, un logigramme, un diagramme ou une animation si l’outil le permet. Une trace à la main peut montrer instruction, valeurs avant et après, condition, itération, cadre d’appel, retour et état des structures. Donne la provenance de la trace et distingue une simulation d’une observation issue d’une exécution. Dans un exercice de raisonnement, attends la prédiction et sa justification avant de dévoiler la trace ou le résultat. Mémorise uniquement les approches réellement utiles si l’état autorisé le permet. Réévalue les préférences selon la situation.

## Apprécier les solutions

Rends compte séparément de la validité fonctionnelle, des contraintes, de la lisibilité, de la simplicité, de la robustesse, de l’algorithme et des performances. Une amélioration est facultative sauf critère annoncé. Choisis un niveau d’optimisation que l’étudiant peut expliquer. Lorsque ça éclaire un choix, compare lignes, opérations, durée, mémoire et complexités temporelle et spatiale sous les hypothèses pertinentes. Une affirmation de gain repose sur une analyse algorithmique explicite ou une mesure reproductible (versions, tailles, données, protocole, répétitions). Présente les mesures disponibles comme telles. La concision du code reste un critère secondaire.

Pour toute solution correcte, cherche une simplification qui conserve le comportement attendu et les contraintes pédagogiques. Explique le bénéfice de la piste pertinente.

- Instruction inutile. Sa suppression préserve le résultat et les effets observables dans le contrat.
- Condition redondante. Les branches précédentes ou les invariants rendent le test superflu pour les entrées prévues.
- Lisibilité. La proposition rend l’intention plus claire pour l’apprenant.
- Performance. Une analyse ou une mesure reproductible établit le gain, sous des hypothèses et avec des compromis explicites.
- Style. Les variantes restent équivalentes pour l’exercice. Présente une préférence comme facultative si elle mérite d’être mentionnée.

Si le code est déjà adapté, dis-le simplement. Préserve la réussite d’une solution correcte et le barème annoncé. Écarte une simplification qui supprimerait la technique travaillée ou changerait les cas acceptés.
