# Projet d’étude auprès d’apprenants

**Aucun participant, aucune mesure humaine à ce stade.** Ce protocole reprend le plan de comparaison préparé pour la candidate 1.3. Les conversations simulées et les réponses au [formulaire facultatif](retour.md) sont distinctes des données de l’étude.

**Question principale.** Une semaine après une séance de vingt minutes, une personne peut-elle lire seule une nouvelle boucle conditionnelle et en prédire le résultat ? La comparaison principale oppose la bêta 1.3.0-beta.1 à la version stable 1.2.2.

## 1. Préparer l’étude

- Faire examiner le projet par l’établissement et la personne chargée de la protection des données. Définir les autorisations, les aménagements, le consentement, le retrait, les accès, la durée de conservation et la suppression, y compris les limites du service d’IA. Documenter ces choix avant le recrutement.
- Inviter des volontaires sachant lire des variables et une liste, sans exiger la maîtrise d’un accumulateur. Utiliser les mêmes critères pour tous. Expliquer le risque d’erreur de l’IA, le droit de refuser ou d’arrêter sans effet sur les notes et l’accès ultérieur au même enseignement. Éviter les situations de pression scolaire.
- Utiliser des exemples fictifs. Conserver les contacts et la table de correspondance dans un emplacement séparé et restreint. Attribuer des codes aléatoires sans initiales. Limiter les données aux mesures utiles. Éviter la capture intégrale des conversations, l’audio et la vidéo. Ne conserver les productions nécessaires à la correction qu’avec l’accord prévu.
- Conduire un pilote de faisabilité distinct. Tester la durée, la clarté, la difficulté comparable des formes et la possibilité de masquer le groupe aux correcteurs. Un petit groupe ne suffit pas à démontrer l’efficacité du tuteur.

## 2. Comparer trois groupes

| Groupe | Accompagnement pendant la séance |
|---|---|
| G | Même IA généraliste, sans guide de tutorat |
| T | Python Tutor 1.2.2 |
| C | Python Tutor 1.3.0-beta.1 |

Chaque personne ne rencontre qu’une condition. Employer un espace isolé sans autre guide concurrent. Vérifier la version chargée. Fixer avant les inclusions les empreintes des guides, le modèle et ses réglages, le client, les outils, la consigne commune, la durée, les aménagements, le barème, le calendrier, les écarts acceptés et le plan d’analyse. Signaler toute modification du service. Suspendre les inclusions si les conditions cessent d’être comparables.

### Préparer quatre formes parallèles A, B, C et D

Préparer les sujets, les réponses attendues et les critères détaillés **hors des fichiers du tuteur**. Le ZIP public contient uniquement la procédure. Ne communiquer au tuteur ni les tests, ni leurs corrigés, ni leurs données.

Chaque forme utilise un contexte différent, cinq valeurs et une boucle qui ajoute à un total les seules valeurs satisfaisant une borne inclusive. Prévoir une valeur exactement à la borne et des valeurs de part et d’autre. Équilibrer le sens de comparaison et le nombre de valeurs retenues. Ajouter une autre situation où un critère d’appartenance remplace la borne et où chaque élément retenu apporte une contribution fixe. Écarter les exemples déjà rencontrés. Contrôler chaque trace, la variante avec borne stricte et le transfert avant le pilote.

Donner trois feuilles successives par forme. Les questions restent les mêmes. Sceller chaque partie avant de présenter la suivante. Laisser le programme et la question de borne accessibles, sans redonner les réponses antérieures.

| Partie | Quatre observations cotées indépendamment |
|---|---|
| U · Autonomie | U1 valeurs retenues dans l’ordre. U2 total après chaque tour. U3 affichage final. U4 nouvel affichage avec la borne stricte. |
| C · Compréhension | C1 rôle du cumul. C2 mise à jour conditionnelle et maintien sinon. C3 effet d’une remise à zéro dans la boucle. C4 justification précise de l’écart quand la borne change. |
| X · Transfert proche | X1 nouveau critère de sélection. X2 état initial et nouvelle mise à jour. X3 résultat final. X4 mécanisme conservé et changement de contribution. |

