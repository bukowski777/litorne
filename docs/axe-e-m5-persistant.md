# Litorne sur M5 · Garder C+D2+E chargé entre 24 tickets

28 décembre 2026 · [Étude de E](axe-e-m5.md) · [Mesures par ticket](axe-e-m5-persistant.csv) · [Temps chronométrés](axe-e-m5-persistant-blocs.csv)

**Avec une seule chauffe pour 24 tickets, la durée baisse de 32,5 % mais aucun passage ne conserve les 182 cas.** La moyenne passe de 6 min 43 s à 4 min 32 s par série de 24, soit **2 min 11 s économisées**. Le résultat tombe de 546 à 525 cas sur 576. On perd 29 réussites et on en gagne huit. Les modules entièrement corrects passent pourtant de 48 à 52 sur 72. Deux réponses sont inexploitables.

**Le prototype I conserve les 182/192 à chacun des trois passages et réduit le temps de 43,2 %.** Il garde le modèle chargé, sépare les demandes et remet à zéro le vocabulaire de propositions de DFlash. Il traite 24 tickets en 3 min 49 s en moyenne, soit 2 min 54 s de moins qu'avec redémarrage. Les 72 réponses sont identiques à celles du témoin. Les dix cas en échec par passage restent les mêmes. La variante est réservée à cette expérience. Pour retrouver ces résultats avec le serveur non modifié, le redémarrage par ticket reste la méthode vérifiée.

## Comparaison principale

La cible fixée avant les essais était une baisse cumulée d'au moins 30 %, avec au moins 182/192 à chaque passage et aucun cas perdu. **CDE** redémarre le moteur pour chaque ticket. **W** garde un serveur pendant les 24 tickets. **R** rejoue le deuxième passage avec redémarrage pendant cette campagne. Toutes les lignes sont comparées aux tickets du même passage CDE.

| Mode et passage | Temps (s) | Réduction | Cas | Modules complets | Utilisables < 90 s | Gains / pertes | Textes identiques |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CDE · 1 | 405,73 | — | 182/192 | 16/24 | 24/24 | 0 / 0 | 24/24 |
| CDE · 2 | 391,02 | — | 182/192 | 16/24 | 24/24 | 0 / 0 | 24/24 |
| CDE · 3 | 412,36 | — | 182/192 | 16/24 | 24/24 | 0 / 0 | 24/24 |
| CDE · cumul | 1 209,11 | — | 546/576 | 48/72 | 72/72 | 0 / 0 | 72/72 |
| W · 1 | 285,85 | 29,5 % | 170/192 | 17/24 | 23/24 | 3 / 15 | 5/24 |
| W · 2 | 231,49 | 40,8 % | 178/192 | 18/24 | 24/24 | 3 / 7 | 5/24 |
| W · 3 | 298,34 | 27,7 % | 177/192 | 17/24 | 23/24 | 2 / 7 | 5/24 |
| W · cumul | 815,68 | 32,5 % | 525/576 | 52/72 | 70/72 | 8 / 29 | 15/72 |
| R · 2 | 365,74 | 6,5 % | 182/192 | 16/24 | 24/24 | 0 / 0 | 24/24 |

Sur trois passages, le démarrage et la préparation passent de 425,04 à 18,89 s. La durée cumulée de la première requête du client, qui sert à demander la lecture du fichier, passe de 100,77 à 20,72 s. Les requêtes suivantes passent de 622,41 à 721,65 s. Les temps des requêtes sont déjà inclus dans ceux du client.

**Contrôle avec redémarrage pendant cette campagne.** Les 24 tickets R prennent 365,74 s, contre 231,49 s pour W2, soit 36,7 % de temps gagné. R reproduit 24/24 réponses de CDE à l'octet près et obtient 182/192. W2 obtient 178/192. Le contrôle R ne figure pas dans le calcul principal.

### Où les résultats changent

Les 72 lectures sont exactes avec le moteur persistant. Seules 15 réponses sur 72 sont identiques au texte du témoin. Les mêmes trois exécutions d'un ticket produisent un texte identique sur 17 tickets sur 24, contre 24 sur 24 avec redémarrage. Quatre tickets expliquent l'intégralité des écarts de score.

