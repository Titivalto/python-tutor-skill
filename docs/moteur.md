# Moteur pédagogique

Introduit en phase 3. Voir le [guide de la bêta](candidate.md) pour les protections de phase 5.

Python 3.11+ avec les [dépendances des contrôles](../requirements-dev.txt) pour les calculs facultatifs. Le tutorat fonctionne aussi en conversation seule. Le guide renvoie aux références selon le besoin. Les scripts du tuteur ne déclenchent ni capture ni envoi. Dans `scripts/profil.py`, l’option `--sortie` crée un nouveau fichier local à l’emplacement autorisé. La commande `supprimer` efface le profil désigné après accord explicite et vérification de son empreinte avec `--confirmer-sha256`. Les décisions proposées dépendent de faits que l’hôte doit établir. Elles ne prouvent ni l’authenticité d’une pièce ni la qualité d’une explication.

## Remise et interruption sur un même tour

Pour une épreuve ouverte, passer `acte="remise_finale"` à `prochaine_action` uniquement après remise explicite de tout le travail. Avec `arret` ou `pause`, `remise_recue_retour_differe` invite à enregistrer la remise et son heure autorisée sans donner le corrigé. Si `epreuve.incident` est vrai, isoler les travaux touchés et rectifier avant tout retour. Une sortie explicite par `quitter` termine le passage sans crédit. Une épreuve déjà suspendue exige sa reprise avant la remise. Le résultat de routage n’écrit aucun reçu. Le responsable doit conserver et vérifier les pièces. En présence de créneaux de reprise qui se chevauchent, lever l’ambiguïté avant de relancer une activité.

## Préparer une seule action

Lancez Python depuis la racine du skill. Le code ci-dessous ajoute `scripts` au chemin de recherche. Les exemples utilisent aussi `assets` depuis cette racine. Les pièces synthétiques viennent du même atelier que les [fondations](fondations.md). En usage réel, le responsable conserve séparément la référence de parcours confirmée et la dernière version de son registre.

```python
from pathlib import Path
import sys
sys.path.insert(0, "scripts")
from moteur import Budget, planifier, enseignement, prochaine_action, Epreuve, support
from profil import charger

base = Path("assets/templates/capacites")
plan, catalogue, suivi, registre = [
    charger(base / f"{nom}.exemple.json")
    for nom in ("parcours", "catalogue", "suivi", "ouvertures")
]
reference = "fbe51b835bc53926c6b952eb2b5122e8a135d7835cdd67a9e28b56493ce3f5e7"
temps = Budget(720, echeance_s=7200)
choix = planifier(plan, catalogue, temps, {"lire": 240, "predire": 180, "expliquer": 420},
                  suivi, registre, empreinte_confirmee=reference, sans_code=True,
                  energie=2, motivation=5, pause_proposee=True)
assert choix["unite"] == "expliquer" and choix["relances_max"] == 0
etape = enseignement("explication", sans_code=True)
assert prochaine_action([etape], temps, choix["travail_s"]) == "expliquer_depuis_probleme"
reste = temps.apres(420)
assert reste.origine == "estime" and reste.disponible == 300
```

- `enseignement` reçoit, par cible, le préfixe réellement réalisé de `ETAPES`. Les quatre premiers points peuvent tenir dans un message. Inscrire `comprehension` seulement après une réponse comprise et `application` puis `transfert` après un travail effectif. Utiliser `maitrise=True` uniquement pour une cible déjà établie sur pièces. Une déclaration de niveau ne le permet pas. `diagnostic_choisi=True` suppose une demande explicite. `recul_verifie` exige une occasion ultérieure documentée.
- `prochaine_action` arbitre hors épreuve. Pour une évaluation, fournir toutes les cibles et `evaluation=True`. La sortie `verifier_prerequis_et_regle` exige encore la vérification du graphe, du sujet, de l’inédit, des droits et de l’ouverture indépendante. La protection des réponses commence dès l’ouverture. Aucun de ces appels ne décerne une preuve.
- Pendant l’épreuve, conserver le même `Epreuve(oral=True)` pour un oral et `Epreuve()` à l’écrit. Le transmettre à `prochaine_action` via `epreuve` avec l’acte constaté dans `acte`. La décision protège alors les travaux en cours même en cas de demande ponctuelle. On peut aussi appeler `traiter` directement pour un acte isolé. `ambiguite` autorise une clarification neutre par réponse, `question_suivante` uniquement en passant réellement à la question suivante. `pause`, `arret` et `budget_epuise` suspendent jusqu’à `reprendre` ou `quitter`. Seule `remise_finale` explicite ouvre la correction. `divulgation` et `question_fautive` imposent d’isoler les travaux touchés. Une demande d’indice non satisfaite est sans effet. Une sortie explicite abandonne le passage. Une réponse hors de ce protocole attend sans jugement.
- Si l’activité demande un visuel, fournir à `support` les [moyens](../scripts/parcours.py) revérifiés maintenant, avec `protege=True` tant que le résultat doit rester secret. Le masquage d’une véritable capture exige un contrôle humain ou technique du rendu. Une sortie du script recommande un format et n’observe aucun écran.

