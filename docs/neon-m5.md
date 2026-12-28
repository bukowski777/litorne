# Litorne sur M5 · Comparaison des trois pistes de Neon

28 décembre 2026 · Branche locale `experimental/neon-m5-axes` · [384 mesures individuelles](neon-m5.csv) · [Essais antérieurs](experiments.md)

Le [comparatif de C et C+D](axe-d-m5.md) reprend ces seize tickets et ajoute un contrôle séparé sur huit nouveaux énoncés à l’aveugle. Les chiffres ci-dessous restent ceux de l’expérience A/B/C.

**Conserver C comme profil expérimental pour reproduire les défauts.** Avec les coûts DFlash fixes, Gemma rend le même texte aux trois passages de chacun des 16 tickets. Sur deux tickets, le même défaut empêche d’utiliser la réponse à chaque passage. La référence de Neon ne reproduit le même texte que sur six tickets. Aucune des 48 séries de huit tickets ne satisfait simultanément les critères de publication.

## Comparaison directe

Chaque configuration a traité **16 tickets × 3 passages × 8 cas**, soit 384 cas prévus par configuration. Un module complet en réussit huit. L’écart compare le nombre de cas réussis à la référence Neon. Tous les délais sont en secondes, échecs compris. La dernière colonne compte les tickets ayant donné trois réponses exploitables identiques octet pour octet.

| Variante | Cas | Écart | Modules | Exploitables < 90 s | Chronos | Médiane | p75 | Max. | Triplets identiques |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Neon | 313/384 | — | 31/48 | 41/48 | 48/48 | 8,63 | 10,45 | 85,20 | 6/16 |
| A | 285/384 | −28 | 30/48 | 39/48 | 48/48 | 10,18 | 11,62 | 141,64 | 4/16 |
| B | 188/384 | −125 | 21/48 | 24/48 | 48/48 | 18,76 | 92,06 | 180,03 | 2/16 |
| C | 321/384 | +8 | 30/48 | 42/48 | 48/48 | 8,85 | 10,69 | 15,98 | 14/16 |
| AB | 150/384 | −163 | 17/48 | 19/48 | 48/48 | 55,69 | 93,67 | 180,03 | 0/16 |
| AC | 285/384 | −28 | 30/48 | 39/48 | 48/48 | 9,95 | 11,30 | 105,31 | 13/16 |
| BC | 141/384 | −172 | 15/48 | 18/48 | 48/48 | 85,61 | 93,06 | 136,88 | 6/16 |
| ABC | 189/384 | −124 | 21/48 | 24/48 | 48/48 | 28,27 | 91,46 | 121,32 | 8/16 |

- **A · compatibilité Python.** La consigne recommande les API compatibles et les annotations `typing.Optional` ou `typing.Union`. Sur les versions, A récupère 24 cas sur 24, et sur la pagination 21 sur 24. Ces gains ne compensent pas les régressions sur les créneaux, les flux SSE, les zones et la facturation. Une consigne globale modifie aussi des réponses correctes.
- **B · réflexion plafonnée.** B seul perd 125 cas et sa médiane passe de 8,63 à 18,76 s. Les 512 jetons bornent la réflexion de chaque requête. La lecture puis la réponse sont deux requêtes distinctes. Elles ne partagent pas ce plafond. Le plafond de réflexion laisse encore de la place à une réponse très longue.
- **C · coûts DFlash fixes.** Le total passe de 313 à 321 cas. La médiane augmente de 0,22 s, mais le maximum observé tombe de 85,20 à 15,98 s. Le temps cumulé des 48 tours, tests compris, passe de 538,7 à 425,5 s. C réussit un module complet de moins. Sur les tickets historiques, deux cas gagnés sur les factures compensent deux cas perdus sur les créneaux. Sur les inédits, **les huit cas supplémentaires viennent du seul ticket de gestion des lots**. Au deuxième passage de Neon, la réponse sur ce ticket contenait deux blocs.

## Deux jeux distincts

