<p align="center">
  <img src="assets/litorne.png" width="112" height="112" alt="Grive litorne stylisée, avec un chevron sur l’aile et trois taches reliées sur le poitrail">
</p>

<h1 align="center">Litorne</h1>

<p align="center"><strong>Codex CLI, avec un modèle qui tourne sur votre Mac.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases/tag/v0.6.0">v0.6.0</a> ·
  <a href="#installer">Installer</a> ·
  <a href="#utiliser">Utiliser</a> ·
  <a href="docs/benchmark.md">Mesures</a> ·
  <a href="SECURITY.md">Sécurité</a> ·
  <a href="README.md" lang="en">English</a>
</p>

Faites expliquer un projet, corriger un bug ou écrire des tests. Gemma 4 travaille en local, sans compte ni clé OpenAI.

<p align="center">
  <img src="assets/session.fr.svg" width="760" alt="Session Litorne sur un M5 Pro : Gemma lit deux fichiers, corrige une ligne de prix.py, lance les tests, qui passent, puis explique son changement. Durée totale : 8,7 secondes."><br>
  <sub>Session réelle, affichage simplifié.</sub>
</p>

## Gemma 4, avec ou sans Alexandrie

**Nouveau en v0.6.0.** Gemma lit directement le fichier demandé et peut consulter vos archives hors ligne avec `--alexandrie`. Une fois [Litorne installé](#installer), ouvrez un terminal dans votre projet et choisissez une commande.

```sh
litorne-gemma 'Lis README.md et explique comment lancer les tests.'
litorne-gemma --alexandrie 'Selon Ékopédia, quels sont les deux autres noms du paillage ? Consulte l’article et cite la source.'
```

Sans option, Gemma travaille sur le Mac avec le projet en lecture seule. `--alexandrie` ajoute votre bibliothèque locale pour cette session. Il faut déjà disposer des archives, d’un serveur OpenZIM de confiance et d’un [profil personnel](docs/setup.md#use-alexandrie-offline). Le [fichier d’exemple](examples/alexandrie.json) indique les huit outils de lecture reconnus.

Ajoutez `--json` pour contrôler les sources. Un événement `mcp_tool_call` terminé pour `zim_search` atteste une recherche. Pour vérifier une lecture, recherchez aussi `zim_get` ou `zim_get_section` et comparez le chemin de l’article à la réponse. Gemma peut se tromper ou s’arrêter à un extrait. Les archives ont une date et peuvent être incomplètes.

**Gemma peut-elle consulter Internet ?** Litorne désactive la recherche web de Codex pour éviter qu’un extrait de votre projet se retrouve dans une requête externe. Les commandes du modèle n’ont pas de réseau, même avec `--workspace-write`. Alexandrie lit les archives du Mac. Vérifiez leur date si votre question porte sur une évolution récente. Un autre serveur autorisé par `--mcp-config` pourrait contacter Internet avec ses propres droits. [Périmètre exact](SECURITY.md#mcp-permissions).

[Mesures sur le M5](docs/benchmark.md#gemma-with-optional-alexandrie) · [Détail des expériences Python](#essais-de-la-v060) · [Limites](#limites)

## Est-ce pour vous ?

| | |
| --- | --- |
| **Il vous faut** | Un Mac Apple Silicon sous macOS 26 ou plus récent, Xcode, [Homebrew](https://brew.sh/fr/) et 20 Go d’espace libre. Nos essais portent sur 24 et 32 Go de mémoire. |
| **Il s’en sort bien** | Expliquer du code, corriger un bug, ajouter un test, retoucher un fichier. |
| **Il se trompe plus** | Renommer dans tout un projet, écrire d’un coup un fichier de plusieurs centaines de lignes. |

## Installer

Il y a 16 Go à télécharger, puis environ 2 minutes de compilation sur un M5 Pro.

**1. Les outils**

```sh
brew install rust
brew install --cask codex
```

**2. Le moteur et le modèle.** [Fieldfare](https://github.com/zw5/ane-fieldfare) fait tourner Gemma sur la puce graphique. La dernière commande vérifie qu’il répond.

```sh
git clone https://github.com/zw5/ane-fieldfare.git ~/ane-fieldfare
cd ~/ane-fieldfare
git checkout c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82
Scripts/build.sh
.build/swift-hotpath/release/ANEFieldfareInstall --output checkpoints/gturbo/gemma4.gturbo
drafter=checkpoints/dflash/gemma-4-26B-A4B-it-DFlash
curl -fL --create-dirs --output-dir "$drafter" --remote-name-all \
  https://huggingface.co/z-lab/gemma-4-26B-A4B-it-DFlash/resolve/77d4202772dfe50b2396ec7bac9cfffc7b9e7057/{config.json,model.safetensors}
.build/swift-hotpath/release/ANEFieldfareHotpathCLI --backend metal \
  --model checkpoints/gturbo/gemma4.gturbo --chat-prompt 'Dis bonjour.' --temperature 0 --max-new 16
```

Si le téléchargement s’interrompt, relancez la commande `ANEFieldfareInstall` avec `--resume` à la fin.

**3. Litorne**

Pour une première installation, récupérez les sources de la version et compilez le pont.

```sh
git clone --branch v0.6.0 --depth 1 https://github.com/bukowski777/litorne.git ~/litorne
cd ~/litorne
cargo build --release --locked
```

**4. Relier les deux**

```sh
server=~/ane-fieldfare/.build/swift-hotpath/release/ANEFieldfareServer
runtime=~/.local/share/litorne
mkdir -p "$runtime"
ln -s "$server" "$runtime/server"
ln -s ~/ane-fieldfare/checkpoints/gturbo/gemma4.gturbo "$runtime/gemma4.gturbo"
ln -s ~/ane-fieldfare/checkpoints/dflash/gemma-4-26B-A4B-it-DFlash "$runtime/dflash"
shasum -a 256 "$server" | cut -d ' ' -f 1 > "$runtime/server.sha256"
./examples/fieldfare --check
```

**Vous utilisez déjà la v0.5.2 ?** Mettez à jour le lanceur et recompilez le pont pour profiter des corrections en lecture seule et des améliorations d’Alexandrie. Pour la restauration du cache, recompilez le [profil M5 optionnel](optimizations/README.md) et vérifiez l’empreinte du nouveau serveur. Conservez les poids de Gemma et de DFlash. Gardez le même serveur actif avec [`--serve` et `--connect`](docs/api.md).

## Utiliser

Si la commande `litorne-gemma` est déjà installée, utilisez-la directement. Sinon, définissez cet alias dans votre terminal pour la copie située dans `~/litorne`.

```sh
alias litorne-gemma='~/litorne/launch.py --backend ~/litorne/examples/fieldfare'
cd /chemin/vers/votre/projet
```

| Commande | Effet |
| --- | --- |
| `litorne-gemma` | Ouvrir une session en lecture seule |
| `litorne-gemma 'Où est calculé le prix ?'` | Poser une seule question |
| `litorne-gemma --workspace-write` | Autoriser les modifications dans ce projet |
| `litorne-gemma --thinking` | Laisser Gemma [réfléchir avant de répondre](docs/thinking.md) (profil M5) |
| `litorne-gemma --alexandrie` | Consulter la [bibliothèque locale](docs/setup.md#use-alexandrie-offline) |
| `litorne-gemma --mcp-config ~/.config/litorne/mcp.json` | Ajouter des [outils MCP](docs/setup.md#connect-mcp-tools) |

Écrivez vos consignes dans un fichier `AGENTS.md` à la racine du projet. Pour garder le modèle en mémoire entre deux sessions, utilisez [`--serve` et `--connect`](docs/api.md).

**Accès aux outils.** Les serveurs MCP sont désactivés par défaut. Les outils autorisés peuvent agir sans confirmation. Le serveur Alexandrie doit appliquer ses propres restrictions de lecture et de réseau. [Précautions](SECURITY.md#mcp-permissions).

## Comment ça marche

```mermaid
flowchart LR
  projet[(Votre projet)] <--> codex[Codex CLI]
  codex -- demande --> litorne[Litorne]
  litorne -- texte --> gemma[Gemma 4 dans Fieldfare]
  gemma -- réponse --> litorne
  litorne -- commande vérifiée --> codex
```

- **Lecture seule par défaut.** `--workspace-write` ouvre seulement le projet courant. `.env` et `.ssh` restent bloqués.
- **Pas de réseau pour les commandes.** Le moteur et la passerelle n’acceptent que les connexions de votre Mac.
- **Commandes vérifiées.** Litorne contrôle chaque appel d’outil et arrête les boucles qui redonnent le même résultat.

## Limites

Litorne est expérimental. Gemma 4 26B reste [derrière les modèles de pointe](docs/benchmark.md#how-does-gemma-compare-with-frontier-models) et peut écraser un fichier qu’il n’a pas lu ou modifier plus de lignes que demandé. Sauvegardez votre projet avant d’autoriser l’écriture, relisez les changements et lancez vos tests. Chaque session tient dans 32 768 tokens.

## Essais de la v0.6.0

**[Contrôle court sur M5](docs/benchmark.md#v060-release-check).** Les huit tickets historiques ont donné huit lectures exactes et huit réponses exploitables en 1 min 48 s au total. Le ticket le plus lent a pris 17,77 s, tests compris. Avec les options expérimentales de correction Python et le moteur F, **4 modules sur 8** passent tous les tests et **59 cas sur 64** réussissent. Les cinq échecs concernent quatre modules. Ce jeu a servi au développement.

Le [banc de débit](docs/benchmark.md#v060-release-check) atteint une médiane de **81,64 jetons/s** avec le moteur habituel du Mac et de **77,40** avec F. Un premier essai distinct de F via la commande installée est resté sous la cible de 50, à **47,00 jetons/s**. Ces mesures dépendent de la charge du Mac et de la réponse générée.

Avec le [profil F](optimizations/README.md#explicit-session-reset), une série de 48 tickets prend **10 min 39 s au lieu de 15 min 53 s** en moyenne sur le M5. La [réinitialisation entre clients](docs/api.md#experimental-session-reset) conserve 182/192 sur les 24 connus et 166/192 sur les 24 inédits avec chauffe identique. Trois réponses inédites restent inexploitables. Un témoin expire à 180 s. [Conditions de mesure](docs/benchmark.md#explicit-session-reset-with-gemma). Ces tests Python se font sans Alexandrie.

Nous avons comparé C+D2 et C+D2+E sur un MacBook Pro M5 de 32 Go. Les 24 tickets Python connus ont chacun été exécutés trois fois par variante, en alternant l'ordre.

**E porte le score de 507 à 546/576, soit 39 cas gagnés sans perte.** Les gains concernent deux tickets. Le scrutin passe de 0 à 6/8 et la modération de 0 à 7/8 par passage. Les huit tickets de validation de D2 passent ainsi de 47 à 60/64. Les neuf séries de huit tickets franchissent les seuils avec E, contre six avec C+D2. Le nombre de modules complets reste à 16/24 par passage.

E corrige localement deux formes de retour, les clés perdues dans une liste d'objets et les compteurs imbriqués au lieu d'un cumul par identifiant. Les deux clients consomment les mêmes jetons et le même nombre de requêtes. Le temps médian, tests inclus, passe de 10,70 à 10,88 s.

**Limite importante.** La version mesurée ne corrige aucune des 42 erreurs de forme proposées dans trois lots synthétiques indépendants. Elle laisse les 42 témoins corrects ou ambigus intacts. Le bénéfice observé sur deux énoncés connus ne garantit aucun gain sur de nouveaux tickets.

Le [banc de débit CSV](docs/axe-e-m5.md#débit-sur-le-scénario-csv-standard) réussit trois blocs sur quatre. Dans un bloc avec le client E, une génération atteint la limite de 7 680 jetons. Les contrôles Python sont inactifs sur cette consigne. Les 144 essais Python de la comparaison avec redémarrage se terminent tous sans troncature.

**[Moteur persistant sur M5](docs/axe-e-m5-persistant.md).** Avec une seule chauffe par passage, le temps total baisse de 32,5 % et le score descend à 525/576. Un prototype distinct qui réinitialise le vocabulaire de DFlash entre tickets réduit le temps de 43,2 % et reproduit les 72 réponses de référence, soit **182/192 à chacun des trois passages**. Ce diagnostic reste hors des compilations habituelles.

Pour l'essayer, utilisez le [moteur à coûts fixes](optimizations/README.md#experimental-dflash-scheduling) avec [`--json --repair-python --repair-returns`](docs/api.md#experimental-python-return-checks) pour une demande Python 3.9 en lecture seule. Sans `--repair-returns`, D2 vérifie seulement la déclaration. Le [rapport M5](docs/axe-e-m5.md) détaille les essais, les limites et les [mesures par ticket](docs/axe-e-m5.csv). Voir aussi les comparaisons [C et D2](docs/axe-d-m5.md) et [A/B/C](docs/neon-m5.md).

La lecture seule reste le mode par défaut. Le lanceur n’impose plus de lister le dossier. Plusieurs lectures restent possibles. Codex applique les restrictions du terminal. Utilisez `--workspace-write` pour modifier le projet. Les serveurs MCP activés séparément gardent leurs propres droits.

**Une lecture suivante plus rapide sur une version intermédiaire.** Avec le [profil M5 optionnel](optimizations/README.md), retrouver une information après la lecture d’un long fichier a pris **2,07 s au lieu de 2,68 s** en médiane. Le moteur peut restaurer les instructions système identiques sorties du cache. Sur trois paires d’essais, la séquence complète prend 16,06 s au lieu de 17,70 s en médiane. La lecture longue elle-même coûte 0,10 s de plus.

Le pont a aussi réduit de **13,6 % le nombre de jetons d’entrée** sur quatre recherches Alexandrie enregistrées. Gemma a retrouvé quatre chemins d’articles sur quatre, contre deux auparavant. Ces exemples ont servi à ajuster la présentation des résultats.

[Huit tickets Python, mesures et limites sur M5](docs/experiments.md) · [Autres bancs d’essai](docs/benchmark.md)

## Aller plus loin

[Installation détaillée](docs/setup.md) · [Profil M5](optimizations/README.md) · [API locale](docs/api.md) · [Contribuer](CONTRIBUTING.md) · [Crédits](UPSTREAM.md)

*Fieldfare* est le nom anglais de la [grive litorne](https://www.oiseaux.net/oiseaux/grive.litorne.html). Projet indépendant, sous [licence Apache 2.0](LICENSE).