### Tickets dont au moins un verdict change en mode W

| Ticket | CDE, par passage | W1 | W2 | W3 | Gains | Pertes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| N6 · Sessions | 8/8 | 0/8* | 8/8 | 8/8 | 0 | 8 |
| V1 · Scrutin préférentiel | 6/8 | 8/8 | 8/8 | 8/8 | 6 | 0 |
| V5 · Retours produits | 7/8 | 8/8 | 8/8 | 0/8* | 2 | 7 |
| V7 · Modération de texte | 7/8 | 0/8 | 0/8 | 7/8 | 0 | 14 |

Un astérisque indique une réponse inexploitable. Les huit cas restent au dénominateur.

- **Sessions.** Au premier passage, Gemma fournit deux blocs de code. Le correcteur n'en choisit aucun.
- **Scrutin.** La réponse en mode W passe directement les huit tests aux trois passages, sans correction de forme.
- **Retours produits.** Aux deux premiers passages, la réponse réussit les huit cas. Au troisième, la génération après la lecture atteint 7 680 jetons. Le client échoue après 108,42 s. Le temps entier est compté et le serveur continue avec le ticket suivant.
- **Modération.** En W1 et W2, le bloc contient deux définitions de la fonction. La dernière retourne une liste de compteurs par message. E exige une seule définition et laisse le code intact. Placé en premier en W3, le ticket retrouve exactement la réponse du témoin après E et réussit sept cas sur huit.

## Retrouver la qualité sans recharger le modèle

Ces contrôles complémentaires ont été définis après la première perte en W1, avant de lancer N ou S. Le principe est de garder les poids en mémoire tout en réduisant ce qui est repris de la demande précédente. Aucun ticket ni texte généré n'est modifié. Chaque comparaison utilise l'ordre de son passage de référence. Les demandes supplémentaires sont séquentielles, sans outil, et incluses dans le temps total.

**N · Demande neutre avant chaque ticket.** Le premier client retrouve deux jetons du préfixe et les 23 suivants en retrouvent 453. La séparation seule coûte environ 0,29 s en médiane après la première chauffe. Sur le premier passage, le résultat est de 181/192 en 225,44 s. Un cas de champ entre guillemets dans les factures CSV, correctement traité avec redémarrage, échoue ici. Les 24 réponses sont exploitables. Cette variante ne passe donc pas le critère de conservation. Elle reste mesurée sur un seul passage.

**S · Amorce système puis demande neutre avant chaque ticket.** Le moteur C peut mémoriser le premier tour système admissible et le restaurer si le préfixe courant ne suffit plus. Une courte consigne système distincte précède donc la première demande neutre. L'objectif est de retrouver les deux jetons de préfixe du démarrage à neuf. Cette procédure ne garantit ni l'effacement du cache, ni la stabilité sur une autre version du moteur. Elle ne s'applique qu'à des clients partageant le même périmètre de confiance.

S reprend deux jetons à chaque fois et met 244,76 s. Les 24 réponses sont identiques à celles de N, dont 19 identiques à la référence. Le résultat reste donc de 181/192. Changer la longueur du préfixe réutilisé n'a pas suffi à rétablir les résultats avec redémarrage.

**I · Même préparation que S, avec une remise à zéro du vocabulaire de DFlash.** Cette hypothèse a été définie après N et S. DFlash propose des jetons à partir d'une liste initiale de 32 768 candidats, enrichie en cours de génération. Le modèle principal vérifie les propositions. La liste peut influencer le découpage des calculs de vérification. Nous avons conservé la gestion du cache KV et réinitialisé cette liste dans une copie séparée du moteur. Le test Metal vérifie la taille, l'ordre des identifiants et l'appartenance après deux cycles d'ajout et de remise à zéro.

Sur les trois passages, les empreintes des brouillons, des réponses après D2 et des réponses finales coïncident toutes avec CDE. On retrouve les 16 modules complets par passage, les mêmes jetons comptabilisés par le client et les mêmes 147 requêtes client. Les 75 requêtes de préparation sont comptées à part. Les 72 premières requêtes des clients réutilisent chacune deux jetons et en traitent 540. Le délai maximal du client avec tests atteint 19,59 s.

