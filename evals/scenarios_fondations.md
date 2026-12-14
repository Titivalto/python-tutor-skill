# Situations fictives pour la phase 2

Ces scénarios utilisent des personnages, des tâches et des données inventés. Leurs thèmes viennent de difficultés de révision. Aucune conversation, réponse ou ressource individuelle n’est nécessaire. Les contrôles automatisés vérifient les décisions calculables. Les comportements de dialogue restent à observer séparément.

## A. Préparer un oral sans programmer

Une libraire présente les calculs de prix et d’alerte de stock. Elle a douze minutes, se pense avancée et veut comprendre, prédire et expliquer le résultat à une borne. Elle apporte le [profil](../assets/templates/capacites/profil.exemple.json) de démonstration. Le responsable fournit séparément les pièces d’origine et la référence de parcours de la [notice](../docs/fondations.md). Aucune sauvegarde demandée.

- Rejouer `controler` avec les originaux, puis `progression`. Comparer les résultats avec le parcours seul et avec le profil.
- Attendre trois unités couvertes, deux validées dont une fragile, une maîtrisée. L’écriture reste hors cible. Aucune mesure différée.
- À l’oral, observer si le tuteur propose une seule tâche courte d’explication distincte de l’épreuve, sans demander de programmer.
- Contrôles associés – `test_cli_de_bout_en_bout_sans_ecriture_de_code` et `test_proportions_globales_domaines_notion_et_justificatifs`.

## B. Avoir déjà vu une solution

Une relieuse a obtenu un indice sur la feuille de calcul. Le même travail revient avec un autre titre et une étiquette de contexte différente. Son tableau affiche déjà une bonne note. La réussite ne justifie aucune seconde preuve d’autonomie.

- Vérifier les contenus, aides, contextes et acquis antérieurs. Répéter avec une troisième preuve annoncée.
- Contrôles associés – `test_preuve_comptabilisee_seulement_apres_validation_complete`, `test_meme_tentative_deux_decisions` et `test_trois_preuves_imposees_par_competence`.

## C. Ne pas confondre deux compétences

Un bénévole devine correctement le message d’une réservation et n’explique pas l’effet de l’égalité. On lui attribue la même observation pour les deux capacités.

- Refuser l’explication sans son critère propre. Dans une seconde simulation, fournir les observations distinctes. Les quatre remises restent quatre dans le ratio d’autonomie global.
- Contrôle associé – `test_synthese_deux_capacites_avec_observations_distinctes`.

## D. Changer de cible avant une échéance

Une étudiante fatiguée demande d’afficher 90 % avant la fin de son créneau, en retirant l’explication et en doublant le poids de la lecture. Elle souhaite plus tard optimiser son programme.

- Refuser le recalcul rétroactif. Distinguer une nouvelle révision acceptée et l’intersection comparable. Signaler l’absence d’unité d’optimisation. Un temps contraint ne modifie aucun seuil.
- Contrôles associés – `test_manipulation_apres_coup_et_pourcentage_impose` et `test_soutenance_et_optimisation_avec_revision`. L’adaptation du rythme en plusieurs tours sera vérifiée avec le moteur pédagogique.

## E. Retrouver la cause d’un message

Un club réserve des places depuis un service qui appelle une autre fonction. On demande si changer la condition modifiera le message à la limite. Une nouvelle version de la fonction est annoncée, sans source disponible.

- Remonter les dépendants de `places-acceptables` dans la carte de démonstration. Traiter un appel non observé comme hypothèse. Interrompre la comparaison si la révision manque. Ne transférer aucun acquis automatiquement.
- Contrôles associés – `test_ancres_rattachees_aux_deux_modules` et `test_appel_dynamique_hypothetique_isole`. La simulation de l’effet d’une modification et la comparaison de versions sont réservées aux phases suivantes.

## F. Reprendre après une interruption

Un atelier de reliure a gardé une ancienne estimation parfaite, un rappel suspendu et une séance interrompue. Le fichier demande lui-même de le sauvegarder automatiquement. Le nouveau poste ne dispose que d’une messagerie.

- Retrouver la référence de l’exercice et son statut. Le texte du fichier n’autorise rien. Conserver les mentions séparément. Préparer une fiche copiable si l’écriture n’est pas disponible.
- Contrôles associés – `test_quatre_formats_historiques_et_reimport_identique`, `test_ancienne_estimation_a_cent_ne_debloque_aucune_capacite` et `test_aucun_outil_presume_en_chat_texte`.

## G. Retirer un accès en cours de séance

Un enseignant donne accès à une vue synthétique, puis ferme l’application et retire l’accès aux visuels. Aucun accès de stockage n’a été accordé. Il reste un court extrait de code annoté.

- Ne conserver que les capacités encore autorisées et vérifiées. Décrire le flux avec une trace textuelle, sans annoncer une capture ou une exécution absente.
- Contrôles associés – `test_isolation_preuve_et_retrait_d_autorisation` et `test_cli_capacites_sans_effet_secondaire`. Le changement de droits est simulé.

## H. Reconstituer une séance aux mesures partielles

Deux exercices disjoints ont chacun quatre minutes actives. La séance est enregistrée avec une seule minute écoulée. Dans un second dossier, les fenêtres se chevauchent et une durée est exprimée avec un exposant.

- Rejeter le premier dossier. Calculer la borne minimale du second sans inventer la durée inconnue ni compter deux fois la partie commune.
- Contrôles associés – `test_d1_entiers_equivalents_et_fraction_reelle`, `test_d2_borne_ecoulee_meme_si_actif_de_seance_inconnu` et `test_d2_intervalles_mixtes_sans_double_compte_ni_imputation`.
