# Litorne sur M5 · C seul et C avec correction Python

**Étude suivante.** La [comparaison avec E](axe-e-m5.md) reprend les 24 tickets, dont le scrutin et la modération, en relançant C+D2 pour chaque paire. Les huit tickets de validation ci-dessous sont désormais connus.

28 décembre 2026 · Branche locale `experimental/neon-m5-d` · [96 mesures de D2 et de son témoin](axe-d-m5.csv) · [96 mesures de D1 et de son témoin](axe-d1-m5.csv) · [48 mesures à l’aveugle](axe-d-m5-validation.csv) · [Contrôle de débit](axe-d-m5-debit.csv) · [Comparatif A/B/C](neon-m5.md)

**Sur les seize tickets rejoués, C+D2 réussit 366 cas sur 384 (95,3 %) contre 321 (83,6 %) pour C seul.** Il récupère 45 cas sans en perdre, soit **+11,7 points**. Les réponses exploitables passent de 42 à 48 sur 48. Les modules entièrement corrects passent de 30 à 33. C+D2 franchit les seuils dans les six séries de huit, C dans aucune.

Les gains viennent de deux tickets, toujours les mêmes aux trois passages. Sur un passage, les historiques progressent de **51 à 59/64** et les huit inédits réutilisés de **56 à 63/64**. D1, qui demandait aussi au modèle de rectifier les noms, atteignait 345/384 et trois séries conformes. La médiane de C+D2 est de 12,63 s contre 12,37 s pour C sur la même période. **Sur huit autres tickets à l’aveugle, les deux variantes obtiennent 47/64 à chaque passage.**

Le changement reste facultatif et expérimental. Il améliore la compatibilité des déclarations observées, sans corriger la logique des fonctions.

## Ce que change D

Le profil **C** conserve les coûts initiaux de DFlash pour choisir les blocs du décodage spéculatif. Le moteur mesure toujours le temps réel. **C+D** ajoute au client un contrôle facultatif de la déclaration Python après la génération. La consigne A et la réflexion B sont désactivées dans les deux configurations.

Les deux versions de D vérifient que Codex a effectué l’unique lecture demandée. Elles extraient le nom de fonction et les paramètres à partir du texte déjà reçu. L’analyse par arbre syntaxique Python (AST) ne lance pas le code.

- **D1** demande à Gemma de proposer une nouvelle ligne de déclaration dès qu’un nom diffère ou qu’une annotation d’union risque d’être évaluée sous Python 3.9.
- **D2** recopie localement le nom explicite demandé lorsqu’il n’existe pas de conflit détecté et que les paramètres correspondent. D2 ne sollicite Gemma que pour les annotations. S’il y a les deux défauts, la requête porte sur l’en-tête avec le nom déjà corrigé. Les deux modifications sont acceptées ou refusées ensemble.

Chaque variante autorise au plus une demande supplémentaire. Elle fournit uniquement le nom et la déclaration comme données de travail. Elle n’expose aucun outil. La proposition est acceptée seulement si son AST correspond au renommage attendu ou à la mise entre guillemets des annotations concernées. Le corps et les paramètres restent intacts. En cas de refus ou d’échec, le brouillon est conservé.

