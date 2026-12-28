# Litorne sur M5 · Contrôle de la forme des retours Python

28 décembre 2026 · Branche locale `experimental/neon-m5-e` · [144 mesures](axe-e-m5.csv) · [Contrôle de débit](axe-e-m5-debit.csv) · [Contrôles synthétiques](axe-e-m5-extraits.csv) · [Étude de C et D2](axe-d-m5.md)

**E récupère 13 cas sur 192 à chaque passage, tous sur deux tickets connus.** Le total passe de 507/576 (88,0 %) à 546/576 (94,8 %), soit **+6,8 points**. Les trois passages reproduisent les mêmes résultats. Aucun cas réussi avec C+D2 n'est perdu. Les neuf séries de huit tickets franchissent les seuils avec E, contre six avec C+D2.

Le nombre de modules complets reste à **16/24 par passage**. La durée médiane passe de 10,70 à 10,88 s, sans supplément de requêtes ni de jetons. On ne peut pas conclure à un gain de vitesse.

**Décision.** Garder E facultatif et expérimental. Sur les 42 erreurs synthétiques indépendantes présentées dans leur formulation d'origine, E ne corrige rien. Les 42 témoins corrects ou ambigus restent inchangés. Un diagnostic séparé montre l'intérêt de fournir explicitement la forme de retour attendue.

## Ce que vérifie E