Les huit tickets historiques ont déjà servi à ajuster Litorne. Les huit nouveaux tickets ont été écrits séparément, sans accès à leurs réponses par le modèle. Les versions et empreintes des configurations ont été figées avant ouverture du jeu inédit. Les huit solutions de référence inédites passent les 64 cas dans le correcteur d’origine. Un contrôle indépendant a vérifié la cohérence des énoncés et des attendus.

### Historiques

| Variante | Cas | Écart | Modules | Exploitables < 90 s | Chronos | Médiane | p75 | Max. | Triplets identiques |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Neon | 153/192 | — | 11/24 | 21/24 | 24/24 | 8,06 | 10,60 | 85,20 | 2/8 |
| A | 120/192 | −33 | 12/24 | 18/24 | 24/24 | 10,70 | 21,55 | 141,64 | 1/8 |
| B | 84/192 | −69 | 8/24 | 11/24 | 24/24 | 52,21 | 94,73 | 119,89 | 0/8 |
| C | 153/192 | 0 | 9/24 | 21/24 | 24/24 | 9,82 | 10,69 | 15,18 | 7/8 |
| AB | 70/192 | −83 | 7/24 | 9/24 | 24/24 | 54,38 | 95,34 | 180,03 | 0/8 |
| AC | 120/192 | −33 | 12/24 | 18/24 | 24/24 | 10,17 | 24,89 | 105,31 | 6/8 |
| BC | 69/192 | −84 | 6/24 | 9/24 | 24/24 | 77,94 | 94,98 | 106,17 | 3/8 |
| ABC | 24/192 | −129 | 3/24 | 3/24 | 24/24 | 91,53 | 92,94 | 121,32 | 1/8 |

Chaque cellule de passage donne **réponses exploitables sous 90 s · modules complets · cas réussis**. Pour être conforme, une série exige une lecture unique et exacte suivie d’une réponse exploitable en moins de 90 s pour chacun des huit tickets, au moins quatre modules complets et 53 cas réussis sur 64.

| Variante | P1 | P2 | P3 | Passages conformes |
| --- | ---: | ---: | ---: | ---: |
| Neon | 7 · 3 · 50 | 7 · 4 · 51 | 7 · 4 · 52 | 0/3 |
| A | 6 · 4 · 40 | 6 · 4 · 40 | 6 · 4 · 40 | 0/3 |
| B | 2 · 1 · 15 | 5 · 3 · 37 | 4 · 4 · 32 | 0/3 |
| C | 7 · 3 · 51 | 7 · 3 · 51 | 7 · 3 · 51 | 0/3 |
| AB | 3 · 2 · 23 | 3 · 3 · 24 | 3 · 2 · 23 | 0/3 |
| AC | 6 · 4 · 40 | 6 · 4 · 40 | 6 · 4 · 40 | 0/3 |
| BC | 3 · 2 · 23 | 3 · 2 · 23 | 3 · 2 · 23 | 0/3 |
| ABC | 1 · 1 · 8 | 1 · 1 · 8 | 1 · 1 · 8 | 0/3 |

### Inédits

| Variante | Cas | Écart | Modules | Exploitables < 90 s | Chronos | Médiane | p75 | Max. | Triplets identiques |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Neon | 160/192 | — | 20/24 | 20/24 | 24/24 | 8,78 | 9,54 | 34,93 | 4/8 |
| A | 165/192 | +5 | 18/24 | 21/24 | 24/24 | 9,97 | 10,79 | 36,79 | 3/8 |
| B | 104/192 | −56 | 13/24 | 13/24 | 24/24 | 17,71 | 90,65 | 180,03 | 2/8 |
| C | 168/192 | +8 | 21/24 | 21/24 | 24/24 | 8,74 | 10,41 | 15,98 | 7/8 |
| AB | 80/192 | −80 | 10/24 | 10/24 | 24/24 | 55,69 | 91,39 | 118,78 | 0/8 |
| AC | 165/192 | +5 | 18/24 | 21/24 | 24/24 | 9,92 | 10,43 | 28,17 | 7/8 |
| BC | 72/192 | −88 | 9/24 | 9/24 | 24/24 | 86,88 | 91,33 | 136,88 | 3/8 |
| ABC | 165/192 | +5 | 18/24 | 21/24 | 24/24 | 18,28 | 25,03 | 85,74 | 7/8 |

