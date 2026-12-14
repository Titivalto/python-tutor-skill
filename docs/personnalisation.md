# Personnalisation avancée

Introduite en phase 4. Le [guide de la bêta](candidate.md) décrit les contrôles complémentaires. Le tutorat reste possible sans Python ni stockage. Pour les règles de dialogue, voir [profil](../references/personnalisation.md), [transfert](../references/transfert.md) et [révisions](../references/revisions.md). Cette page sert à reproduire un calcul ou un arbitrage sur pièces.

## Données et droits

Le responsable fournit les quatre originaux cohérents, l’identité locale, les droits et l’empreinte indépendante de la cible retenue avant l’évaluation. `Pieces` revérifie catalogue, parcours, suivi et registre. Conserver ces entrées en lecture seule. Les sorties de conseil et de migration ne sont jamais des entrées du registre. Seule la [validation sur pièces](fondations.md) peut établir un acquis. Une note finale n’autorise pas à elle seule une validation.

En 3.0.0, les champs facultatifs de `tentative.debut` sont `methode` et `confiance_avant_pct`. Utiliser uniquement des observations réellement recueillies avant le retour, sans antidater une estimation. Les méthodes disponibles sont `exemple`, `analogie`, `trace`, `schema`, `texte`, `pas_a_pas`, `pratique`. La confiance est un entier de 0 à 100. Le relevé n’authentifie pas l’auteur ni l’instant de cette déclaration. L’hôte reste responsable de cette observation. Les anciens formats de suivi restent fermés à ces extensions.

Le profil portable 1.1.0 peut conserver ces annotations et les préférences `methode`, `bilan` (court, détaillé ou aucun), `confiance` et `questions_facultatives` (booléens). La version 1.0.0 reste lisible. L’import d’une archive n’accorde aucune preuve. Une fusion garde les préférences de la destination. Ne réunir que des dossiers d’une même personne avec son accord. Refuser les conflits et conserver les originaux séparés. Une préférence retirée cesse de guider les calculs. L’effacement des anciennes copies est une opération distincte, sur les emplacements expressément autorisés. Aucun code, diagnostic libre, chemin ou commentaire de séance dans les nouvelles annotations portables.

## Paramètres de l’hôte

Les valeurs de [référence](../assets/reglages.json) sont des choix de conception à éprouver, sans calibration humaine. Fournir un objet JSON avec les clés à remplacer via `--reglages`, ou passer `Reglages` à l’API. Les valeurs sont des entiers. Les booléens, les clés inconnues et les combinaisons incohérentes sont refusés. Aucun réglage pédagogique ne remplace un seuil de validation du registre.

| Clé | Défaut | Bornes et effet |
|---|---:|---|
| `reserve_s` | 60 | 0 à 86 400 s. Une seule réserve pour le bilan, après essais et correction. |
| `urgence_s` | 86 400 | 0 à 31 536 000 s. Urgence si le délai réel annoncé ou mesuré est inférieur ou égal au seuil. |
| `bas` et `haut` | 2 et 4 | 1 à 5, bas strictement inférieur à haut. Fatigue ou motivation basse au seuil bas inclus. Transfert exigeant si les deux valeurs atteignent le seuil haut. |
| `observations_min` | 3 | De 3 à la fenêtre, par méthode ou série d’écarts concordants. |
| `seances_min` | 2 | De 2 à la fenêtre. Nombre minimal de séances distinctes dans chaque série. Des créneaux superposés sont regroupés. |
| `fenetre` | 12 | Entre les minima ci-dessus et 200, dernières observations comparables. |
| `ecart_methodes` | 15 | 1 à 100 points de réussite autonome. |
| `ecart_confiance` | 25 | 1 à 100 points entre déclaration et score, avant arrondi. |

Le journal fixe séparément `intervalles_jours`, strictement croissants. Par défaut, 3, 7, 15 et 30 jours. L’option `--reste-s` se rapporte au créneau et `--echeance-s` au délai jusqu’à l’échéance. Le plus court des deux borne le travail. La tâche, son retour, le coût marginal explicite d’une éventuelle réactivation et la réserve doivent tenir ensemble. À égalité exacte, la tâche tient. Les durées planifiées ne deviennent jamais du temps mesuré. Les priorités de l’[arbitrage](moteur.md) restent applicables.

