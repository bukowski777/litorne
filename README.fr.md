<p align="center">
  <img src="assets/litorne.png" width="136" height="136" alt="Grive litorne stylisée, avec un chevron sur l’aile et trois taches reliées sur le poitrail">
</p>

<h1 align="center">Litorne v0.2.1</h1>

<p align="center"><strong>Utilisez Gemma 4 en local dans Codex CLI sur un Mac Apple Silicon.</strong></p>

<p align="center">
  <a href="https://github.com/bukowski777/litorne/releases/download/v0.2.1/litorne-v0.2.1-source.zip">Télécharger les sources (ZIP)</a> ·
  <a href="https://github.com/bukowski777/litorne/releases/tag/v0.2.1">Notes de version</a> ·
  <a href="#démarrage">Démarrage</a> ·
  <a href="#autoriser-les-modifications">Écriture</a> ·
  <a href="optimizations/README.md">Optimisations M5</a> ·
  <a href="SECURITY.md">Sécurité</a> ·
  <a href="README.md" lang="en">English</a>
</p>

---

Litorne relie Codex CLI à [Fieldfare](https://github.com/zw5/ane-fieldfare) sur votre Mac. La passerelle Rust traduit les requêtes Responses au format Chat Completions, transmet les réponses en continu et vérifie les appels d’outils. Codex contrôle l’exécution des commandes.

## Performances dans Codex sur Apple M5

Sur un Mac de 32 Go alimenté sur secteur, la v0.2.1 a dépassé 50 tok/s sur **7 des 9 tours** en lecture seule. Les 18 lectures de fichier des deux versions ont réussi.

| Mesure par tour | v0.2.0 | v0.2.1 |
| --- | ---: | ---: |
| Débit médian, client et outils compris | 42,74 tok/s | **53,90 tok/s** |
| Tours au-dessus de 50 tok/s | 1 sur 9 | **7 sur 9** |
| Durée médiane | 42,61 s | **32,36 s** |
| Tokens d’entrée à recalculer en médiane | 3 244 | **251** |

Chaque tour lance un client Codex, lit un fichier et génère du code Python avec ses tests. La charge du Mac a varié pendant la génération. Aucune paire n’a rempli tous les critères de charge équivalente. Ces mesures ne garantissent pas un débit continu de 50 tok/s.

[Protocole et résultats détaillés](docs/benchmark.md#v021-experimental) · [Mesures M5 en JSON](https://github.com/bukowski777/litorne/releases/download/v0.2.1/litorne-v0.2.1-m5.json) · [Reproduire le test](docs/benchmark.md#run-it)

## Réutiliser le cache KV

Démarrez un [serveur local avec `--serve`](docs/api.md), puis utilisez `--connect` depuis le même projet avec les mêmes permissions. Chaque client reçoit un dossier vide au même emplacement. Le début du prompt reste stable et Fieldfare peut réutiliser les calculs précédents. Une session concurrente reçoit un chemin distinct. Un lancement autonome démarre son propre moteur.

Le [profil M5](optimizations/README.md) utilise Metal et DFlash avec 32 768 candidats et jusqu’à six tokens proposés par étape. Si vous avez déjà compilé ce moteur pour la v0.2.0, vous pouvez le conserver.

## Démarrage

Ce profil expérimental utilise Gemma 4 26B-A4B Instruct en 4 bits, Metal et DFlash. Installez séparément [Codex CLI, Fieldfare et les fichiers du modèle](docs/setup.md#what-you-need). Utilisez une version stable de Rust compatible avec l’édition 2024. Avec le [ZIP de la v0.2.1](https://github.com/bukowski777/litorne/releases/tag/v0.2.1), ouvrez le dossier extrait et exécutez uniquement la dernière commande. Pour la branche principale, exécutez le bloc entier.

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

## Autoriser les modifications

Par défaut, Codex peut seulement lire les fichiers. Quittez la session puis utilisez `--workspace-write` pour autoriser ce client à créer, modifier et supprimer des fichiers ordinaires dans le projet courant.

```sh
"$litorne/launch.py" --backend "$litorne/examples/fieldfare" --workspace-write
```

Essayez *« Ajoute un test pour cette fonction, exécute-le et montre-moi les changements. »* Vérifiez les fichiers avec `git status` et `git diff`. Omettez l’option au prochain lancement pour revenir à la lecture seule. Les modifications sur disque persistent.

> [!IMPORTANT]
> Sauvegardez votre projet. Les commandes restent sans accès réseau dans les deux modes. Le [confinement](SECURITY.md) bloque notamment `.env` et `.ssh`, mais des fichiers accessibles peuvent contenir des secrets. Gardez les deux services sur `127.0.0.1`.

Sur un serveur partagé, passez `--connect --workspace-write` au client qui doit écrire. Consultez le [guide des permissions et des tests](docs/setup.md#choose-what-codex-can-change).

## API et développement

L’[API locale](docs/api.md) accepte le texte, les flux SSE, les réponses JSON et un appel d’outil à la fois. Le contexte de référence est de 32 768 tokens. Le [guide de contribution](CONTRIBUTING.md) explique comment tester la passerelle sans les poids du modèle.

## Origine et licence

La [grive litorne](https://www.oiseaux.net/oiseaux/grive.litorne.html) s’appelle *fieldfare* en anglais. Le chevron dans son aile rappelle l’invite du terminal. Les trois taches reliées sur son poitrail évoquent un réseau de neurones.

Litorne est un projet indépendant sous [licence Apache 2.0](LICENSE). Consultez la [provenance des composants](UPSTREAM.md) et les [crédits](NOTICE).
