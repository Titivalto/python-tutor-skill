# Essayer Python Tutor 1.3.0-beta.1

**Préversion publique.** [Python Tutor 1.2.2](https://github.com/Titivalto/python-tutor-skill/releases/tag/v1.2.2) reste la version stable officielle. Cette bêta s’adresse notamment aux personnes qui veulent lire du code, préparer un oral ou reprendre un travail interrompu. Les utilisateurs de la stable peuvent la conserver sans changement.

[Télécharger le ZIP](https://github.com/Titivalto/python-tutor-skill/releases/download/v1.3.0-beta.1/Python-Tutor-1.3.0-beta.1.zip) · [Empreinte SHA-256](https://github.com/Titivalto/python-tutor-skill/releases/download/v1.3.0-beta.1/Python-Tutor-1.3.0-beta.1.zip.sha256) · [Page de la préversion](https://github.com/Titivalto/python-tutor-skill/releases/tag/v1.3.0-beta.1) · [Sources](https://github.com/Titivalto/python-tutor-skill/tree/v1.3.0-beta.1)

## Installation locale sous Windows avec Codex

Le ZIP installable contient le dossier `python-tutor`. Utilisez l’archive nommée ci-dessus. Les archives « Source code » générées par GitHub contiennent aussi les fichiers du dépôt et les tests.

Dans PowerShell, ouvrez un **nouveau dossier vide** réservé à l’essai. Copiez le bloc entier. Il vérifie l’empreinte avant l’extraction et laisse l’installation globale en place.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    if (Get-ChildItem -Force | Select-Object -First 1) { throw 'Choisissez un dossier vide.' }
    $zip = 'Python-Tutor-1.3.0-beta.1.zip'
    $base = 'https://github.com/Titivalto/python-tutor-skill/releases/download/v1.3.0-beta.1'
    $sha = 'addb85652c42dd6852353b04790bc4bdf7b17bddf7ab23d925ae3b6befab7713'
    Invoke-WebRequest -Uri "$base/$zip" -OutFile $zip
    Invoke-WebRequest -Uri "$base/$zip.sha256" -OutFile "$zip.sha256"
    $somme = (Get-Content -LiteralPath "$zip.sha256" -Raw).Trim()
    if ($somme -ne "$sha  $zip" -or (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $sha) {
        throw 'Empreinte incorrecte. Installation interrompue.'
    }
    if (Test-Path -LiteralPath '.\.agents') { throw 'Une installation locale existe déjà.' }
    Expand-Archive -LiteralPath $zip -DestinationPath '.\.agents\skills'
    Get-Content -LiteralPath '.\.agents\skills\python-tutor\SKILL.md' -Encoding UTF8 -TotalCount 6
}
```

1. Vérifiez le nom `python-tutor` et la version `1.3.0-beta.1`. Ouvrez ce projet dans Codex, puis une conversation neuve.
2. Sélectionnez explicitement le guide du projet `.agents/skills/python-tutor/SKILL.md`. Contrôlez sa provenance. Avec une copie globale homonyme, la sélection par le nom seul reste ambiguë. Si vous ne pouvez pas distinguer les copies, utilisez un environnement d’essai séparé.
3. Essayez par exemple cette demande.

> J’ai huit minutes pour préparer un oral. Je veux comprendre une boucle sans écrire de code. Explique le mécanisme sur un exemple, puis attends ma prédiction sur un autre.

Pour quitter la bêta, fermez la conversation et le projet d’essai. Gardez vos fiches à part. Si nécessaire, déplacez uniquement le dossier local `python-tutor` hors de `.agents/skills`. Testez les migrations sur des copies autorisées, sans écraser un profil stable.

[Guide et commandes facultatives](https://github.com/Titivalto/python-tutor-skill/blob/v1.3.0-beta.1/docs/candidate.md) · [Comparaison avec la stable](https://github.com/Titivalto/python-tutor-skill/blob/v1.3.0-beta.1/docs/changements.md) · [Retour facultatif](https://github.com/Titivalto/python-tutor-skill/blob/v1.3.0-beta.1/docs/retour.md) · [Protocole d’étude](https://github.com/Titivalto/python-tutor-skill/blob/v1.3.0-beta.1/docs/experience.md)

## Les 20 évolutions fonctionnelles

| Réf. | Fonction | Ce qui change pour l’utilisateur |
|---|---|---|
| F01 | Parcours hybride | Combinez Python, projet et examen. Vous pouvez travailler la lecture et l’explication sans écrire de code. |
| F02 | Diagnostic adaptatif | Choisissez un positionnement court ou progressif. Les réponses permettent d’ajuster la difficulté. Le niveau annoncé reste indicatif. |
| F03 | Enseignement adaptatif | Une notion nouvelle est expliquée sur un exemple résolu, puis vérifiée avant application sur un autre cas, sauf diagnostic choisi. |
| F04 | Visuels utiles et traçables | Le tuteur adapte le support à la tâche et précise la provenance d’un schéma, d’une simulation ou d’une capture. Une description textuelle reste possible. |
| F05 | Profil évolutif des erreurs | Les difficultés récurrentes orientent les exercices suivants. Une erreur du tuteur appelle une rectification séparée. |
| F06 | Progression par capacité | Les bilans distinguent ce qui a été abordé, évalué, validé ou maîtrisé. Une acquisition exige au moins deux travaux distincts, inédits et autonomes. |
| F07 | Temps et échéance | Les tâches et leur correction sont planifiées avec une réserve pour le bilan. Les durées estimées restent identifiables. |
| F08 | Énergie, motivation et pauses | Les indications facultatives changent le rythme et la taille des tâches. Le barème reste inchangé. |
| F09 | Évaluation selon l’objectif | L’épreuve vise les capacités choisies et garde les réponses protégées jusqu’à la remise finale explicite de l’ensemble. |
| F10 | Révisions intégrées | Des rappels prennent place dans le travail en cours. Les révisions aidées restent séparées des preuves autonomes. |
| F11 | Migration de projet | Après une modification, un renommage ou une suppression, la comparaison des versions indique quoi conserver et quoi revérifier. |
| F12 | Vérification technique | Les explications s’appuient sur les sources autorisées. Le tuteur signale les incertitudes et revoit les conclusions affectées par ses erreurs. |
| F13 | Profil pédagogique | Les préférences sont modifiables. Les suggestions de méthode s’appuient sur plusieurs observations comparables. |
| F14 | Deux graphes de connaissances | Les prérequis d’apprentissage sont distingués des dépendances du code. Un changement de module peut entraîner une révision ciblée. |
| F15 | Transfert entre projets | Avec accord, les acquis généraux vérifiables peuvent être réutilisés. Les exigences propres au nouveau projet restent à évaluer. |
| F16 | Bilans et reprise | La fiche conserve le dernier pointage, les aides, le modèle montré, les contributions et la prochaine étape. Une épreuve interrompue reste protégée. |
| F17 | Calibration de la confiance | Sur demande, la confiance déclarée avant correction est comparée aux résultats autonomes différés, sans modifier la note. |
| F18 | Persistance portable | Les profils autorisés peuvent être contrôlés, exportés et rapprochés. Une fiche copiable sert de relais sans stockage. Un import seul ne valide aucun acquis. |
| F19 | Capacités de la plateforme | Le tuteur vérifie les outils et droits disponibles. La conversation peut se poursuivre sans exécution Python ni mémoire durable. |
| F20 | Validation comparative | Les tests logiciels, comparaisons de réponses simulées et mesures d’apprentissage humain ont des protocoles et des résultats distincts. |

## Résultats et limites

**Aucune supériorité pédagogique auprès d’apprenants humains n’est démontrée.** Ces résultats mesurent les réponses produites dans des scénarios simulés. L’étude humaine proposée porte sur la compréhension, l’autonomie, la rétention et le transfert.

### Comparaison ciblée

Les trois configurations ont reçu les mêmes 109 messages répartis sur 34 situations, dont une de 34 tours, avec le même client Codex CLI 0.177.4, le modèle `gpt-6.2-sol` et le même outil de lecture. Les guides sont fournis au modèle dans des fils séparés. Les réponses masquées sont évaluées sur des critères binaires par deux juges IA et un troisième en cas de désaccord. Le style peut laisser deviner la configuration.

| Mesure | 1.2.2 | 1.3 RC7 R3 | 1.3.0-beta.1 |
|---|---:|---:|---:|
| 28 situations reprises du banc historique | 90/97 | 93/97 | 95/97 |
| Dont pratique autonome | 10/11 | 11/11 | 10/11 |
| Dont fiches de reprise | 22/24 | 22/24 | 24/24 |
| Dont cinq critères autrefois favorables à la stable | 3/5 | 3/5 | 5/5 |
| Contrôles complémentaires | 5/12 | 8/12 | 12/12 |
| Six situations supplémentaires | 16/18 | 18/18 | 18/18 |
| Guide principal, jetons `o200k_base` | 557 | 947 | 880 |
| Jetons d’entrée cumulés | 2 613 188 | 3 139 832 | 2 450 533 |
| Jetons d’entrée hors cache | 252 100 | 295 160 | 198 885 |
| Sollicitations administratives jugées inutiles | 0 | 0 | 2 |

Les sous-ensembles « dont » se recouvrent. Les 28 cas ont été choisis pour réexaminer des difficultés précises. Les six autres étaient inédits au premier essai et ont été rejoués après corrections. Les réponses des deux témoins ont été conservées. Sur les 97 critères, les deux états intermédiaires de la bêta obtenaient 94 puis 91. Le tableau présente la dernière mesure. Une génération différente ou un autre juge peut changer le résultat.

Par rapport à R3, les entrées cumulées diminuent de 22,0 % et les entrées hors cache de 32,6 %. Face à la stable, les écarts sont de −6,2 % et −21,1 %. Pourtant, 22 des 34 conversations dépassent la stable en volume d’entrée. La réduction du cumul se concentre donc dans certains parcours. Les mesures dépendent notamment du cache, des outils et du modèle. La série historique de 62 cas n’a pas été rejouée.

### Compatibilité et précautions

- Les 650 tests logiciels antérieurs et les 39 nouveaux ont réussi localement sous Windows 11 avec Python 3.12.14. Les scripts sont facultatifs pour le tutorat en conversation.
- Sur le [tag de la bêta](https://github.com/Titivalto/python-tutor-skill/actions/runs/49294991053), les 689 tests ont réussi sur chacun des trois environnements GitHub Actions avec Python 3.12 — Windows, Linux (Ubuntu) et macOS. Cette vérification porte sur les scripts et les tests automatisés du dépôt.
- Le chargement du guide local par chemin explicite a été vérifié sous Windows 11 avec Codex CLI 0.177.4. La priorité automatique entre homonymes, le tutorat sur macOS ou Linux et les autres assistants restent à vérifier. Les tests Python ne valident pas ces usages.
- Un indice peut rester trop vague. Une explication abrégée de `continue` peut manquer de précision. Cette instruction saute le reste de l’itération courante. Une affectation précédente conserve son propre effet.
- Un message préparatoire a précédé un JSON valide. Avant tout import, isolez et vérifiez le message final. Un test généré acceptait aussi les entiers 0 et 1 à la place de booléens. Une vérification humaine reste indispensable.
- Utilisez des exemples fictifs et anonymes. Le service d’IA peut traiter vos messages. Gardez les notes, corrigés privés, journaux de suivi, données personnelles et secrets hors des retours publics.

Le [code de la bêta](https://github.com/Titivalto/python-tutor-skill/tree/v1.3.0-beta.1) est fourni sous [licence MIT](https://github.com/Titivalto/python-tutor-skill/blob/v1.3.0-beta.1/LICENSE). Les documents qui mentionnent des étapes de développement antérieures décrivent leur contexte d’origine. Ce guide concerne la préversion publiée.
