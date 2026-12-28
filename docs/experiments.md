# Litorne v0.6.0 sur M5 — 27 décembre 2026

> Les résultats ci-dessous décrivent les premières séries. Le [comparatif Neon du 28 décembre](neon-m5.md) mesure les trois pistes suivantes sur les huit tickets historiques et huit nouveaux tickets.

## Point de reprise

**La lecture est corrigée. La génération du code reste instable.** Sur le M5 de 32 Gio, les 16 séries complètes de développement après correction ont toutes respecté la commande unique, soit 128 lectures sur 128. Les mêmes huit tickets ont servi à régler les consignes. Leur taux de réussite ne prédit pas celui de nouveaux projets.

Dans la série 16, le pont `2b8f300f` et le lanceur `5783720c` ont rendu **7 réponses exploitables sur 8**. Ces identifiants sont des préfixes SHA-256 du binaire local et de `launch.py`. Le ticket qui demande un lecteur de flux SSE provoque une répétition de texte pendant la génération du module Python. La commande réussit en premier. La passe suivante s’arrête après 84,15 s avec `repeated=true` et `length=false`. Le tour se termine en échec au bout de 85,77 s, sans second appel de commande. Le modèle a produit 5 modules entièrement corrects et réussi 53 des 64 cas prévus. 56 ont pu être exécutés. Le débit de cette combinaison reste à valider.

| Série | Pont / lanceur | Réponses exploitables | Modules complets | Cas réussis / prévus | Tour le plus long, tests compris |
| --- | --- | ---: | ---: | ---: | ---: |
| 12 | `ee87be67` / `94937aee` | 8 | 4 | 53/64 | 11,42 s |
| 13 | `2b8f300f` / `592c8048` | 6 | 4 | 45/64 | 99,48 s |
| 14 | `e488b89f` / `94937aee` | 7 | 4 | 51/64 | 13,94 s |
| 15 | `2b8f300f` / `94937aee` | 8 | 4 | 51/64 | 29,25 s |
| 16 | `2b8f300f` / `5783720c` | 7 | 5 | 53/64 | 85,77 s |

La série 12 atteint les seuils des tickets mais échoue au contrôle des marqueurs du [banc de débit](benchmark.md). La série 13 atteint 73,50 jetons/s en médiane mais dépasse les 90 s sur un ticket. La série 14 échoue aussi au contrôle des marqueurs. Il faut une seule version qui réussisse les deux bancs. Le contrôleur ne reprend aucun bloc d’une autre réponse.

**Où regarder.** Suivre le mode du client depuis [`session_facts`](../launch.py) et [le pont HTTP](../src/main.rs), puis examiner [les consignes des outils](../src/tools.rs), [`history` et `read_body`](../src/request.rs), [le flux du moteur](../src/backend.rs) et [`Events::repeated` et `finish`](../src/events.rs). Le seuil de répétition protège les longues sorties légitimes. L’abaisser couperait le flux plus tôt sans fournir un module utilisable. Une piste à vérifier est de comparer à entrée identique le rendu après lecture du fichier et le parcours direct sans outils, puis d’isoler l’effet du décodage spéculatif. La cause de la boucle reste ouverte.

**Contrôle reproductible sans poids.** Depuis la racine, ports 18086 et 18087 libres, ce test vérifie qu’une répétition simulée est signalée comme un échec. Il ne reproduit pas la décision du modèle de répéter du texte.

```sh
cargo build --release --locked
/usr/bin/python3 -I tests/protocol.py TestBridge.test_read_only_repeated_text_is_not_a_completed_answer
```

Avec le [moteur local configuré](setup.md), tester aussi une demande de module dans un projet temporaire avec une seule commande de lecture de fichier. Examiner séparément le nombre de commandes, la fin du tour, la présence d’un seul bloc Python importable et son comportement. Le banc local de huit tickets et ses cas cachés restent hors dépôt. Les clients utilisent le mode normal, sans Thinking ni MCP. Conserver les permissions du terminal, les limites de génération et le [seuil de débit](benchmark.md).

## Comparaison avec la v0.5.2

La référence est `acb7a0f`. Le pont Rust compacte les résultats Alexandrie. Le [profil M5 optionnel](../optimizations/README.md) ajoute la restauration du cache système, ce qui demande de recompiler le moteur. Les poids restent les mêmes. Nous avons écarté le transfert des estimations de coût DFlash d’une requête à la suivante. Il avait ralenti les requêtes courtes de 3,7 % en médiane.

