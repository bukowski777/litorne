# Litorne sur M5 · Réinitialiser une session sans recharger le modèle

28 décembre 2026 · [Litorne](../README.fr.md) · [Commande](api.md#experimental-session-reset) · [Compilation F](../optimizations/README.md#explicit-session-reset)

**F économise 5 min 14 s en moyenne sur une série de 48 tickets.** Sur les trois passages avec chauffe, Gemma 4 conserve chaque cas réussi par le témoin C+D2+E. Le score reste à **182/192 sur les 24 connus** et **166/192 sur les 24 inédits**. Sur 144 paires, 141 produisent deux textes identiques, octet pour octet. Trois ne donnent de réponse finale dans aucun des deux modes.

**Décision.** Garder F comme option pour les clients indépendants d’un même utilisateur. La commande réussit les contrôles de session. Les trois échecs récurrents empêchent de généraliser la qualification du parcours Python aux inédits. Une réponse rapide ne suffit pas à valider un module.

## Gain mesuré sur trois passages

Chaque durée moyenne porte sur une série de 24 tickets, ou de 48 pour l’ensemble. CDE redémarre le serveur pour chaque ticket. F garde les poids chargés sur une série de 24 et réinitialise explicitement le moteur avant chaque client. Les deux modes envoient la même requête de chauffe. Les secondes sont arrondies après le calcul des écarts.

| Jeu | Durée moyenne CDE | Durée moyenne F | Temps gagné | Réduction | Facteur | Réduction au chronomètre |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Connus | 6 min 45 s | 4 min 17 s | 2 min 28 s | 36,5 % | 1,57× | 36,8 % |
| Inédits | 9 min 08 s | 6 min 21 s | 2 min 46 s | 30,4 % | 1,44× | 30,6 % |
| Ensemble | 15 min 53 s | 10 min 39 s | 5 min 14 s | 33,0 % | 1,49× | 33,2 % |

Le seuil de réduction de 30 % s’applique au cumul des trois passages de chaque jeu. **Les 30,4 % sur les inédits sont fragiles.** Les deux premiers passages donnent ensemble 26,2 %. Sur le dernier, un témoin atteint le délai maximal de 180 s et un autre prend presque 120 s. Ces tentatives restent dans le résultat. Sur les connus, les passages 2 et 3 réunis donnent encore 31,4 % après un premier passage particulièrement favorable à F. Ces mesures décrivent ce Mac pendant l'essai. La charge des autres applications n'était pas contrôlée.

| Jeu | Gain ≥ 30 % | Aucun cas perdu | 182/192 à chaque passage | Commande dans le budget | 9 groupes conformes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Connus | oui | oui | oui | oui | oui |
| Inédits | oui | oui | — | oui | non |

Les scores et nombres de modules communs aux deux modes sont inscrits une seule fois. Une flèche indique un changement de CDE à F. Les gains et pertes portent sur les mêmes cas nommés. Deux réponses absentes ne comptent jamais comme deux textes identiques.

| Jeu et passage | CDE (s) | F (s) | Réduction | Cas | Modules complets | Textes identiques | Gains / pertes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Connus · 1 | 475,78 | 264,69 | 44,4 % | 182/192 | 16/24 | 24/24 | 0 / 0 |
| Connus · 2 | 356,15 | 230,20 | 35,4 % | 182/192 | 16/24 | 24/24 | 0 / 0 |
| Connus · 3 | 383,88 | 277,15 | 27,8 % | 182/192 | 16/24 | 24/24 | 0 / 0 |
| Connus · cumul | 1 215,81 | 772,04 | 36,5 % | 546/576 | 48/72 | 72/72 | 0 / 0 |
| Inédits · 1 | 491,70 | 361,54 | 26,5 % | 166/192 | 19/24 | 23/24 | 0 / 0 |
| Inédits · 2 | 493,08 | 365,69 | 25,8 % | 166/192 | 19/24 | 23/24 | 0 / 0 |
| Inédits · 3 | 658,48 | 416,81 | 36,7 % | 166/192 | 19/24 | 23/24 | 0 / 0 |
| Inédits · cumul | 1 643,26 | 1 144,04 | 30,4 % | 498/576 | 57/72 | 69/72 | 0 / 0 |
| Ensemble · cumul | 2 859,07 | 1 916,08 | 33,0 % | 1044/1152 | 105/144 | 141/144 | 0 / 0 |

## D’où vient le temps gagné

Les démarrages et la préparation représentent **79,3 % de l’économie totale**, soit 747,74 s sur les trois passages des deux jeux. Sur les seuls inédits, ils expliquent 357,86 s, soit 21,8 % du temps de référence. L’écart restant inclut les variations de cadence du Mac pendant les requêtes. Les essais ne permettent pas d’attribuer l’ensemble du gain au décodage.

Temps cumulés en secondes. Les colonnes de chauffe et de réinitialisation détaillent la préparation. Un montant négatif sur une ligne d’économies correspond à un surcoût.

| Jeu et mode | Démarrage | Préparation | Dont chauffe | Dont reset | Client | Tests | Total | Chronomètre des blocs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Connus · CDE | 302,17 | 136,43 | 134,39 | 0,00 | 744,92 | 32,29 | 1 215,81 | 1 243,64 |
| Connus · F | 13,22 | 35,49 | 31,37 | 2,17 | 692,58 | 30,74 | 772,04 | 785,94 |
| Connus · économies | 288,94 | 100,94 | 103,02 | −2,17 | 52,34 | 1,55 | 443,77 | 457,70 |
| Inédits · CDE | 275,77 | 129,41 | 127,48 | 0,00 | 1 212,29 | 25,79 | 1 643,26 | 1 669,50 |
| Inédits · F | 10,75 | 36,57 | 32,29 | 2,14 | 1 068,88 | 27,84 | 1 144,04 | 1 159,00 |
| Inédits · économies | 265,03 | 92,84 | 95,19 | −2,14 | 143,41 | −2,05 | 499,22 | 510,50 |

Les durées suivantes mesurent le client et les tests en secondes. La colonne sous 90 s compte les réponses exploitables respectant ce délai. Les deux dernières colonnes chronomètrent séparément la commande de réinitialisation complète, en millisecondes.

| Jeu et mode | Médiane | p75 | Maximum | < 90 s | Exploitables | Lectures exactes | F p75 (ms) | F max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Connus · CDE | 9,45 | 11,96 | 34,04 | 72/72 | 72/72 | 72/72 | — | — |
| Connus · F | 9,00 | 11,56 | 33,82 | 72/72 | 72/72 | 72/72 | 34,2 | 44,7 |
| Inédits · CDE | 6,72 | 12,10 | 180,15 | 63/72 | 63/72 | 71/72 | — | — |
| Inédits · F | 6,64 | 11,03 | 120,29 | 63/72 | 63/72 | 72/72 | 34,2 | 64,0 |

La commande F prend **34,2 ms au p75** et **64,0 ms au maximum** sur 144 appels, sous les budgets de 250 et 1 000 ms. Toutes les chauffes démarrent avec zéro jeton repris. Le premier appel de Codex réutilise ensuite deux jetons de cette chauffe dans les deux modes. Le prétest Metal décrit plus bas vérifie la remise à zéro sans chauffe.

## Ce qui bloque sur les inédits

Les trois nombres d’une cellule suivent les trois ordres. Pour les deux modes, les 9 séries de huit tickets connus passent et les 9 séries inédites échouent. Chaque lot inédit dépasse les seuils de 4 modules et 53 cas. Il lui manque une huitième réponse exploitable en moins de 90 s.

| Lot et mode | Cas sur 64 | Modules sur 8 | Exploitables < 90 s sur 8 | Passages conformes |
| --- | ---: | ---: | ---: | ---: |
| H · CDE et F | 59 · 59 · 59 | 4 · 4 · 4 | 8 · 8 · 8 | 3/3 |
| N · CDE et F | 63 · 63 · 63 | 7 · 7 · 7 | 8 · 8 · 8 | 3/3 |
| V · CDE et F | 60 · 60 · 60 | 5 · 5 · 5 | 8 · 8 · 8 | 3/3 |
| X · CDE et F | 55 · 55 · 55 | 6 · 6 · 6 | 7 · 7 · 7 | 0/3 |
| Y · CDE et F | 56 · 56 · 56 | 7 · 7 · 7 | 7 · 7 · 7 | 0/3 |
| Z · CDE et F | 55 · 55 · 55 | 6 · 6 · 6 | 7 · 7 · 7 | 0/3 |

- **X4** contient deux blocs Python. **Z3** en contient douze. Le contrat exige une seule proposition. Le juge n’assemble aucun bloc et ne sélectionne aucune solution.
- **Y4** ne livre aucun texte final. Cinq essais atteignent 7 680 jetons sur la seconde requête. Le dernier témoin expire à 180 s. Sa lecture exacte ne peut pas être confirmée et le décompte de sortie de cette seconde requête est incomplet. Les huit cas restent en échec.
- Sur les trois passages F des inédits, le client et les tests de ces trois tickets prennent **604,81 s sur 1 144,04 s**. Cela représente 52,9 % de la durée totale, démarrages et préparation compris. Ils mobilisent 64,5 % des jetons de sortie et expliquent 24 des 26 cas manquants à chaque passage. La priorité est de produire une solution unique dans le délai imparti.

Chaque note est sur huit. L’astérisque indique une réponse inexploitable. Les 24 connus ont tous des textes et des verdicts identiques entre CDE et F sur les trois passages. Les textes concordent également avec les 72 réponses CDE de la campagne E.

| Ticket | CDE sur 8 | F sur 8 | Identiques | Gains / pertes |
| --- | ---: | ---: | ---: | ---: |
| X1 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| X2 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| X3 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| X4 | 0* · 0* · 0* | 0* · 0* · 0* | 3/3 | 0 / 0 |
| X5 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| X6 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| X7 | 7 · 7 · 7 | 7 · 7 · 7 | 3/3 | 0 / 0 |
| X8 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Y1 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Y2 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Y3 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Y4 | 0* · 0* · 0* | 0* · 0* · 0* | 0/3 | 0 / 0 |
| Y5 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Y6 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Y7 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Y8 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Z1 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Z2 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Z3 | 0* · 0* · 0* | 0* · 0* · 0* | 3/3 | 0 / 0 |
| Z4 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Z5 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Z6 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |
| Z7 | 7 · 7 · 7 | 7 · 7 · 7 | 3/3 | 0 / 0 |
| Z8 | 8 · 8 · 8 | 8 · 8 · 8 | 3/3 | 0 / 0 |

## Requêtes et corrections

Les trois dernières colonnes comparent les textes non vides de F à CDE aux étapes successives. Les jetons concernent les appels client. La chauffe est comptée à part dans les fichiers de mesures. Les compteurs du témoin interrompu s’arrêtent au dernier appel documenté.

| Jeu et mode | Démarrages | Requêtes client | Entrée | Dont cache | Sortie | Brouillons identiques | Après D2 | Après E |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Connus · CDE | 72 | 147 | 93 741 | 40 269 | 38 148 | — | — | — |
| Connus · F | 3 | 147 | 93 741 | 40 269 | 38 148 | 72/72 | 72/72 | 72/72 |
| Inédits · CDE | 72 | 147 | 89 033 | 39 712 | 59 109 | — | — | — |
| Inédits · F | 3 | 147 | 89 712 | 40 269 | 66 789 | 69/72 | 69/72 | 69/72 |

D2 intervient six fois et E six fois sur les connus, par mode. Sur les inédits, D2 intervient trois fois et E ne modifie aucun texte. Les deux variantes possèdent ces contrôles. Cette comparaison isole F et ne mesure pas un gain indépendant de D2 ou de E.

## Ce qui peut servir à d’autres modèles

Le banc, la comparaison des cas et le lancement de clients indépendants sont réutilisables. Le [renommage D2](../python_repair.py) et [les deux corrections E](../python_returns.py) s’appliquent localement à un format précis de sortie Python 3.9. D2 peut redemander une ligne au modèle pour une annotation. L’efficacité dépend des erreurs réellement produites. Sur un [contrôle synthétique distinct](axe-e-m5.md), E n’a corrigé aucune des 42 erreurs proposées.

Le [lanceur](../launch.py) et le [traducteur de requêtes](../src/request.rs) de cette branche ciblent Gemma 4. Les marqueurs de conversation, le vocabulaire et les réglages de DFlash sont propres à cette pile. Le contrat de F peut être porté, à condition de vérifier dans chaque moteur que le cache, les positions et l’état adaptatif sont effectivement réinitialisés avant le prochain appel. Aucun gain chiffré de cette page n’est extrapolable à un autre modèle.

## Fichiers et périmètre

- [288 essais avec chauffe](axe-f-m5.csv) et [18 blocs chronométrés](axe-f-m5-blocs.csv)
- [Contrôles des 36 groupes de huit](axe-f-m5-groupes.csv), en distinguant les modes et les ordres

La comparaison principale s’est terminée sans interruption sur secteur. La plus forte hausse de swap observée dans un bloc était de 836,74 Mio, sous la limite de 2 Gio.

Un contrôle secondaire sans chauffe avait été prévu sur l’ordre 2. Après un premier démarrage interrompu avant génération et douze témoins terminés, le Mac est passé sur batterie pendant le bloc F suivant. Les douze réponses de ce bloc sont restées sans note. Ce contrôle a été suspendu pour raccourcir la validation de la version. Aucun des 24 essais supplémentaires n’entre dans les résultats. Le prétest Metal demeure le seul contrôle terminé sans chauffe. On ne peut pas extrapoler les scores Python au cas sans chauffe.

## Comment reproduire la comparaison

### Deux parcours, les mêmes fichiers de travail

Le témoin **CDE** relance Fieldfare et le pont pour chaque ticket. **F** utilise un serveur par passage de 24 tickets. Une commande authentifiée [`./target/release/litorne --reset-session`](api.md#experimental-session-reset) précède chaque ticket F, y compris le premier. Un nouveau client Codex démarre à chaque essai. Les deux modes utilisent le même lanceur Python, les mêmes scripts D2 et E, le même catalogue et les mêmes modèles. Les deux profils utilisent les coûts DFlash fixes de C. D2 vérifie la déclaration de la fonction et E contrôle deux formes du résultat.

Sur le parcours principal, chaque mode envoie **la même demande de chauffe** juste avant le client. Elle demande seulement « Réponds uniquement OK. » avec une limite de 16 jetons. Aucun message système spécial ne déclenche la remise à zéro. Tous les clients utilisent `--connect --json --repair-python --repair-returns`, sans Thinking ni MCP. Le premier appel de Codex demande la lecture de `ticket.txt`. Un seul ticket est présent dans le répertoire de travail.

Le moteur [F](../optimizations/README.md#explicit-session-reset) exige une action explicite alors que le [prototype I](axe-e-m5-persistant.md) déduisait une frontière de session à partir d'un changement de rôle. Lorsque le moteur est libre, F invalide le préfixe et le point de reprise du message système, réinitialise les positions de calcul et restaure le vocabulaire initial du modèle et du proposeur DFlash. Les poids restent chargés. Le pont efface les règles d’outils mémorisées et renouvelle l’identifiant de session après confirmation. La commande contrôle le nouvel identifiant à son tour.

Le prétest Metal a utilisé un seul serveur, dix générations et quatre réinitialisations sans demande de chauffe. Deux requêtes identiques avec instruction système ont réutilisé 44 jetons sur 45. Après une demande différente, la restauration du point de reprise a réutilisé 27 jetons sur 45. Une réinitialisation a ramené ce compteur à 0, puis une nouvelle répétition à 44. Sans instruction système, le compteur est passé de 17/18 à 0/18, puis à 17/18. Les quatre commandes ont pris de 28,10 à 28,76 ms et produit cinq sessions distinctes en comptant la première. Il s’agit d’une réinitialisation logique. Elle ne garantit ni l’écrasement physique de la mémoire ni l’isolation de plusieurs utilisateurs. Réserver le serveur à un client à la fois et attendre sa sortie complète.

### Jeux et déroulement

- **K** reprend sans modification les lots H, N et V de [l’axe E](axe-e-m5.md). La référence historique sert à vérifier les réponses. Les gains sont tous calculés face aux redémarrages de la nouvelle campagne.
- **U** réunit trois lots X, Y et Z de huit nouveaux problèmes. Les 24 sujets ont été conçus séparément, sans accès aux anciennes réponses. Une revue indépendante a vérifié les attendus des 192 cas et l'absence de doublon fonctionnel entre les deux jeux. Les références passent les 192 cas. Un défaut volontaire par ticket est détecté sur 24/24 tickets. Le jeu et les huit cas par ticket ont été figés avant les inférences. Ce test mesure un transfert sur de nouveaux énoncés internes. Il ne prouve aucune absence dans les données d’entraînement du modèle.
- Pour chaque passage, le témoin traite les 12 premiers tickets, F traite les 24 dans le même ordre, puis le témoin traite les 12 autres. Les trois ordres de K reprennent ceux de E. Les mêmes permutations sont appliquées aux trois nouveaux lots. L’ordre des séries est K1, U1, U2, K2, K3 et U3. Cela donne **144 paires** et 288 exécutions.
- Les réponses sont enregistrées avec leur empreinte avant notation. Le pilote attend l’arrêt du serveur avant de lancer les tests cachés dans des processus Python isolés par Seatbelt. Aucune exécution concurrente de deux modèles. Les cas, oracles et réponses restent privés. Les CSV permettent de recalculer la comparaison, sans reproduire les énoncés ni les solutions.

### Critères et durées

Un ticket qualifié exige une seule lecture exacte et réussie par `cat ticket.txt`, la sortie attendue du client, un seul bloc Python et un appel effectif de la fonction. Si la réponse est inexploitable, ses huit cas restent au dénominateur avec zéro réussite. Les gains et pertes comparent chaque cas nommé entre les deux bras d’une paire. Une nouvelle réussite ne compense pas une régression ailleurs. Les répétitions ne créent pas de nouveaux problèmes indépendants.

Le **temps comparé** additionne démarrage, préparation, client et tests. La préparation inclut la mise en place du ticket, les sondes, la chauffe éventuelle et la commande F complète. Les colonnes `dont_neutre_s` et `dont_reset_s` y sont déjà incluses. Le démarrage d’un serveur F est compté une seule fois, sur son premier ticket. Les comparaisons de temps portent donc sur des séries entières. Le **chronomètre des blocs** inclut également les arrêts, la collecte des preuves et le lancement des correcteurs. Un gain de temps est la différence des sommes rapportée à la somme du témoin. Les percentiles utilisent une interpolation linéaire inclusive.

Les seuils sont fixés avant les essais. L’objectif par jeu est de réduire le temps cumulé d’au moins 30 % sans perdre un seul cas réussi. Sur K, F doit aussi conserver au moins 182/192 à chaque passage. Le budget de la commande complète est de 250 ms au p75 et de 1 s maximum. Le délai limite du client reste de 180 s. **Le seuil produit est distinct.** Chaque groupe de huit doit fournir huit lectures exactes et huit réponses exploitables strictement sous 90 s, client et tests compris, avec au moins quatre modules complets et 53/64. Un module complet passe ses huit cas.

### Environnement et traçabilité

MacBook Pro Apple M5, 32 Gio, macOS 27.3 (26C62), secteur, Gemma 4 26B-A4B IT 4 bits, DFlash, Codex CLI 0.180.0 et Python système 3.9.6. Les relevés du swap concernent tout le Mac. La règle d’arrêt du bloc est une perte d’alimentation secteur ou une hausse de plus de 2 Gio du swap. Aucun rejeu n’est autorisé pour améliorer une note.

Le code F est le commit `e4f2df0`, issu de `391845f`. Le serveur est construit depuis la [révision Fieldfare verrouillée](../UPSTREAM.md#reference-environment) avec les changements de C et le [correctif F](../optimizations/fieldfare/session-reset.patch). Le jeu de sources testé a été comparé à un nouvel assemblage du même commit et des correctifs. Les empreintes des binaires ci-dessous décrivent cette machine. Une recompilation peut en produire d’autres.

| Élément | SHA-256 |
| --- | --- |
| Pont CDE | `e2bc7892303a74b14901369615e837567057351c9f55e00cd490450ee3b86abc` |
| Pont F | `8abc451e4de448b8ea91beff0e65d582921b01a946c914bfe323e4d6887e2849` |
| Serveur CDE | `0ce1f76f04bc4eb45319fe833dd7aedc341713693add1f31b76999038064b4b7` |
| Serveur F | `cd1ef09d001b9167ab7696c3285e45c31e11a06053bae03e5c1ae8d3715caef1` |
| Manifeste du jeu inédit | `3d871c5cc535db6bbc714e99a30d81de96becd2ac0d3e5e5ff455d688ca268d4` |
| Plan d’exécution principal | `3a89a6d6bb6e92ccdec2f72c84056a8a2f848f54d6a690381079ddf8fed9d598` |
| Protocole complémentaire | `10a7b3e35d191ca5776e2989e4482d45bfdc4c86f339d938f40a8a7d8f3d5081` |

### Recalcul depuis les CSV

Les huit positions de `cas_detail` suivent les noms des cas triés par ticket. `p` signifie réussite, `w` résultat incorrect, `o` ordre incorrect, `m` mutation de l’entrée et `x` réponse inexploitable. Les autres lettres codent des erreurs d’exécution. `ordre_axe_e` relie K à la ligne CDE historique. Les empreintes comparent le brouillon, le résultat après D2 et le texte final.

Depuis la racine du dépôt, cette commande recalcule les durées, la conservation des cas et l’identité des réponses. Elle ne charge aucun code généré.

```sh
/usr/bin/python3 -I - <<'PY'
import csv, hashlib
from pathlib import Path
path = Path("docs/axe-f-m5.csv")
expected = 288
with path.open(encoding="utf-8") as file:
    rows = list(csv.DictReader(file))
assert len(rows) == expected
for dataset in ("K", "U"):
    arms = {"CDE": {}, "F": {}}
    for r in rows:
        if r["jeu"] != dataset:
            continue
        key = (r["passage"], r["ticket"])
        arm = arms[r["mode"]]
        assert key not in arm
        assert len(r["cas_detail"]) == 8
        assert r["cas_detail"].count("p") == int(r["cas_valides"])
        elapsed = sum(float(r[c]) for c in ("demarrage_s", "preparation_s", "client_s", "tests_s"))
        assert abs(float(r["temps_s"]) - elapsed) < 1e-6
        assert int(r["reinitialisation_confirmee"]) == (r["mode"] == "F")
        assert int(r["requetes_preparation"]) == 1
        assert int(r["cache_chauffe"]) == 0
        arm[key] = r
    a, b = arms.values()
    assert a.keys() == b.keys() and len(a) == expected // 4
    before, after = (sum(float(r["temps_s"]) for r in g.values()) for g in (a, b))
    scores = [sum(int(r["cas_valides"]) for r in g.values()) for g in (a, b)]
    pairs = [(x == "p", y == "p") for k in a
             for x, y in zip(a[k]["cas_detail"], b[k]["cas_detail"])]
    empty = hashlib.sha256(b"").hexdigest()
    same = sum(a[k]["sha256_reponse"] == b[k]["sha256_reponse"] != empty for k in a)
    print(path.name, dataset, "CDE/F", round(before, 2), round(after, 2),
          "gain", f"{1-after/before:.1%}", "cas", scores, "gains", pairs.count((False, True)),
          "pertes", pairs.count((True, False)), "textes identiques", same)
PY
```