L’[option de ligne de commande](api.md#experimental-python-declaration-repair) est réservée aux demandes ponctuelles `--json` en lecture seule qui précisent Python 3.9. La lecture doit être un `cat` explicite d’un fichier texte simple. Le contrôle accepte une seule signature explicite et une déclaration simple sur une ligne. Une demande ambiguë ou des paramètres complexes peuvent donc rester sans contrôle. La demande H1 répète sa signature et ne déclenche pas d’édition.

## Résultats de D2 face à son témoin C

Chaque ligne d’un jeu cumule huit tickets et trois passages. Chaque ticket a huit cas de test. Un module complet réussit les huit. Les délais sont exprimés en secondes et incluent les échecs. Un tour exploitable peut comporter des réponses fausses.

| Jeu | Variante | Cas | Modules complets | Exploitables < 90 s | Médiane | p75 | Max. | Séries conformes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Historiques | C | 153/192 | 9/24 | 21/24 | 12,77 | 15,45 | 19,69 | 0/3 |
| Historiques | C+D2 | 177/192 | 12/24 | 24/24 | 13,05 | 15,33 | 19,54 | 3/3 |
| Inédits réutilisés | C | 168/192 | 21/24 | 21/24 | 11,79 | 13,88 | 21,54 | 0/3 |
| Inédits réutilisés | C+D2 | 189/192 | 21/24 | 24/24 | 11,99 | 13,98 | 21,52 | 3/3 |
| Ensemble | C | 321/384 | 30/48 | 42/48 | 12,37 | 14,68 | 21,54 | 0/6 |
| Ensemble | C+D2 | 366/384 | 33/48 | 48/48 | 12,63 | 14,42 | 21,52 | 6/6 |

Une série de huit tickets passe le seuil si les huit lectures sont uniques et exactes, si les huit réponses sont exploitables chacune en **moins de 90 secondes**, et si au moins **quatre modules complets** et **53 cas sur 64** réussissent. Une réponse doit contenir un bloc Python importable et produire au moins un résultat comparable lors des appels. Chaque cellule donne les **réponses exploitables dans le délai · modules complets · cas réussis**.

| Jeu | Variante | Passage 1 | Passage 2 | Passage 3 |
| --- | --- | ---: | ---: | ---: |
| Historiques | C | 7 · 3 · 51 | 7 · 3 · 51 | 7 · 3 · 51 |
| Historiques | C+D2 | 8 · 4 · 59 | 8 · 4 · 59 | 8 · 4 · 59 |
| Inédits réutilisés | C | 7 · 7 · 56 | 7 · 7 · 56 | 7 · 7 · 56 |
| Inédits réutilisés | C+D2 | 8 · 7 · 63 | 8 · 7 · 63 | 8 · 7 · 63 |

## Gains par ticket

Cas réussis sur 24 par configuration. Les colonnes de durée indiquent les médianes de trois passages. La dernière colonne donne les positions des cas manqués au moins une fois avec D selon l’ordre du CSV. Une case vide de défaut est marquée par un tiret.

| Ticket | C | C+D2 | Gain | D2 appliqué | C, s | C+D2, s | Cas manqués après D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| H1 · Fusion JSON | 21 | 21 | 0 | 0/3 | 5,69 | 5,75 | 1 |
| H2 · Centimes | 24 | 24 | 0 | 0/3 | 14,92 | 15,28 | — |
| H3 · Flux SSE | 18 | 18 | 0 | 0/3 | 12,26 | 12,50 | 2, 3 |
| H4 · Dépendances | 24 | 24 | 0 | 0/3 | 10,14 | 10,64 | — |
| H5 · Factures CSV | 21 | 21 | 0 | 0/3 | 14,60 | 15,18 | 2 |
| H6 · Versions | 0 | 24 | +24 | 3/3 | 18,02 | 19,06 | — |
| H7 · Quota | 24 | 24 | 0 | 0/3 | 8,25 | 8,63 | — |
| H8 · Créneaux | 21 | 21 | 0 | 0/3 | 15,72 | 16,29 | 5 |
| N1 · Gestion des lots | 24 | 24 | 0 | 0/3 | 21,47 | 21,32 | — |
| N2 · Colisage | 24 | 24 | 0 | 0/3 | 8,23 | 8,14 | — |
| N3 · Itinéraire | 24 | 24 | 0 | 0/3 | 14,28 | 13,97 | — |
| N4 · Mesures | 24 | 24 | 0 | 0/3 | 5,84 | 6,19 | — |
| N5 · Rapprochement | 24 | 24 | 0 | 0/3 | 13,53 | 14,01 | — |
| N6 · Sessions | 24 | 24 | 0 | 0/3 | 11,72 | 11,72 | — |
| N7 · Zones | 24 | 24 | 0 | 0/3 | 12,93 | 12,88 | — |
| N8 · Pagination | 0 | 21 | +21 | 3/3 | 9,99 | 9,39 | 2 |

Le ticket **H6** devient entièrement correct après la mise entre guillemets d’une annotation d’union. Pour **N8**, la correction du nom public rend le module appelable. Sept cas sur huit passent. Le dernier cas révèle une erreur de traitement des doublons contradictoires. C’est pourquoi les huit réponses du second jeu sont exploitables alors que seuls sept modules sont complets.

Les autres erreurs concernent la création d’un objet imbriqué dans la fusion JSON (H1), la séparation de CR et LF entre deux fragments et un champ de données vide dans le flux SSE (H3), une facture en double à ignorer (H5) et une journée entièrement libre (H8). D2 n’intervient sur aucun de ces quatre tickets.

## Délais et attribution

Chaque paire compare deux exécutions indépendantes du même ticket au même passage. Chaque écart est calculé dans le sens **C+D moins C**. Une valeur positive pour le temps signifie une attente supplémentaire. La médiane des écarts appariés peut différer de la différence des deux médianes.

| Périmètre | Paires | Cas gagnés | Cas perdus | Médiane des écarts, s | p75 des écarts, s | Écart cumulé, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ensemble | 48 | 45 | 0 | +0,02 | +0,44 | +5,03 |
| Historiques | 24 | 24 | 0 | +0,29 | +0,58 | +7,88 |
| Inédits réutilisés | 24 | 21 | 0 | −0,11 | +0,05 | −2,85 |
| Nom corrigé localement | 3 | 21 | 0 | −0,20 | −0,09 | −1,38 |
| Avec appel au modèle | 3 | 24 | 0 | +0,98 | +1,15 | +2,15 |
| Sans correction | 42 | 0 | 0 | +0,05 | +0,41 | +4,26 |
| C en premier | 24 | 23 | 0 | −0,02 | +0,41 | +0,88 |
| C+D2 en premier | 24 | 22 | 0 | +0,06 | +0,46 | +4,14 |

Pour les **48 paires**, la réponse de C et le brouillon de C+D2 ont exactement la même empreinte SHA-256. Les compteurs de jetons traités, mis en cache et produits avant correction concordent également. Les six réponses modifiées ne diffèrent que sur une ligne de déclaration. Les 42 autres restent identiques. Chaque configuration reproduit le même texte aux trois passages de chaque ticket.

Les 48 tours de C totalisent **587,94 s**, ceux de C+D2 **592,97 s**, soit **5,03 s de plus (+0,86 %)**. La médiane des écarts appariés est de +15 ms. L’écart change de signe selon l’ordre de passage. La différence de durée d’une paire englobe la variabilité de la machine et la durée des tests. Un écart négatif ne démontre donc pas une accélération du moteur.

Sur les 45 réponses sans appel supplémentaire, le contrôle interne de D2 prend **2,71 ms au p75**, sous le budget de 100 ms. Les trois renommages prennent 1,56 à 3,75 ms. Les trois corrections d’annotation prennent 0,77 à 0,84 s et ajoutent 51 jetons de sortie au total. Sur les 48 réponses, D2 passe **2,49 s** dans le contrôle, dont 2,39 s pour les trois corrections avec Gemma.

### Interventions de D2

Le temps de contrôle de D mesure le traitement des événements reçus et, le cas échéant, l’aller-retour vers Gemma. La durée de la requête indiquée par le pont est comprise dans ce temps. L’import du module, la mise en mémoire du flux et la sérialisation finale sont inclus dans le délai client, hors du chronomètre interne de D. Les jetons supplémentaires sont inclus dans la consommation du client.

| Ticket | Passage | Défaut | Méthode | Décision | Contrôle D2, s | Requête, s | Jetons ajoutés |
| --- | --- | --- | --- | --- | ---: | ---: | ---: |
| N8 | 1 | nom | local | appliquée | 0,004 | — | 0 |
| H6 | 1 | annotation | gemma | appliquée | 0,783 | 0,778 | 17 |
| N8 | 2 | nom | local | appliquée | 0,002 | — | 0 |
| H6 | 2 | annotation | gemma | appliquée | 0,839 | 0,833 | 17 |
| N8 | 3 | nom | local | appliquée | 0,002 | — | 0 |
| H6 | 3 | annotation | gemma | appliquée | 0,770 | 0,766 | 17 |

## D1, première version conservée

Les mesures de D1 sont conservées dans leur intégralité. La décision de préparer D2 a suivi deux refus de correction sur le nom de N8. D1 est resté inchangé jusqu’à la fin des trois passages. Chaque campagne a son propre témoin C. L’ordre de passage de C et de la variante testée a été inversé dans la seconde campagne. Les délais de D1 et de D2 ne sont donc pas directement appariés.

| Jeu | Variante | Cas | Modules complets | Exploitables < 90 s | Médiane | p75 | Max. | Séries conformes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Historiques | C | 153/192 | 9/24 | 21/24 | 13,41 | 18,00 | 22,18 | 0/3 |
| Historiques | C+D1 | 177/192 | 12/24 | 24/24 | 14,49 | 17,56 | 26,22 | 3/3 |
| Inédits réutilisés | C | 168/192 | 21/24 | 21/24 | 12,22 | 14,68 | 35,02 | 0/3 |
| Inédits réutilisés | C+D1 | 168/192 | 21/24 | 21/24 | 12,85 | 15,96 | 38,86 | 0/3 |
| Ensemble | C | 321/384 | 30/48 | 42/48 | 13,06 | 15,98 | 35,02 | 0/6 |
| Ensemble | C+D1 | 345/384 | 33/48 | 45/48 | 13,63 | 17,08 | 38,86 | 3/6 |

| Jeu | Variante | Passage 1 | Passage 2 | Passage 3 |
| --- | --- | ---: | ---: | ---: |
| Historiques | C | 7 · 3 · 51 | 7 · 3 · 51 | 7 · 3 · 51 |
| Historiques | C+D1 | 8 · 4 · 59 | 8 · 4 · 59 | 8 · 4 · 59 |
| Inédits réutilisés | C | 7 · 7 · 56 | 7 · 7 · 56 | 7 · 7 · 56 |
| Inédits réutilisés | C+D1 | 7 · 7 · 56 | 7 · 7 · 56 | 7 · 7 · 56 |

| Ticket | Passage | Défaut | Décision | Contrôle D, s | Requête, s | Jetons de sortie ajoutés |
| --- | --- | --- | --- | ---: | ---: | ---: |
| N8 | 1 | nom | refusée | 0,897 | 0,893 | 10 |
| H6 | 1 | annotation | appliquée | 1,134 | 1,121 | 17 |
| N8 | 2 | nom | refusée | 0,800 | 0,797 | 10 |
| H6 | 2 | annotation | appliquée | 0,671 | 0,667 | 17 |
| N8 | 3 | nom | refusée | 0,579 | 0,576 | 10 |
| H6 | 3 | annotation | appliquée | 0,818 | 0,812 | 17 |

D1 conserve **48 brouillons identiques à C sur 48 paires**. Il récupère les huit cas de H6 à chacun des trois passages, sans perte ailleurs. Les six requêtes ajoutent 81 jetons de sortie. L’écart médian apparié du temps total est de +0,11 s. Sur les 42 réponses sans requête supplémentaire, le p75 de la vérification est de 5,26 ms.

Pour N8, les trois corrections du nom ont été refusées par le contrôle de structure. Le client ne conserve pas le texte rejeté. Dans un diagnostic distinct sur la déclaration du premier passage, Gemma a produit le nom initial au lieu du nom demandé. D1 a donc gardé le brouillon. D2 a appliqué le nom demandé sans utiliser de jeton supplémentaire. Ce diagnostic ne reconstitue pas les trois propositions originales et ne remplace aucun essai.

## Vérification séparée sur huit tickets à l’aveugle

Les huit inédits du premier comparatif étaient déjà connus. Pour vérifier ce qui se passe sur d’autres demandes, un auteur indépendant a créé huit tickets supplémentaires après le gel de D2, sans connaître les variantes. Il disposait du format et des anciens domaines à éviter. Les 64 résultats attendus ont été vérifiés avec des fonctions de référence et le même correcteur isolé avant toute génération. Aucun énoncé de ce jeu n’a servi à ajuster D2.

**Aucun gain mesuré à l’aveugle.** C et C+D2 obtiennent chacun **141/192 cas (73,4 %), 15/24 modules complets et 24/24 réponses exploitables**. Chaque passage donne 47/64 avec cinq modules complets. Il manque six réussites pour atteindre le seuil de 53 cas. D2 n’a détecté aucun défaut de déclaration à corriger. Les 24 paires ont des textes identiques, sans appel ni jeton supplémentaire. Le contrôle interne prend 1,54 ms au p75. L’écart médian apparié du temps complet est de −44 ms, avec un p75 de +0,51 s.

Après les mesures, le correcteur isolé a rejoué uniquement les 17 cas donnant une valeur fausse, une fois par réponse distincte, pour situer le premier écart de chaque cas. Cette vérification ne modifie aucun score.

- **Scrutin (V1)**. Les huit cas échouent. Dans six cas, le premier écart est une liste de scores au lieu d’un objet associant chaque candidat à son score. Deux cas diffèrent d’abord par le nombre de tours.
- **Modération (V7)**. Les huit cas échouent. La fonction renvoie les comptes par message au lieu de les cumuler par terme. Le premier écart est une liste au lieu d’un entier dans cinq cas, une longueur dans deux cas et une valeur dans un cas.
- **Retours produits (V5)**. Un cas échoue. La réponse inclut un ticket cité dans les demandes sans achat correspondant. La référence interprète les tickets connus comme ceux des achats.

Ces observations localisent les premières différences. Elles ne prouvent pas qu’une conversion de format résoudrait tous les cas. Le correcteur compare les clés et valeurs des objets JSON. Pour ces huit tâches, il ne vérifie pas l’ordre d’insertion des clés. Les fautes de déclaration sont absentes de cet échantillon. Le résultat ne mesure donc pas l’efficacité de D2 sur de nouvelles occurrences de ces fautes.

Même seuil, même protocole et trois passages. Chaque cellule d’un passage donne les **réponses exploitables dans le délai · modules complets · cas réussis**. Les durées par ticket sont les médianes de trois passages. Le [CSV séparé](axe-d-m5-validation.csv) contient 48 essais sur secteur. L’[annexe d’alimentation](axe-d-m5-incident.csv) conserve les deux observations d’origine et leur contrôle. Aucun de ces résultats ne contribue aux tableaux des 16 tickets initiaux.

| Variante | Passage 1 | Passage 2 | Passage 3 | Médiane, s | p75, s | Max., s | Séries conformes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| C | 8 · 5 · 47 | 8 · 5 · 47 | 8 · 5 · 47 | 9,91 | 12,97 | 24,79 | 0/3 |
| C+D2 | 8 · 5 · 47 | 8 · 5 · 47 | 8 · 5 · 47 | 10,17 | 13,52 | 25,97 | 0/3 |

| Ticket | C sur 24 | C+D2 sur 24 | Gain | D2 appliqué | C, s | C+D2, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V1 · Scrutin préférentiel | 0 | 0 | 0 | 0/3 | 14,52 | 13,68 |
| V2 · Classement sportif | 24 | 24 | 0 | 0/3 | 9,26 | 9,55 |
| V3 · Jours ouvrés | 24 | 24 | 0 | 0/3 | 6,64 | 6,50 |
| V4 · Contrôle d’accès | 24 | 24 | 0 | 0/3 | 11,98 | 13,29 |
| V5 · Retours produits | 21 | 21 | 0 | 0/3 | 24,15 | 24,16 |
| V6 · Cycle d’abonnement | 24 | 24 | 0 | 0/3 | 7,37 | 7,30 |
| V7 · Modération de texte | 0 | 0 | 0 | 0/3 | 11,42 | 10,88 |
| V8 · Mouvements de stock | 24 | 24 | 0 | 0/3 | 6,26 | 6,29 |

**Incident d’alimentation.** L’essai 24, côté C sur V7 au deuxième passage, a démarré sur secteur et s’est terminé sur batterie. Le pilote s’est arrêté après enregistrement de la réponse, puis a repris au 25 sur secteur. Le vérificateur de durée a refusé la série mixte. Les 48 observations brutes donnent les mêmes scores, avec des médianes de 10,18 s pour C et 10,08 s pour C+D2.

Le tableau sur secteur conserve 46 observations et reprend la paire complète dans l’ordre C+D2 puis C. L’annexe identifie les deux positions du plan (23, 24) et les deux nouveaux lancements (49, 50). Les deux réponses et leurs huit verdicts respectifs sont identiques aux originaux. Seules les mesures de temps de la paire sont remplacées dans le tableau sur secteur. Aucun résultat n’a été sélectionné en fonction du score. Les 50 lectures sont exactes. La croissance maximale du swap sur un essai est de 476,81 Mio.

SHA-256 de l’inventaire des tickets `93a6850cefc253f50005aa755bba2f55baa281eadd00711fd6be1c23de691297`, du plan de validation `13a8f4c2f5bbad5095b56d72528b70725ab6f43d72924c4af5fdee8d7e7775a9` et du contrôle sur secteur `49711fa323ff190e3a56ca94084fe729aa7c8bc9fa11f5f83e0bf22411a66df6`.

## Contrôle séparé sur douze déclarations

Douze déclarations inédites ont été préparées indépendamment et scellées avant leur ouverture. Les deux clients ont reçu les mêmes entrées, une fois chacun, en alternant le premier appelé. Chaque épreuve compare l’arbre de la déclaration finale à la cible et vérifie que le corps reste identique. Un contrôle des requêtes vérifie l’absence d’outil et du corps de fonction.

| Déclarations | D1 conformes | D2 conformes | Appels D1 | Appels D2 |
| --- | ---: | ---: | ---: | ---: |
| Nom seul | 6/7 | 7/7 | 7 | 0 |
| Annotation seule | 2/2 | 2/2 | 2 | 2 |
| Les deux défauts | 0/1 | 0/1 | 1 | 1 |
| Témoins déjà corrects | 2/2 | 2/2 | 0 | 0 |
| Ensemble | 10/12 | 11/12 | 10 | 3 |

Le cas combiné échoue avec les deux versions. La proposition ne respecte pas l’arbre attendu et le brouillon reste intact. D2 évite les sept appels consacrés à un simple nom. Ce petit contrôle porte sur des déclarations isolées. Il ne contribue à aucun score de ticket. Empreinte du jeu `2d8e1d94aff8a6a677234888793d2fcf8a5f93f95c3e0fb1bb2498d26a7844e6`.

## Débit du scénario standard

Le [banc du projet](benchmark.md) utilise sa tâche CSV inchangée, avec une chauffe puis trois tours chronométrés par bloc. Il contrôle la lecture et des marqueurs dans la réponse. Il ne valide pas les résultats du code. Les deux ordres ont été prévus avant ce contrôle. Un adaptateur identique sélectionne le client et active l’option pour C+D. Ce prompt ne précise pas Python 3.9. La correction est donc inactive. D1 et D2 partagent le même lanceur. Sur ce scénario, il n’importe pas le module de correction. C utilise le lanceur de référence de Neon. Ce test contrôle le débit du parcours ordinaire. Le véritable coût de D figure dans les mesures par ticket ci-dessus.

| Ordre | Variante | Trois tours, jetons/s | Médiane | Variation du swap, Mio | Seuil de 50 jetons/s |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | C | 60,85 · 64,23 · 62,17 | 62,17 | −72,0 | atteint |
| 2 | C+D1 | 64,47 · 69,07 · 64,14 | 64,47 | −40,0 | atteint |
| 3 | C+D1 | 63,97 · 64,22 · 65,39 | 64,22 | −86,9 | atteint |
| 4 | C | 59,65 · 64,29 · 68,87 | 64,29 | −56,0 | atteint |

Les quatre médianes dépassent **50 jetons/s**. Le banc a tourné avec le client D1 avant l’intégration de D2. À option inactive, le fichier modifié pour D2 n’est jamais chargé. L’écart entre les deux configurations vaut +2,30 jetons/s dans le premier ordre puis −0,07 dans l’autre. Ce changement de sens et le faible nombre de blocs empêchent de conclure à une accélération. Le [banc précédent](neon-m5.md) avait mesuré C à 97,98 puis 96,71 jetons/s. L’écart entre sessions touche aussi le témoin. Il serait trompeur de l’attribuer à D.

## Protocole et reproductibilité

- **Machine.** MacBook Pro M5 standard de 32 Gio, macOS 27.3, alimentation secteur, Python système 3.9.6, Codex CLI 0.180.0. Gemma 4 26B-A4B IT 4 bits, Metal, DFlash, contexte de 32 768 jetons, température zéro. Le moteur, le brouillon spéculatif et le classement du vocabulaire sont identiques dans les deux configurations.
- **Versions.** Client C de Neon au commit `47f4398` (SHA-256 local du lanceur commençant par `21745bbc`), lanceur commun de D1 et D2 `d0db2c57`. D1 au commit `997c478` (module `a0b98a1f`), D2 au commit `1f6263f` (module `3e6ae6c8`). Pont Rust commun `e2bc7892`, même binaire Fieldfare `0ce1f76f` issu du [correctif C](../optimizations/README.md#experimental-dflash-scheduling). Les versions installées restent indépendantes.
- **Ordre.** Les campagnes D1 et D2 reprennent les huit tickets historiques et les huit inédits de l’expérience précédente, désormais connus. Trois passages, 48 paires et 96 essais par campagne, soit 192 essais. La validation séparée ajoute 24 paires, soit 48 essais. Dans chaque paire, les deux variantes se suivent. Chacune passe en premier sur quatre tickets de chaque jeu par passage. L’ordre de chaque ticket s’inverse au passage suivant.
- **Lecture.** Même demande en français, même dossier de travail, exactement une commande `cat ticket.txt`, sortie vérifiée, aucun autre outil et aucun changement des fichiers. Les outils MCP et la réflexion sont désactivés. Le serveur redémarre avant chaque essai. La chauffe utilise une requête neutre. D est exécuté après le client Codex et avant l’émission de la réponse finale.
- **Séparation.** Le client ne reçoit ni les cas de test ni les résultats. Après arrêt de la génération et enregistrement de l’empreinte de la réponse, le correcteur d’origine contrôle l’AST puis exécute les cas dans des processus Python isolés par Seatbelt, sans réseau, sans écriture ni sous-processus. Une réponse inexploitable ou un cas non exécuté vaut zéro. Une mutation d’argument ou une réponse fausse ne rapporte aucun point. L’échange JSON ne distingue pas un tuple d’une liste.
- **Temps.** Le délai retenu additionne le temps du client et celui des tests. La commande, la génération et toute correction sont incluses. Démarrage et chauffe sont chronométrés à part. Le p75 utilise des quantiles inclusifs. Le délai maximal du client reste de 180 secondes et la limite préventive de croissance du swap est de 2 Gio par essai.
- **Contrôles.** Les 11 tests ciblés de D1, les 12 tests ciblés de D2, 21 tests de profil, 63 tests de protocole, cinq tests de permissions et le contrôle du lanceur de moteur ont réussi. Les huit déclarations synthétiques utilisées pour mettre au point la consigne ont vérifié l’unicité et le contenu de la requête de correction. Un témoin sans défaut n’a généré aucune requête supplémentaire. Un essai complet via Codex sur un fichier fictif a vérifié la lecture et la concordance des jetons. Les tests existants du moteur et du pont portent sur les mêmes artefacts que lors du [banc C](neon-m5.md). Les [alertes SwiftNIO du moteur optionnel](../SECURITY.md#optional-fieldfare-build) restent applicables.

Les 192 commandes de lecture des deux campagnes principales sont exactes. Ces 192 essais se sont déroulés sur secteur, sans dépassement de la limite de swap. Les horaires sont ceux du Mac (UTC+1). La dernière colonne indique la plus forte hausse du swap pendant un seul essai.

| Campagne | Début | Fin | Démarrage médian | Chauffe médiane | Hausse max. du swap |
| --- | ---: | ---: | ---: | ---: | ---: |
| C et C+D1 | 11 h 43 min 54 s | 12 h 16 min 32 s | 4,15 s | 2,04 s | 660,94 Mio |
| C et C+D2 | 12 h 22 min 59 s | 12 h 52 min 33 s | 3,85 s | 1,89 s | 242,75 Mio |

Les 48 réponses de C de chaque campagne reproduisent celles du [comparatif A/B/C](neon-m5.md). Sa médiane de 8,85 s sur ce premier banc était plus basse que les 13,06 s puis 12,37 s mesurées ici. C’est pourquoi les comparaisons de durée reposent sur le témoin relancé dans chaque paire. Les deux implémentations ont fait l’objet d’une revue indépendante avant leurs mesures.

## Limites d’interprétation

Une annotation mise entre guillemets permet de charger le module et d’appeler la fonction. Sous Python 3.9.6, `typing.get_type_hints()` peut encore lever `TypeError` en réévaluant l’union. Ce cas a été reproduit séparément sur une fonction fictive. Le contrôle de déclaration ne répare ni les règles métier ni les erreurs d’algorithme. Il n’accorde aucune garantie de sécurité au code généré.

Les trois répétitions d’un même énoncé ne sont pas trois problèmes indépendants. D a été conçu en connaissant les défauts de deux des seize tickets initiaux. Les huit tickets de validation ne couvrent qu’un petit nombre de tâches. Ces mesures sur un seul M5 ne suffisent pas à prédire la fréquence réelle des défauts de déclaration ni les performances sur d’autres machines.

## Vérifier les résultats depuis les CSV

Chaque export contient une ligne par essai pour une campagne. Les numéros d’ordre repartent à 1 à chaque campagne. `CD` désigne C+D. `total_s` additionne `client_s` et `tests_s` avant arrondi. `cas_detail` ordonne les huit cas par identifiant local. Les lettres `p`, `w`, `y`, `m`, `o`, `s`, `t`, `f`, `x` et `e` représentent un succès, une valeur fausse, une erreur de type, une mutation, une erreur d’ordre, une erreur de syntaxe, un délai dépassé, un refus par le filtre, un tour non qualifié ou une autre erreur d’exécution. `sha256_brouillon` est calculé avant la correction. `sha256_reponse` porte sur le texte transmis au correcteur. Le CSV ne contient ni énoncés privés, ni réponses générées, ni valeurs attendues.

Depuis la racine du dépôt, ce contrôle recalcule les scores de chaque configuration, les modules complets, les réponses exploitables dans le délai et la médiane en secondes. Il n’exécute aucun code généré.

```sh
/usr/bin/python3 -I - <<'PY'
import csv, statistics

for name in ("axe-d1-m5", "axe-d-m5", "axe-d-m5-validation"):
    with open("docs/" + name + ".csv", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    for arm in ("C", "CD"):
        trials = [r for r in rows if r["variante"] == arm]
        scores = [int(r["cas_valides"]) for r in trials]
        valid = sum(r["exploitable"] == r["sous_90s"] == "1" for r in trials)
        seconds = statistics.median(float(r["total_s"]) for r in trials)
        print(name, arm, sum(scores), scores.count(8), valid, round(seconds, 2))
PY
```

Le calcul des agrégats est reproductible depuis le dépôt. La régénération des réponses et leur nouvelle notation requièrent les fichiers privés du banc local.

SHA-256 du manifeste de D2 `fe9b8e0ebb4e1ef27e47fb0ec0660482886bb95c8123b5674be1a0bd283051e8`. Manifeste de D1 `d22e827fc07316bf44f2bd513f95ed38154201981824e05a74ea928daf491ab5`. Manifeste du débit `58a42680062ca21f2a50cb080db5120f79c64e64dd4f9c7f00fa6c5b1f9e5eae`.