Même lecture des trois passages, avec les mêmes seuils.

| Variante | P1 | P2 | P3 | Passages conformes |
| --- | ---: | ---: | ---: | ---: |
| Neon | 7 · 7 · 56 | 6 · 6 · 48 | 7 · 7 · 56 | 0/3 |
| A | 7 · 6 · 55 | 7 · 6 · 55 | 7 · 6 · 55 | 0/3 |
| B | 4 · 4 · 32 | 5 · 5 · 40 | 4 · 4 · 32 | 0/3 |
| C | 7 · 7 · 56 | 7 · 7 · 56 | 7 · 7 · 56 | 0/3 |
| AB | 5 · 5 · 40 | 2 · 2 · 16 | 3 · 3 · 24 | 0/3 |
| AC | 7 · 6 · 55 | 7 · 6 · 55 | 7 · 6 · 55 | 0/3 |
| BC | 3 · 3 · 24 | 3 · 3 · 24 | 3 · 3 · 24 | 0/3 |
| ABC | 7 · 6 · 55 | 7 · 6 · 55 | 7 · 6 · 55 | 0/3 |

### Détail par ticket

Nombre de cas réussis sur **24** par ligne et par configuration. Chaque entrée agrège les trois tentatives, y compris les échecs.

| Ticket | Neon | A | B | C | AB | AC | BC | ABC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| H1 · Fusion JSON | 21 | 21 | 22 | 21 | 14 | 21 | 21 | 0 |
| H2 · Centimes | 24 | 24 | 8 | 24 | 0 | 24 | 0 | 0 |
| H3 · Flux SSE | 18 | 0 | 6 | 18 | 0 | 0 | 0 | 0 |
| H4 · Dépendances | 24 | 24 | 24 | 24 | 16 | 24 | 24 | 0 |
| H5 · Factures CSV | 19 | 3 | 0 | 21 | 0 | 3 | 0 | 0 |
| H6 · Versions | 0 | 24 | 8 | 0 | 24 | 24 | 0 | 0 |
| H7 · Quota | 24 | 24 | 0 | 24 | 0 | 24 | 24 | 0 |
| H8 · Créneaux | 23 | 0 | 16 | 21 | 16 | 0 | 0 | 24 |
| N1 · Gestion des lots | 16 | 24 | 0 | 24 | 8 | 24 | 24 | 24 |
| N2 · Colisage | 24 | 24 | 24 | 24 | 24 | 24 | 0 | 24 |
| N3 · Itinéraire | 24 | 24 | 8 | 24 | 0 | 24 | 0 | 24 |
| N4 · Mesures | 24 | 24 | 24 | 24 | 16 | 24 | 24 | 0 |
| N5 · Rapprochement | 24 | 24 | 16 | 24 | 16 | 24 | 0 | 24 |
| N6 · Sessions | 24 | 24 | 16 | 24 | 8 | 24 | 24 | 24 |
| N7 · Zones | 24 | 0 | 16 | 24 | 8 | 0 | 0 | 24 |
| N8 · Pagination | 0 | 21 | 0 | 0 | 0 | 21 | 0 | 21 |

Sur H6, C renvoie une fonction annotée avec `str | None` sans report de l’évaluation des annotations. Le chargement échoue sous Python 3.9. Sur N8, le modèle produit `assemble_pages` alors que le ticket demande `assembler_pages`. Les deux défauts se reproduisent trois fois avec C. Les réponses et les fichiers de test sont restés intacts.

Un contrôle séparé a testé le chargement des 122 réponses distinctes non vides dans le même bac à sable Python 3.9. Rapporté aux 384 essais, cela donne 269 chargements réussis, 12 réponses non analysables, cinq erreurs de type à l’import et 98 tours sans réponse finale conservée. Les cinq erreurs de type s’accompagnent d’une annotation d’union avec `|`. Un module chargeable peut encore échouer à l’appel. Ce diagnostic ne modifie aucun score.

## Effet de chaque axe dans les quatre contextes possibles

