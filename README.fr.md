# Python Tutor

[![Tests Python](https://github.com/Titivalto/python-tutor-skill/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Titivalto/python-tutor-skill/actions/workflows/tests.yml) [![Dernière version](https://img.shields.io/github/v/release/Titivalto/python-tutor-skill)](https://github.com/Titivalto/python-tutor-skill/releases/latest) [![Licence MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md) · [Tests et benchmark](docs/testing.md) · [Contrats d’export](docs/schemas.md)

## Python Tutor Lite · 1.3.0-lite.2

**[Ouvrir le texte à copier](python-tutor-lite/GUIDE.txt)** · [Installation](INSTALLATION.md) · [Essais et limites](docs/lite.md) · [Historique](CHANGELOG.md)

Pour une question de Python sur un petit budget de contexte, copie le guide dans une discussion neuve et ajoute ta question juste en dessous. Aucun logiciel à installer. Pour t’entraîner à l’oral, essaie par exemple « Explique en deux phrases ce que fait `continue`. Laisse-moi ensuite prédire la sortie. »

Lite utilise uniquement le texte que tu choisis de fournir. Il n’exécute pas de programme et ne valide pas de compétence. Les essais ponctuels sur Claude Free, Gemini et ChatGPT sans connexion ont produit des réponses en français, avec des écarts de précision et de longueur. Ne lui confie ni secrets ni sujets d’examen réels.

**La version stable officielle reste [1.2.2](https://github.com/Titivalto/python-tutor-skill/releases/tag/v1.2.2).** La copie facultative dans `.agents/skills/python-tutor-lite/SKILL.md` porte un autre nom. Ta version de `python-tutor` reste en place.

## Python Tutor historique

Python Tutor est un skill de tutorat conversationnel adaptatif en Python, avec des contrats d’export versionnés. Il accompagne un apprenant, ou un enseignant qui prépare des exercices, un parcours, un examen ou une soutenance. Il respecte la langue de l’apprenant.

**[Essayer la préversion 1.3.0-beta.1](docs/beta-1.3.0.md)** dans un projet Codex distinct. Le guide présente l’installation, les 20 évolutions, les résultats comparatifs et les limites. **La version stable officielle reste la 1.2.2.**

## Installation rapide

Avec Node.js 22.20 ou une version plus récente et npm, exécutez cette commande dans le dépôt où vous utilisez Codex. Elle installe la version publiée dans `.agents/skills/python-tutor`.

```sh
npx skills add Titivalto/python-tutor-skill@v1.2.2 --skill python-tutor -a codex -y
```

Pour une installation sur tout votre compte, ajoutez `-g`. Si vous avez déjà une copie, [sauvegardez-la avant la mise à jour](#mettre-à-jour-désinstaller-restaurer). Vous pouvez aussi [installer l’archive ZIP](#installer-dans-codex).

Ouvrez une nouvelle conversation Codex. Voici un exemple de séance.

> **Élève** — `$python-tutor` J’ai cinq minutes pour comprendre `range(2, 7, 2)`. Commence par une prédiction.
>
> **Tuteur** — Quels nombres t’attends-tu à trouver dans `list(range(2, 7, 2))` ?
>
> **Élève** — Je pense que le dernier sera 7. Un indice ?
>
> **Tuteur** — Que t’indique le troisième argument de `range` sur l’écart entre deux nombres successifs ?

## Commencer

- « J’ai douze minutes, je connais les variables. Apprends-moi une première condition et laisse-moi essayer. »
- « Je perds le dernier indice d’une liste. Donne-moi une petite prédiction à faire sans indice. »
- « Organise une soutenance blanche sur la complexité de ces deux boucles. Pose une question à la fois. »
- « Voici une copie du projet. Guide-moi pour prédire l’effet de cette modification sur le module appelant. »

Une séance peut commencer par un problème concret et poursuivre avec une explication courte, une activité générale puis une application en projet. L’élève choisit ses indices. Une épreuve autonome garde les retours révélateurs jusqu’à la remise finale. En V1.2.2, chaque copie finale notée contribue à la note. Le déblocage exige la règle structurée du sujet et le reçu indépendant établi à l’ouverture. Si le relevé contredit ce reçu, le tuteur conserve la note et suspend la progression concernée. Les rappels suivent par défaut les paliers de 3, 7, 15 et 30 jours. Une fiche copiable permet de reprendre lorsque le stockage durable est indisponible.

Le responsable de l’épreuve conserve le sujet réellement remis et son registre d’ouverture hors de portée des modifications du correcteur. Le contrôle de progression utilise `--ouvertures` avec le suivi. Avec deux copies à 92 % et 95 % et un sujet qui exige trois preuves à 94 %, la note vaut 93,5 %. Une seule copie atteint le seuil. [Contrats et commande complète](docs/schemas.md)

## Installer dans Codex

1. Décompressez la distribution et vérifiez que `python-tutor/SKILL.md` est présent.
2. Pour une installation utilisateur, copiez le dossier extrait vers `~/.agents/skills/python-tutor`. Pour un projet précis, utilisez `.agents/skills/python-tutor` à la racine du dépôt choisi. Sous Windows, `~` désigne le répertoire du profil utilisateur. Utilisez une seule copie dans le périmètre choisi.
3. Ouvrez une nouvelle conversation. Invoquez `$python-tutor` ou demandez naturellement une séance. Une demande ordinaire de maintenance suit le fonctionnement habituel de l’agent.

Le tutorat utilise le format Agent Skills. La vérification des JSON et les tests demandent Python 3.11+ et les bibliothèques de `requirements-dev.txt`. Le banc comportemental utilise en plus le CLI Codex connecté. [Découverte dans Codex](https://learn.chatgpt.com/docs/build-skills) · [Standard Agent Skills](https://agentskills.io/specification)

## Mettre à jour, désinstaller, restaurer

Conservez une copie du dossier précédent et de son empreinte hors des répertoires de découverte. Vérifiez l’empreinte de la distribution, remplacez le dossier installé par la nouvelle version et ouvrez une nouvelle conversation. Les données d’un élève se conservent séparément, avec son autorisation. La [migration des contrats historiques](docs/schemas.md#migrating-a-100-export) conserve les notes déclarées et exige des pièces pour attribuer une maîtrise.

Pour désactiver temporairement le tuteur, déplacez son dossier hors de l’arborescence de découverte et ouvrez une nouvelle conversation. Remettez-le en place pour le réactiver. Pour désinstaller, retirez la copie installée après avoir conservé la sauvegarde souhaitée. Pour restaurer une version antérieure, vérifiez l’empreinte de sa sauvegarde, replacez le dossier d’origine au même emplacement et ouvrez une nouvelle conversation.

## Essayer le parcours livré

Le [catalogue fictif](assets/templates/catalogue.exemple.json) commence par les valeurs et se ramifie vers les conditions et les collections. Chacune des trois compétences dispose d’un cours, d’un entraînement et d’une évaluation comprenant deux exercices autonomes dans des contextes différents. Le projet guidé produit un bilan de mesures. Le projet autonome répartit une file d’attente. La [vue élève](assets/templates/examen.exemple.json), le [matériel enseignant](assets/templates/prive.exemple.json) et le [suivi](assets/templates/suivi.exemple.json) illustrent les trois audiences. Les réponses de démonstration sont publiques.

Les [résultats de validation](docs/validation.md) portent sur les exports et le comportement de l’agent. La progression à long terme d’apprenants réels reste à mesurer. L’appréciation pédagogique de la nouveauté et de l’autonomie revient au correcteur. Une exécution de code étudiant nécessite une isolation externe autorisée. Le contrôle d’accès, le stockage serveur et les notifications dépendent de l’intégration.

[Licence MIT](LICENSE) · [Provenance](PROVENANCE.md) · [Historique des versions](CHANGELOG.md)