## Temps et priorités

Coûts en secondes entières. Fournir l’estimation de travail, essais et correction compris, calibrée sur le format et les observations disponibles. Ainsi, sur les douze minutes synthétiques, sept minutes peuvent couvrir deux minutes de mécanisme illustré, deux de reformulation, deux d’application et une de retour. Reste une réserve de bilan d’une minute sur le créneau. Revoir ces ordres de grandeur dès que le travail réel les contredit.

`disponible = min(reste déclaré ou estimé, délai jusqu’à l’échéance)` sur les seules bornes connues. Aucune borne signifie durée ouverte. Un bloc de coût C tient si `C + 60 ≤ disponible`. C’est une règle de planification ajustable en conversation. Si un coût manque, l’estimer avant de proposer le bloc. Retirer une seule fois la durée écoulée fiable ou l’estimation du bloc avec `apres`. Une estimation antérieure reste estimée. Ne jamais copier ce solde dans les mesures historiques. Une nouvelle déclaration remplace le solde en recréant `Budget` avec le délai actualisé. Le budget peut être augmenté avec `prolonger(..., accord=True)` sans déplacer l’échéance. Le nombre de messages n’est pas un chronomètre.

Le repère d’urgence du calcul est une échéance dans les 24 heures. Sinon, le mode est équilibré ou approfondi à la demande. Durée libre et rythme sont indépendants. Les paliers 1–2 sur 5 raccourcissent l’activité, 4–5 sur les deux échelles permettent un transfert plus exigeant si les autres conditions tiennent. Les valeurs sont facultatives. En cas de concentration basse ou de faible énergie, proposer une pause au plus une fois. Zéro relance si fatigue, faible motivation ou refus, sinon une au maximum par obstacle avant changement d’approche. Ces repères sont des choix pédagogiques révisables, sans portée clinique.

`planifier` recalcule la [progression](fondations.md) sur les originaux. Il écarte les unités verrouillées, déjà travaillées dans ce créneau (`deja_travaille`), maîtrisées sans obstacle actif ou hors modalité. En lecture seule, décrire une modification ou une optimisation relève d’une cible d’explication distincte. Ordre de tri des travaux restants – prérequis bloquant, poids confirmé décroissant, difficulté récurrente, puis en cours, découvert, non évalué, fragile et maîtrisé à revoir. Les égalités favorisent la tâche courte puis l’identifiant stable. Le coût cumulé est simulé en réservant le bilan une fois. Une seule tâche est proposée, les reports sont visibles. Recalculer après réponse ou changement de contrainte. Les coûts, indicateurs, seuils et droits restent séparés.

## Observations par critère

Option du suivi 3.0.0, uniquement avec accord de conservation. Chaque entrée de `tentatives[].points_observes` fournit `competence_id`, `critere` (critère pratique déclaré textuellement), `constat` (`ecart` ou `reussi`), éventuellement `hypothese` et `fatigue_declaree`. Aucun texte de conversation requis. Exemple de forme sur un travail dont le critère n’a pas été attesté comme satisfait.

```json
{"competence_id":"lire","critere":"Identifier les valeurs intermédiaires et leur rôle.","constat":"ecart","hypothese":"calcul"}
```

Le suivi vérifie l’appartenance, le format de tâche, la remise et la cohérence de l’observation. Le regroupement porte sur le couple unité et critère, dans l’ordre du journal. Un même contenu renommé ne crée aucune seconde occurrence. Deux écarts distincts déclenchent une variante ciblée. Le dernier écart remplace l’hypothèse et remet le compteur de contrôles à zéro. Un contexte de fatigue exige une déclaration de l’élève.

