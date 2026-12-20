<p align="center">
  <img src="assets/litorne.png" width="136" height="136" alt="Grive litorne stylisée, avec un chevron sur l’aile et trois taches reliées sur le poitrail">
</p>

<h1 align="center">Litorne</h1>

<p align="center"><strong>Utilisez Gemma 4 en local dans Codex CLI sur un Mac Apple Silicon.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases/tag/v0.2.1">Télécharger la v0.2.1</a> ·
  <a href="#démarrage">Démarrage</a> ·
  <a href="#autoriser-les-modifications">Écriture</a> ·
  <a href="optimizations/README.md">Optimisations M5</a> ·
  <a href="SECURITY.md">Sécurité</a> ·
  <a href="README.md" lang="en">English</a>
</p>

---

Litorne relie Codex CLI à [Fieldfare](https://github.com/zw5/ane-fieldfare) sur votre Mac. La passerelle Rust traduit les requêtes Responses au format Chat Completions, transmet les réponses en continu et vérifie les appels d’outils. Codex contrôle l’exécution des commandes.

| Option | Fonctionnement |
| --- | --- |
| **Écriture dans le projet** | Lecture seule par défaut. Ajoutez `--workspace-write` pour autoriser Codex à créer, modifier et supprimer les fichiers ordinaires du projet courant pendant une session. |
| **Optimisations M5** | [Compilez un serveur Fieldfare séparé](optimizations/README.md). DFlash part de 32 768 candidats classés pour le français et l’anglais et propose jusqu’à six tokens par étape. Le serveur présélectionne les experts à préparer sur le GPU sans trier tous les scores. |

Les deux options sont indépendantes. Le profil M5 conserve les poids du modèle et les permissions de Codex.

**La v0.2.1** stabilise le préfixe du prompt pour les clients `--connect` successifs du [même serveur](docs/api.md). À projet et permissions identiques, Codex retrouve le même chemin temporaire dans un dossier vide. Fieldfare peut ainsi réutiliser davantage de tokens du cache KV. Le moteur M5 de la v0.2.0 reste compatible.

## Démarrage

Ce profil expérimental utilise Gemma 4 26B-A4B Instruct en 4 bits, Metal et DFlash. Installez séparément [Codex CLI, Fieldfare et les fichiers du modèle](docs/setup.md#what-you-need). Compilez la passerelle avec une version stable de Rust compatible avec l’édition 2024.

```sh
git clone --branch v0.2.1 https://github.com/bukowski777/litorne.git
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

## Autoriser les modifications

Quittez la session en lecture seule. Depuis le même dossier de projet, autorisez l’écriture pour ce client.

```sh
"$litorne/launch.py" --backend "$litorne/examples/fieldfare" --workspace-write
```

Essayez *« Ajoute un test pour cette fonction, exécute-le et montre-moi les changements. »* Vérifiez les fichiers avec `git status` et `git diff`. Omettez l’option au prochain lancement pour revenir à la lecture seule. Les modifications sur disque persistent.

> [!IMPORTANT]
> Sauvegardez votre projet. Les commandes restent sans accès réseau dans les deux modes. Le [confinement](SECURITY.md) bloque notamment `.env` et `.ssh`, mais des fichiers accessibles peuvent contenir des secrets. Gardez les deux services sur `127.0.0.1`.

Sur un serveur partagé, passez `--connect --workspace-write` au client qui doit écrire. Consultez le [guide des permissions et des tests](docs/setup.md#choose-what-codex-can-change).

## Performances sur M5

Sur un M5 de 32 Go alimenté sur secteur, la [v0.2.1](docs/benchmark.md#v021-experimental) a atteint **53,90 tok/s en médiane** sur neuf tours Codex en lecture seule. Sept ont dépassé 50 tok/s. La v0.2.0 a atteint 42,74 tok/s sur neuf tours. Le nombre médian de tokens d’entrée à recalculer est passé de 3 244 à 251. La charge du Mac a varié et aucune paire n’a satisfait tous les critères de comparaison.

### Mesures historiques

Essais de la [v0.1.0](https://github.com/bukowski777/litorne/releases/tag/v0.1.0) sur un M5 de 32 Go avec les optimisations. Chaque médiane couvre trois tours à chaud et inclut le démarrage du client, la lecture d’un fichier et la réponse en Python.

| Session Codex | Sur secteur | Batterie faible |
| --- | ---: | ---: |
| Lecture seule | **50,91 tok/s** | 45,04 tok/s |
| `--workspace-write` | **52,21 tok/s** | Non mesuré |

Les deux modes ont effectué la même tâche de lecture. Un test distinct a vérifié la copie d’un fichier sur disque. [Voir les résultats et reproduire les mesures](docs/benchmark.md).

## API et développement

L’[API locale](docs/api.md) accepte le texte, les flux SSE, les réponses JSON et un appel d’outil à la fois. Le contexte de référence est de 32 768 tokens. Le [guide de contribution](CONTRIBUTING.md) explique comment tester la passerelle sans les poids du modèle.

## Origine et licence

La [grive litorne](https://www.oiseaux.net/oiseaux/grive.litorne.html) s’appelle *fieldfare* en anglais. Le chevron dans son aile rappelle l’invite du terminal. Les trois taches reliées sur son poitrail évoquent un réseau de neurones.

Litorne est un projet indépendant sous [licence Apache 2.0](LICENSE). Consultez la [provenance des composants](UPSTREAM.md) et les [crédits](NOTICE).