Le gain de temps vient surtout des démarrages évités. Démarrage et préparation passent de 425,04 à 39,43 s. En incluant ces coûts, 71 essais sur 72 sont plus courts avec I. Le chronomètre du pilote mesure 699,14 s sur les trois passages, arrêts et collecte des preuves compris. Dans l'ordre du deuxième passage, I prend 226,66 s, soit 38,0 % de moins que les 365,74 s du témoin R mesuré pendant cette campagne. Ce témoin encadre W2 et a été exécuté avant I. Les différences de charge entre passages empêchent d'attribuer le gain entier au moteur.

Le passage de S1 à I1 rétablit les cinq réponses qui différaient du témoin, dont les factures. Cela appuie l'hypothèse du vocabulaire adaptatif dans ce protocole. L'expérience ne sépare pas les effets de chaque changement entre W et I. Elle ne démontre ni l'absence de tout état partagé, ni la répétabilité sur d'autres tâches.

La [modification expérimentale](../optimizations/fieldfare/diagnostic-draft-reset.patch) intervient entre deux requêtes, quand une demande sans rôle système suit une demande avec ce rôle encore en cache. Ce signal correspond au déroulement du banc. Il ne couvre ni deux demandes successives sans rôle système, ni une interruption qui vide le cache. Aucun compteur interne ne confirme chaque déclenchement. Les caches KV et système restent actifs. Ce mécanisme ne garantit aucun cloisonnement entre utilisateurs. Le script de compilation standard ne l'applique pas.

### Reproduire les appels de préparation

