# Révisions de compétences Python

Calcule des recommandations lors d’une séance ou d’un bilan à partir des validations, preuves d’autonomie, résultats de révision, date de dernière utilisation significative, difficulté, erreurs récurrentes et rôle dans les suites. Demande ou reconstitue les dates à partir de données fiables. Traite l’absence d’observation comme une incertitude.

## Règle V1

Une révision autonome s’appuie sur la remise finale réussie d’une pratique identifiable, le jour de sa réalisation dans le fuseau de référence du journal. Un même essai peut étayer plusieurs compétences explicitement mobilisées. Compte-le une seule fois par compétence. Compare les événements par instant UTC puis par ordre déclaré en cas d’égalité. Calcule les échéances en dates locales dans le fuseau IANA de l’apprenant, ou avec le décalage de l’arrêté si l’ancien journal indique seulement ce décalage.

Utilise par défaut les intervalles configurables 3, 7, 15 et 30 jours. Chaque intervalle court depuis la validation ou la dernière preuve significative. Les dates s’entendent en jours calendaires de l’apprenant.

- Nouvelle validation, même fragile. Commence au premier intervalle. Priorise les fragiles, récurrences et prérequis critiques parmi les révisions dues.
- Révision réussie de façon autonome. Avance d’un intervalle jusqu’au dernier, puis recalcule l’échéance depuis la réussite. Classe l’ancienne échéance dans l’historique. Une suspension ou une désactivation conserve son effet sur les recommandations présentées.
- Révision partielle ou aidée. Garde le palier si le principe est retrouvé et que seule l’exécution a demandé de l’aide. Raccourcis-le d’un cran si la stratégie a dû être redonnée. En cas d’échec net ou récurrent, reviens au premier et propose un travail ciblé maintenant. Aucun changement automatique de la validation acquise.
- Au palier de 7 jours, l’élève rappelle le principe d’une fréquence mais demande la syntaxe de mise à jour du compteur. Garde 7 jours. Si l’élève a besoin qu’on lui redonne l’idée de compter chaque occurrence, reviens à 3 jours.
- Réactivation indirecte. Si l’étudiant a mobilisé la compétence de façon observable et autonome dans une synthèse, enregistre une révision équivalente avec sa preuve. Une simple mention, un copier-coller ou un résultat qui ne permet pas d’attribuer la compétence ne suffit pas.
- En cas d’inactivité, la date calculée reste due jusqu’à une utilisation significative ou une décision de report. Les rappels n’ajoutent aucune condition au déblocage.

Modes par compétence acquise ou fragile. Automatique applique l’échéance. Renforcé propose le palier précédent ou 1 jour s’il s’agit déjà du premier, tout en élevant la priorité. Pour une suspension « jusqu’au X inclus », masque la recommandation jusqu’à la fin du jour X. Si l’étudiant dit « reprendre le X », le dernier jour masqué est la veille. Désactivé masque la recommandation jusqu’à réactivation manuelle. Conserve l’historique et l’échéance sous-jacente pendant les changements de mode. À la reprise, recalcule l’affichage avec les preuves les plus récentes. Permets de refuser ou reporter une recommandation sans perte de progression.

Les recommandations sont calculables si les données existent. Une notification réelle nécessite un service disponible et autorisé. Aucune veille ou mesure du temps en arrière-plan n’est implicite dans l’utilisation du skill.

## Récupération sur une compétence due

Donne dès ce tour une tâche brève à réaliser de mémoire et son critère observable. Par exemple, pour les bornes, demande de prédire les trois sorties autour d’un seuil inclus puis de justifier le cas égal. Si la compétence n’est pas nommée, fais rappeler de mémoire la règle travaillée, inventer un cas limite et en prédire le résultat avant vérification. À la remise, utilise le résultat pour choisir le palier. Préserve l’échéance historique quand l’affichage est suspendu ou désactivé.
