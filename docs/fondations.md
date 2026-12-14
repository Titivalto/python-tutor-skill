# Fondations de Python Tutor V1.3

**Fondations introduites en phase 2.** Pour la bêta, voir le [guide actuel](candidate.md). Le contrat d’épreuve `3.0.0` ajoute les capacités. Les documents `parcours` et `carte` portent le numéro `1.0.0`. Le profil portable accepte `1.0.0` et `1.1.0`. Toujours regarder le type avec la version. Les versions du catalogue, des exercices, des règles et du projet étudié évoluent séparément. Les [anciens contrats](schemas.md) restent lisibles.

## Essayer la démonstration isolée

À la racine de la copie de développement, utiliser l’environnement de test décrit dans le [guide](candidate.md). Les commandes suivantes lisent des exemples fictifs. Sans `--sortie`, les opérations de proposition, contrôle, migration et fusion écrivent seulement un bilan dans le terminal. Python s’exécute ici avec `-B` pour éviter les caches. Aucun serveur n’est nécessaire.

```sh
python -B scripts/profil.py moyens
python -B scripts/profil.py proposer assets/templates/capacites/catalogue.exemple.json --apprenant demo --objectif comprendre_application --capacite comprehension --capacite prediction --capacite explication --diagnostic rapide
python -B scripts/profil.py progression assets/templates/capacites/catalogue.exemple.json assets/templates/capacites/parcours.exemple.json --suivi assets/templates/capacites/suivi.exemple.json --ouvertures assets/templates/capacites/ouvertures.exemple.json --empreinte-confirmee fbe51b835bc53926c6b952eb2b5122e8a135d7835cdd67a9e28b56493ce3f5e7
python -B scripts/profil.py carte assets/templates/capacites/catalogue.exemple.json assets/templates/capacites/carte.exemple.json places-acceptables
python -B scripts/profil.py migrer assets/templates/suivi.exemple.json --catalogue assets/templates/catalogue.exemple.json --ouvertures assets/templates/ouvertures.exemple.json
python -B scripts/profil.py controler assets/templates/capacites/profil.exemple.json --suivi assets/templates/capacites/suivi.exemple.json --catalogue assets/templates/capacites/catalogue.exemple.json --ouvertures assets/templates/capacites/ouvertures.exemple.json
```

Le résultat attendu sur pièces est une expression comprise et maîtrisée, une prédiction fragile, une explication découverte et l’écriture hors objectif. La prochaine unité est `expliquer`. L’empreinte fournie ici est celle de cette seule démonstration. Un parcours réel exige l’empreinte retenue par le responsable avant les évaluations, dans un emplacement distinct des données modifiables par l’apprenant. Le calcul seul ne prouve ni l’identité du responsable ni l’antériorité de l’accord.

## 1. Choisir et réviser la cible

Répondre directement à une question isolée. Pour un parcours, partir des informations déjà données. Faire préciser le but si nécessaire, proposer un jalon et permettre l’acceptation, la modification ou l’ajout d’un objectif. Chaque occurrence de `--objectif` complète l’ensemble. Sans `--capacite`, le moteur propose l’union des capacités par défaut.

| Objectif | Capacités proposées au départ |
|---|---|
| `python` | Compréhension, explication, prédiction, modification, écriture, débogage |
| `comprendre_application` et `soutenance` | Compréhension, prédiction, explication, architecture |
| `creer_application` | Architecture, modification, écriture, débogage |
| `deboguer` | Prédiction, débogage, modification |
| `examen` | Compréhension, explication, prédiction |
| `notion` | Compréhension, prédiction. Préciser la notion avec `--notion` si connue |
| `optimiser` | Compréhension, optimisation |

Les valeurs répétées de `--capacite` remplacent cette liste. Utiliser les identifiants sans accents du [schéma](../assets/schemas/profil.schema.json). Les unités éligibles découlent du catalogue et du filtre de notion. Répéter `--unite lire=2 --unite predire` pour sélectionner précisément ces deux unités avec les poids 2 et 1. Cette liste remplace la sélection automatique. Une capacité demandée sans unité est signalée. Compléter le catalogue ou convenir d’une cible plus restreinte avant la mesure. Ne jamais présenter le résultat d’un sous-ensemble comme celui d’un programme complet.