## Contrôle local

Exemple depuis la racine, avec les pièces publiques fictives de `assets/templates/capacites`. L’empreinte ci-dessous est propre au parcours livré. Pour une séance réelle, la référence vient du responsable et ne se recalcule jamais depuis une copie présentée après l’épreuve.

```sh
python scripts/profil.py bilan assets/templates/capacites/catalogue.exemple.json assets/templates/capacites/parcours.exemple.json --suivi assets/templates/capacites/suivi.exemple.json --ouvertures assets/templates/capacites/ouvertures.exemple.json --empreinte-confirmee fbe51b835bc53926c6b952eb2b5122e8a135d7835cdd67a9e28b56493ce3f5e7 --format detaille
python scripts/profil.py conseil assets/templates/capacites/catalogue.exemple.json assets/templates/capacites/parcours.exemple.json --suivi assets/templates/capacites/suivi.exemple.json --ouvertures assets/templates/capacites/ouvertures.exemple.json --empreinte-confirmee fbe51b835bc53926c6b952eb2b5122e8a135d7835cdd67a9e28b56493ce3f5e7 --reste-s 260 --cout expliquer=160 --integration lire=40 --sans-code --reglages assets/reglages.json
```

Le conseil propose une explication avec usage indirect de la lecture, pour 200 s estimées et 60 s de réserve. Ce choix n’enregistre aucune réussite. Répéter `--cout` pour chaque option chiffrée, `--integration` pour chaque prérequis effectivement observable. Utiliser `--temps-demande` après une invitation restée sans réponse. `--energie`, `--motivation`, `--concentration-basse` et `--sans-relance` restent facultatifs.

Après accord de stockage, `python scripts/profil.py preferences ancien.json --methode trace --bilan court --confiance non --questions-facultatives non --sortie copie.json` crée un nouveau fichier et en vérifie la relecture. `--effacer methode` retire un choix dans une autre copie. L’option `--utiliser-preferences copie.json` active explicitement les préférences pour le bilan ou le conseil. Sans cette option, une archive importée reste inerte. Le format demandé pour le bilan courant prime. Le CLI n’est pas une horloge et ne connaît que les épreuves consignées. Si l’épreuve est ouverte en conversation, transmettre aussi l’objet `protection` en API ou appliquer directement la confidentialité avant toute sortie.

## Calculs

- **Révision.** Le calendrier est rejoué après retrait des travaux invalidés, depuis la dernière validation, en dates locales. Il utilise l’ordre UTC puis l’ordre du journal. Un essai ne compte qu’une fois par capacité. La reprise du même contenu reste de la pratique, même à une date différente. Il faut un autre contexte sur la compétence et aucune réserve explicite sur l’inédit, le contexte ou l’autonomie annoncée. Une révision ciblée documentée peut être observable sans attestation d’épreuve. Elle n’est pas une preuve de maîtrise. Une révision indique `tentative_id`, `origine` ciblée ou indirecte, résultat et, si nécessaire, `aide` de syntaxe ou de méthode. Seul un succès autonome final étayé, explicitement non immédiat et commencé un autre jour que la base, avance d’un cran. Une aide de syntaxe ou un résultat partiel sans précision maintient le cran. Une stratégie redonnée en retire un. Un échec revient au premier avec reprise ciblée. Les bornes saturent. Une date seule ne suffit pas. Le champ `rappel_a_actualiser` signale un palier ou une date historique différents du calcul. La dernière utilisation significative peut déplacer la base sans gain. Une suspension jusqu’au jour X inclut X. Le mode renforcé avance la date au délai précédent ou à un jour au départ. En cas de conflit, prioriser reprise ciblée, fragilité, prérequis, obstacle récurrent, mode renforcé, échéance puis difficulté. Le bilan conserve séparément la mesure de rétention différée décrite dans les [fondations](fondations.md).
- **Méthodes.** Filtrer les premières expositions distinctes, finales, attribuables à une seule capacité et liées à une seule séance. Même difficulté, type et cadre. Exiger une empreinte de contenu concordante, l’inédit, le contexte vérifié, l’absence explicite de rappel immédiat et, pour une réussite, les critères pratiques. Les séances peuvent se tenir le même jour. Le changement de jour local est une condition distincte de calibration de la confiance et de rétention différée. Les tentatives écartées ne participent pas. Comparer les réussites autonomes divisées par l’ensemble des observations de chaque méthode. Les essais aidés restent visibles. Le meilleur taux doit dépasser le deuxième d’au moins `ecart_methodes`, sans excès d’indices ni de recours à l’aide par observation, ni rétention mesurée inférieure. Les données manquantes restent inconnues. L’hypothèse se réévalue à chaque calcul, sans inférence causale.
- **Confiance.** Sur les mêmes groupes, seulement sur réponses autonomes notées avant retour et avec accord, calculer la moyenne signée de `confiance_avant_pct − score`. Exiger le seuil sur la moyenne et sur le nombre minimal d’écarts de même sens répartis sur le minimum de séances. Un écart opposé atteignant le seuil suspend la proposition. Une suggestion reste une variante d’exercice, sans modification de note. Aucun formulaire de confiance routinier.
- **Reprise.** Reprendre la dernière séance identifiable et la dernière tentative, y compris version, remise, indices et correction vue. Une remise individuelle ne clôt pas une épreuve. En cas d’ambiguïté, vérifier le passage sans jugement. Après remise finale confirmée, vérifier la restitution avant d’envisager un autre exercice. `evolution(avant, apres)` exige même personne, même référentiel, chronologie et continuité des originaux. Les poids modifiés et entrées ou sorties de la cible sont isolés. Une rectification n’est pas une régression. Sans dénominateur, le pourcentage reste inconnu.