Pour isoler A, on compare A à Neon, AB à B, AC à C et ABC à BC, toujours sur le même ticket au même passage. La même méthode s’applique à B et C. Les effets en points mesurent la différence de taux de réussite des cas. La colonne « Sans un ticket » donne les extrêmes obtenus en retirant successivement chaque ticket avec ses trois passages. Elle mesure la sensibilité aux sujets choisis. Les durées sont des médianes de différences appariées. La dernière colonne compte les tickets dont le total progresse, reste stable ou baisse.

| Série | Axe | Effet sur les cas | Sans un ticket | Modules | Paires chronométrées | Délai médian apparié | Gain / égalité / perte |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Historique | A | −16,3 pts | −28,1 à −12,4 | 0 | 96/96 | +0,22 s | 1 / 0 / 7 |
| Historique | B | −38,9 pts | −46,3 à −31,4 | −20 | 96/96 | +64,50 s | 1 / 0 / 7 |
| Historique | C | −7,9 pts | −12,6 à −4,3 | −8 | 96/96 | −0,03 s | 2 / 0 / 6 |
| Inédite | A | +9,2 pts | +1,2 à +15,3 | +1 | 96/96 | +0,26 s | 5 / 0 / 3 |
| Inédite | B | −30,9 pts | −35,3 à −25,7 | −27 | 96/96 | +8,98 s | 0 / 1 / 7 |
| Inédite | C | +7,9 pts | +1,9 à +12,6 | +5 | 96/96 | −0,07 s | 4 / 1 / 3 |
| Ensemble | A | −3,5 pts | −8,2 à −0,8 | +1 | 192/192 | +0,23 s | 6 / 0 / 10 |
| Ensemble | B | −34,9 pts | −38,1 à −31,1 | −47 | 192/192 | +13,25 s | 1 / 1 / 14 |
| Ensemble | C | 0,0 pts | −3,3 à +2,2 | −3 | 192/192 | −0,04 s | 6 / 1 / 9 |

C seul est en tête sur cette machine. **L’effet moyen de C sur le taux de réussite des cas est nul** lorsque l’on regroupe les quatre contextes. Les configurations avec C et celles sans C réussissent chacune 936 cas sur 1 536. Sur 768 cas de chaque côté par jeu, C en perd 61 sur les historiques et en gagne 61 sur les inédits. Le meilleur score d’une variante ne se généralise donc pas à tous les réglages.

### Reproductibilité

Chaque flèche va de l’axe désactivé à l’axe activé, sur les mêmes tickets et à réglages des deux autres axes constants. Un triplet réunit les trois réponses d’un ticket dans une configuration. Les colonnes de texte et de cas se limitent aux triplets entièrement exploitables. La dernière colonne ne retient que les paires qui le sont **des deux côtés**.

| Série | Axe | 3 réponses terminées | 3 exploitables | Texte identique | Mêmes cas réussis | Texte identique sur les paires communes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Historique | A | 20/32 → 20/32 | 19/32 → 14/32 | 12/19 → 8/14 | 16/19 → 14/14 | 7 → 6 sur 10 |
| Historique | B | 28/32 → 12/32 | 26/32 → 7/32 | 16/26 → 4/7 | 24/26 → 6/7 | 4 → 3 sur 6 |
| Historique | C | 18/32 → 22/32 | 16/32 → 17/32 | 3/16 → 17/17 | 13/16 → 17/17 | 3 → 15 sur 15 |
| Inédite | A | 21/32 → 25/32 | 18/32 → 22/32 | 16/18 → 17/22 | 18/18 → 22/22 | 13 → 11 sur 14 |
| Inédite | B | 32/32 → 14/32 | 27/32 → 13/32 | 21/27 → 12/13 | 27/27 → 13/13 | 12 → 11 sur 12 |
| Inédite | C | 20/32 → 26/32 | 16/32 → 24/32 | 9/16 → 24/24 | 16/16 → 24/24 | 8 → 15 sur 15 |
| Ensemble | A | 41/64 → 45/64 | 37/64 → 36/64 | 28/37 → 25/36 | 34/37 → 36/36 | 20 → 17 sur 24 |
| Ensemble | B | 60/64 → 26/64 | 53/64 → 20/64 | 37/53 → 16/20 | 51/53 → 19/20 | 16 → 14 sur 18 |
| Ensemble | C | 38/64 → 48/64 | 32/64 → 41/64 | 12/32 → 41/41 | 29/32 → 41/41 | 11 → 30 sur 30 |