## Résultats Alexandrie

Le pont valide le JSON de `mcp__alexandrie.zim_search` puis enlève les blancs hors chaînes avant la coupe à 32 768 octets. L’ordre, les échappements, les nombres et l’en-tête restent intacts. Le modèle reçoit le résultat cité comme donnée non fiable. Pour une recherche multi-archives, une indication fixe rappelle où se trouvent les chemins d’articles. Codex garde sa réponse originale. Un résultat trop grand peut toujours être coupé.

Les quatre recherches réelles sur dix archives, trois résultats au plus par archive, sont rejouées après l’appel MCP. Le premier chemin demandé doit être exact, hormis les espaces périphériques et délimiteurs Markdown. Les requêtes des deux versions ont la même empreinte. Les mesures de la v0.5.2 proviennent de la série ABC du même jour. Le temps exclut la recherche ZIM et le lancement du serveur.

| Recherche | Jetons neufs v0.5.2 → v0.6.0 | Durée v0.5.2 → v0.6.0 | Chemin exact v0.5.2 → v0.6.0 |
| --- | ---: | ---: | --- |
| Compost | 10 201 → 9 129 | 32,23 → 25,53 s | oui → oui |
| Rosier | 10 796 → 9 888 | 45,85 → 27,89 s | non → oui |
| Photosynthèse | 9 972 → 8 211 | 29,37 → 22,87 s | oui → oui |
| Thermodynamique | 9 511 → 7 735 | 28,16 → 21,63 s | non → oui |

**34 963 jetons au lieu de 40 480 (−13,6 %), quatre réponses exactes sur quatre au lieu de deux.** Les quatre résultats tiennent sans coupe, contre deux précédemment. Le compactage seul puis les retours à la ligne entre objets ont donné le nom de l’archive pour compost. L’indication de structure corrige cette erreur. Ce petit jeu a servi à la mise au point. Chaque recherche a été mesurée une fois par version, en séries distinctes. Seules deux paires donnent deux réponses exactes. Aucune conclusion générale sur la latence ou d’autres archives.

## Retour après une lecture longue

Le moteur conserve le premier tour système complet admissible, jusqu’à 2 048 jetons. Il copie sur le GPU les clés et valeurs de Gemma et de DFlash tant que leurs anneaux sont intacts. Le cache vivant reste prioritaire s’il peut revenir au moins aussi loin. Sinon le moteur restaure la copie uniquement pour les mêmes jetons système en décodage spéculatif. Un changement d’instructions, de dossier ou d’outils peut empêcher cette réutilisation. Ne partager un processus qu’entre clients de confiance. La copie disparaît à l’arrêt. Sur ces poids, elle occupe 240 Kio par jeton, au plus 480 Mio hors allocations temporaires.

Un contrôle HTTP ciblé remplit le cache, traite ensuite 4 318 jetons neufs et revient au système initial. La v0.6.0 restaure 1 009 jetons et en relit 18. Après modification des instructions, seuls quatre jetons communs sont réutilisés. Les quatre réponses sont exactes.

Le pilote `sessions` concatène deux fichiers avec une seule commande. Les deux versions répondent `Profile` au lieu de `EnginePin`. Cette paire est exclue des gains et conservée comme échec de qualité. Le scénario complémentaire `project` identifie les classes dans deux lectures séparées. Chaque série démarre un serveur neuf, puis trois clients Codex en lecture seule dans le même projet temporaire. Le premier effectue un calcul, le deuxième lit `tests/profile.py` et le troisième lit `tests/backend.py`. Le banc vérifie les sorties des commandes et les réponses finales. Il ne rejoue aucune conversation privée.

### Trois paires avec le lanceur de chaque version, série 12

Nous avons alterné l’ordre des versions. La v0.5.2 commence les première et troisième paires, la v0.6.0 la deuxième. Les deux clients lisent les mêmes fichiers de test du dépôt v0.6.0. Les 18 réponses sont exactes et les neuf paires d’empreintes des réponses correspondent. La première lecture traite 5 795 à 5 798 jetons neufs en v0.5.2 et 5 767 en v0.6.0. Au retour, le moteur v0.6.0 restaure 452, 454 et 453 jetons système, soit environ 106 Mio. La référence en reprend zéro. Les noms aléatoires des dossiers temporaires expliquent de petites différences de longueur entre clients.