La cible porte un pseudonyme, un identifiant, une révision, l’identité et l’empreinte du catalogue, les objectifs, les capacités et les poids. Une unité correspond à une seule combinaison **portée × notion × capacité** dans le catalogue. La portée est `python`, `bibliotheque.identifiant` ou `projet.identifiant`. L’identifiant d’unité relie la cible, la règle, le journal et la carte. Un doublon sémantique est rejeté même sous un autre identifiant. Chaque unité relève d’un domaine principal (`branche`).

Pour modifier la cible, utiliser une nouvelle `--revision` et conserver l’ancienne. La commande `comparer CATALOGUE ANCIENNE NOUVELLE` liste les périmètres, ajouts, retraits, changements de poids et l’intersection stable du même parcours, du même apprenant et du même catalogue. Pour comparer deux dates, limiter les deux calculs aux unités de cette intersection, avec leurs poids inchangés. Présenter aussi chaque résultat sur son périmètre d’origine. Un changement de périmètre ne mesure aucun apprentissage. Aucune équivalence automatique entre catalogues différents.

### Positionnement

Le niveau `debutant`, `intermediaire` ou `avance` est facultatif. `rapide` propose une tâche courte ciblée, `progressif` observe l’activité normale. Une tâche déjà expliquée sert d’entraînement. Un diagnostic qui prétend valider applique toutes les règles d’une épreuve. Un seul prochain pas est suggéré. Le moteur signale les prérequis obligatoires manquants, y compris hors cible, sans les intégrer d’office à la note.

La difficulté de départ reprend le plus haut niveau validé parmi les unités ciblées, à défaut la déclaration, puis débutant. Après deux dernières remises finales en échec ou avec aide, baisser la suggestion d’un cran. Après deux dernières réussites autonomes à 90 % ou plus et une validation au niveau retenu, essayer le cran suivant. Borner aux trois niveaux. Ce réglage est provisoire et réversible. L’effectif et le motif sont rendus. Il ne modifie aucun seuil et ne démontre aucun niveau général. Parmi les unités non validées accessibles, minimiser l’écart de difficulté, puis privilégier le poids supérieur et enfin l’identifiant croissant.

## 2. Vérifier une preuve avant de compter

Le [journal](../scripts/suivi.py) conserve les règles 2.x. Avec le contrat 3, chaque `competence.cible` doit correspondre à `regle_validation.cibles[id]`. La projection ordonnée du sujet contient la règle, les critères, les prérequis, les seuils et les exercices. Le reçu indépendant lie son empreinte au passage, au pseudonyme et à la version. Les contrôles comparent ces pièces, les débuts, les remises finales et l’arrêté. Une contradiction bloque le calcul sur pièces entier. Conserver les notes d’origine et résoudre l’écart avec l’émetteur. Une empreinte détecte une modification relative à une référence fiable. Elle ne signe aucun document.