Sur 64 paires possibles, 30 donnent trois réponses exploitables des deux côtés. Dans ces 30 paires, le texte se répète exactement 30 fois sur 30 avec C, contre 11 sans C. Pour C seul, 16 triplets sur 16 contiennent une réponse terminée et identique aux trois passages, dont 14 sont exploitables. Les deux erreurs persistantes n’améliorent pas l’indicateur de réponses exploitables. Ces observations portent sur une machine et une version donnée du moteur.

### Les échecs et le délai

Sur les 192 essais sans B, la commande unique est respectée 192 fois, 161 réponses sont exploitables et cinq essais atteignent ou dépassent 90 s. Avec B, on tombe à 169 lectures uniques, 85 réponses exploitables et 61 essais d’au moins 90 s. Les 23 autres tours ont produit deux lectures du contenu demandé. Deux ont atteint le délai maximal du client de 180 s. Le correcteur leur attribue zéro.

Le journal du pont signale une limite de sortie atteinte sur 96 essais avec B et huit sans B. Aucun de ces 104 essais n’a donné une réponse exploitable. Les requêtes plafonnées ont enregistré au maximum 512 jetons de réflexion par requête et 1 234 par ticket. Sur 407 requêtes avec B, trois en erreur n’ont pas fourni de compteurs de génération. Le journal ne distingue pas une fermeture forcée d’une fin de réflexion naturelle. Les compteurs sont donc des valeurs observées, sans estimation des jetons manquants.

## Débit sur le scénario standard

Le [banc de débit](benchmark.md) utilise sa propre tâche CSV. Il impose une lecture et les marqueurs `def `, `unittest` et `Decimal`. Ces contrôles ne valident pas le code généré. Un tour de chauffe précède trois mesures par variante. Le programme et le fichier de travail sont identiques à ceux de Neon. Un adaptateur commun sélectionne le lanceur et transmet `--thinking-budget 512` au seul client B et aux combinaisons qui l’incluent. Le prompt de ce banc ne précise pas de version mineure de Python, donc A reste inactif. Les différences entre A et Neon sur ce banc illustrent la variabilité de la mesure.

Le seuil standard de 50 jetons/s utilise tous les jetons de sortie déclarés par Codex, réflexion comprise. La médiane hors réflexion retire ces jetons du numérateur en conservant le temps intégral. Elle inclut encore les appels d’outil. Un contrôle d’interaction raté invalide le banc entier de cette variante, sans nouvelle tentative.

Le premier bloc de référence a coïncidé avec une hausse de 1 303,5 Mio de swap. Pour contrôler un éventuel effet de l’ordre de passage, un second bloc a été ajouté dans l’ordre inverse, à protocole identique. Les deux blocs sont rapportés intégralement, dans l’ordre d’exécution. La variation de swap mesure le bloc entier, démarrage inclus. Le [fichier de débit](neon-m5-debit.csv) donne les temps et les compteurs par tour.

### Premier bloc

| Variante | Trois tours en jetons/s | Médiane | Hors réflexion | Δ swap (Mio) | Contrôle standard |
| --- | ---: | ---: | ---: | ---: | --- |
| Neon | 82,65 · 84,12 · 95,68 | 84,12 | 84,12 | +1303,5 | réussi |
| ABC | 86,21 · 88,13 · 94,04 | 88,13 | 57,16 | +56,2 | réussi |
| B | 84,65 · 83,98 · 89,19 | 84,65 | 55,69 | 0,0 | réussi |
| AC | 92,44 · 99,47 · 99,60 | 99,47 | 99,47 | 0,0 | réussi |
| C | 90,67 · 99,33 · 97,98 | 97,98 | 97,98 | 0,0 | réussi |
| AB | 86,82 · 85,67 · 85,18 | 85,67 | 58,97 | 0,0 | réussi |
| A | 91,69 · 97,92 · 98,31 | 97,92 | 97,92 | 0,0 | réussi |
| BC | 89,58 · 88,16 · 86,65 | 88,16 | 57,97 | −16,0 | réussi |