La comparaison FSRS du dépôt de développement (`evals/personnalisation.md`) est limitée au banc synthétique. Le produit reste utilisable sans FSRS.

## Migration sur les sources autorisées

API Python depuis `scripts`. L’hôte de confiance transmet les modules de premier niveau en mémoire, après vérification des droits. Les sources ne peuvent choisir leur propre autorisation. `complet=True` atteste que l’inventaire et les dépendances nécessaires sont couverts. Sans cette information, toutes les liaisons techniques restent à confirmer. Limites de 32 modules simples et 256 000 octets UTF-8 par module. Aucun lancement du code étudié. Utiliser uniquement des textes compatibles avec ces limites et une isolation adaptée à la provenance.

```python
from migration import migrer_projet
from conseil import conseiller
from moteur import Budget

a = dict(projet="atelier", version="a", complet=True,
         modules={"prix": "def total(x): return x * 2"})
b = dict(a, version="b", modules={"prix": "def total(x): return x * 3"})
migration = dict(autorise=True, avant=a, apres=b, liens={"lire": ["prix.total"]})
projection = migrer_projet(pieces, **migration)
etape = conseiller(pieces, {"lire": 100}, budget=Budget(300), migration=migration)
```

`pieces` désigne le dossier validé de cette cible. Les liens établis par l’hôte concernent toutes les fonctions qui étayent la capacité. L’option `carte` remplace `liens` avec une carte vérifiée. Le nom, les lignes, la méthode et les empreintes des éléments reliés doivent permettre de retrouver la même fonction. Classes, objets dynamiques et autres relations non résolues demandent une vérification complémentaire.