1. Un passage de diagnostic, validation, examen ou synthèse peut fournir une preuve. Les prérequis doivent être validés avant l’ouverture. Une copie finale doit se rattacher à un passage documenté, avec contexte vérifié, autonomie annoncée, contenu inédit, réussite, critères pratiques respectés et observations couvrant les critères de l’exercice et de l’unité.
2. Un brouillon, une correction vue, un indice, un exercice d’entraînement ou un contenu déjà tenté empêchent le crédit autonome. Le contrôle canonique rapproche consigne, code initial et contraintes, indépendamment des titres, versions et identifiants. Le correcteur vérifie les paraphrases, les contextes réellement différents et les aides hors journal.
3. Vérifier le [type de tâche](../scripts/regles.py) pour chaque capacité. Un QCM seul ne suffit jamais. Lecture ou prédiction peuvent démontrer une compréhension. L’écriture requiert une fonction, un problème ou une synthèse qui l’évalue. Un travail transversal exige des critères distincts et des observations propres à chaque unité. Il ne compte qu’une fois par unité et une fois par tentative dans l’autonomie globale.
4. Pour chaque preuve `t` de l’unité `u`, calculer séparément les seuils effectifs bas, haut et de nombre par le **maximum** entre la règle de compétence applicable, la règle commune du passage et l’éventuel renforcement public propre à `u`. Pour le contrat 3, minima publics de 80 %, 90 % et 2 preuves. Les bornes sont inclusives. Les règles plus exigeantes priment. Un changement ultérieur ne réécrit aucune épreuve passée.
5. Pour l’ensemble retenu, exiger au moins le plus grand nombre effectif requis. Toutes les tentatives doivent atteindre leur propre seuil bas. Exiger autant de contenus et de contextes distincts que de tentatives. Au moins une preuve sans rappel immédiat, ou chacune si annoncé. Vérifier qu’aucune preuve n’a déjà servi à une validation antérieure de cette unité. Une nouvelle consolidation exige une nouvelle série. Le catalogue contrôle qu’un chemin de preuves reste possible, y compris lorsque trois démonstrations sont annoncées.
6. Le score de l’unité est le **minimum** des scores retenus. La maîtrise stricte exige que chaque preuve atteigne son seuil haut individuel. Si la série est admissible et qu’au moins une preuve reste sous son seuil haut, l’unité est fragile. Une validation fragile ouvre les suites compatibles. Une révision manquée invite à retravailler la notion sans retirer automatiquement l’acquis. Ne jamais étendre ce verdict à toute une famille.

La note d’épreuve suit un autre calcul. Avec `sᵢ` en pourcentage et `pᵢ` les points du barème public, elle vaut `Σ(pᵢ × sᵢ) / Σpᵢ`, arrondie au centième, demi supérieur. Inclure les remises finales prévues, même aidées ou insuffisantes. Une moyenne élevée ne compense aucune preuve manquante. Les contrôles ne déduisent pas la qualité sémantique d’une réponse à partir de sa seule note.

## 3. Calculer et interpréter la progression

Le calcul [parcours.py](../scripts/parcours.py) part du catalogue validé, de la cible confirmée et des pièces originales du responsable. Une proposition sans journal n’attribue aucune maîtrise. Depuis un profil, seule la cible correspondant à l’empreinte indépendante peut être extraite. Toutes les mentions historiques restent exclues du calcul.

| État de l’unité, par ordre de décision | Justification |
|---|---|
| Hors objectif | Unité absente de la cible. Poids effectif nul |
| Maîtrisé | Validation documentée au seuil haut individuel pour toute la série |
| Fragile | Validation documentée respectant tous les minima sans remplir le cas précédent |
| En cours | Tentative compatible observée, avec ou sans aide, sans validation suffisante |
| Découvert | Exposition explicitement inscrite dans `seances[].abordees`, sans tentative compatible |
| Non évalué | Aucune trace exploitable. Aucune note d’échec attribuée |

Pour une notion dans une portée, ignorer les capacités hors objectif. Aucune capacité restante donne hors objectif. Toutes maîtrisées donnent maîtrisé. Toutes validées dont au moins une fragile donnent fragile. Sinon une tentative ou une validation partielle donne en cours, puis une exposition donne découvert, puis non évalué. Les identifiants de séances, tentatives et preuves ainsi que les scores, dates, contextes et seuils des preuves retenues rendent chaque verdict vérifiable.

Pour l’ensemble des unités ciblées `U`, chaque poids `wᵤ` est un entier entre 1 et 1 000 000, égal à 1 par défaut, annoncé et figé avant évaluation. Le dénominateur `D = Σᵤ∈U wᵤ` inclut les unités non évaluées. Pour chaque ligne, le numérateur `N` additionne les poids des seules unités remplissant le critère. Le résultat est `100 × N / D`. Utiliser les valeurs entières jusqu’à l’arrondi final, `⌊(20 000 × N + D) / (2 × D)⌋ / 100`. Avec `D = 0`, afficher « sans objet » (`null`). Toujours afficher le périmètre, `N`, `D` et les unités sans mesure.