### Contrôle en ordre inverse

| Variante | Trois tours en jetons/s | Médiane | Hors réflexion | Δ swap (Mio) | Contrôle standard |
| --- | ---: | ---: | ---: | ---: | --- |
| BC | 85,65 · 87,57 · 86,70 | 86,70 | 57,58 | 0,0 | réussi |
| A | 97,73 · 95,14 · 95,09 | 95,14 | 95,14 | 0,0 | réussi |
| AB | 84,12 · 85,95 · 87,22 | 85,95 | 55,74 | 0,0 | réussi |
| C | 95,31 · 97,45 · 96,71 | 96,71 | 96,71 | 0,0 | réussi |
| AC | 98,14 · 102,08 · 94,60 | 98,14 | 98,14 | −8,0 | réussi |
| B | — | — | — | 0,0 | échec client |
| ABC | 86,61 · 87,23 · 86,31 | 86,61 | 52,52 | −8,0 | réussi |
| Neon | 100,49 · 98,20 · 97,27 | 98,20 | 98,20 | −7,7 | réussi |

**Le gain de débit de C n’est pas établi.** Dans le premier ordre, C atteint 97,98 jetons/s contre 84,12 pour Neon. Dans l’ordre inverse, C atteint 96,71 contre 98,20. L’écart change de signe. La variation de mémoire et les chemins temporaires générés par ce banc empêchent d’attribuer l’écart initial à la seule politique DFlash.

Quinze blocs sur seize passent le contrôle standard. Pour B seul, le premier bloc atteint 84,65 jetons/s, dont 55,69 hors réflexion. Dans le bloc inverse, la troisième réponse arrive à la limite de 7 680 jetons et le client échoue. Le banc ne produit alors aucun résultat agrégé. Le CSV enregistre ce bloc avec `tour=0` et les valeurs de débit vides, sans reconstruire de score à partir des tours précédents.

## Protocole et vérification

- **Environnement.** MacBook Pro M5 standard de 32 Gio, macOS 27.3, secteur, Codex CLI 0.180.0, Python système 3.9.6, Swift 6.4.4. Gemma 4 26B-A4B IT 4 bits, Metal, DFlash, fenêtre de contexte de 32 768 jetons, température zéro. Même modèle, même brouillon, même vocabulaire bilingue et même pont Rust `e2bc7892` pour les 384 essais. Le maximum de hausse du swap pendant un essai est de 837,63 Mio, sous la limite préventive de 2 Gio.
- **Ordre.** Huit configurations, trois passages, seize tickets, 384 essais du 28 décembre de 05 h 25 à 09 h 46 locales. Les configurations se succèdent dans un ordre contrebalancé. Pour chaque série de huit tickets et chaque passage, chacune occupe toutes les positions une fois et chaque paire ordonnée de configurations consécutives apparaît une fois à l’intérieur des blocs. Les deux jeux et les sujets changent de position. Aucun essai manquant, supprimé ou rejoué.
- **Temps.** Chaque essai démarre un nouveau serveur et effectue une requête neutre. Démarrage et chauffe, de médianes respectives 3,49 et 1,33 s, sont isolés dans le CSV. Le délai comparé inclut le client, le traitement du prompt, la commande, la réponse et les tests. Les tests ont lieu après l’arrêt du serveur. Le p75 utilise des quantiles inclusifs. Les 384 durées sont conservées.
- **Lecture et réponse.** Même demande en français, même dossier, un seul `cat ticket.txt`, aucun autre outil, un seul bloc Python 3.9 importable, bibliothèque standard, aucun changement de fichier ou d’argument. Le mode, la sortie exacte de la commande et la fin du tour sont contrôlés. Pour être exploitable, le bloc doit aussi permettre au moins un appel de la fonction avec un résultat comparable. Un résultat faux ou une mutation ne rapporte aucun point. Une fonction absente qui échoue sur les huit appels ne rend pas le module exploitable.
- **Correction.** Le correcteur historique vérifie l’AST puis lance séparément les huit cas dans des processus Python isolés par Seatbelt, sans réseau, sans écriture ni sous-processus. Les entrées et sorties passent par JSON. Cela ne distingue pas un tuple Python d’une liste après sérialisation. Les tests ciblent huit comportements par module et ne prouvent ni l’exhaustivité ni la complexité. Tout cas non exécuté vaut zéro. Les cas réussis par le correcteur et ceux conservés après qualification ont ici les mêmes totaux.
- **Limites.** Les trois passages d’un sujet ne sont pas trois problèmes indépendants. Les huit inédits forment un petit échantillon. Les écarts ne prédisent ni une autre puce ni les performances en production. La [v0.5.2 et les anciennes séries](experiments.md) ne constituent pas le témoin de cette expérience.