Démarrer [le serveur local](api.md) avec le moteur à coûts fixes ou, pour I seulement, avec la [copie recompilée](../optimizations/README.md#persistent-engine-diagnostic). Attendre que le serveur soit prêt. La variante W envoie le premier corps JSON ci-dessous une seule fois après le démarrage. N l'envoie avant chaque ticket. S et I envoient le second corps une seule fois au démarrage puis le premier avant chaque ticket, premier ticket compris. Utiliser la route authentifiée `POST /v1/responses` et attendre le statut `completed` de chaque préparation avant d'ouvrir le client suivant. Les corps de préparation et les sorties des tickets ne sont jamais ajoutés à la conversation suivante.

| Demande | Corps JSON |
| --- | --- |
| Neutre | `{"model":"gemma-4-26b-a4b-it","input":"Réponds uniquement OK.","max_output_tokens":16}` |
| Amorce système | `{"model":"gemma-4-26b-a4b-it","input":"Réponds uniquement OK.","instructions":"Réponds uniquement OK.","max_output_tokens":16}` |

Chaque ticket est traité ensuite par un client [`--connect --json --repair-python --repair-returns`](api.md#experimental-python-return-checks). Le passage suivant repart d'un nouveau serveur. Ces demandes de préparation sont pilotées par le banc. Le lanceur ne les insère pas automatiquement.

| Mode et passage | Temps (s) | Réduction | Cas | Modules complets | Utilisables < 90 s | Gains / pertes | Textes identiques |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N · 1 | 225,44 | 44,4 % | 181/192 | 16/24 | 24/24 | 0 / 1 | 19/24 |
| S · 1 | 244,76 | 39,7 % | 181/192 | 16/24 | 24/24 | 0 / 1 | 19/24 |
| I · 1 | 236,55 | 41,7 % | 182/192 | 16/24 | 24/24 | 0 / 0 | 24/24 |
| I · 2 | 226,66 | 42,0 % | 182/192 | 16/24 | 24/24 | 0 / 0 | 24/24 |
| I · 3 | 223,13 | 45,9 % | 182/192 | 16/24 | 24/24 | 0 / 0 | 24/24 |
| I · cumul | 686,34 | 43,2 % | 546/576 | 48/72 | 72/72 | 0 / 0 | 72/72 |

## Temps et seuils

| Mode | Démarrage (s) | Préparation (s) | Client (s) | Tests (s) | Médiane (s) | p75 (s) | Max. (s) | Séries conformes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CDE · 72 essais | 291,48 | 133,56 | 750,41 | 33,66 | 10,88 | 13,05 | 25,82 | 9/9 |
| W · 72 essais | 11,02 | 7,87 | 767,89 | 28,90 | 8,29 | 10,28 | 108,42 | 7/9 |
| R · 24 essais | 90,83 | 38,23 | 226,26 | 10,42 | 9,21 | 11,53 | 21,42 | 3/3 |
| N · 24 essais | 3,55 | 9,26 | 203,11 | 9,52 | 8,30 | 10,56 | 26,33 | 3/3 |
| S · 24 essais | 3,69 | 9,73 | 221,21 | 10,14 | 9,01 | 11,44 | 26,93 | 3/3 |
| I · 72 essais | 10,60 | 28,83 | 617,11 | 29,80 | 8,77 | 10,97 | 19,59 | 9/9 |

Les quatre premiers postes sont cumulés sur les essais indiqués. Les trois colonnes suivantes décrivent le délai client et tests par ticket. Les totaux utilisent les mesures non arrondies. Les deux séries non conformes en W dépassent le minimum de 53 cas, mais contiennent chacune une réponse inexploitable.

### Cas par jeu de huit tickets

| Mode et passage | Historiques | Inédits réutilisés | Validation de D2 |
| --- | ---: | ---: | ---: |
| CDE · 1 | 59/64 | 63/64 | 60/64 |
| CDE · 2 | 59/64 | 63/64 | 60/64 |
| CDE · 3 | 59/64 | 63/64 | 60/64 |
| W · 1 | 59/64 | 55/64 | 56/64 |
| W · 2 | 59/64 | 63/64 | 56/64 |
| W · 3 | 59/64 | 63/64 | 55/64 |
| R · 2 | 59/64 | 63/64 | 60/64 |
| N · 1 | 58/64 | 63/64 | 60/64 |
| S · 1 | 58/64 | 63/64 | 60/64 |
| I · 1 | 59/64 | 63/64 | 60/64 |
| I · 2 | 59/64 | 63/64 | 60/64 |
| I · 3 | 59/64 | 63/64 | 60/64 |

## Requêtes et cache

| Mode | Serveurs | Requêtes de préparation | Jetons de préparation, entrée / sortie | Requêtes client | Entrée client | Dont cache | Sortie client |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CDE | 72 | 72 | 1 296 / 216 | 147 | 93 741 | 40 269 (43,0 %) | 38 148 |
| W | 3 | 3 | 54 / 9 | 144 | 93 351 | 77 351 (82,9 %) | 50 294 |
| R | 24 | 24 | 432 / 72 | 49 | 31 247 | 13 423 (43,0 %) | 12 716 |
| N | 1 | 24 | 432 / 72 | 49 | 31 247 | 23 796 (76,2 %) | 12 962 |
| S | 1 | 25 | 460 / 75 | 49 | 31 247 | 13 423 (43,0 %) | 12 962 |
| I | 3 | 75 | 1 380 / 225 | 147 | 93 741 | 40 269 (43,0 %) | 38 148 |

En W, **64 essais sur 72 sont plus courts**, démarrage et préparation inclus. Le client seul utilise pourtant 17,49 s de plus au total. Il produit 50 294 jetons contre 38 148 avec redémarrage, y compris les jetons de la génération interrompue. Le nombre de requêtes client diminue de trois car D2 ne fait plus appel au modèle pour l'annotation de H6 dans ces trois passages. Les compteurs du pont incluent les requêtes en échec, même quand le client ne fournit aucun bilan d'usage.

Sur la première requête, CDE et R réutilisent 2 des 542 jetons de l'entrée. En W, c'est aussi le cas du premier ticket de chacun des trois serveurs. Sur les 69 autres, 68 réutilisent 541 jetons et un en réutilise 453 après la génération longue. Le moteur peut [restaurer un préfixe système](../optimizations/README.md) et le vocabulaire utilisé pour proposer les jetons peut évoluer entre les requêtes. Les mesures ne suffisent pas à isoler une cause unique des écarts de réponse. Une conversation neuve ne garantit pas une sortie identique à température nulle.

## Protocole et vérification

### Ce qui change

- **CDE** désigne les 72 essais de référence avec [C+D2+E](axe-e-m5.md). Chaque ticket part d'un serveur neuf après une demande de chauffe. Seuls les essais de la variante CDE sur secteur entrent dans la comparaison.
- **W** garde un serveur pendant les 24 tickets d'un passage. Une unique requête de chauffe précède le premier ticket. Les trois passages emploient trois serveurs distincts et les trois ordres de CDE.
- **R** reprend les 24 tickets du deuxième passage avec redémarrage par ticket. Les 12 premiers précèdent le deuxième passage W et les 12 suivants le suivent. Cela permet d'estimer l'effet des conditions du jour, sans changer de référence en cours d'essai.

Les essais se déroulent sur un MacBook Pro M5 de 32 Gio, macOS 27.3, Python 3.9.6 et Codex CLI 0.180.0. Tous utilisent Gemma 4 26B-A4B IT 4 bits, Metal, DFlash à coûts fixes, une température nulle et un contexte de 32 768 jetons. CDE, W, R, N et S emploient le même exécutable Fieldfare. Seul I utilise un serveur modifié et recompilé. Les empreintes du serveur, du pont, du client et des correcteurs sont vérifiées avant et après chaque bloc. Le modèle et les paramètres sont inchangés.

Le pilote lance [`--serve`](api.md) sur la boucle locale avec une clé éphémère. Pour chaque ticket, il ouvre une **nouvelle conversation** avec `--connect --json --repair-python --repair-returns`. Il vérifie que le même processus serveur et la même session du pont restent actifs sur chaque serveur partagé. MCP, écriture et réflexion sont désactivés. Le client voit seulement la consigne et le texte du ticket par une commande `cat ticket.txt`. Aucune réponse attendue ne lui est fournie. Les 24 tickets étaient déjà connus avant cette expérience. Les [limites de sécurité du moteur optionnel](../SECURITY.md#optional-fieldfare-build) restent applicables.

Le pilote enregistre une empreinte de chaque réponse. Après l'arrêt du serveur, le correcteur d'origine exécute les cas en série dans des processus Python isolés par Seatbelt. Les tests ne tournent jamais en même temps que le modèle. Une lecture inexacte, une réponse inexploitable ou plusieurs blocs de code valent zéro. Un module est complet quand ses huit cas réussissent. Une série de huit doit fournir huit lectures exactes et huit réponses exploitables en moins de 90 s chacune, quatre modules complets au minimum et au moins 53/64 cas.

### Lecture des temps

Le **temps comparable** additionne démarrage, préparation, client et tests, en comptant chaque coût une seule fois. La préparation regroupe la mise en place du ticket, les sondes de l'observateur et les éventuelles requêtes neutres. Le délai client inclut l'appel de l'outil, la génération et les contrôles D2 et E. Les médianes, le p75 inclusif et les maxima par ticket portent sur le client et les tests, comme le seuil de 90 s. Le temps global inclut aussi le démarrage et la préparation. Une réduction positive indique un traitement plus court. Elle se calcule sur les sommes des durées appariées.

Le [chronomètre par bloc](axe-e-m5-persistant-blocs.csv) inclut en plus les arrêts, la collecte des preuves et le lancement des correcteurs. La campagne historique ne chronométrait pas des blocs continus de 24 tickets CDE. Les pourcentages utilisent donc les mêmes quatre postes pour toutes les variantes. Le coût de démarrage figure sur le premier ticket de chaque serveur. Un gain par ticket dépend de sa position.

### Incident et limites

Le tout premier lancement du passage W1 a fait monter le swap de 7 711,88 à 10 240,25 Mio, soit **+2 528,37 Mio** au premier ticket. Le pilote a arrêté le moteur conformément au seuil de 2 Gio. La réponse de H1 avait la même empreinte que celle de référence. Elle est archivée sans notation, hors agrégat. W1 a repris depuis le début avec le même manifeste, à 10 240,25 Mio de swap utilisé. La hausse après H1 a été de 189,31 Mio. Aucun ticket n'a été rejoué en fonction de la qualité.

Le swap est une mesure de tout le Mac. Il a notamment diminué d'environ 5,4 Gio au début du deuxième passage W. La charge du système, la longueur des sorties et l'ordre des tickets peuvent affecter les temps. Les trois passages mesurent la répétabilité sur ce Mac et ces 24 sujets. Ce ne sont pas 72 problèmes indépendants.

### Recalcul depuis les CSV

Le [CSV des mesures](axe-e-m5-persistant.csv) relie chaque essai à la ligne CDE d'origine par `ordre_reference`. Les huit positions de `cas_detail` suivent les noms de cas triés par ticket. `p` indique une réussite et `w` un résultat incorrect. Un tour inexploitable est codé `xxxxxxxx`, indépendamment du motif. Les durées sont arrondies à la microseconde. Le champ `dont_neutre_s` inclut l'éventuelle amorce système. Il est déjà compris dans la préparation et reste vide pour les mesures historiques qui ne l'isolaient pas. Les jetons et requêtes de préparation sont séparés des compteurs du client.

Cette commande se lance à la racine du dépôt. Elle ne charge aucun code généré.

```sh
/usr/bin/python3 -I - <<'PY'
import csv
from collections import defaultdict
from pathlib import Path
with Path("docs/axe-e-m5-persistant.csv").open(encoding="utf-8") as file:
    rows = list(csv.DictReader(file))
groups = defaultdict(dict)
for row in rows:
    key = (row["passage"], row["ticket"])
    assert key not in groups[row["mode"]]
    groups[row["mode"]][key] = row
    assert row["cas_detail"].count("p") == int(row["cas_valides"])
    assert len(row["cas_detail"]) == 8
    total = sum(float(row[c]) for c in ("demarrage_s", "preparation_s", "client_s", "tests_s"))
    assert abs(total - float(row["temps_s"])) < 0.000003
base = groups["CDE"]
assert len(groups["W"]) == len(base) == 72 and len(groups["R"]) == 24
for mode, trial in groups.items():
    seconds = sum(float(r["temps_s"]) for r in trial.values())
    reference = sum(float(base[k]["temps_s"]) for k in trial)
    points = sum(int(r["cas_valides"]) for r in trial.values())
    losses = gains = 0
    for key, row in trial.items():
        assert base[key]["ordre_reference"] == row["ordre_reference"]
        for a, b in zip(base[key]["cas_detail"], row["cas_detail"]):
            losses += a == "p" and b != "p"
            gains += a != "p" and b == "p"
    print(mode, len(trial), points, gains, losses, round(seconds, 2),
          round(100 * (1 - seconds / reference), 2))
PY
```

Le dépôt fournit les mesures et les empreintes. Les tickets, les cas cachés, les réponses et les fichiers du modèle restent locaux.

### Empreintes des campagnes

- Version de travail `b305fcd` sur `experimental/neon-m5-e`, code client de `9e6053a`. Serveur de référence `0ce1f76f`, pont `e2bc7892`, lanceur `698e2f98`, D2 `e4a2895a`, E `21d90368`.
- Référence C+D2+E `4dceea94b5c306ad8a6974ae82edae20986034068bfb6f07b4743dbe2110b9e3`.
- Plan de la comparaison W et R `7405dbba803f2939155b3120f0b4ee340651d46714ce0d169e2e7ccf53018a10`.
- Reçu de l'interruption initiale `7588653b67e7fb927dc37ae36ecfcfbc28638327d6587994ebddc6a460f31c68`.
- Plan N et S `9c558fc8743a6092ca61bd21020e19515c8abe0d623c282ca8c38c30e13cc517`.
- Plan I `0cfcc4efce52c19a803f9c63e254096117bdca1d9371111a848fcbc5c1d001fc`. Serveur I `60e69593d77f908199ab5105114c234145d0db962411ac23601af5ce9654fa18`.
- Diff I du banc `dfe609184da6b2fcea805e59e932fb2134dc850cf65c3aa4954d792488db487a`. [Copie du diagnostic](../optimizations/fieldfare/diagnostic-draft-reset.patch) `96f0d29b8e9bee8378fef1df778f9d6c95b243763b84e6d1b3c159793e9a4d68`. Cette copie retire trois espaces de contexte sur des lignes vides. Après application sur C, les sources et les tests Swift sont identiques octet pour octet à ceux du serveur I.