| Indicateur | Unités incluses dans le numérateur | Atelier du livre, poids égaux |
|---|---|---|
| Couverture | Découvert, en cours, fragile ou maîtrisé | 3/3 = 100 % |
| Évaluation | Remise finale compatible avec score et, si rattachée à une épreuve, passage documenté | 2/3 = 66,67 % |
| Validation | Fragile ou maîtrisé | 2/3 = 66,67 % |
| **Maîtrise stricte** | Maîtrisé seulement | **1/3 = 33,33 %** |

Recalculer sur les unités de chaque domaine et de chaque capacité. Le global prend l’union des unités uniques, sans moyenne des pourcentages des domaines. Dans l’exemple, les scores de lecture 100 et 90 donnent une note de 95 et une maîtrise à 90. Les prédictions à 90 et 80 donnent une note de 85 et une validation fragile à 80. L’explication a été abordée. L’écriture est exclue. Avec des poids choisis d’avance de 2, 1, 1, les quatre ratios deviennent 4/4, 3/4, 3/4 et 2/4. Avec cinq unités équipondérées respectivement maîtrisée, fragile, en cours mesurée, découverte et non évaluée, ils deviennent 80 %, 60 %, 40 % et 20 %.

Deux ratios séparés décrivent le travail. **Autonomie** = tentatives finales autonomes / tentatives finales compatibles dont l’aide est connue. Une tentative autonome peut échouer. **Rétention** = contrôles différés réussis en autonomie / contrôles différés évaluables. Un contrôle exige une révision liée à une tentative finale pertinente, sans rappel immédiat, commencée un jour local postérieur à une validation de cette unité. Dédupliquer par unité et tentative. Exclure les contenus déjà exposés, même sous un autre identifiant, les exercices sans identifiant de contexte, les contextes déjà tentés sur la même compétence et les réserves explicites sur l’inédit, le contexte ou l’autonomie annoncée. Un rappel ciblé peut fournir une observation de rétention sans reçu formel d’épreuve. Il ne valide aucune nouvelle maîtrise. Le journal reste consultable. Une reprise aidée ne fournit aucun succès autonome. Présenter les dates, les effectifs et les révisions sans mesure. Les modèles sans contrôle différé renvoient `null`. Aucun de ces ratios, aucun objectif de pourcentage, niveau déclaré, délai, fatigue ou degré de confiance n’ajoute de point à la maîtrise.


## 4. Lire une carte et vérifier les durées

La carte pédagogique du catalogue est acyclique. La [carte technique](../assets/schemas/carte.schema.json) sépare fonctions, classes, modules et fonctionnalités. Chaque nœud, lien et ancrage cite un document, une révision, une ligne et une méthode (`statique`, `execution` ou `hypothese`). L’identifiant du document est une étiquette sans droit d’ouverture. La carte d’exemple cite les fichiers de réservation du dépôt de développement par SHA-256 après conversion CRLF vers LF. Les tests vérifient les empreintes et les lignes.

Une arête va du dépendant vers la dépendance. Pour chercher des conséquences possibles, partir de la dépendance et remonter en sens inverse, en visitant chaque nœud au plus une fois. Ignorer les hypothèses, y compris les extrémités incertaines. Relier les unités affectées à leurs prérequis puis, par leur identifiant, aux preuves du bilan. La carte propose des points à vérifier. Elle ne modifie aucun acquis, ne lit aucun projet et ne prouve pas elle-même la vérité d’une source déclarée. Le contrôle automatique des effets réels relève du moteur pédagogique ultérieur.

Les durées de séance ne remplacent jamais un chronomètre. Pour chaque fenêtre de tentative, le minimum actif est l’actif mesuré si présent. Le minimum écoulé est le plus grand de l’actif et de l’écoulé connus. En l’absence de mesure, la contrainte est nulle et la valeur reste inconnue. Traiter les fenêtres par date de fin croissante. Compter la partie déjà couverte, puis réserver la durée supplémentaire le plus tard possible dans les intervalles disponibles. La somme de l’union est une borne inférieure. Vérifier chaque durée de séance fournie contre sa propre borne, sans écrire les champs manquants.