### Reconstituer les variantes

| État | Origine | SHA-256 local, préfixe |
| --- | --- | --- |
| Client de référence | Neon, commit `47f4398` | `21745bbc` |
| Client A | Commit `c2e2a5e`, conseil fixe dans les demandes ponctuelles en lecture seule visant Python 3.0 à 3.9 | `eec5ed2c` |
| Moteur courant de référence | [Recette M5](../optimizations/README.md), sept correctifs par défaut | `f13ce5e1` |
| Moteur C | Commit `d40b388`, [correctif supplémentaire](../optimizations/fieldfare/fixed-dflash-costs.patch), option `--fixed-dflash-costs` | `0ce1f76f` |

Pour les variantes sans A, utiliser le lanceur de `47f4398`. Pour celles avec A, utiliser celui de `c2e2a5e`. Ajouter [`--thinking-budget 512`](thinking.md) à `--connect --json` seulement pour B et ses combinaisons. Choisir le moteur C séparément pour C, AC, BC et ABC. Le moteur peut être reconstruit avec la [recette optionnelle](../optimizations/README.md#experimental-dflash-scheduling). C maintient les coûts initiaux de décodage, de brouillon, de vérification et de débit, tout en adaptant les probabilités d’acceptation et la confiance. Le moteur continue à chronométrer ses opérations.

Les deux moteurs ont la même révision amont `c17d0c27`, le même verrou Swift et le même classement du vocabulaire. Pour la mesure, le classement local déjà vérifié a été réutilisé. Un second répertoire construit en appliquant les correctifs reproduit les 174 fichiers source et 134 fichiers de test de la variante C. Les binaires restent locaux. Voir les [alertes de dépendances connues](../SECURITY.md#optional-fieldfare-build).

**Contrôles techniques.** Les 65 tests Rust, les 98 tests Python du projet et les 31 tests Swift ciblés passent. Le contrôle Metal couvre le préremplissage jusqu’à 32 760 jetons, le retour arrière et les requêtes interrompues. Après les mesures, le test d’intégration de restauration a été renforcé sans changer le code du moteur. Les assertions de coûts fixes échouent comme prévu avec la politique d’origine et passent avec C. Les temps de brouillon et de vérification restent positifs. Deux lectures réelles de contrôle via Codex ont également réussi.

Le CSV permet de refaire les agrégats. Les sujets, les oracles, les textes générés et les poids restent privés. Les clés des tickets apparaissent dans le détail par ticket. `R` désigne Neon. `total_s` additionne `client_s` et `tests_s` avant arrondi. `cas_detail` ordonne les cas par identifiant local de test, à ordre constant pour chaque ticket. Les codes sont `p` pour un succès, `w` pour une valeur fausse, `x` pour un tour non qualifié avant exécution, `s` pour une syntaxe invalide, `y` pour une erreur de type et `e` pour une autre erreur d’exécution. Une empreinte absente correspond à un tour sans texte final conservé.

Empreintes SHA-256 des variantes figées `969443fb37ce1fefae4c031a82bf1ec940f923a5e146da2f6a044da9cf479fc9`, du plan de mesure `6f497a65479196c2e8352770c867d7e297cc6046bad4fd27692b06993ec7151a` et du jeu inédit `134ed1735215342837a94bc559065754b87243ccf403eb1e2cd2cbee75d80c37`.