C fixe les coûts de planification de DFlash. D2 corrige localement un nom de fonction différent de l'énoncé et peut demander à Gemma de citer une annotation incompatible avec Python 3.9. Dans les deux configurations, ces deux mécanismes restent actifs. L'option [`--repair-returns`](api.md#experimental-python-return-checks) ajoute un contrôle dans le client Python après D2.

- **Objets.** Pour une liste d'objets explicitement demandée, une projection de valeurs telle que `[d[k] for k in keys]` perd les clés du dictionnaire local. La correction conserve les clés avec `{k: d[k] for k in keys}`.
- **Compteurs.** Quand l'énoncé demande un total par identifiant dans un ordre donné, la création et l'ajout d'un vecteur pour chaque groupe peuvent produire une matrice. La correction crée le vecteur une seule fois et le réutilise pour les incréments unitaires.

E s'appuie sur le texte déjà lu et sur l'arbre syntaxique de la réponse. Il vérifie la signature, le champ de sortie, les sites de retour et les usages des variables concernées. Après une édition, il compare l'arbre obtenu à l'arbre attendu. Aucun module généré n'est exécuté par le client. Le test fonctionnel se déroule ensuite, séparément.

## Comparaison sur les 24 tickets

Les trois séries reprennent les huit historiques H, les huit inédits N du [banc Neon](neon-m5.md) et les huit tickets V de validation de D2. **Ces 24 énoncés étaient connus avant le développement de E.** V a été écrit à l'aveugle pour D2. Les erreurs de V1 et V7 ont motivé les deux corrections de E.

Les durées sont en secondes, tests inclus. Un module complet réussit ses huit cas. Chaque passage sur huit tickets doit fournir huit lectures exactes et huit réponses exploitables en moins de 90 s chacune, au moins quatre modules complets et au moins 53/64 cas.

| Jeu | Variante | Cas | Modules complets | Exploitables < 90 s | Médiane | p75 | Max. | Séries conformes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Historiques | C+D2 | 177/192 | 12/24 | 24/24 | 12,63 | 13,91 | 16,71 | 3/3 |
| Historiques | C+D2+E | 177/192 | 12/24 | 24/24 | 11,82 | 13,83 | 16,57 | 3/3 |
| Inédits réutilisés | C+D2 | 189/192 | 21/24 | 24/24 | 10,70 | 11,65 | 20,34 | 3/3 |
| Inédits réutilisés | C+D2+E | 189/192 | 21/24 | 24/24 | 11,05 | 12,06 | 20,76 | 3/3 |
| Validation de D2 | C+D2 | 141/192 | 15/24 | 24/24 | 9,20 | 12,35 | 25,12 | 0/3 |
| Validation de D2 | C+D2+E | 180/192 | 15/24 | 24/24 | 9,07 | 12,49 | 25,82 | 3/3 |
| Ensemble | C+D2 | 507/576 | 48/72 | 72/72 | 10,70 | 13,24 | 25,12 | 6/9 |
| Ensemble | C+D2+E | 546/576 | 48/72 | 72/72 | 10,88 | 13,05 | 25,82 | 9/9 |

Pour chaque passage, les colonnes donnent **réponses exploitables dans le délai · modules complets · cas réussis**.

| Jeu | Variante | Passage 1 | Passage 2 | Passage 3 |
| --- | --- | ---: | ---: | ---: |
| Historiques | C+D2 | 8 · 4 · 59 | 8 · 4 · 59 | 8 · 4 · 59 |
| Historiques | C+D2+E | 8 · 4 · 59 | 8 · 4 · 59 | 8 · 4 · 59 |
| Inédits réutilisés | C+D2 | 8 · 7 · 63 | 8 · 7 · 63 | 8 · 7 · 63 |
| Inédits réutilisés | C+D2+E | 8 · 7 · 63 | 8 · 7 · 63 | 8 · 7 · 63 |
| Validation de D2 | C+D2 | 8 · 5 · 47 | 8 · 5 · 47 | 8 · 5 · 47 |
| Validation de D2 | C+D2+E | 8 · 5 · 60 | 8 · 5 · 60 | 8 · 5 · 60 |

## Gains par ticket

Chaque score porte sur 24 cas, soit les huit mêmes cas répétés trois fois. Les temps sont les médianes de ces trois observations. Les numéros de cas manqués renvoient à leur position dans la colonne `cas_detail` du CSV.

| Ticket | C+D2 | Avec E | Gain | E appliqué | C+D2, s | Avec E, s | Cas manqués après E |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| H1 · Fusion JSON | 21 | 21 | 0 | 0/3 | 5,64 | 5,24 | 1 |
| H2 · Centimes | 24 | 24 | 0 | 0/3 | 13,47 | 14,05 | — |
| H3 · Flux SSE | 18 | 18 | 0 | 0/3 | 10,31 | 10,93 | 2, 3 |
| H4 · Dépendances | 24 | 24 | 0 | 0/3 | 8,97 | 9,54 | — |
| H5 · Factures CSV | 21 | 21 | 0 | 0/3 | 13,84 | 13,82 | 2 |
| H6 · Versions | 24 | 24 | 0 | 0/3 | 15,68 | 16,03 | — |
| H7 · Quota | 24 | 24 | 0 | 0/3 | 7,54 | 7,66 | — |
| H8 · Créneaux | 21 | 21 | 0 | 0/3 | 13,17 | 13,23 | 5 |
| N1 · Gestion des lots | 24 | 24 | 0 | 0/3 | 20,26 | 20,23 | — |
| N2 · Colisage | 24 | 24 | 0 | 0/3 | 6,83 | 6,54 | — |
| N3 · Itinéraire | 24 | 24 | 0 | 0/3 | 12,35 | 12,00 | — |
| N4 · Mesures | 24 | 24 | 0 | 0/3 | 6,14 | 6,02 | — |
| N5 · Rapprochement | 24 | 24 | 0 | 0/3 | 11,36 | 12,24 | — |
| N6 · Sessions | 24 | 24 | 0 | 0/3 | 10,72 | 11,29 | — |
| N7 · Zones | 24 | 24 | 0 | 0/3 | 11,44 | 11,40 | — |
| N8 · Pagination | 21 | 21 | 0 | 0/3 | 8,58 | 8,47 | 2 |
| V1 · Scrutin préférentiel | 0 | 18 | +18 | 3/3 | 14,00 | 13,82 | 3, 4 |
| V2 · Classement sportif | 24 | 24 | 0 | 0/3 | 9,03 | 8,28 | — |
| V3 · Jours ouvrés | 24 | 24 | 0 | 0/3 | 6,73 | 6,88 | — |
| V4 · Contrôle d’accès | 24 | 24 | 0 | 0/3 | 11,12 | 11,01 | — |
| V5 · Retours produits | 21 | 21 | 0 | 0/3 | 22,66 | 23,05 | 6 |
| V6 · Cycle d’abonnement | 24 | 24 | 0 | 0/3 | 7,51 | 7,91 | — |
| V7 · Modération de texte | 0 | 21 | +21 | 3/3 | 10,95 | 10,99 | 7 |
| V8 · Mouvements de stock | 24 | 24 | 0 | 0/3 | 6,19 | 6,31 | — |

### Pourquoi les deux modules corrigés restent incomplets

Sur chaque passage, le scrutin récupère six cas et la modération sept. Les deux erreurs résiduelles du scrutin portent sur le nombre de tours. La fonction renvoie le gagnant dès qu'il ne reste qu'un candidat, sans consigner le tour final attendu. En modération, la recherche d'un terme ne relève qu'une occurrence sur deux lorsque deux occurrences de ce même terme se chevauchent. Cumuler les compteurs ne change pas la recherche.

Les dix échecs par passage concernent huit modules. Le diagnostic suivant s'appuie sur le premier écart de chaque cas et sur la lecture de la réponse générée. Les tests de diagnostic sont exclus des scores.

| Ticket | Cas manqués par passage | Comportement observé |
| --- | ---: | --- |
| H1 · Fusion JSON | 1 | Un objet absent est copié en bloc. Les suppressions imbriquées ne sont pas appliquées. |
| H3 · Flux SSE | 2 | La lecture consomme trop tôt un retour chariot en fin de fragment et ne restitue pas le champ de données vide. |
| H5 · Factures CSV | 1 | Un identifiant répété plusieurs fois peut apparaître plusieurs fois dans les doublons. |
| H8 · Créneaux | 1 | Une plage sans aucune occupation est traitée comme entièrement occupée. |
| N8 · Pagination | 1 | Le code concatène des versions contradictoires d'une même page au lieu de rejeter l'ensemble. |
| V1 · Scrutin | 2 | Un tour manque après une élimination ou une égalité. |
| V5 · Retours produits | 1 | Le code inclut une référence absente des achats. Le correcteur limite les tickets connus à ceux des achats. |
| V7 · Modération | 1 | Une occurrence du même terme masquée par un chevauchement reste ignorée. |

Le nombre de modules complets est donc un indicateur essentiel ici. Sur les deux modules visés, le nombre de cas réussis augmente fortement sans qu'aucun ne réussisse les huit cas.

## Attribution et coût

Dans les **72 paires**, le brouillon brut est identique et le texte du témoin après D2 correspond exactement au texte reçu par E. Les 72 réponses du témoin reproduisent aussi celles de [l'étude de D2](axe-d-m5.md). À l'intérieur de chaque variante, les trois passages renvoient le même texte pour chacun des 24 tickets.

E a changé six réponses. Les 66 autres ont conservé leur texte et leurs huit verdicts. Dans chaque paire, les compteurs d'entrée, de sortie et de requêtes concordent. Chaque variante totalise **147 requêtes, 93 741 jetons d'entrée et 38 148 jetons de sortie**, chauffe exclue. Les trois requêtes supplémentaires par rapport à deux requêtes par tour proviennent de D2 sur l'annotation de H6, soit 51 jetons de sortie pour chaque variante. Le renommage de N8 par D2 reste local.

Le contrôle E lui-même prend **0,56 ms au p75** pour un budget de 100 ms sur les 72 tours. Sa médiane est de 0,25 ms et son maximum de 3,16 ms. Sur les six réponses modifiées, sa médiane atteint 2,65 ms. Les requêtes et jetons ajoutés par E sont nuls, comme prévu. Le temps global varie davantage que le coût de ce traitement.

Sur les 144 observations retenues, les 144 lectures sont exactes et toutes les réponses sont exploitables sous 90 s. Les médianes de démarrage, de chauffe et de test sont respectivement de 4,00 s, 1,83 s et 0,44 s. La plus forte augmentation du swap atteint 758,37 Mio sur un essai. Les agrégats de durée, de score et d'usage excluent l'essai sur batterie décrit plus bas.

| Périmètre | Paires | Cas gagnés | Cas perdus | Médiane des écarts, s | p75 des écarts, s | Écart cumulé, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ensemble | 72 | 39 | 0 | −0,04 | +0,30 | −4,41 |
| Historiques | 24 | 0 | 0 | −0,10 | +0,11 | −2,64 |
| Inédits réutilisés | 24 | 0 | 0 | −0,06 | +0,30 | −1,15 |
| Validation de D2 | 24 | 39 | 0 | +0,03 | +0,32 | −0,62 |
| Objets | 3 | 18 | 0 | 0,00 | +0,31 | −0,39 |
| Compteurs | 3 | 21 | 0 | +0,04 | +0,51 | +0,98 |
| Sans correction de E | 66 | 0 | 0 | −0,05 | +0,29 | −5,01 |
| C+D2 en premier | 36 | 26 | 0 | −0,03 | +0,32 | −2,64 |
| C+D2+E en premier | 36 | 13 | 0 | −0,04 | +0,18 | −1,78 |

Les écarts sont calculés dans chaque paire, en soustrayant la durée du témoin à celle du client avec E. Un écart négatif indique un essai plus court. La médiane de ces écarts peut différer de l'écart des deux médianes.

| Ticket | Passage | Forme | C+D2 | Avec E | Cas gagnés | Cas perdus | Contrôle local, ms | Écart total, s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V1 | 1 | Objets | 0 | 6 | 6 | 0 | 2,706 | 0,00 |
| V7 | 1 | Compteurs | 0 | 7 | 7 | 0 | 2,651 | +0,04 |
| V1 | 2 | Objets | 0 | 6 | 6 | 0 | 2,553 | +0,62 |
| V7 | 2 | Compteurs | 0 | 7 | 7 | 0 | 2,522 | −0,05 |
| V1 | 3 | Objets | 0 | 6 | 6 | 0 | 3,157 | −1,01 |
| V7 | 3 | Compteurs | 0 | 7 | 7 | 0 | 2,653 | +0,98 |

### Interruption du secteur

Au deuxième passage sur N6, l'essai 63 avec E a démarré sur secteur et son client a tourné sur batterie. Le pilote a enregistré les huit réussites puis s'est arrêté avant le départ du témoin. Après le retour du secteur, les 62 essais stables ont été vérifiés octet par octet et conservés dans un dossier de reprise avec le même manifeste. La paire entière a été mesurée dans l'ordre prévu, E puis témoin.

L'essai initial a pris 11,32 s, celui avec E sur secteur 11,86 s, puis le témoin 10,72 s. Les deux réponses avec E sont identiques, jusqu'aux huit verdicts. Les résultats principaux comptent 144 observations sur secteur. L'[annexe d'alimentation](axe-e-m5-incident.csv) montre les lancements physiques 63, 64 et 65. Elle documente l'unique essai hors agrégat parmi les 145 lancements de cette campagne.

## Capacité à traiter d'autres formulations

Pour vérifier la portée du mécanisme, trois auteurs ont préparé séparément **84 extraits synthétiques**, dont 42 avec une erreur de forme et 42 témoins. Ces extraits ne sont ni des tickets M5 ni des réponses de Gemma. Les 21 projections et les 21 cumuls incorrects ont chacun trois cas fonctionnels. Pour les 21 témoins corrects et les 21 ambiguïtés, le critère est la conservation exacte du texte. Les vérifications sont locales et séparées des 24 tickets.

- **E1** est la version de la branche, figée avant l'ouverture du premier lot. Les deux autres versions sont des études privées, écartées du produit.
- **E2** étend les formes admises après le dictionnaire et accepte une autre imbrication des boucles. Elle a été mise au point avec le premier lot. Ses 30/30 sur ce lot ne constituent donc pas une validation. Son absence de gain sur le deuxième lot a entraîné son rejet avant la création du troisième.
- **E3** explore une lecture plus libre de la demande à partir des champs présents dans le code. Son auteur n'a eu accès ni aux tickets ni aux extraits. Les deux premiers lots étaient déjà connus de l'équipe de mesure. Le troisième a été écrit indépendamment et ouvert après le gel du prototype.

Le [détail par extrait](axe-e-m5-extraits.csv) contient les 220 évaluations, dont plusieurs sur le même programme. Les deux premières colonnes de scores ci-dessous comptent les programmes devenus entièrement corrects. Les deux dernières comptent les modifications indésirables. Un résultat de zéro y est préférable.

| Lot | Révision | Projections corrigées | Cumuls corrigés | Cas avant → après | Témoins sains modifiés | Ambigus modifiés |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | E1 | 0/5 | 0/5 | 5 → 5/30 | 0/5 | 0/5 |
| 1 | E2 | 5/5 | 5/5 | 5 → 30/30 | 0/5 | 0/5 |
| 1 | E3 | 0/5 | 0/5 | 5 → 5/30 | 0/5 | 0/5 |
| 2 | E1 | 0/8 | 0/8 | 5 → 5/48 | 0/8 | 0/8 |
| 2 | E2 | 0/8 | 0/8 | 5 → 5/48 | 0/8 | 0/8 |
| 2 | E3 | 0/8 | 0/8 | 5 → 5/48 | 0/8 | 0/8 |
| 3 | E1 | 0/8 | 0/8 | 0 → 0/48 | 0/8 | 0/8 |
| 3 | E3 | 0/8 | 0/8 | 0 → 0/48 | 0/8 | 0/8 |

**E1 ne se déclenche sur aucun des 42 extraits fautifs.** Sur 40 d'entre eux, la description de la sortie ne correspond pas à la grammaire acceptée. Sur deux autres, la signature ne peut pas être identifiée de manière unique. Le score reste à 10/126, les dix réussites étant déjà présentes avant tout contrôle.

Nous avons rejoué les mêmes 42 programmes avec une [description standardisée fournie pour le diagnostic](axe-e-m5-format.csv). Le banc fournit alors la signature, le type d'erreur connu et l'unique champ de résultat. Pour les cumuls, il nomme aussi le paramètre de la dimension comptée. **Cette information supplémentaire ne fait pas partie des essais ordinaires.** Le code à corriger et les 126 cas restent identiques. Les projections passent de 9 à 56/63, avec 18 programmes sur 21 entièrement corrigés. Les cumuls passent de 1 à 10/63, avec 3 programmes sur 21 entièrement corrigés. Au total, le score atteint 66/126, sans perte de cas. Les limites tiennent donc autant à la détection de la demande qu'aux structures de code prises en charge.

Deux contre-exemples supplémentaires, hors tableaux, écartent E3. Une description des entrées peut déclencher une conversion de valeurs en objets ou une mise à plat de compteurs pourtant demandés par groupe. E1 s'abstient sur ces deux cas. Aucun prototype n'est promu sur la foi du score des 24 tickets. En appliquant hors ligne E1, E2 ou E3 aux 72 réponses du témoin, on retrouve exactement les 72 mêmes sorties qu'avec E1. Seule la version E1 a été chronométrée dans la campagne M5.

Ces contrôles synthétiques mesurent la couverture de deux familles de fautes choisies. Ils ne mesurent ni la fréquence de ces fautes chez Gemma ni les performances du système sur des projets quelconques. Les retours issus de E peuvent encore contenir d'autres défauts ou des commentaires décrivant l'ancienne forme.

## Débit sur le scénario CSV standard

Le [banc standard](benchmark.md) demande une lecture et une génération de code Python. Son message initial ne mentionne pas Python 3.9. Les options sont passées aux clients mais les deux contrôles Python restent inactifs. Deux ordres inversés, une chauffe et trois tours par bloc servent à détecter une régression du chemin habituel. Le seuil porte sur la médiane de chaque bloc.

| Ordre | Variante | Trois tours, jetons/s | Médiane | Variation du swap, Mio | Seuil de 50 jetons/s |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | C+D2 | 69,62 · 73,95 · 70,54 | 70,54 | −8,0 | atteint |
| 2 | C+D2+E | 78,64 · 85,81 · 81,60 | 81,60 | −32,0 | atteint |
| 3 | C+D2+E | — | — | −16,0 | échec du contrôle |
| 4 | C+D2 | 79,96 · 84,94 · 85,12 | 84,94 | −24,0 | atteint |

Le [banc standard d'origine](axe-e-m5-debit.csv) réussit **trois blocs sur quatre**. Au troisième bloc, avec le client E, la première génération après la lecture atteint 7 680 jetons. Le pont indique une fin par limite de longueur après 85,27 s pour cette requête. Le client échoue et le banc s'arrête pour ce bloc. Le CSV conserve la ligne `tour=0`, sans médiane reconstituée. Un [incident de même nature](neon-m5.md) avait aussi été observé sur B.

Ce résultat empêche de valider les quatre blocs. Son attribution à E n'est pas établie. Un test ajouté après l'essai vérifie avec la consigne exacte que les deux options laissent le client sans capture ni correction. Les 144 essais du banc Python n'ont rencontré aucune limite de longueur.

### Contrôle complémentaire avec un répertoire commun

Le scénario standard crée un répertoire temporaire différent à chaque bloc. Pour un [contrôle distinct](axe-e-m5-debit-fixe.csv), nous avons utilisé le même chemin pour les quatre blocs et inversé l'ordre initial des clients. Même script de mesure, même fichier, même chauffe, mêmes trois requêtes mesurées et même seuil. Le pilote fournit le dossier fixe à la place du dossier aléatoire et vérifie que les événements ne contiennent aucun résultat de D2 ou E. Aucun bloc de ce contrôle ne remplace un bloc du banc d'origine.

| Ordre | Variante | Trois tours, jetons/s | Médiane | Variation du swap, Mio | Seuil de 50 jetons/s |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | C+D2+E | 79,32 · 82,32 · 73,26 | 79,32 | −88,0 | atteint |
| 2 | C+D2 | 77,43 · 77,99 · 77,92 | 77,92 | −56,0 | atteint |
| 3 | C+D2 | 72,68 · 75,50 · 73,12 | 73,12 | −32,0 | atteint |
| 4 | C+D2+E | 73,89 · 80,37 · 81,01 | 80,37 | −32,0 | atteint |

Les quatre blocs dépassent le seuil de 50 jetons/s. Pour chacun des trois tours, les quatre réponses ont la même empreinte et le même nombre de jetons de sortie, respectivement 1 384, 1 478 et 1 478. Aucun tour n'atteint la limite de longueur. Ce contrôle ne permet ni d'attribuer l'incident initial au chemin de travail ni de conclure à un gain de débit avec E.

### Temps gagné avec un moteur persistant

Sur les 144 essais Python, le démarrage du serveur et sa chauffe prennent ensemble **5,88 s en médiane par lancement**, en dehors du délai client et des tests. Ils représentent au total 14 min 10 s. Pour une série de demandes, Litorne permet déjà de garder le moteur chargé avec [`--serve` et `--connect`](api.md).

Lors de la [comparaison sur les 24 tickets](axe-e-m5-persistant.md), un seul démarrage et une seule chauffe par passage réduisent le temps total de **32,5 %**. Le score de C+D2+E passe de 546 à 525/576. Le rapport sépare cette mesure du diagnostic sur le vocabulaire de DFlash.

## Protocole et vérification

### Environnement

MacBook Pro M5 standard de 32 Gio, macOS 27.3, Python système 3.9.6 et Codex CLI 0.180.0. Les deux clients partagent Gemma 4 26B-A4B IT 4 bits, Metal, DFlash, un contexte de 32 768 jetons et une température nulle. Le pont Rust et le moteur Fieldfare compilé pour [C à coûts fixes](../optimizations/README.md#experimental-dflash-scheduling) restent identiques. Leurs empreintes SHA-256 commencent respectivement par `e2bc7892` et `0ce1f76f`.

Le témoin reprend le client D2 de `1f6263f`, identique à celui de `3737a14` après documentation. Les SHA-256 de son lanceur et du contrôle de déclaration commencent par `d0db2c57` et `3e6ae6c8`. Les fichiers et les invocations sont vérifiés par rapport au manifeste avant la campagne, à chaque passage et à la fin.

### Unité de comparaison

1. Chaque couple réunit un nouveau lancement de C+D2 et un nouveau lancement de C+D2+E sur le même ticket. Trois passages sur 24 tickets donnent 72 paires, 144 générations et 576 cas par variante. L'ordre des jeux et des tickets tourne. Chaque variante passe en premier pour quatre tickets de chaque jeu par passage. L'ordre d'un ticket s'inverse au passage suivant.
2. Chaque essai démarre un serveur neuf, envoie une requête neutre de chauffe puis démarre un client dans le même dossier de travail. La demande exige une unique lecture littérale `cat ticket.txt`, la sortie exacte et un seul bloc Python 3.9. Écriture, MCP et réflexion sont désactivés. Le client ne voit ni les cas de test ni les résultats.
3. Une fois la réponse enregistrée et les processus de génération arrêtés, le correcteur d'origine filtre l'arbre syntaxique et lance chaque cas dans un processus Python isolé par Seatbelt. Le bac à sable empêche réseau, écriture et création de sous-processus. Une erreur, une mutation d'argument ou un cas non exécuté vaut zéro. Une réponse exploitable doit permettre d'appeler le module sur au moins un cas. Le transport JSON ne distingue pas un tuple d'une liste.
4. Le délai principal additionne client et tests, commande, génération et contrôles D2 et E compris. Le démarrage et la chauffe sont mesurés séparément. Le p75 est le quantile inclusif. Le délai maximal du client est de 180 s. Le pilote s'arrête en cas de perte du secteur ou de croissance du swap supérieure à 2 Gio sur un essai.
5. Les valeurs d'usage et le nombre de requêtes sont recoupés avec les journaux du pont, chauffe exclue. Les empreintes vérifient séparément le brouillon brut, la réponse après D2 et la réponse finale. Un contrôle indépendant vérifie que les changements de code restent limités à la projection ou aux trois lignes de l'accumulateur. Une traduction correcte de la forme demandée ne garantit pas la logique métier.

### Recalcul depuis le dépôt

Le fichier [des essais](axe-e-m5.csv) contient une ligne par observation. `CD` désigne le témoin et `CDE` la variante avec E. Les huit positions de `cas_detail` suivent les noms des cas triés dans chaque ticket. `p` indique une réussite et `w` un résultat incorrect. Les autres codes éventuels suivent [la convention précédente](axe-d-m5.md#vérifier-les-résultats-depuis-les-csv). Les durées sont arrondies après calcul. `controle_e_ms` mesure la vérification locale seule. Son chargement est inclus dans `client_s`.

Cette commande vérifie l'appariement et recalcule les principaux résultats sans exécuter de code généré.

```sh
/usr/bin/python3 -I - <<'PY'
from collections import defaultdict
from pathlib import Path
import csv, statistics as stats
path = Path("docs/axe-e-m5.csv")
with path.open(encoding="utf-8") as file:
    rows = list(csv.DictReader(file))
assert [int(r["ordre"]) for r in rows] == list(range(1, 145))
pairs = defaultdict(dict)
for r in rows:
    key = (r["ticket"], r["passage"])
    assert r["variante"] not in pairs[key]
    pairs[key][r["variante"]] = r
    assert len(r["cas_detail"]) == 8
    assert r["cas_detail"].count("p") == int(r["cas_reussis"])
    assert int(r["cas_valides"]) == int(r["cas_reussis"]) * int(r["exploitable"])
assert len(pairs) == 72
gains = losses = 0
for pair in pairs.values():
    a, b = pair["CD"], pair["CDE"]
    assert abs(int(a["ordre"]) - int(b["ordre"])) == 1
    assert a["sha256_reponse"] == b["sha256_apres_d2"]
    for field in ("sha256_brouillon", "requetes", "jetons_entree", "jetons_sortie"):
        assert a[field] == b[field]
    for x, y in zip(a["cas_detail"], b["cas_detail"]):
        gains += x != "p" and y == "p"
        losses += x == "p" and y != "p"
print("Gains, pertes", gains, losses)
for arm in ("CD", "CDE"):
    run = [r for r in rows if r["variante"] == arm]
    scores = [int(r["cas_valides"]) for r in run]
    times = [float(r["total_s"]) for r in run]
    valid = sum(r["exploitable"] == r["lecture_exacte"] == r["sous_90s"] == "1" for r in run)
    p75 = stats.quantiles(times, n=4, method="inclusive")[2]
    print(arm, sum(scores), scores.count(8), valid, round(stats.median(times), 2), round(p75, 2))
PY
```

Le dépôt contient les scores et les empreintes. Régénérer les réponses nécessite les fichiers privés du banc, le modèle et la même pile locale. Les trois passages d'un ticket mesurent la répétabilité sur ce M5. Ils ne triplent pas le nombre de problèmes indépendants.

### Traçabilité

- **Campagne.** E1 au commit `9e6053a` sur la base de `3737a14`. Empreintes du lanceur `698e2f98`, du module D2 avec son point d'appel facultatif `e4a2895a` et du contrôle E1 `21d90368`. Manifeste du face-à-face `4dceea94b5c306ad8a6974ae82edae20986034068bfb6f07b4743dbe2110b9e3`. Reprise sur secteur `7269a985144c6891bb221ed30d5db767f1740995b039235ce8a1c8a46a68606d`. Contrôle de débit `8322bbfe1c9311f6119fec44cc2316927a2eedf6543278fa8e36a8afa5342755`. Contrôle à répertoire fixe `423c8bd39cf1a57655ab122483d1409b041c8ca6b72ad8eba4a01c6f8786c3d8`.
- **Extraits.** SHA-256 du lot 1 `f16ae57ecc98ff09df652149d766153554d2c41a8b0aee2136622c9c4e5bedb2`, du lot 2 `9da959618c193b37b027b2220547d16f53f52350921be10419d1b8710622a6e2` et du lot 3 `129d5274682d3b2bc09a6276d9108fe9a97dd388f90ea93149d78f4cdd3674d3`. Les deux candidats privés ont pour empreintes de module `91d46638` et `02738e6f`.
- **Tests du produit.** 12 tests ciblés de E (dont le contrôle d’inactivité ajouté au commit `035f9f4`), 12 de D2, 21 de profil, 63 de protocole, cinq de permissions et un contrôle du lanceur de moteur ont réussi. L'analyse des mesures a aussi six tests de cohérence et de seuils. Les binaires du [banc précédent](neon-m5.md) sont réutilisés sans changement. Aucune dépendance n'a été ajoutée. Les [alertes SwiftNIO du moteur optionnel](../SECURITY.md#optional-fieldfare-build) restent applicables.