Ainsi deux tentatives disjointes de 240 secondes actives ne peuvent tenir en 60 secondes écoulées, même sans champ d’activité de séance. Deux fenêtres superposées peuvent partager de la durée. Les entiers JSON `240`, `240.0` et `24e1` ont la même valeur exacte. Une véritable fraction de seconde pour un champ entier reste invalide.

## 5. Migrer, fusionner et reprendre

L’[enveloppe portable](../assets/schemas/profil.schema.json) garde les parcours par révision et les mentions historiques séparées. Elle reste volontairement incomplète. Les originaux autorisés servent à reconstituer le contexte et à contrôler une décision. Aucun export de profil ne devient le registre du responsable.

| Source du suivi | Traitement | Ce qui reste à établir |
|---|---|---|
| 1.0.0 | Contrôle du schéma historique, conservation des mentions sans ordre inventé | Aucune ouverture déduite |
| 2.0.0 et 2.1.0 | Migration du journal seul, notes, refus et aides historiques | Pas d’autorité indépendante créée |
| 2.2.0 | Migration du journal seul ou contrôle lié avec catalogue et registre d’origine | Les acquis 2.2 restent vérifiables sur les pièces 2.2. Aucune conversion automatique en capacité 3 |
| 3.0.0 | Même séparation, recalcul natif sur pièces avec une cible confirmée | Un profil seul ne valide rien |
| Inconnu ou incohérent | Refus avant fusion, originaux inchangés | Demander un format reconnu ou les pièces manquantes |

1. Obtenir séparément les accords de traitement local, de conservation de code et de transmission éventuelle. Utiliser uniquement des fichiers locaux autorisés dans un dossier privé. Un import ne donne aucun droit. Les chemins et les autorisations proviennent de l’utilisateur ou de l’hôte. Conserver une copie intacte sous le contrôle du propriétaire selon la durée convenue.
2. Prévisualiser avec `migrer SUIVI` ou `controler PROFIL`. Pour rapprocher une archive précise du journal d’origine, ajouter `--suivi SUIVI` au contrôle. Sans journal, la concordance reste inconnue. Pour 2.2 et 3, ajouter `--catalogue CATALOGUE --ouvertures REGISTRE` si le responsable possède les originaux. Une contradiction entre pièces fournies bloque la conversion. Sans ces pièces, une archive reste une déclaration. Contrôler les exclusions avant d’exporter.
3. Pour les contrats 2.2 et 3.0, une note déclarée sans remise documentée bloque la migration du dossier. Conserver l’original protégé et faire rapprocher les pièces. Une empreinte publique 2.x est relue selon sa convention initiale, y compris les contraintes répétées après normalisation et les retours chariot isolés. Le traitement des doublons en 3.0 reste distinct. Pour un dossier migrable, les identifiants, notes déclarées exactes, états rapportés, tentatives référencées, dates et ordres disponibles, aides, résultats, révisions, rappels, références de séance, expositions explicitement consignées et consentement historique sont conservés dans `historique_non_probant`. Un refus de preuve conserve le statut `insuffisante` lorsqu’il existe. La sélection exclut code, réponses, commentaires, consignes libres, corrigés, parcours détaillé des projets, réglages d’épreuve et registre lui-même. Une empreinte du journal permet de le rapprocher de l’original. Si des informations manquent pour reprendre, demander seulement le fragment utile.
4. Si l’enregistrement est autorisé, ajouter `--sortie NOUVEAU_FICHIER`. L’écriture exclusive refuse tout écrasement. Le processus vide les tampons, demande la synchronisation, relit la structure et les octets puis renvoie leur SHA-256. Une erreur laisse l’écriture non confirmée. Un fichier incomplet peut subsister si le support échoue. Le vérifier séparément avant toute nouvelle tentative.
5. Pour reprendre ailleurs, transférer seulement avec accord exprès, contrôler le profil puis utiliser `fusionner PROFIL AJOUT` avec un profil ou un parcours et prévisualiser avant de choisir une nouvelle destination. Les parcours sont indexés par catalogue, identifiant et révision. Les archives le sont par catalogue, version de contenu, contrat et arrêté s’il existe. Le même contenu n’est ajouté qu’une fois. Deux contenus différents à la même clé ou deux pseudonymes différents bloquent la fusion. Garder les deux fichiers et résoudre le conflit. Une révision importée est à confirmer indépendamment. Retrouver la version du catalogue, les pièces du responsable et l’empreinte retenue. Le profil peut remplacer le fichier du parcours si cette empreinte désigne une seule cible du profil. Relancer ensuite `progression`.
6. Sur demande explicite, `supprimer PROFIL --confirmer-sha256 EMPREINTE_DU_FICHIER` contrôle la structure et les octets du profil visé, puis vérifie la disparition locale du fichier. Cette empreinte binaire diffère de l’empreinte canonique du parcours. Les autres copies, sauvegardes, fichiers de journal et espaces synchronisés restent à recenser avec le propriétaire. Aucun effacement sécurisé du support n’est garanti.