| Mesure | v0.5.2 médiane / p75 | v0.6.0 médiane / p75 |
| --- | ---: | ---: |
| Calcul initial, s | 2,451 / 2,835 | 2,013 / 2,016 |
| Lecture longue, s | 11,870 / 12,076 | 11,972 / 12,126 |
| Retour avec lecture courte, s | 2,679 / 2,902 | 2,066 / 2,110 |
| Préremplissage du premier appel au retour, ms | 1 049 / 1 102 | 337 / 343 |
| Séquence des trois clients, s | 17,704 / 17,781 | 16,057 / 16,251 |

**Après lecture longue, le délai médian baisse de 22,9 %.** La lecture suivante est plus rapide dans les trois paires. La séquence complète gagne 9,3 % en médiane et son p75 baisse aussi. Elle est plus rapide dans deux paires, puis plus lente de 0,055 s dans la troisième. La lecture longue seule prend 0,10 s de plus en médiane. Les deux versions diffèrent par le lanceur, le pont et le moteur. Ces mesures ne permettent pas d’attribuer tous les écarts au cache ni de prédire la fréquence de sa réutilisation en pratique.

Le p75 est interpolé. Chaque durée comprend le lancement de Codex, les outils et la réponse, hors démarrage du serveur. La séquence additionne les trois durées. Le swap n’a augmenté entre le début et la fin d’aucune de ces six séquences. Le seuil d’arrêt reste à 2 Gio par essai. Ces relevés ponctuels ne mesurent pas les pics en cours d’exécution. Les empreintes SHA-256 des requêtes couvrent la consigne et les fichiers, celles des réponses portent sur le texte final.

Lors d’une première série avant la correction de la lecture seule, les deux versions utilisaient le même lanceur et un fichier de test plus court. Le retour médian passait de 4,438 à 2,736 s et la séquence de 22,390 à 21,161 s. Le premier appel coûtait 0,36 s de plus. Ces observations antérieures sont conservées séparément.

## Huit tickets Python sur les installations locales

### Essai intermédiaire en lecture seule, série 12

Le critère de publication exige huit réponses exploitables en moins de 90 s chacune, quatre modules entièrement corrects et 53 cas réussis sur 64. Chaque tour doit exécuter exactement `cat ticket.txt`, lire le bon contenu et fournir un seul bloc Python. Un module qui lève une exception à chaque appel ne compte pas comme exploitable. Le temps comprend ici les tests. Le démarrage du serveur et la demande neutre restent exclus.

Sur l’installation parallèle, le pont `ee87be67` et le lanceur `94937aee` ont donné **huit commandes exactes et huit blocs Python exploitables**. Quatre modules passent leurs huit tests, soit **53 cas réussis sur les 64 exécutés**. Tests compris, la durée médiane est de **8,27 s**, le p75 de **9,92 s** et le maximum de **11,42 s**. Sur les huit tickets, le client seul cumule 62,85 s et le total avec vérifications atteint 66,36 s.

| Ticket | Cas réussis | Client seul | Avec tests |
| --- | ---: | ---: | ---: |
| Fusion JSON | 7/8 | 4,19 s | 4,60 s |
| Centimes | 8/8 | 6,81 s | 7,20 s |
| Flux SSE | 1/8 | 8,37 s | 8,78 s |
| Dépendances | 8/8 | 7,33 s | 7,77 s |
| Factures CSV | 6/8 | 10,42 s | 10,98 s |
| SemVer | 7/8 | 10,98 s | 11,42 s |
| Quota API | 8/8 | 5,66 s | 6,06 s |
| Créneaux | 8/8 | 9,09 s | 9,57 s |

**Onze cas échouent.** Sept concernent la lecture du flux SSE, notamment les fragments, les fins de ligne et les données vides. Les quatre autres portent sur la création imbriquée en JSON, les doublons et les guillemets en CSV, et les chiffres dans SemVer. Les réponses se chargent et se testent sans intervention. Il faut vérifier leur logique.

Ces exemples ont servi à ajuster la présentation des lectures. Le dernier essai a lieu après la comparaison alternée, sur la même machine et avec les mêmes cas, dans le même ordre. Le contrôleur ne transmet pas les tests au modèle. On conserve la première réponse de chaque ticket sur chaque build, sans regrouper les meilleurs résultats. Le nombre limité de tâches et les variations de génération à température zéro empêchent de généraliser ce score.

