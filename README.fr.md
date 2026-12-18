<p align="center">
  <img src="assets/litorne.png" width="136" height="136" alt="Grive litorne stylisée, avec un chevron sur l’aile et trois taches reliées sur le poitrail">
</p>

<h1 align="center">Litorne</h1>

<p align="center"><strong>Une passerelle légère pour l’IA locale sur Mac.</strong><br>
Utilisez Gemma 4 dans Codex CLI pour lire un projet ou autoriser les modifications locales.</p>

<p align="center">
  <a href="README.md" lang="en">English</a> ·
  <a href="docs/setup.md">Installation du moteur</a> ·
  <a href="optimizations/README.md">Profil M5</a> ·
  <a href="docs/api.md">API</a> ·
  <a href="SECURITY.md">Sécurité</a> ·
  <a href="CONTRIBUTING.md">Contribuer</a>
</p>

---

[Fieldfare](https://github.com/zw5/ane-fieldfare) exécute Gemma sur Apple Silicon. Litorne traduit les requêtes Responses de Codex CLI au format Chat Completions de Fieldfare, puis renvoie le texte et les appels d’outils au fil de la génération. La passerelle Rust vérifie les appels. Codex garde la main sur les autorisations et l’exécution des commandes.

Le profil de référence utilise Gemma 4 26B-A4B Instruct en 4 bits, Metal et DFlash. L’intégration est expérimentale. Le moteur, les poids et Codex CLI s’installent séparément.

Vous pouvez conserver votre moteur compatible ou [reconstruire le profil M5](optimizations/README.md). Il combine un classement français–anglais des tokens, jusqu’à six propositions par étape DFlash et une présélection partielle des experts. Cette option ne modifie ni les poids ni les permissions de Codex.

## Démarrage

Utilisez une version stable de Rust compatible avec l’édition 2024. Les essais ont été réalisés avec Rust 1.93.0, Python 3.9 et Codex CLI 0.178.0. Le lanceur dépend de `/usr/bin/sandbox-exec` sur macOS. Cet utilitaire est déprécié.

```sh
git clone https://github.com/bukowski777/litorne.git
cd litorne
cargo build --release --locked
cargo test --release --locked
/usr/bin/python3 -I tests/profile.py
/usr/bin/python3 -I tests/backend.py
```

Pour tester la passerelle sans modèle, exécutez `/usr/bin/python3 -I tests/protocol.py` lorsque les ports 18086 et 18087 sont libres. Ce test utilise un serveur de simulation local.

Suivez le [guide d’installation de Fieldfare](docs/setup.md) pour relier votre exécutable et vos poids. Examinez le script de lancement avant de l’utiliser. Il s’exécute avec les droits de votre compte avant d’appliquer le profil de confinement au moteur. Vérifiez l’installation, puis ouvrez une première conversation.

```sh
./examples/fieldfare --check
./launch.py --backend ./examples/fieldfare 'Quel modèle utilises-tu et où tournes-tu ?'
```

Pour démarrer une session interactive, placez-vous dans le projet à lire.

```sh
litorne="$PWD"
cd /chemin/vers/le/projet
"$litorne/launch.py" --backend "$litorne/examples/fieldfare"
```

Le lanceur crée un profil Codex temporaire et deux clés distinctes. Il relève le nom de la puce pour les instructions de session. À la fermeture de Codex, il arrête les deux services qu’il a lancés.

## Autoriser les modifications

La **lecture seule** est le mode par défaut. Pour autoriser les modifications pendant une session, quittez la session précédente puis exécutez la commande suivante depuis le dossier du projet.

```sh
"$litorne/launch.py" --backend "$litorne/examples/fieldfare" --workspace-write
```

Codex peut alors créer, modifier et supprimer les fichiers ordinaires du dossier courant et de ses sous-dossiers. Le réseau des outils reste désactivé. Commencez avec un projet sauvegardé et vérifiez les changements avec `git status` et `git diff`. Au lancement suivant, omettez l’option pour revenir en lecture seule.

Avec un moteur déjà lancé par `--serve`, ajoutez l’option à `--connect` pour chaque client qui a besoin d’écrire. Consultez le [guide des permissions et des tests](docs/setup.md#choose-what-codex-can-change).

> [!IMPORTANT]
> Un fichier accessible en lecture peut contenir un secret. Choisissez un dossier de travail sans information confidentielle. Conservez les services sur `127.0.0.1` et consultez les [limites du confinement](SECURITY.md).

## Capacités et mesures

Litorne accepte le texte, les flux SSE, les réponses JSON et un appel d’outil par tour. L’historique complet est transmis à chaque requête. Le Web, les images, les appels parallèles et les conversations stockées ne sont pas pris en charge.

Le [banc d’essai](docs/benchmark.md) chronomètre trois réponses de programmation avec lecture d’un fichier. Les résultats incluent le temps de démarrage du client et le passage par l’outil. Le débit dépend du moteur installé, du texte généré et des autres applications actives.

Sur un M5 de 32 Go branché au secteur, les [mesures de la v0.1.0](docs/benchmark.md#v010-on-apple-m5) donnent une médiane de **50,91 tok/s** en lecture seule et de **52,21 tok/s** avec l’écriture autorisée. Une série précédente à batterie faible a donné 45,04 tok/s en lecture seule.

## Origine et licence

La [grive litorne](https://www.oiseaux.net/oiseaux/grive.litorne.html) s’appelle *fieldfare* en anglais. Le chevron dans son aile rappelle l’invite du terminal. Les trois taches reliées sur son poitrail évoquent un réseau de neurones.

Litorne est un projet indépendant sous [licence Apache 2.0](LICENSE). Consultez la [provenance des composants](UPSTREAM.md) et les [crédits](NOTICE).
