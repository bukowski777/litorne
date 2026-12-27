<p align="center">
  <img src="assets/litorne.png" width="112" height="112" alt="Grive litorne stylisée, avec un chevron sur l’aile et trois taches reliées sur le poitrail">
</p>

<h1 align="center">Litorne</h1>

<p align="center"><strong>Codex CLI, avec un modèle qui tourne sur votre Mac.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases">v0.5.2</a> ·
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

## Essais de la v0.6.0

**Branche expérimentale pour revue.** La [v0.5.2](https://github.com/bukowski777/litorne/releases/tag/v0.5.2) reste la version publiée. Le [point de reprise](docs/experiments.md#point-de-reprise) indique où chercher, comment reproduire le contrôle et ce qui bloque la v0.6.0.

**Une seule lecture quand vous le demandez.** Sur un M5 de 32 Go, Codex a exécuté exactement la commande demandée sur **8/8 tickets Python**, contre **0/8** avec la v0.5.2. Les huit tours ont pris moins de 90 s chacun, contrôles compris, hors démarrage et échauffement du serveur.

**Sept réponses exploitables sur huit.** Gemma s’est répétée en écrivant le lecteur de flux SSE. Litorne a signalé un échec au bout de 85,77 s. Cinq modules passent tous leurs tests. Au total, **53 cas réussissent sur 64 prévus**, dont 56 exécutés. La fusion JSON et la facturation CSV restent imparfaites. Ces huit exemples ont servi à régler les consignes. Le résultat peut varier.

La lecture seule reste le mode par défaut. Le lanceur n’impose plus de lister le dossier. Plusieurs lectures restent possibles. Codex applique les restrictions du terminal. Utilisez `--workspace-write` pour modifier le projet. Les serveurs MCP activés séparément gardent leurs propres droits.

**Une lecture suivante plus rapide sur une version intermédiaire.** Avec le [profil M5 optionnel](optimizations/README.md), retrouver une information après la lecture d’un long fichier a pris **2,07 s au lieu de 2,68 s** en médiane. Le moteur peut restaurer les instructions système identiques sorties du cache. Sur trois paires d’essais, la séquence complète prend 16,06 s au lieu de 17,70 s en médiane. La lecture longue elle-même coûte 0,10 s de plus.

Le pont a aussi réduit de **13,6 % le nombre de jetons d’entrée** sur quatre recherches Alexandrie enregistrées. Gemma a retrouvé quatre chemins d’articles sur quatre, contre deux auparavant. Ces exemples ont servi à ajuster la présentation des résultats.

[Huit tickets Python, mesures et limites sur M5](docs/experiments.md) · [Autres bancs d’essai](docs/benchmark.md)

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

```sh
git clone https://github.com/bukowski777/litorne.git ~/litorne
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

```sh
alias litorne='~/litorne/launch.py --backend ~/litorne/examples/fieldfare'
cd /chemin/vers/votre/projet
```

| Commande | Effet |
| --- | --- |
| `litorne` | Ouvrir une session en lecture seule |
| `litorne 'Où est calculé le prix ?'` | Poser une seule question |
| `litorne --workspace-write` | Autoriser les modifications dans ce projet |
| `litorne --thinking` | Laisser Gemma [réfléchir avant de répondre](docs/thinking.md) (profil M5) |
| `litorne --mcp-config ~/.config/litorne/mcp.json` | Ajouter des [outils MCP](docs/setup.md#connect-mcp-tools) |

Écrivez vos consignes dans un fichier `AGENTS.md` à la racine du projet. Pour garder le modèle en mémoire entre deux sessions, utilisez [`--serve` et `--connect`](docs/api.md).

**MCP** : aucun serveur externe n’est activé par défaut. Nous avons testé [OpenZIM](https://github.com/cameronrye/openzim-mcp) de bout en bout avec la bibliothèque Alexandrie. Chaque outil que vous autorisez agit sans confirmation, même hors du bac à sable.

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

## Aller plus loin

[Installation détaillée](docs/setup.md) · [Profil M5](optimizations/README.md) · [API locale](docs/api.md) · [Contribuer](CONTRIBUTING.md) · [Crédits](UPSTREAM.md)

*Fieldfare* est le nom anglais de la [grive litorne](https://www.oiseaux.net/oiseaux/grive.litorne.html). Projet indépendant, sous [licence Apache 2.0](LICENSE).
