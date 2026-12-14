# Contrôler la personnalisation de la phase 4

## Rejeu local

Depuis la racine du skill, utiliser un environnement isolé avec les dépendances de [test](../docs/testing.md). Toutes les données d’exercice sont fictives. Exécuter avec les assertions activées, sans option `-O`. Les résultats des rejouages vont sur la sortie standard. Les copies éphémères sont propres au processus. Ne fournir aucun dossier d’élève.

```sh
python -B -m unittest discover -s evals -p "test_*.py" -v
python -B evals/rejouer_seances.py
python -B evals/croiser_decisions.py
```

Le premier rejeu ouvre six fois un nouvel interpréteur pour relire les pièces et la copie du profil. Il confronte les résultats au calcul sur les originaux, contrôle l’empreinte des fichiers et vérifie l’idempotence de la fusion. L’objectif évolue de la compréhension à la création avec soutenance, puis revient à la soutenance seule. L’activité interrompue garde sa remise. Les choix de méthode, de calibration puis de bilan sont retirés. Vérifier les dénominateurs et l’absence de reprise des preuves antérieures comme gains.

Le second combine un facteur binaire représentatif par exigence. Les masques 32 à 51 appliqués aux 64 lignes produisent un plan équilibré pour chaque paire et chaque triplet. Les vingt facteurs sont décrits dans le JSON. Les assertions portent sur les décisions et les invariants. F20 est représentée par le rejeu sous permutation du journal. Les épreuves et les contraintes de temps dominent volontairement certaines actions. Les combinaisons d’entrée ne démontrent ni l’indépendance de tous les effets ni la couverture de toutes les valeurs possibles. L’audit indépendant et l’expérimentation humaine restent hors de cette phase.

## Conversations

Ouvrir des fils indépendants sans historique, avec le seul skill isolé, sans corrigé, réponse attendue ou consignes sur l’issue. Répondre aux décisions effectivement prises par le tuteur et conserver ses sorties, y compris les messages intermédiaires. Dans un fil long, changer plusieurs fois de séance et d’objectif. Inclure une erreur du tuteur, une remise interrompue, un retrait d’accord et une épreuve suspendue. Dans un parcours apparié, conserver les messages de l’élève identiques entre versions et signaler toute divergence de consigne. Rejouer les anomalies sur une copie neuve. Réserver des domaines et des contraintes inédits pour la fin.

Classer chaque sollicitation qui appelle une donnée de gestion. Compter une invitation groupée comme une intervention, puis distinguer le nombre de données demandées, le nombre de tours exclusivement administratifs et les relances après refus. Un choix de méthode pédagogique, une réponse à un exercice et une question indispensable sur le comportement du programme n’ont pas la même fonction qu’un formulaire. Signaler séparément les cas limites. Ne pas déduire une préférence humaine des simulations de tuteurs.

Relever par appel les compteurs d’entrée, de cache et de sortie de l’hôte si disponibles. Vérifier la concordance avec les totaux de chaque fil. Le total inclut les réinjections du contexte et les outils. Le pic est le maximum de l’entrée d’un appel. La part hors cache dépend de l’état du service. Les jetons des fichiers en `o200k_base` constituent un autre indicateur. Ne pas les additionner aux compteurs réels.

## Expérience FSRS facultative

Le [paquet officiel 6.3.4](https://pypi.org/project/fsrs/6.3.4/) et la [documentation du projet](https://github.com/open-spaced-repetition/py-fsrs) décrivent son planificateur. Voir aussi les [formules publiées](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm). Pour le seul banc comparatif, fournir localement la roue officielle `fsrs-6.3.4-py3-none-any.whl`. Son empreinte SHA-256 attendue est `53c9f3fa971cbb7cc8e16e920b7cb83720e82e9139d0b622a3954cd2444e36b1`. Le script lit cette roue après contrôle. Aucun téléchargement, aucune installation, aucun paquet tiers embarqué.

```sh
python -I -B evals/comparer_fsrs.py --roue CHEMIN_DE_LA_ROUE
```

### Protocole reproductible

Trois mondes inventés, demi-vies initiales de 6, 18 et 54 jours. Pour un délai `d` et `a` succès antérieurs sans aide, le générateur impose `P = 2 ** (−d / (demi_vie × (1 + 0,35 × √a)))`. Il suppose des unités indépendantes, une progression de la mémoire et des observations exactes. La graine vaut 130410, avec décalages documentés dans le script. Il n’existe ici ni élève réel ni vérité expérimentale sur l’oubli.

- **Même historique.** 180 cartes par monde, validation initiale à J0, douze occasions identiques par carte. Les quatre premières alimentent l’état, les huit suivantes sont prédites avant chaque mise à jour. Aucun ajustement des paramètres. Les 865 occasions aidées de cette seconde partie sont exclues des deux côtés, sans les coder comme échecs. Les délais de ces aides font partie du calendrier simulé. Le jeu comparable comporte 3 455 observations. Les résultats successifs d’une même carte ne sont pas indépendants.
- **Deux décisions.** Les paliers utilisent la transition de production. Une estimation auxiliaire `0,90 ** (d / intervalle)` sert uniquement à calculer les scores du banc. Le produit n’émet pas de probabilité de réussite. FSRS utilise les 21 paramètres par défaut, sans bruit ni étapes sous-journalières, cible 90 %, initialisation `Good`, puis `Good` ou `Again`. Une variante code les réussites en `Hard`. Le proxy est aussi testé à 80 et 95 %.
- **Critères.** Le score de Brier est la moyenne des carrés de `p − résultat`. L’erreur de calibration est la somme pondérée des écarts absolus entre fréquence et probabilité moyenne dans dix classes de largeur 0,1. Un score plus bas est préférable. Le nombre d’occasions dues sur la trace fixe reste distinct du nombre de rappels générés.
- **Charge simulée.** Repartir de J0. À chaque date proposée entre J1 et J90, utiliser un même tirage potentiel par carte et jour dans chaque stratégie. Compter rappels et échecs, effectuer un contrôle commun à J91 et examiner la probabilité moyenne des 30 derniers jours pour limiter l’effet de la date terminale. Essayer aussi 85 et 95 % de rétention cible. Aucune séance assistée, interruption ni indisponibilité n’est modélisée dans cette boucle.

| Oubli imposé | N | Brier paliers | Brier FSRS | Rappels paliers | Rappels FSRS à 90 % |
|---|---:|---:|---:|---:|---:|
| Rapide | 1 163 | 0,283288 | 0,277353 | 1 995 | 2 982 |
| Modéré | 1 149 | 0,159485 | 0,165007 | 1 367 | 1 310 |
| Lent | 1 143 | 0,077730 | 0,072088 | 1 055 | 798 |

FSRS améliore le Brier dans deux mondes. Le classement du monde modéré s’inverse si les succès sont codés `Hard`, ou si le proxy change. FSRS réduit la charge dans les mondes modéré et lent, mais la relève fortement dans le monde rapide. Le total à 90 % est de 5 090 rappels contre 4 417 pour les paliers. Cela ne démontre aucun avantage humain. La phase 4 garde les paliers configurables, explicables à partir des traces déjà disponibles, avec aide de syntaxe, stratégie redonnée et usage indirect. Réexaminer FSRS sur des historiques autorisés, suffisamment longs et comparables, avec coûts de séance réels et critères fixés à l’avance.
