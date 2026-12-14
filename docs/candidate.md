# Essayer Python Tutor 1.3.0-beta.1

**La version stable officielle reste la 1.2.2.** Cette bêta permet d’essayer un autre accompagnement dans un projet séparé. Pour découvrir le tuteur, une conversation suffit. Les scripts Python sont facultatifs.

[Changements depuis 1.2.2](changements.md) · [Retour facultatif](retour.md) · [Protocole d’étude](experience.md)

## Installer le ZIP dans un projet Codex sous Windows

**Privilégiez un environnement de test distinct sans autre tuteur du même nom**, par exemple un compte Windows réservé aux essais. Laissez votre installation globale en place. Sur Windows 11 avec Codex CLI 0.177.4, la copie du projet a été détectée, mais une copie globale déjà installée restait aussi visible. Le seul nom `$python-tutor` ne suffit donc pas à établir quelle version sera utilisée.

1. Créez un dossier local **neuf, vide et de confiance**, hors de vos projets habituels. Placez-y uniquement `Python-Tutor-1.3.0-beta.1.zip`. Obtenez l’empreinte SHA-256 du ZIP auprès de la personne qui le distribue, par un canal de confiance.
2. Ouvrez PowerShell dans ce dossier. Copiez le bloc entier, de `& {` à la dernière accolade. Il demande les 64 caractères de l’empreinte et interrompt l’installation si la vérification échoue ou si `.agents` existe déjà.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $archive = '.\Python-Tutor-1.3.0-beta.1.zip'
    $attendu = (Read-Host 'SHA-256 de confiance du ZIP').Trim()
    if ($attendu -notmatch '^[0-9a-fA-F]{64}$' -or
        (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $attendu) {
        throw 'Empreinte invalide ou différente. Vérifiez le fichier reçu.'
    }
    if (Test-Path -LiteralPath '.\.agents') { throw 'Choisissez un nouveau dossier vide.' }
    Expand-Archive -LiteralPath $archive -DestinationPath '.\.agents\skills'
    Get-Content -LiteralPath '.\.agents\skills\python-tutor\SKILL.md' -Encoding UTF8 -TotalCount 6
}
```

3. Vérifiez le nom `python-tutor` et la version `1.3.0-beta.1` dans le guide. Ouvrez ce projet dans Codex, puis une conversation neuve. Sélectionnez explicitement le guide `.agents/skills/python-tutor/SKILL.md` du projet. Vérifiez dans Codex le chemin du guide effectivement chargé et rapprochez-le du fichier contrôlé à l’étape 2. Une déclaration du modèle sur sa version ne suffit pas à confirmer la copie active. Si deux copies se présentent et que la sélection reste ambiguë, interrompez l’essai et utilisez un environnement sans doublon.
4. Si le tuteur est absent, contrôlez le dossier ouvert, le chemin du guide et les droits de lecture, puis ouvrez une nouvelle conversation. Si l’extraction s’est interrompue, recommencez dans un dossier neuf après avoir résolu la cause.

Pour terminer, conservez vos éventuelles fiches dans un espace privé, fermez la conversation et quittez le projet d’essai. Pour désactiver la copie locale, déplacez uniquement son dossier `python-tutor` hors de `.agents/skills` et recommencez dans une conversation neuve. Ne déplacez pas la copie globale.

## Premier essai

Une fois la bêta identifiée et le risque de doublon écarté, copiez une des demandes suivantes dans la conversation.

**Pour préparer un oral**

> $python-tutor J’ai huit minutes. Je connais les listes et je découvre les boucles. Je veux prédire puis expliquer le résultat à l’oral, sans écrire de code. Montre un exemple et attends ma réponse à une question courte.

**Pour chercher seul**

> $python-tutor Propose un exercice libre sur les dictionnaires. Si je demande un indice, aide-moi à choisir ce qu’il faut observer et laisse-moi faire le calcul.

**Pour un diagnostic**

> $python-tutor Je choisis un diagnostic de lecture sans rappel préalable. Donne-moi une seule consigne. Précise ce que je dois rendre et attends ma remise finale avant de corriger.

Vous pouvez ignorer les questions sur la motivation et l’énergie, refuser une relance, changer d’objectif ou vous arrêter. Un budget de huit minutes exprime une durée prévue. Si vous connaissez le temps restant, indiquez-le.

## Faire une pause sans perdre le fil

> Prépare une fiche courte à copier. Reprends mes résultats, les aides reçues et ce qu’il reste à vérifier. Garde les conditions de remise déjà convenues.

Relisez la [fiche de reprise](../assets/templates/reprise.md) avant de la transmettre. Gardez les consignes exactes, le dernier pointage connu et la distinction entre **ce que vous avez montré**, **ce que vous avez déclaré** et **ce que le tuteur a donné**. Un rappel avant la tentative, un indice pendant le travail et une correction après remise ont des effets différents. Une aide extérieure inconnue reste inconnue.

Dans un nouveau fil, fournissez la fiche utile et l’objectif actuel. Vérifiez la version du projet et l’exercice en cours. Si l’assistant n’a aucun moyen de sauvegarde autorisé, gardez vous-même la fiche. Une épreuve interrompue reste protégée. Seule la remise finale explicite de l’ensemble permet la correction. Un abandon explicite permet de revenir à l’entraînement sans corriger l’épreuve.

Avec les outils de suivi, un profil portable peut signaler une interruption, même s’il est fourni pour ses préférences. Si le journal et le registre du catalogue concerné ne permettent pas de vérifier la clôture du même passage, le tuteur suspend les conseils et le bilan de fond. Rapprochez les originaux autorisés. La date à vérifier est celle de la remise, qui peut précéder la notation. Conservez les heures et les identifiants tels quels. Une fiche importée ne suffit jamais à valider un acquis.

## Interpréter le bilan

Une bonne lecture ne valide pas l’écriture du même programme. Une note locale peut être correcte sans suffire pour acquérir la compétence. Le parcours exige un registre indépendant et au moins deux travaux inédits, distincts et autonomes dans des contextes différents. Au moins un se fait sans rappel immédiat. Les règles annoncées peuvent être plus exigeantes.

Le tuteur peut se tromper. Si une consigne, une correction ou un calcul semble douteux, demandez la vérification sur un autre exemple et la rectification des conclusions touchées. Gardez l’original. Si le tuteur a révélé une solution, demandez un nouveau travail pour vérifier l’autonomie.

## Limites de l’essai

- Ce guide décrit le parcours Codex sous Windows. La prise en charge d’un autre système, d’une autre IA, des images, du stockage ou des rappels automatiques dépend de l’environnement. Aucun résultat chez des apprenants humains n’est établi.
- Utilisez des exemples fictifs. Laissez les dossiers privés, les coordonnées et les secrets hors du projet d’essai. Le service d’IA peut traiter vos messages. L’installation locale du guide ne rend pas la conversation hors ligne.
- Les exemples du ZIP sont publics. Un enseignant prépare de nouvelles épreuves, garde les corrigés hors de portée de l’élève et du tuteur en séance et vérifie lui-même les conditions d’autonomie. Les contrôles automatiques peuvent manquer une paraphrase, un extrait ou une dépendance dynamique.
- Une correction officielle, un changement de projet et une exécution de code demandent un contrôle humain. N’exécutez jamais un document importé ou du code étudiant sans autorisation et isolation effectives.

<details>
<summary>Pour les enseignants et les personnes qui vérifient un parcours</summary>

### Démonstration sur données fictives

Avec Python 3.12 et les [dépendances épinglées](../requirements-dev.txt) déjà installées dans un environnement isolé, ouvrez le dossier qui contient `SKILL.md`. Ces commandes lisent les exemples fournis. Leurs empreintes ne s’appliquent qu’à ces exemples.

```powershell
python -B scripts/profil.py moyens
python -B scripts/verifier_liens.py assets/templates/capacites/catalogue.exemple.json --suivi assets/templates/capacites/suivi.exemple.json --ouvertures assets/templates/capacites/ouvertures.exemple.json --empreintes
python -B scripts/profil.py conseil assets/templates/capacites/catalogue.exemple.json assets/templates/capacites/parcours.exemple.json --suivi assets/templates/capacites/suivi.exemple.json --ouvertures assets/templates/capacites/ouvertures.exemple.json --empreinte-confirmee fbe51b835bc53926c6b952eb2b5122e8a135d7835cdd67a9e28b56493ce3f5e7 --empreinte-dossier 54a4bfdfe1a87806c0d1581988c9d716a19ccb50a616476b54c442ab1091996c --reste-s 360 --sans-code --cout expliquer=120 --cout predire=150 --cout lire=120
```

Le conseil attendu est de travailler `expliquer`, avec un coût estimé de 120 secondes. Cette proposition n’accorde aucune preuve. La commande `moyens` décrit seulement les moyens qu’elle peut vérifier elle-même.

### Vérifier avant de décider

- Conservez séparément le sujet délivré, sa règle, les reçus du registre et l’empreinte du parcours accepté avant la première tentative. Comparez les pièces reçues à ces références. Une empreinte calculée sur le seul dossier de l’élève ne permet pas de vérifier son origine. Relisez le sujet public face aux corrigés et tests réservés avant diffusion.
- Vérifiez nouveauté, contextes réellement distincts, aides et prérequis, y compris ceux propres à l’exercice. La valeur `null` de `rappel_immediat` signifie que l’information manque. `aide_signalee=false` indique qu’aucun signal d’aide prévu n’est enregistré. L’absence de signal ne démontre pas l’autonomie. Pour la tentative effectivement reprise, `autonomie_consignee` rapporte le champ du journal. `aide_exterieure` vaut `null` puisque le journal ne décrit pas cette source. `aides_revision` donne les aides de révision par compétence (`syntaxe`, `methode` ou `null` si non précisée). Ces repères ne créent aucune preuve. N’ajoutez pas ces champs du bilan aux fichiers de suivi.
- [Calcul des acquis et des pourcentages](fondations.md) · [Règles de séance](moteur.md) · [Réglages et transferts](personnalisation.md) · [Formats de données](schemas.md).
- Migrez sur une copie autorisée. `migrer` extrait une archive non probante. `controler --suivi` la rapproche des originaux. `fusionner` refuse les conflits. En cas de refus, conservez les pièces intactes. L’option `--sortie` crée un nouveau fichier. La commande `supprimer` efface le profil désigné après confirmation de son empreinte. Vérifiez la destination et gardez une sauvegarde indépendante.

</details>
