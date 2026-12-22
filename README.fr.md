<p align="center">
  <img src="assets/litorne.png" width="136" height="136" alt="Grive litorne stylisée, avec un chevron sur l’aile et trois taches reliées sur le poitrail">
</p>

<h1 align="center">Litorne v0.4.0</h1>

<p align="center"><strong>Utilisez Gemma 4 26B-A4B Instruct en 4 bits dans Codex CLI sur un Mac Apple Silicon.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases">Versions publiées</a> ·
  <a href="#démarrage">Démarrage</a> ·
  <a href="#activer-thinking-à-la-demande">Thinking</a> ·
  <a href="#autoriser-les-modifications">Écriture</a> ·
  <a href="optimizations/README.md">Optimisations M5</a> ·
  <a href="SECURITY.md">Sécurité</a> ·
  <a href="README.md" lang="en">English</a>
</p>

---

**Demandez à Codex de trouver un bug, puis de le corriger et de lancer les tests.** Litorne relie Codex CLI à [ANE Fieldfare](https://github.com/zw5/ane-fieldfare), qui fait tourner Gemma sur votre Mac. La passerelle Rust convertit les requêtes Responses de Codex au format Chat Completions, transmet les réponses en continu et vérifie chaque appel d’outil avant de le transmettre à Codex pour exécution.

- **Vous choisissez quand écrire.** La session démarre en lecture seule. Activez [`--workspace-write`](#autoriser-les-modifications) pour modifier le projet. Les commandes restent sans accès réseau dans les deux modes.
- **Gemma écrit directement les commandes shell.** Litorne [les convertit au format attendu par Codex](docs/api.md#raw-shell-commands), vérifie leurs arguments et bloque les boucles de commandes qui renvoient les mêmes résultats.
- **Gardez le modèle en mémoire entre deux sessions.** Avec [`--serve` et `--connect`](#réutiliser-le-cache-kv), Fieldfare peut réutiliser le début du contexte. Chaque client Codex reçoit un dossier personnel temporaire vide.

## Performances dans Codex sur Apple M5

**MCP en option dans la v0.4.0.** Sur un M5 de 32 Go, le [test de code à chaud](docs/benchmark.md#optional-mcp-on-a-32-gb-m5) atteint 78,15 tokens/s sans MCP, 63,78 avec huit outils et 65,25 avec neuf outils répartis sur deux serveurs. [Choisissez les outils à activer](#utiliser-des-outils-mcp) pour chaque session.

### Résultats antérieurs de la v0.3.0

**Neuf tâches réussies de plus sur 24, avec le même moteur.** Les [essais sur M5 Pro de 24 Go](docs/benchmark.md#v030-task-success) vérifient les fichiers produits, par exemple après la correction d’un calcul de prix, l’ajout de tests ou la modification d’un SVG.

| Un passage par version | Avant (`fb62154`) | v0.3.0 avant revue |
| --- | ---: | ---: |
| Tâches réussies | 10/24 | **19/24** |
| Tâches témoins réussies | 1/10 | **6/10** |
| Appels d’outils invalides sur les 24 tâches | 22 | **2** |
| Durée des 24 tâches | 13 min 35 s | **5 min 36 s** |

**63,01 tok/s de médiane sur M5 de 32 Go.** Après les corrections de revue, les [trois tours en lecture seule](docs/benchmark.md#v030-throughput-on-a-32-gb-m5) ont atteint 50,90, 63,01 et 67,97 tok/s sur secteur. Le chronomètre inclut le lancement de Codex, la lecture du fichier et la réponse. Les essais historiques utilisaient une autre compilation de Fieldfare et la charge du Mac n’a pas été contrôlée. Ces mesures ne permettent pas d’isoler l’effet de la passerelle sur le débit.

## Démarrage

Pour essayer ce profil expérimental, installez séparément [Codex CLI, Fieldfare et les fichiers du modèle](docs/setup.md#what-you-need). Utilisez une version stable de Rust compatible avec l’édition 2024. Si vous avez déjà extrait les sources de la v0.4.0, exécutez uniquement la dernière commande dans le dossier extrait.

```sh
git clone --branch main https://github.com/bukowski777/litorne.git
cd litorne
cargo build --release --locked
```

Examinez le lanceur et [reliez le moteur et les poids](docs/setup.md#link-your-installation). Vérifiez ensuite l’exécutable et posez une première question.

```sh
./examples/fieldfare --check
./launch.py --backend ./examples/fieldfare 'Quel modèle utilises-tu et où tournes-tu ?'
```

Pour une session en **lecture seule**, partez du dossier de Litorne.

```sh
litorne="$PWD"
cd /chemin/vers/le/projet
"$litorne/launch.py" --backend "$litorne/examples/fieldfare"
```

## Utiliser des outils MCP

**Aucun serveur externe n’est activé par défaut.** Litorne ne reprend pas les serveurs de votre configuration [Codex CLI](https://github.com/openai/codex). Pour la v0.4.0, le seul serveur documentaire validé de bout en bout est [OpenZIM MCP](https://github.com/cameronrye/openzim-mcp) 3.5.2, installé séparément pour **Alexandrie**. Cette bibliothèque locale utilise [python-libzim](https://github.com/openzim/python-libzim) pour consulter des archives ZIM hors ligne.

Le profil Alexandrie utilisé pour les essais autorise huit outils en lecture seule. Litorne peut utiliser plusieurs serveurs dans une même session. Chaque autre serveur doit être [configuré et testé séparément](docs/setup.md#connect-mcp-tools).

Créez votre fichier de configuration, puis ajoutez `--mcp-config "$HOME/.config/litorne/mcp.json"` au lancement du client ou à `--connect`. Vérifiez les connexions avec `/mcp verbose`. Chaque outil autorisé peut agir sans confirmation, même en dehors du bac à sable des commandes. Utilisez `--no-mcp` pour désactiver explicitement les serveurs externes.

Codex peut aussi afficher `codex_tui` dans `/mcp`, même avec `--no-mcp`. Ce serveur interne gère les conversations. Litorne masque ses outils à Gemma.

## Réutiliser le cache KV

Démarrez un [serveur local avec `--serve`](docs/api.md), puis utilisez `--connect` depuis le même projet avec les mêmes permissions. Chaque client reçoit un dossier vide au même emplacement. Le début du prompt reste stable et Fieldfare peut réutiliser les calculs précédents. Une session concurrente reçoit un chemin distinct. Un lancement autonome démarre son propre moteur.

Si vous avez déjà compilé le [profil M5](optimizations/README.md) pour la v0.2.0, vous pouvez le conserver en mode normal. La liste initiale de 32 768 candidats de DFlash est indépendante de la taille du contexte.

## Activer Thinking à la demande

Pour utiliser Thinking avec Litorne v0.4.0, compilez le [profil M5 avec le correctif Thinking](optimizations/README.md), puis [reliez ce serveur](docs/setup.md#link-your-installation).

Depuis le dossier de Litorne, ajoutez `--thinking` pour une session interactive ou pour une seule question.

```sh
./launch.py --backend ./examples/fieldfare --thinking
./launch.py --backend ./examples/fieldfare --thinking 'Compare ces deux algorithmes et justifie ton choix.'
./launch.py --backend ./examples/fieldfare --thinking-budget 512
```

`--thinking-budget` active la réflexion et la plafonne à `512`, `1024` ou `2048` tokens. Avec les outils activés, Litorne réserve 512 des 8 192 tokens de sortie habituels pour une éventuelle reprise. Si Gemma utilise tout son plafond de réflexion, il lui reste respectivement 7 168, 6 656 ou 5 632 tokens pour la première réponse ou le premier appel. Sans outil, la première génération dispose des 8 192 tokens, réflexion comprise.

La confirmation ou la correction d’un appel partage le budget de la requête. Chaque nouvelle requête de Codex, y compris après un résultat d’outil, renouvelle le budget. Si une écriture est tronquée, Litorne demande à Gemma de la fractionner en plusieurs appels. Le plafonnement de la réflexion nécessite de recompiler le moteur avec le [correctif expérimental](optimizations/fieldfare/thinking-budget.patch).

Avec un [serveur déjà lancé](docs/api.md), utilisez `./launch.py --connect --thinking`. Relancez le client sans cette option pour revenir au mode normal. Les permissions restent identiques. Gemma peut prendre plus de temps avant de répondre. Les tokens de réflexion consomment une partie du budget de sortie et restent masqués.

## Autoriser les modifications

Par défaut, Codex peut seulement lire les fichiers. Quittez la session puis utilisez `--workspace-write` pour autoriser ce client à créer, modifier et supprimer des fichiers ordinaires dans le projet courant.

Le lanceur applique `approval_policy="never"` et `skills.include_instructions=false` à ce seul client Codex. Les commandes restent dans les permissions choisies et le prompt ne contient plus le catalogue des skills. La passerelle peut demander une seule fois à Gemma de [régénérer un appel mal formé](docs/api.md#malformed-standalone-calls) dans le budget de tokens restant.

```sh
"$litorne/launch.py" --backend "$litorne/examples/fieldfare" --workspace-write
```

Essayez *« Ajoute un test pour cette fonction, exécute-le et montre-moi les changements. »* Vérifiez les fichiers avec `git status` et `git diff`. Omettez l’option au prochain lancement pour revenir à la lecture seule. Les modifications sur disque persistent.

> [!IMPORTANT]
> Sauvegardez votre projet. Les commandes restent sans accès réseau dans les deux modes. Le [confinement](SECURITY.md) bloque notamment `.env` et `.ssh`, mais des fichiers accessibles peuvent contenir des secrets. Gardez les deux services sur `127.0.0.1`.

Sur un serveur partagé, passez `--connect --workspace-write` au client qui doit écrire. Consultez le [guide des permissions et des tests](docs/setup.md#choose-what-codex-can-change).

## Quel modèle tourne sur le Mac ?

Le profil M5 utilise les [poids `mlx-community/gemma-4-26b-a4b-it-4bit`](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-4bit/tree/0d77464eeb233a2da68ebf9d7dc4edaac7db956d) convertis au format `.gturbo`. C’est la version de Gemma 4 entraînée à suivre des instructions. Son [architecture à mélange d’experts](https://arxiv.org/pdf/2607.02770) active environ **3,8 milliards de paramètres par token sur 26 milliards**.

Le [serveur local](examples/fieldfare) utilise Metal, un contexte de 32 768 tokens au total et une température de zéro. [DFlash](UPSTREAM.md#reference-environment) propose jusqu’à six tokens par étape dans le profil optimisé. Gemma les vérifie et décide lesquels conserver.

## Où se situe Gemma face aux modèles de pointe ?

Sur l’[indice général de capacités d’Epoch AI](https://epoch.ai/data-insights/naive-eci-frontier) de décembre 2026, Gemma 4 26B-A4B obtient **141,7 points**, derrière GPT-6.2 Astra (170,9) et Claude Fable 5.2 (172,4). Cet indice agrège plusieurs évaluations. Il ne prédit pas le taux de réussite d’un agent sur votre dépôt.

Sur les exercices de programmation de LiveCodeBench v6, [Google publie 77,1 %](https://deepmind.google/models/gemma/gemma-4/) pour ce modèle avec le mode *Thinking* activé. [Par défaut, Fieldfare le désactive](https://github.com/zw5/ane-fieldfare/blob/c17d0c27c26ab9984a62f3b9e9d12cc77a7c0f82/Sources/ANEFieldfareHotpath/Tokenization/Tokenizer.swift#L258-L286). Ces scores ne mesurent pas la version 4 bits exécutée ici. Pour évaluer une correction, examinez les changements et exécutez les tests du dépôt.

## Résultats historiques de la v0.2.1

Sur un Mac de 32 Go alimenté sur secteur, en mode normal, la v0.2.1 a dépassé 50 tok/s sur **7 des 9 tours** en lecture seule. Les 18 lectures de fichier des deux versions ont réussi.

| Mesure par tour | v0.2.0 | v0.2.1 |
| --- | ---: | ---: |
| Débit médian, client et outils compris | 42,74 tok/s | **53,90 tok/s** |
| Tours au-dessus de 50 tok/s | 1 sur 9 | **7 sur 9** |
| Durée médiane | 42,61 s | **32,36 s** |
| Tokens d’entrée à recalculer en médiane | 3 244 | **251** |

Chaque tour lance un client Codex, lit un fichier et génère du code Python avec ses tests. Le [banc de mesure](tests/benchmark.py#L18-L30) vérifie la lecture et la présence de trois éléments dans la réponse. Il n’exécute pas le code généré. La charge du Mac a varié et aucune paire n’a rempli tous les critères de charge équivalente. Ces mesures ne garantissent pas un débit continu de 50 tok/s.

[Protocole et résultats détaillés](docs/benchmark.md#v021-experimental) · [Mesures M5 en JSON](https://github.com/bukowski777/litorne/releases/download/v0.2.1/litorne-v0.2.1-m5.json) · [Reproduire le test](docs/benchmark.md#run-it)

## API et développement

L’[API locale](docs/api.md) accepte le texte, les flux SSE, les réponses JSON et un appel d’outil à la fois. Le contexte de référence est de 32 768 tokens. Le [guide de contribution](CONTRIBUTING.md) explique comment tester la passerelle sans les poids du modèle.

## Origine et licence

La [grive litorne](https://www.oiseaux.net/oiseaux/grive.litorne.html) s’appelle *fieldfare* en anglais. Le chevron dans son aile rappelle l’invite du terminal. Les trois taches reliées sur son poitrail évoquent un réseau de neurones.

Litorne est un projet indépendant sous [licence Apache 2.0](LICENSE). Consultez la [provenance des composants](UPSTREAM.md) et les [crédits](NOTICE).
