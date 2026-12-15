# Démarrer avec Lite · Quick start

[Installation rapide](INSTALLATION.fr.md) · [English setup](INSTALLATION.en.md) · [Benchmark](BENCHMARK.md)

[Français](README.fr.md) · [English](README.md) · [Essais](docs/lite.md)

## Par copier-coller

1. Ouvre [GUIDE.txt](python-tutor-lite/GUIDE.txt) en texte brut. Copie son contenu entier.
2. Commence une conversation vide. Colle le texte et écris ta question en dessous **avant l’envoi**. Si ton interface en fait une pièce jointe, colle les paragraphes en deux fois dans le même message et vérifie que le texte est visible.
3. Essaie « Je débute. Avec un exemple distinct, explique la différence entre afficher et renvoyer. » Pour chercher seul, demande ensuite « Une seule question pour me guider, sans résultat. »

Si l’interface propose l’import de texte, joins seulement `GUIDE.txt` et demande de le lire avant ta question. La prise en compte des fichiers dépend du service. Les essais web ont porté sur le collage.

Une reprise peut tenir en six champs. Note l’objectif, l’état d’une éventuelle épreuve, l’essai, le rôle de l’auteur, l’aide et la prochaine étape. Relis et anonymise la fiche. Une reprise est une déclaration, sans valeur de validation. Évite les identités, le code confidentiel et les sujets d’épreuve. Effacer un fichier local ne supprime pas les copies déjà confiées à un service.

## Facultatif pour un client de skills

Vérifie la provenance et le SHA-256 du ZIP Lite. Décompresse uniquement `python-tutor-lite/` dans `.agents/skills/` d’un projet d’essai. Ouvre une nouvelle conversation et appelle `$python-tutor-lite` si proposé. Pour retirer Lite, enlève seulement ce dossier d’essai. La racine du dépôt contient toujours la version historique. Son installateur et son nom `python-tutor` lui sont réservés. La version Lite figure dans `LITE_VERSION`.

## Quick start in English

Copy all of [GUIDE.txt](python-tutor-lite/GUIDE.txt). Start an empty chat. Paste the guide, add your question underneath and send both together. If the service converts a long paste into an attachment, paste in two parts before sending. Text uploads depend on the service and were not qualified. The guide is in French and asks the assistant to use your language. Only French responses were assessed.

For clients supporting project skills, verify the Lite ZIP and extract the inner folder to `.agents/skills/python-tutor-lite/` in a test project. Restart the conversation. Select `$python-tutor-lite` if listed. To uninstall, remove just that folder. Avoid real assessments, personal data and confidential code. A copied summary cannot establish mastery.

## Tests

Depuis la racine du dépôt, `python -B -m unittest discover -s tests -v` contrôle Lite avec la bibliothèque standard. La suite historique sous `evals/` conserve ses dépendances et sa procédure propres. The Lite tests check the package and instructions. They do not measure student learning.