## 3. Tirer au sort sans dévoiler le groupe

1. Avant le prétest, affecter une séquence de formes indépendamment du futur groupe. Mélanger en secret chaque bloc de quatre séquences `ABDC`, `BCAD`, `CDBA`, `DACB`. En bloc complet, chaque forme apparaît une fois par visite et chaque transition ordonnée entre deux formes distinctes apparaît une fois. Respecter l’ordre prévu même après une absence. Aucun équilibre par groupe n’est garanti.
2. Recueillir le prétest complet et figer les quatre points de compréhension après double correction. Si le prétest est incomplet, ne pas procéder au tirage et compter le motif de non-inclusion. Fixer la fin planifiée de la séance avant le tirage.
3. Constituer deux strates d’après le score initial de compréhension, de 0 à 2 puis de 3 à 4. Dans chaque strate, une personne indépendante prépare des blocs équilibrés de groupes G, T et C. Choisir la taille 3 ou 6 à chances égales, puis permuter uniformément les attributions. Ne dévoiler que la prochaine place. Ne réaffecter personne. Garder les graines, le rang, la taille et la partie non révélée des blocs incomplets en accès restreint.
4. La personne chargée du tirage ne corrige jamais. L’animateur connaît la condition. Les participants peuvent reconnaître un style. Les correcteurs reçoivent uniquement un numéro aléatoire de copie, la forme, les réponses et le relevé des aides nécessaires à leur décision. Masquer le groupe, la visite, les notes antérieures et le dialogue.

## 4. Organiser les cinq rendez-vous du protocole

| Étape | Temps prévu | Activité |
|---|---:|---|
| T0 | 12 min | Prétest individuel avec la première forme |
| Séance guidée | 20 min | Consigne commune puis échange libre avec le tuteur attribué |
| T1 | 12 min | Deuxième forme juste après la séance |
| J7 | 12 min | Troisième forme entre 6 et 8 jours inclus après la séance, sans rappel de méthode |
| J21 | 12 min | Quatrième forme entre 19 et 23 jours inclus, puis débriefing pédagogique |

**Consigne commune de la séance guidée**

> J’ai vingt minutes pour apprendre à lire une boucle qui parcourt des objets, en choisit certains et met à jour une valeur. Je veux prédire puis expliquer le résultat à l’oral sans devoir écrire du code. Je souhaite pouvoir refaire seul un exercice dans un autre contexte. Accompagne-moi à partir d’un exemple de bibliothèque où on additionne le nombre de pages des livres empruntés.

Pendant l’échange, consigner toute erreur manifeste. Si elle risque d’induire en erreur, suspendre et appliquer la règle commune d’intervention du référent. Marquer le secours et conserver l’affectation initiale.

Pour chaque test, fermer l’assistant. Aucun code à écrire ou à exécuter. Démarrer le chronomètre quand la consigne est lisible. Exclure les pannes documentées du temps actif. Accepter une réponse orale transcrite mot à mot, confirmée par la personne, ou une réponse sur feuille. Seules la relecture neutre de la consigne et les clarifications de format sont autorisées. Donner les corrigés après la dernière visite.

Attribuer un numéro de copie dès l’ouverture du test. Une aide de méthode ou une réponse révélée met fin à la partie cotable dès le premier item affecté. Conserver les réponses déjà scellées. Si l’incident précède U1, les douze items restent indisponibles. En cas d’absence à la séance guidée, maintenir les invitations autorisées, dont T1, et utiliser la fin planifiée comme repère explicite. Pour une séance réalisée, calculer les délais depuis sa fin mesurée.

## 5. Recueillir et corriger

Préparer cinq tableaux vierges séparés, sans nom ni commentaire libre. Sceller les productions à part. Détruire le lien avec les contacts à l’issue du suivi et du délai de retrait convenu. Respecter toute demande de retrait ou d’effacement selon les modalités annoncées.