### Avant la correction de la lecture seule

Le 27 décembre 2026, nous avons exécuté chaque ticket une fois par version sur le même M5, en alternant la version qui passe en premier. Les deux installations utilisent les mêmes poids, en mode normal et en lecture seule. Chaque tentative démarre un serveur neuf, envoie une demande neutre puis démarre un client Codex neuf. Le délai mesure le tour Codex, échecs compris, hors chargement du serveur, échauffement et tests. Python 3.9.6. Une réponse par ticket, sans retour des tests au modèle.

**Parcours strict.** Le banc local exige une commande unique dont la sortie correspond au ticket, une réponse finale et huit tests cachés réussis. Chacun des 16 essais a exécuté au moins deux commandes. Aucune des deux versions ne résout un ticket selon cette règle, y compris avec l’objectif de 90 s tests compris. La limite de génération était de 180 s.

**Diagnostic des modules.** Pour isoler le code, nous avons évalué les réponses finales telles quelles, sans imposer le nombre de commandes. Un bloc Python unique peut être extrait. Aucun choix manuel entre plusieurs blocs, aucune correction. Chaque cas est exécuté sous le profil macOS isolé du banc, sans réseau ni écriture. Un module absent ou non analysable compte pour zéro sur les huit cas prévus. Les scores ci-dessous ne valident pas le parcours strict.

| Ticket | v0.5.2 | v0.6.0 avant correction |
| --- | ---: | ---: |
| Fusion JSON | 3/8 · 13,7 s | 3/8 · 11,2 s |
| Centimes | 8/8 · 28,7 s | délai dépassé · 180,1 s |
| Flux SSE | non testable · 121,3 s | délai dépassé · 180,1 s |
| Dépendances | 8/8 · 26,1 s | 8/8 · 20,7 s |
| Factures CSV | 7/8 · 30,2 s | 8/8 · 29,5 s |
| SemVer | délai dépassé · 180,1 s | 0/8 · 29,1 s |
| Quota API | non testable · 27,9 s | non testable · 29,2 s |
| Créneaux | non testable · 35,7 s | non testable · 29,1 s |

| Bilan Codex | v0.5.2 | v0.6.0 avant correction |
| --- | ---: | ---: |
| Réponses finales | 7/8 | 6/8 |
| Modules testables | 4/8 | 4/8 |
| Modules entièrement corrects | 2/8 | 2/8 |
| Cas réussis / exécutés / prévus | 26 / 32 / 64 | 19 / 32 / 64 |
| Durée médiane / p75 | 29,46 / 57,09 s | 29,17 / 67,12 s |
| Durée cumulée hors tests | 463,72 s | 509,00 s |

La v0.6.0 réussit le cas des factures en double mais perd les huit cas de répartition des centimes. La fusion modifie les entrées dans cinq cas sur les deux versions. La médiane change peu, le p75 augmente de 17,6 % et le cumul de 9,8 %. Aucun appel Alexandrie n’est demandé ici. La divergence sur les centimes précède toute restauration du système. Les sorties d’outils et les métadonnées des clients peuvent varier. Ce petit échantillon ne permet pas d’attribuer l’écart aux changements de moteur.

### Contre-épreuves distinctes

En rejouant uniquement les centimes dans l’ordre inverse, les deux versions lisent bien le ticket, puis enchaînent des commandes qui échouent. Un classement par motifs de commande relève six tentatives apparentes d’écriture sur la v0.5.2 et cinq sur la v0.6.0. Les deux tours se terminent sans solution correcte, en 99,4 et 66,5 s respectivement. Ces observations illustrent la variabilité du parcours en lecture seule. Elles ne remplacent pas le premier essai.

Pour mesurer le code sans intervention du terminal, le contrôle complémentaire envoie directement les huit énoncés à l’API Responses, sans outils. Le plafond de sortie est de 4 096 jetons. Chaque groupe de quatre utilise un serveur chaud par version et une demande neutre avant chaque énoncé. La v0.5.2 passe d’abord pour les quatre premiers, la v0.6.0 pour les quatre derniers. Les mêmes tests cachés sont appliqués au module final.