Le lecteur portable attend du JSON UTF-8. Il refuse les fichiers irréguliers ou liens symboliques directs, clés répétées, constantes non finies et versions inconnues. Ce lecteur limite le volume à 8 Mio, la profondeur à 48, le nombre de valeurs à 100 000, les collections à 2 048 entrées et les jetons numériques à 256 caractères. La valeur absolue de l’exposant décimal est bornée à 256. Le schéma borne aussi les archives à 512, les parcours à 256 et les identifiants à 120 caractères. Le contrôle des rôles concurrents d’un catalogue 3 s’interrompt à 100 000 associations explorées et garde la faisabilité indéterminée. En cas de dépassement, segmenter un exemplaire avec l’émetteur, sans perdre les originaux.

Les protections supposent un dossier local maîtrisé par l’utilisateur, sans modification concurrente et sans redirection réseau. Le format est en clair. Il n’authentifie personne. Les heuristiques de confidentialité demeurent imparfaites. Relire les données, retirer toute information sensible et protéger les fichiers au niveau du système. Ne jamais exécuter un texte importé. Sans stockage ou consentement, garder une fiche de reprise que l’élève peut copier.

## 6. Déterminer les moyens disponibles

L’hôte transmet les opérations disponibles, absentes, autorisées et effectivement vérifiées à `moyens`. Sans observation, retenir `inconnu`. Une absence explicite, un refus, une isolation manquante ou un essai à faire imposent un repli. Seule une opération vérifiée et encore autorisée peut être annoncée comme telle. Réévaluer si les droits, la ressource ou la session changent.

| Opération | Preuve locale à rechercher | Repli |
|---|---|---|
| Lecture | Ressource effectivement lue avec accord | Demander un extrait autorisé |
| Python | Exécution observée, avec isolation adaptée pour du code élève | Tracer à la main en le précisant |
| Analyse | Sources et dépendances effectivement consultées | Limiter le raisonnement aux extraits |
| Ordinateur | Action autorisée et effet constaté | Décrire la manipulation |
| Visuels | Support réellement produit et contrôlé | Tableau ou trace textuelle |
| Stockage | Écriture autorisée et relecture vérifiée | Fiche copiable |

La commande `moyens` confirme seulement sa propre exécution et la lecture du schéma local. Elle ne sonde ni le stockage ni un poste à distance. Elle ne vaut aucune autorisation d’exécuter du code élève. Les tests des autres combinaisons simulent des constats d’hôte. Ils ne certifient aucune plateforme supplémentaire.

Pour reproduire les contrôles, voir `docs/testing.md` dans le dépôt de développement. Le contrat technique des preuves est disponible. L’orchestration pédagogique, les vérifications sur projet, les révisions adaptatives, les transferts et la validation humaine restent des phases distinctes.