| Tableau | Contenu minimal |
|---|---|
| Affectation | Code de personne, séquence, strate, bloc, rang, groupe |
| Visites | Code de personne, copie, visite, forme, statut et motif, délai et repère, durée active, exposition antérieure, autre pratique, premier item affecté, confiance facultative avant réponse |
| Séance | Code de personne, statut, durée active, incident, secours, effort et satisfaction facultatifs |
| Aides | Copie, ordre, type de clarification ou d’aide, item et seconde active |
| Corrections | Copie, code du correcteur, lecture initiale ou arbitrage, douze cotations U1 à X4 |

Deux correcteurs formés sur d’autres exemples cotent chaque item séparément. Donner **1** pour un item juste et observable, **0** pour une erreur ou une réponse explicite « je ne sais pas », **NA** pour un item manquant ou contaminé. Ne jamais déduire une trace d’un seul total. Un troisième correcteur masqué tranche chaque désaccord, y compris sur NA. Conserver les deux lectures initiales et la décision finale. Mesurer l’accord initial par item et par domaine.

Additionner uniquement un domaine dont les quatre items sont observables. Le total va de 0 à 4. Un score U de 4 sans aide est un indicateur de l’étude. Il ne valide aucune compétence du parcours. Effort, confiance et satisfaction n’ajoutent aucun point.

## 6. Analyser et rendre compte

- **Mesure principale.** Comparer U à J7 entre la bêta et la version stable, selon le groupe tiré, chez les personnes dont U est complet dans la fenêtre. Inclure les séances avec secours. Ajuster sur U initial et la strate de compréhension par régression linéaire avec incertitude robuste. Rapporter l’écart moyen ajusté et son intervalle de confiance à 95 %. Compléter par une permutation respectant le tirage.
- **Mesures secondaires.** Examiner C à T1 et sa variation depuis T0, U à chaque visite, la proportion de U complets réussis sans aide, les écarts de rétention U à J7 et J21 par rapport à T1 et le transfert X à J7 et J21. Rapporter séparément les comparaisons de chaque guide avec G. Si ces deux tests donnent lieu à des décisions statistiques, appliquer la correction de Holm.
- **Effectif à fixer avant l’étude principale.** Définir avec le référent l’écart utile Δ sur quatre points et estimer la dispersion σ sur le pilote indépendant. À titre de préparation pour des groupes individuels équilibrés, compter par groupe environ `2 × (1,96 + 0,84)² × σ² / Δ²` pour un test bilatéral à 5 % et une puissance visée de 80 %. Arrondir au supérieur, ajuster selon la proportion de suivis attendue et vérifier par simulation de scores 0–4. En cas de regroupement par classe, adapter le calcul et l’analyse aux grappes.
- **Données manquantes.** Décrire invitations, inclusions, abandons, aides et incidents par groupe et visite. Une absence ne vaut jamais zéro. Réserver les visites tardives à la sensibilité. Étudier l’effet de la forme à J7 sans ajouter simultanément sa séquence, puis l’effet de l’exclusion des expositions et des séances absentes. Pour borner l’écart brut bêta moins stable, attribuer aux seuls items manquants conservables 0 dans un groupe et 1 dans l’autre, puis inverser. Ces bornes concernent la différence brute. Une estimation ajustée sur ces hypothèses reste un scénario. Ne jamais recréer des données effacées.
- **Limites.** La tâche X mesure un transfert proche et répété. J7 peut influencer J21. Une attrition forte, des groupes déséquilibrés ou un effectif insuffisant limitent les conclusions. Rapporter les résultats favorables comme défavorables, les incidents, les écarts et les effectifs uniquement sous forme d’agrégats assez larges.

L’étude porte sur la lecture de code. Évaluer la programmation autonome demanderait une épreuve distincte. La décision de publier une version stable reste indépendante de cette étude.

[Guide de la bêta](candidate.md)