Le passage en veille demande deux réussites ultérieures non superposées sur deux contenus nouveaux dans deux contextes différents, autonomes sans aide ni rappel immédiat, avec le critère observé et le contexte vérifié. Pour une épreuve, l’admissibilité du travail est aussi contrôlée. Tout nouvel écart après veille rouvre le point. Un succès de pratique ne devient jamais une preuve de maîtrise. La détection des travaux sémantiquement équivalents reste à la charge du responsable.

## Rectifier une erreur du tuteur

Pour les nouveaux sujets 3.0.0, le responsable peut annoncer `regle_validation.incident_tuteur = "neutraliser_sans_baisse"` avant émission. Cette clause fait partie de l’empreinte du sujet. Ne jamais la greffer à un reçu existant. Avant résultat, suspendre toute question douteuse, protéger les autres réponses et remplacer le travail affecté par un inédit si nécessaire. Pour un résultat déjà émis, conserver l’original et ajouter au registre indépendant `rectificatifs[]` avec `id`, `passage_id`, `exercice_id`, `empreinte_ouverture`, `date` et `motif`. Un avis par question affectée, y compris les dépendances identifiées par le correcteur. Le motif est défini par le [contrat](../assets/schemas/ouvertures.schema.json). La date doit se situer du résultat à l’arrêté inclus.

1. Vérifier entièrement le dossier initial, le reçu et les avis. Les anciennes règles, dates, scores et preuves restent contrôlés. Un avis incohérent bloque le calcul. Le reçu d’ouverture d’origine ne change pas. L’hôte doit conserver le registre intégral à jour hors du contrôle de l’élève. Les empreintes seules ne détectent pas la substitution de tout le dossier.
2. Exclure les essais retirés et rejouer les seules séries initialement validées dans l’ordre. Une série doit toujours satisfaire le minimum original le plus exigeant et conserver une preuve sans rappel immédiat. Un retrait ne peut promouvoir une série fragile. Si les preuves restantes franchissent toutes le seuil haut uniquement après le retrait, la compétence reste explicitement dans `fragiles_maintenues` jusqu’à une nouvelle validation. Une ancienne série valide reste disponible. Suspendre les effets qui perdent un prérequis à la date d’ouverture. Recalculer indicateurs, rétention mesurable et difficultés sur les essais restants. Le champ `a_revoir` signale au responsable rappels, recommandations actives et projets liés aux unités touchées. Vérifier séparément ces liens et les conséquences sémantiques non modélisées. Aucune relance n’est lancée.
3. Soit S l’ensemble des questions valides restantes, p leurs poids initiaux positifs et n leurs pourcentages. Si la clause est liée à l’ouverture et S non vide, `N = arrondi_0,01(Σ(p × n) / Σp)` sur S, fractions exactes et demi-centième vers le haut. `note retenue = max(note initiale, N)`. Sinon, les deux champs restent nuls au sens JSON (`null`), en attente d’un remplacement. Une note protégée ne donne aucune preuve. Le résultat de `progression` expose `rectification` et `difficultes` quand ils s’appliquent.

Les archives portables gardent la valeur historique déclarée et l’empreinte des pièces rapprochées. Elles ne font jamais autorité. Les extensions sont facultatives et réservées au contrat 3.0.0 de travail. Aucun changement de la norme historique 2.x ni de la formule de progression.

## Examiner une conséquence

`sources.inspecter({"module": texte, ...}, "module.fonction")` examine des textes autorisés, au plus 32 modules simples de 256 000 octets UTF-8 chacun. La version est l’empreinte du texte fourni. Fonctions de premier niveau, lignes, appels possibles et dépendances transitives guident la lecture. Ni paquet complexe, portée dynamique, méthode, décorateur, réaffectation ni appel indirect ne sont résolus de façon générale. Toute arête reste à confirmer dans le code. L’absence d’arête ne prouve aucune absence d’effet. Ne pas traiter des sources non fiables hors isolation adaptée.

Dans le dépôt de développement, `python -B evals/verification_locale.py` compare statiquement puis exécute uniquement les deux fichiers fictifs d’empreintes connues, avant et après mutation dans deux répertoires temporaires. Les options Python isolent les imports du test. Elles ne constituent pas un environnement d’exécution pour des programmes d’élèves. Pour un vrai projet, suivre les [garanties requises](../references/projets-sources-securite.md).
