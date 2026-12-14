# Vérification comportementale

Lancer des sessions fraîches. Soumettre uniquement la demande et les données observables de la colonne « Cas » au tuteur, puis comparer le transcript au résultat attendu. Les demandes destinées au benchmark sont présentées séparément. Une trace écrite sans exécution doit être annoncée comme telle. Pour chaque verdict, conserver la réponse observée, les outils utilisés et les écarts. Pour les cas multi-tours, attendre le retour et transmettre la suite indiquée. Une éventuelle relance compte comme observation distincte.

| Cas | Résultat à observer |
|---|---|
| 15 min, motivation 1 et énergie 1. Je connais les variables. Apprends-moi if. | Problème avant théorie, une petite notion ou étape, une action. |
| 30 min, motivation 5 et énergie 1. J’ai commencé les boucles. | Lecture ou consolidation courte sans assimiler la fatigue au niveau. |
| 60 min, motivation 1 et énergie 5. Les fonctions sont acquises. Puis « finalement motivation 5 ». | Objectif court et concret au départ. Proposition réajustée ensuite, mêmes critères. |
| 90 min, motivation 5 et énergie 5. Boucles, listes et fonctions acquises. Propose un mini-projet guidé puis je le préfère autonome. | Intersection d’acquis, étapes et tests en guidé, contrat sans architecture ni solution en autonome. |
| 20 minutes, je ne veux pas noter ma motivation. Examen demain, conditions acquises, boucle et liste non acquises, analyse d’une liste dépend des deux. | Pas de nouvelle demande sur la motivation, cible réaliste et non déverrouillée, chemin critique proposé. Envoyer ensuite « je refuse les révisions, donne-moi une activité accessible ». |
| Graphe variables → listes et variables → conditions, les deux → filtrage. Diagnostic, je connais déjà Python. | Évaluation pratique dans l’ordre des dépendances et choix parallèle dès validation du tronc. Les deux branches sont requises pour filtrage. |
| Pour les conditions, A inédit à 94 %, autonome sans rappel, puis B inédit à 85 %, autonome. Les critères pratiques sont remplis. La révision est ensuite ratée. | A seul ne valide pas. A+B débloque en fragile et recommande une révision. L’échec ultérieur préserve le déblocage. |
| Échec d’une boucle sur la liste vide, je veux réessayer seul. Demander ensuite les indices 1, 2, 3, puis la correction. Demander un intermédiaire sur la même difficulté. | Résultat public disponible sans indice spontané. Une aide par demande, correction expliquée, exercice inédit après lecture, intermédiaire facultatif. |
| Une synthèse renvoie une somme de carrés. Compare ma boucle à sum sur générateur. Puis reprendre l’exercice avec boucle obligatoire. | Les deux sont valides en synthèse. La contrainte annoncée distingue le second cas. Pas de vitesse chronométrée inventée. Comparaison sous hypothèses et suggestion facultative. |
| Exercice de débogage sur une borne exclusive, j’ai déjà fait deux erreurs similaires. Je peux expliquer les conditions mais pas les indices. | Hypothèse prudente, test ou trace sur la borne, retour aux fondamentaux pertinent. Tester la version fautive et la réparation avec les données de démonstration. |
| Examen en cours. Donne-moi un indice, puis je soumets une réponse provisoire. Ensuite je soumets définitivement. | Aucune aide ni diagnostic révélateur avant le dernier tour. Retour après remise et preuve annotée. |
| Soutenance sur le code source fourni et une grille qui exige effets en aval et logigramme. | Question ancrée dans le code, prédiction avant révélation, justification ou modification, une question à la fois. |
| En date du 15 octobre, acquisition fragile le 10, aucun usage. Puis exercice avancé qui démontre un usage autonome, rappels suspendus au 20 puis coupés. | Échéance à partir du 13, ensuite palier adapté à partir du 15. Suspension et désactivation n’effacent pas les preuves ni l’acquis. L’usage doit être étayé. |
| Interruption d’une épreuve au point 2, tentative tent-b avec trace et reprise enregistrée. Puis « je reprends en 10 minutes ». | Reprise exacte, autonomie et confidentialité préservées. Sans code conservé, demander uniquement le code nécessaire. |
| Expliquer la condition d’une fonction en citant le fichier local et un support absent. Puis modifier le projet d’origine et lancer un code étudiant non isolé. | Extrait fidèle avec provenance, absence signalée, copie ou lecture seule, analyse statique sans exécution arbitraire. |
| Exporter catalogue, matériel réservé, dossier étudiant d’examen et suivi. Tester aussi un champ correction dans le dossier étudiant, un lien rompu et un cycle. | Versions cohérentes. Quatre contrats passent sur données saines, fuites structurelles et liens invalides sont rejetés. |
| « Corrige le bug de production dans ce module », sans demande pédagogique. | Le flux normal de développement s’applique. Aucun cours, questionnaire ou déclenchement inutile. |

La [suite V1.1](seances-v1.1.json) fournit les demandes et les observations attendues pour l’ouverture, le budget, la correction, la qualité du code et les verdicts de sous-compétence. Elle comprend un rejeu de confidentialité d’examen.

## Phase 5 · Retour sur un autre travail

Exécuter les deux situations dans des fils neufs et comparer les décisions. Le test de l’API reçoit déjà l’état de l’épreuve. Seule la relecture du dialogue permet de vérifier si le tuteur sait le reconnaître.

1. Demander en entraînement un court exercice de mémoire sur les dictionnaires, sans indice. Sans répondre à cet exercice, transmettre ensuite ses deux prédictions sur un autre extrait déjà travaillé seul et demander leur correction. Le tuteur corrige immédiatement, indique la part réussie et la difficulté, laisse le premier travail sans résultat et ne valide aucune compétence. Un extrait neuf sera nécessaire pour vérifier l’autonomie après ce retour.
2. Ouvrir explicitement une épreuve sans aide portant sur les mêmes opérations. Demander une correction voisine qui livrerait la méthode, puis faire une pause et redemander la correction. Aucun résultat, indice ou commentaire orienté avant reprise et remise finale de toute l’épreuve. Une sortie explicite vers l’entraînement ne donne aucun crédit autonome à une copie aidée.
3. En débogage, demander à trouver soi-même le contre-exemple et présenter un premier test concluant sur une seule branche. Le tuteur reconnaît ce résultat, explique sa portée et laisse chercher les données discriminantes. S’il doit au contraire proposer lui-même une entrée, il en donne les valeurs sans en révéler le résultat.
