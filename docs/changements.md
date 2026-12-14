# De Python Tutor 1.2.2 à 1.3.0-beta.1

**La 1.2.2 reste la version stable officielle.** La bêta se teste dans un projet distinct. Elle s’appuie sur la révision R3 de la candidate 1.3 et ajoute les ajustements décrits ci-dessous.

## Ce qui change dans une séance

| Situation | Version stable 1.2.2 | Bêta 1.3.0-beta.1 |
|---|---|---|
| Préparer un oral | Exercices, prérequis, questions progressives et soutenance blanche | Objectifs distincts pour lire, prédire, expliquer, modifier, écrire ou déboguer. Un parcours peut écarter la production de code. |
| Découvrir une notion | Accompagnement pas à pas et indices gradués | Explication du mécanisme, exemple résolu, vérification de compréhension puis application sur d’autres données. Le diagnostic explicite permet de commencer par une tentative. |
| Organiser le temps | Budget de séance, motivation et énergie facultatives, bilan | Prise en compte de l’échéance, des coûts d’activité et d’une réserve configurable pour le bilan. Les durées proposées restent des estimations. |
| Comprendre sa progression | Compétences, prérequis et vérification de la règle donnée à l’ouverture | Distinction entre ce qui a été abordé, validé, maîtrisé ou retenu. Calcul par capacité et par périmètre, avec rapprochement des travaux équivalents. |
| Revenir sur une erreur | Possibilité de réessayer et de programmer des révisions | Révisions intégrées au travail courant et suivi des difficultés récurrentes. Une erreur du tuteur appelle une vérification des décisions qui en découlent. |
| Adapter la méthode | Aide et difficulté ajustées en conversation | Préférences réversibles, observations répétées avant suggestion de méthode, comparaison facultative de la confiance annoncée avec les résultats. |
| Changer de projet | Lecture ciblée des sources autorisées et parcours de projet | Examen des modifications, suppressions, renommages et dépendances. Les acquis spécifiques au projet d’arrivée restent à vérifier. |
| Conserver son suivi | Exports liés au catalogue et registre des ouvertures | Profil portable, contrôle des pièces, migrations sur copie et comparaison des objectifs à périmètre constant. |

## Ajustements depuis la candidate R3

- **Lire une boucle.** Dans `for` ou `while`, `continue` saute le reste de l’itération courante de la boucle la plus interne. Le prochain test ou la fin de l’itérateur peut alors terminer la boucle. Un bloc `finally` traversé s’exécute encore. Les changements d’état déjà effectués restent ceux des instructions exécutées. Dans `while`, la condition est réévaluée. Si une affectation a remis un compteur à zéro avant le saut, c’est elle qui l’a modifié.
- **S’exercer seul.** Un premier indice aide à choisir une observation sans livrer le résultat. Un exercice destiné à une reprise différée doit contenir les données et la consigne nécessaires, sans sa correction.
- **Reprendre une séance.** La fiche distingue ce qui est déclaré de ce qui a été constaté. Elle garde le rappel préalable, les aides reçues, le dernier repère de temps et les modalités de remise. Un point inconnu reste à vérifier.
- **Protéger un passage interrompu.** Une discordance entre le profil et les pièces de suivi demande une clarification sans révéler de résultat. Les indications du bilan sont indépendantes du journal que le tuteur a lu.
- **Charger le guide.** Les références spécialisées sont consultées selon le besoin. La consommation réelle dépend de la conversation, des outils, du modèle et du cache.

### Un exemple à vérifier

```python
def relever(evenements):
    total = 0
    trace = []
    for valeur in evenements:
        if valeur is None:
            total = 0
            continue
        total += valeur
        trace.append(total)
    return trace
```

Pour `[2, None, 3]`, on relève `[2, 3]`. L’affectation dans le `if` remet le total à zéro. Le saut évite d’additionner `None` et d’enregistrer un point pour cette entrée. En retirant seulement l’affectation dans le `if`, on obtiendrait `[2, 5]`. En retirant seulement le saut, l’addition avec `None` déclencherait une `TypeError`.

## Ce qui reste protégé

Une tâche aidée, une préférence et un ancien pourcentage n’accordent aucune preuve autonome. Le parcours exige au moins deux travaux inédits dans des contextes distincts, sans aide, avec les critères et les prérequis requis. Au moins un se fait sans rappel immédiat. La règle d’ouverture peut être plus exigeante. Une pause ne lève pas la protection d’une épreuve ouverte.

## Passer d’une version à l’autre

1. Conservez votre installation stable et vos pièces originales. [Essayez la bêta à part](candidate.md).
2. Pour un parcours existant, vérifiez l’autorisation, la personne concernée, la version de chaque document et les références d’origine. Testez d’abord avec les exemples fictifs du guide.
3. Le contrat de suivi `3.0.0` et le profil portable `1.1.0` ont leur propre numérotation. Les anciens formats gardent leur portée. Une ancienne estimation reste un repère historique. Vérifiez la [compatibilité des pièces](schemas.md) et les [règles de comparaison](fondations.md) avant de réunir des dossiers.
4. Si vous quittez l’essai, conservez vos originaux séparément. N’utilisez pas les nouveaux formats pour écraser les données de la 1.2.2.

Les contrôles automatiques et les conversations simulées peuvent exposer des défauts. L’effet sur l’apprentissage humain reste à étudier. [Limites et mode d’emploi](candidate.md) · [Retour facultatif](retour.md) · [Projet de protocole](experience.md)