| API directe | v0.5.2 | v0.6.0 |
| --- | ---: | ---: |
| Fusion JSON | 7/8 · 7,5 s | 7/8 · 7,3 s |
| Centimes | 8/8 · 23,8 s | 8/8 · 10,1 s |
| Flux SSE | 6/8 · 7,9 s | 7/8 · 8,9 s |
| Dépendances | 8/8 · 7,9 s | 8/8 · 8,2 s |
| Factures CSV | 7/8 · 12,3 s | 7/8 · 12,2 s |
| SemVer | 0/8 · 7,9 s | 0/8 · 13,5 s |
| Quota API | 8/8 · 6,6 s | 8/8 · 7,8 s |
| Créneaux | 8/8 · 9,1 s | 8/8 · 9,2 s |

- v0.5.2 — 4/8 modules, 52/64 cas, médiane de 7,88 s et p75 de 9,94 s.
- v0.6.0 — 4/8 modules, 53/64 cas, médiane de 9,01 s et p75 de 10,59 s.

Les réponses complètes ont la même empreinte sur 4 des huit paires. Ces essais n’exercent ni la sélection d’outils ni le retour à un préfixe système après lecture longue. Ils ne remplacent pas le contrôle Codex. Les tickets et le contrôleur locaux viennent du banc `thinking-m5`, extérieur à ce dépôt. Le fichier local `benchmark-m5-litorne-v0.5.2-v0.6.0-tickets.json` rassemble les mesures et les empreintes des scripts.

### Diagnostic des commandes en lecture seule