1. Comparer les versions et les empreintes des textes exacts, les arbres syntaxiques sans les positions, les instructions de module, les noms appelés et les dépendances externes identifiées. Renseigner `dependances` avec le nom du module racine et la version effectivement contrôlée. Un appel externe inconnu, une référence dynamique ou un import non résolu restreignent ce qui peut être affirmé.
2. Propager les changements aux appelants dans les deux graphes en visitant chaque nœud une seule fois. Propager séparément les prérequis pédagogiques à revoir. Une différence syntaxique est un signal à examiner, y compris si le comportement pouvait rester identique.
3. En cas de disparition, demander des pièces complémentaires au responsable, pas à l’élève en pleine séance. Fournir, si elles existent, des `constats` indépendants liés au champ `comparaison` de la première analyse. `retraits` liste les fonctions dont la suppression est confirmée. `renommages` relie ancien et nouveau nom, `tests_concordants` associe l’ancien nom à l’empreinte SHA-256 du rapport indépendant. Passer séparément `rapports={ancien_nom: rapport}`. Chaque rapport contient `comparaison`, `avant`, `apres` (noms de fonctions qualifiés) et `cas`, liste non vide d’objets avec `entree` et résultats `avant` et `apres`. Chaque résultat doit concorder. Calculer l’empreinte sur le document canonique avec `empreinte_document`. Conserver ce rapport et ses cas limites hors du projet étudié. L’hôte doit en vérifier la provenance et le contenu. La simple forme d’une empreinte ne les authentifie pas. Les épreuves de l’apprenant ne sont jamais remplacées par ces tests logiciels.
4. Archiver uniquement si tous les ancrages directs d’une capacité sont retirés. Une dépendance restante ne rétablit aucun ancrage supprimé. Conserver un renommage corroboré seulement si la correspondance est unique, la définition normalisée identique et les dépendances compatibles. Toute divergence reste à vérifier. Les éléments en attente restent au dénominateur sans crédit actuel. L’historique est inchangé.
5. Pour le suivi après changement, passer les mêmes arguments à `bilan(..., migration=migration)` et à `conseiller`. La projection de migration est provisoire. Préparer ensuite un nouveau parcours versionné et faire confirmer son périmètre avant les épreuves. L’ancien dossier seul continue de décrire son ancienne version.

Le champ `revalidation` énumère tout le périmètre affecté. Le champ `priorites` ne garde que les capacités dont les prérequis sont disponibles et compatibles. Le tri privilégie le poids puis l’identifiant. Si la lecture a changé, réexaminer cette lecture avant la prédiction ou l’explication qui en dépendent. Si elle est retirée, revoir le périmètre avant la suite. Cette propagation traverse aussi les nœuds intermédiaires hors objectif. Une préparation à la revérification ne lance aucune épreuve. Avant l’activité elle-même, il faut son estimation, les sources et une cible confirmée.

## Profil global et transfert

`profil_global([source1, source2], autorise=True)` recalcule une vue locale de Python général à partir de dossiers vérifiés. Garder un identifiant de catalogue stable par projet. Utiliser l’arrêté le plus récent par origine, pour l’union des cibles confirmées fournies qui partagent exactement le même catalogue. Deux originaux contradictoires simultanés bloquent le rapprochement. Les mêmes contenus ne comptent qu’une fois et les retraits priment. Les empreintes restent dans l’espace source. Sans autorisation, reprendre depuis la seule destination.

`transferer([source], destination, autorise=True, contextes_confirmes=["lire"])` transmet uniquement des propositions par identifiant de destination. L’hôte confirme explicitement les contextes pédagogiques équivalents, contrôle les critères et les versions. Pour une bibliothèque, passer `versions_sources={identifiant_catalogue: {portee: version}}` et `versions_cibles={portee: version}`. Un niveau plus exigeant, des critères différents ou un contexte inconnu demandent un contrôle. Le niveau réutilisable est borné par l’exercice probant le moins difficile et celui de la capacité. Un projet garde ses propres exigences locales. `conseiller(..., partage=dict(dossiers=[source], autorise=True, contextes_confirmes=["lire"]))` peut proposer ce rappel en entraînement. Les noms de projets, codes, notes et empreintes de l’origine n’accompagnent pas cette proposition.

Signaler les unités qui introduisent un mécanisme neuf via `nouveautes`, même si une compétence voisine a déjà été validée. La séquence pédagogique redémarre alors par une explication. Les étapes ordinaires de `etapes` ne sont jamais reprises pour cette nouveauté. Pour signaler les étapes réellement parcourues sur le nouveau contenu, passer un préfixe de `ETAPES` dans `etapes_nouvelles` sous la clé de l’unité. Changer ce repère quand le contenu change. Un diagnostic explicitement choisi constitue l’exception. Les prérequis concernés passent avant les révisions de leurs dépendants, même si la fatigue incite à consolider. Passer dans `reports` les identifiants que l’élève écarte pour cette séance. Une reprise ou une activité ordinaire ne doit pas les réintroduire. Un rappel masqué ne déclenche pas non plus de consolidation spontanée. Un diagnostic ou une évaluation choisis restent possibles sur les capacités admissibles. Les bilans protégés et le refus de questions restent prioritaires.