Le lanceur demandait de commencer par `ls` même quand l’utilisateur indiquait une commande unique. Le pont montrait aussi comment écrire un fichier avec `tee`. En lecture seule, ces consignes ont disparu. Le client indique son mode au pont à chaque requête. Le [contrat de l’API](api.md#raw-shell-commands) distingue ces indications des permissions que Codex impose aux commandes. Les serveurs MCP activés séparément gardent leurs propres droits.

Après un `cat` simple et réussi, le pont présente le texte cité comme le contenu du fichier. Le modèle confondait parfois une première ligne littérale `Output:` avec l’en-tête du terminal. Les échecs et les sorties tronquées conservent leur contexte. En mode automatique, si Gemma place un unique appel shell valide entre deux paragraphes, Litorne conserve cet exemple dans le texte et précise que la commande n’a pas été envoyée pour exécution. Une réponse qui se termine par un appel après une introduction reste soumise à confirmation.

Les neuf contrôles complémentaires sur fichiers temporaires sont passés. Ils couvrent un calcul sans outil, une lecture nommée, deux lectures successives, une demande de modification, une question en français, sa variante en anglais, une lecture avec `tail`, la première ligne `Output:` et une ligne de JavaScript. À la demande de modification, le client a indiqué `--workspace-write` sans exécuter de commande. Les fichiers sont restés intacts.

Un essai distinct avec Thinking a révélé une confusion entre nom d’outil et nom de programme. La ligne brute `exec_command cat preuve.txt` provoquait une commande introuvable, puis une seconde commande. La v0.6.0 rejette désormais les préfixes ambigus en lecture seule et demande un nouvel appel sans transmettre le texte rejeté. Dans un projet temporaire, la vérification à froid avec Thinking a ensuite exécuté uniquement `cat preuve.txt` et rendu la valeur exacte. Elle ne contribue pas au score des huit tickets.

Des [répétitions d’appels avec Gemma](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/1732#issuecomment-4233888578) ont aussi été signalées dans LM Studio. Le [correctif de Google ADK](https://github.com/google/adk-python/commit/3d07960a70031fb7786485f58a964a98dbdb932d) adapte le rôle des réponses d’outils pour Ollama et LiteLLM. Le [serveur Fieldfare épinglé](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/Sources/ANEFieldfareServerCore/OpenAI/OpenAIRequests.swift#L368-L385) ne prend pas ce rôle en charge. Litorne conserve donc les sorties d’outils sous forme de citations, sans les promouvoir au rang d’instructions système.

Le [gabarit officiel de Gemma 4 26B-A4B](https://huggingface.co/google/gemma-4-26B-A4B-it/discussions/47) a aussi reçu un correctif sur l’enchaînement des tours. Dans le [chemin texte de Fieldfare](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/Sources/ANEFieldfareServerCore/Engine/CompletionBackend.swift#L221-L227), le moteur applique son [propre rendu Swift](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/Sources/ANEFieldfareHotpath/Tokenization/Tokenizer.swift#L268-L291). Mettre à jour le fichier Jinja seul ne changerait donc pas ces échanges.

Une [autre piste signalée sur le forum du modèle](https://huggingface.co/google/gemma-4-26B-A4B-it/discussions/48) concerne les répétitions après réinjection du raisonnement de tours antérieurs. Les huit tickets tournent sans Thinking. Le [pont](../src/request.rs) ignore les éléments de raisonnement de l’historique. Cette hypothèse n’explique donc pas les répétitions observées ici.

## Reproduction

MacBook Pro M5 standard 32 Gio, macOS 27.3, sur secteur, Codex CLI 0.180.0, Swift 6.4.4. Gemma 4 26B-A4B IT 4 bits, Metal, DFlash 6/32 768, contexte 32 768, température zéro. Le serveur v0.5.2 installé reste en place. Le serveur v0.6.0 a été compilé en release avec les dépendances verrouillées et le vocabulaire bilingue vérifié. Chaque essai démarre le moteur local et, si nécessaire, le pont avec des clés temporaires sur les ports 18086 et 18087. Les services de test tournent directement hors des profils sandbox du lanceur. N’utiliser que des exécutables de confiance. Les commandes Codex restent en lecture seule.

Compiler le pont avec `cargo build --release --locked`. Dans un dossier privé neuf désigné par `work`, préparer le [profil M5](../optimizations/README.md) et placer le dossier release complet, avec ses bundles, dans `$work/ff/.build/release`. La référence nécessite le lanceur et le pont installés dans `~/.local/share/litorne/0.5.2/` et le moteur épinglé correspondant. Vérifier leurs empreintes. Le [banc M5](../tests/bench_m5.py) utilise le lanceur de chaque version pour les clients Codex et refuse de remplacer un relevé existant.

```sh
/usr/bin/python3 -I tests/bench_m5.py candidate codex "$work" 0 || exit 1
for i in 0 1 2; do
  if [ "$i" = 1 ]; then set -- candidate ref; else set -- ref candidate; fi
  for v in "$@"; do
    /usr/bin/python3 -I tests/bench_m5.py "$v" project "$work" "$i" || exit 1
  done
done
/usr/bin/python3 -I tests/bench_m5.py candidate C "$work" 1
```

Pour A, placer dans `$work` les réponses JSON brutes de `zim_search` en plein texte avec `cross_file=true` et `limit=3`. Les indices 0 à 3 correspondent à `compost.json`, `rosier3.json`, `photosynthèse3.json` et `thermodynamique3.json`. Exécuter le banc avec `ref A` puis `candidate A` pour chaque indice. Les archives évoluent. Comparer les empreintes des requêtes. Le banc conserve les échecs avec `valid=false`. Le parcours `sessions` reproduit le pilote concaténé et `codex` exécute le [test historique](benchmark.md).

## Vérifications et limites

Le formatage, Clippy strict et les builds release Rust et Swift passent. Les 64 tests Rust, les 63 tests de protocole, les 21 tests de profil, les cinq tests de permissions, les six tests de préparation et le test du moteur épinglé sont verts. Les 31 tests Swift ciblés passent, dont la comparaison des octets de Gemma et DFlash après écrasement puis restauration et des 16 jetons générés. La réapplication des correctifs dans un checkout vierge reproduit les 174 fichiers de sources et 134 fichiers de tests, ressources incluses. Le verrou Swift, le vocabulaire source et le vocabulaire empaqueté ont les empreintes attendues.

Le serveur et le pont ont été testés localement, sans remplacer la v0.5.2. Les dépendances restent inchangées. Les [avis de sécurité existants](../SECURITY.md#optional-fieldfare-build) restent à traiter avant diffusion d’un binaire. Les symboles de NIOCore sont présents dans le serveur v0.6.0. Sur l’installation parallèle, le test Codex de lecture à froid a réussi. Le contrôle de préremplissage a couvert 32 760 jetons en entrée et huit jetons en sortie, puis vérifié les réponses après interruption. Les tests Swift sont ciblés et le scan de dépendances ne constitue pas un audit exhaustif.

Avant la correction de la lecture seule, le [banc Codex historique](benchmark.md) sans MCP mesurait **53,89 jetons/s** de bout en bout pour un seuil de 50. Trois tours après échauffement, durée médiane de 28,04 s et p75 de 28,49 s. La référence du même jour atteignait 46,58 jetons/s. La charge et les sorties divergent. Ce contrôle vérifie la lecture et des marqueurs du code généré, sans exécuter ce code ni isoler l’effet du cache.
