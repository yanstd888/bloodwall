![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | **🇫🇷 Français** | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Site web : [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall est un pare-feu de sécurité pour agents, conçu pour les hooks de Claude Code** — le pare-feu entre votre agent de code et le modèle. Écrit dans le [langage de programmation Blood](https://github.com/anomalyco/blood), il combine dans un seul binaire local la rédaction de secrets, une garde d'identifiants, le scan de sécurité MCP et une garde de coût en tokens.

Les secrets dans la sortie des outils sont rédigés avant que le modèle ne les lise, les fichiers d'identifiants sont refusés avant qu'un outil ne les ouvre, les boucles incontrôlées et la dépense de tokens de session ont un frein, et les serveurs MCP et skills sont scannés et épinglés par hash avant installation. Aucun compte, aucune télémétrie, et aucun appel réseau dans cette compilation.

**Claude Code d'abord, OpenCode et Codex via des adaptateurs.** Le contrat de hooks est prouvé sur Claude Code ; OpenCode (`adapters/opencode/`) et Codex (`adapters/codex/`) exécutent le même moteur, chacun vérifié contre son runtime réel avec un fournisseur mock local. L'adaptateur Cursor (`adapters/cursor/`) est un prototype vérifié en mock uniquement, pas encore contre une vraie installation de Cursor. Les autres agents ne sont pas encore pris en charge (voir la FAQ).

> État : **v0.3.5** (2027-01-01). Adaptateur Codex, déduplication réversible (opt-in, désactivée par défaut) et durcissement shell/scan, par-dessus v0.3.3. Couvert par 190 tests de package. `bloodwall version` rapporte `0.3.5`. Compiler depuis les sources demande Blood 0.0.30 et Clang 16+ (Clang 18+ sous Linux/macOS arm64 ou Apple Clang 17+ sous macOS arm64).

| Plateforme | Vérification |
|---|---|
| Linux x86_64 | Claude Code 2.1.358 réel contre un serveur Anthropic mock local |
| Linux arm64 | Compilation, tests et smoke-run au vert en CI |
| macOS arm64 | Compilation, tests et smoke-run au vert en CI |
| Windows x86_64 | Compilation, tests et smoke-run au vert en CI (Blood considère la cible Windows comme expérimentale) |

Les binaires de release sont ces artefacts de CI. OpenCode 1.19.6 et Codex 0.164.0-alpha.9 ont été vérifiés contre leur runtime réel avec des fournisseurs mock locaux ; Cursor, en mock uniquement.

## Installation

Linux/macOS, une ligne. Le script télécharge le binaire de release de votre plateforme, le vérifie contre le `SHA256SUMS.txt` de la release (en cas de discordance, il n'installe rien) et le place dans `~/.local/bin/bloodwall`. Lisez-le avant de le passer à un shell ; ce conseil vaut pour tout installateur, celui-ci compris. Il vit dans ce repo sous le nom `install.sh`, et la forme à version épinglée est `sh install.sh v0.3.5`. Pour mettre à jour, relancez l'installateur : il remplace le binaire sur place et ne touche ni à vos hooks ni à votre configuration. Ajoutez `--init` si vous voulez aussi qu'il fusionne les hooks et lance `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # fusionne les hooks dans les réglages de Claude Code, avec sauvegarde
bloodwall doctor  # vérifie que tout est branché (élague aussi l'état expiré)
```

Windows (PowerShell) : `install.ps1`, dans ce repo, fait la même chose dans `%LOCALAPPDATA%\Programs\bloodwall`, checksum d'abord. Téléchargez-le, lisez-le, puis lancez `.\install.ps1`.

Vous préférez le faire à la main ? Téléchargez le binaire de votre plateforme (`linux-x86_64`, `linux-arm64`, `macos-arm64` ou `windows-x86_64.exe`) plus `SHA256SUMS.txt` depuis la page de la release, et vérifiez le fichier téléchargé. Les releases à partir de v0.3.1 portent aussi une attestation de provenance de compilation GitHub pour chaque binaire ; avec la CLI GitHub installée, vérifiez où le fichier a été compilé avant de l'exécuter :

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Déplacez-le ensuite dans votre `PATH` sous le nom simple `bloodwall` (pour que `init` enregistre ce nom stable dans vos hooks, pas le nom de téléchargement versionné), puis lancez `bloodwall init` et `bloodwall doctor`. Si `~/.local/bin` (ou votre dossier Windows) n'est pas encore dans le `PATH`, ajoutez-le d'abord ou lancez `init` avec le chemin complet du binaire renommé. Toutes les compilations utilisent un plancher CPU générique, sans exigence AVX2 ni Graviton2. `init` est idempotent, laisse vos autres hooks tranquilles et refuse des réglages JSON invalides au lieu de les écraser. `bloodwall init --remove` désinstalle uniquement les entrées de bloodwall. Depuis les sources : `blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## Ce qu'il fait

**Rédaction.** Le ruleset v1 couvre les clés de fournisseurs d'IA (Anthropic, OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate, Fireworks), les tokens dev/infra (GitHub, GitLab, npm, PyPI, AWS, Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean, secrets de webhook) et les cas structurels : blocs de clé privée, JWT, mots de passe de chaînes de connexion, en-têtes bearer, affectations d'environnement à haute entropie. Les clés publiables et les identifiants comme `hf_model_name` restent intacts. Sur le corpus synthétique gelé, le rappel était de 35/35 tous niveaux confondus, avec 0 faux positifs pour 10k lignes propres ; voir [BENCHMARK.md](BENCHMARK.md) pour ce que cela prouve et ne prouve pas.

**Garde avant exécution.** Lire `.env*` (sauf `.env.example`), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` ou des magasins de tokens connus est refusé, via l'outil Read comme via les lectures shell évidentes. Les commandes destructrices demandent d'abord : suppression récursive hors des dossiers de build, `git reset --hard`, `git push --force` (pas `--force-with-lease`), `chmod 777` récursif, SQL destructeur, téléchargement passé à un shell. Une commande que bloodwall ne peut pas tokeniser en confiance demande au lieu de s'exécuter sans être vue. Le même outil avec des arguments identiques plus de 4 fois sans résultat changé est arrêté comme une boucle. Un plafond de budget optionnel, en tokens mesurés ou en USD selon votre propre `prices.toml` daté, avertit à 80 % et refuse au-delà de votre plafond ; aucun plafond par défaut. Un plafond en USD n'est appliqué que si l'usage de chaque modèle de la session peut être tarifé par date d'usage ; sinon il est rapporté comme non appliqué, jamais tarifé au hasard.

**Scan et rapport.** `bloodwall scan` vérifie les configurations MCP, `SKILL.md`, `AGENTS.md`, les réglages d'agent et les packages Blood (`package.blood` / `workspace.blood` / sources `.blood`) avant installation : secrets embarqués (type et emplacement, jamais la valeur), texte d'annulation d'instructions, demandes d'identifiants, exfiltration probable, téléchargement-vers-shell, instructions cachées à largeur nulle, permissions larges, MCP distant sans authentification visible. Ce qui est propre est épinglé par hash ; une description modifiée ensuite est un constat élevé `pin-changed`, et `--accept-pins` est la seule façon de l'approuver. `bloodwall report` agrège les tokens mesurés par modèle et classe de cache depuis les transcriptions Claude Code, plus les compteurs d'événements de garde. Le coût n'apparaît qu'à partir d'une table de prix datée que vous fournissez (`~/.bloodwall/prices.toml`) ; sinon le rapport affiche les tokens et le dit. La tarification se fait par date d'usage : chaque jour prend la dernière ligne dont `effective_from` est ce jour-là ou avant, donc ajouter une ligne plus récente ne retarife jamais l'ancien usage.

**Déduplication réversible (opt-in, désactivée par défaut).** Avec `dedup_mode = "on"` sous `[hook]` dans votre `~/.bloodwall/config.toml`, un grand bloc de sortie d'outil — un paragraphe séparé par des lignes vides d'au moins 1024 octets — passe en entier la première fois et son texte rédigé est stocké localement par hash sous `~/.bloodwall/dedup/` (propriétaire uniquement). Un bloc identique ultérieur est remplacé par une courte référence `[bloodwall dedup: repeated block <hash> ...]`, et `bloodwall recall <hash>` affiche l'original rédigé stocké, exactement. Seul du texte rédigé est stocké, donc recall ne peut pas ressusciter un secret ; une sortie marquée comme injection probable n'est jamais dédupliquée ; un `.bloodwall.toml` de projet ne peut ni l'activer ni la désactiver. Répétitions exactes uniquement : un bloc changé d'un caractère, une petite répétition ou un bloc unique ne fait rien économiser. Elle reste désactivée par défaut car l'économie se concentre sur le travail très répétitif et les taux réels de répétition/recall ne sont pas encore mesurés ; aucun pourcentage d'économie en session réelle n'est revendiqué.

### Nouveau dans v0.3.5

Les fonctions suivantes font partie de v0.3.5 :

- **Garde sortante (outbound guard).** Écrire un secret littéral dans un fichier (Write/Edit/apply_patch) est refusé, l'envoyer via une commande réseau (curl/wget/ssh/rsync et compagnie) est refusé, et un secret dans les arguments WebFetch/MCP demande d'abord. Les références de variables d'environnement et les placeholders passent ; écrire dans un fichier d'identifiants comme `.env` demande toujours seulement, car c'est le but du fichier.
- **Boucle A-B-A-B.** La détection de boucle attrape aussi l'oscillation A-B-A-B, pas seulement les répétitions identiques.
- **`bloodwall explain`.** `bloodwall explain -- rm -rf src` affiche la décision, le type de règle et une alternative plus sûre, sans rien exécuter.
- **`bloodwall verify`.** Exécute le corpus de garde intégré (54 cas d'attaque + propres) à travers les mêmes décisions.
- **Scan de `package.blood`.** `scan` couvre les packages Blood : `caps` manquantes (omettre les caps autorise tout l'accès à l'hôte localement dans Blood), caps larges Net/Process/Db et Grants, dépendances Git non épinglées ou épinglées par branche, `allow_ffi`/`allow_callbacks`, dépendances crypto/TLS non auditées, dépendances précoces de la suite MCP, toolchain non épinglée, `std.Unsafe`/FFI dans les sources.
- **Sept gardes de plus :**
  1. `bloodwall scan --cap-diff OLD NEW` liste les capacités qu'une mise à jour de manifeste ajoute.
  2. `blood pkg add` et `blood toolchain install` demandent d'abord, car Blood n'a pas de registre central.
  3. `doctor` vérifie le pin de toolchain du manifeste sans exécuter le binaire.
  4. Le scan MCP joint les descriptions d'outils pour attraper les phrases d'instruction divisées entre elles (split-payload).
  5. Triade létale (lethal-trifecta) : après une session qui lit des données privées et reçoit du contenu marqué comme injection, les appels sortants (WebFetch, MCP, commandes réseau) sont refusés.
  6. Une demande de confirmation de commande destructrice sauvegarde d'abord un instantané borné du worktree sous `~/.bloodwall/snapshots/` (profondeur 2, 200 fichiers maximum, 8 Mio maximum ; noms d'identifiants ignorés ; une copie de fichiers, pas un git stash).
  7. `init` installe un hook UserPromptSubmit qui bloque un secret littéral collé avant qu'il n'entre dans une transcription, uniquement pour les types de secret connus.
- **Autres audits et gardes dans v0.3.5 :** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, garde d'écriture persistante (mémoire de l'agent, réglages, shell rc, git config), garde d'installation contre les paquets hallucinés et refus du `git add` explicite de fichiers d'identifiants.

## Comment ça marche

bloodwall est un hook, pas un proxy. Claude Code l'appelle avant et après chaque outil ; il répond par une décision ou un remplacement de même forme. Par défaut, il échoue ouvert (exit 0, aucune sortie) sur tout ce qui est propre, malformé ou inconnu, avec deux exceptions délibérées : les payloads de plus de 64 Mio sont retenus au lieu de passer sans scan, et l'option `fail_closed = true` fait bloquer les payloads malformés au lieu de les laisser passer. Blood est en pré-alpha et ses TLS et crypto ne sont pas audités, donc bloodwall ne termine jamais TLS et ne détient jamais vos clés d'API. Le routage vers une passerelle appartient à une passerelle locale comme [9RouterX](https://github.com/yanstd888/9routerx) ; bloodwall garde ce que le modèle lit et ce qui peut s'exécuter ensuite. L'état vit dans `~/.bloodwall/` (configuration, `events.jsonl` sans secrets, `pins.json`) ; `BLOODWALL_HOME` le remplace. Les événements de garde et les journaux de boucle par session plus vieux que `state.retention_days` (30 par défaut) sont élagués automatiquement ; un `.bloodwall.toml` de projet ne peut pas changer la rétention dans un sens ni dans l'autre.

## Limites honnêtes

- La sortie d'un appel d'outil échoué ne peut pas être réécrite via le hook. Le blocage en PreToolUse est la défense principale à cet endroit.
- La détection d'injection est heuristique. Une sortie d'outil notée 5+ sur des signaux pondérés (annulation d'instructions, demande d'identifiants, exfiltration, usurpation de rôle, unicode caché) reçoit un avertissement de contenu non fiable pour le modèle et un événement `quarantine`. Le mode par défaut `hook.injection_mode = "flag"` laisse le contenu inchangé ; l'opt-in `"wrap"` marque en plus les valeurs de chaîne signalées entre des marqueurs de contenu non fiable, forme préservée. Une injection manquée passe sans marque dans tous les modes ; rien ici ne bloque toute injection. Le taux de faux positifs en sessions réelles n'est pas mesuré.
- Les clés `st-` de SUPERTOKEN n'ont pas encore de motif dédié : la forme exacte de la clé n'est pas vérifiée, donc aucune n'est devinée. Un token `st-...` nu dans la sortie passe ; un token dans une affectation d'allure d'identifiant (`SUPERTOKEN_API_KEY=st-...`) est toujours attrapé par la règle générique de secret.
- Les plafonds de budget comptent les tokens mesurés, ou les USD selon votre propre `prices.toml` daté (`budget.session_cap_usd`). Sans ligne de prix utilisable pour un modèle de la session, le plafond en USD n'est pas appliqué et `doctor`/`report` le disent. Aucune table de prix n'est inventée et aucun pourcentage d'économie n'est revendiqué.
- Les cibles de symlink sont résolues pour Read/Edit/Write et pour les commandes lectrices du shell ; un chemin qui n'existe pas encore est jugé lexicalement. Les empreintes de boucle utilisent le JSON canonique des arguments.
- Les payloads de hook de plus de 64 Mio sont retenus derrière un placeholder au lieu de passer sans scan. Les anciennes transcriptions sur disque peuvent encore contenir une sortie d'avant bloodwall ; `doctor` avertit, bloodwall ne réécrit pas l'histoire.

## Configuration

Tout est optionnel. Les défauts sont sûrs. Votre propre `~/.bloodwall/config.toml` peut assouplir ou durcir ; un `.bloodwall.toml` de projet ne peut que durcir, jamais assouplir le refus d'identifiants : un repo cloné pourrait livrer ce fichier, il ne peut donc pas dé-refuser votre `.env`.

| Clé | Défaut | Signification |
|---|---|---|
| `budget.session_cap_tokens` | `0` (aucun plafond) | Plafond de tokens mesurés par session ; au-delà, les appels sont refusés |
| `budget.session_cap_usd` | `0` (aucun plafond) | Plafond en USD par session selon votre `prices.toml`, tarifé par date d'usage ; non appliqué si un usage ne peut pas être tarifé par date |
| `budget.warn_at_percent` | `80` | Avertit une fois à ce pourcentage du plafond |
| `report.tz_offset_hours` | non défini (UTC) | Décalage de la limite de jour du rapport, heures entières `-12..+14` ; le drapeau `--tz` le remplace |
| `loop.max_identical_calls` | `4` | Appels identiques sans résultat changé avant l'arrêt de boucle |
| `hook.fail_closed` | `false` | Bloque les payloads de hook malformés au lieu de les laisser passer |
| `dedup_mode` (sous `[hook]`) | `"off"` | `"on"` stocke les grands blocs rédigés (paragraphes d'au moins 1024 octets) sous `~/.bloodwall/dedup/` et remplace les blocs identiques ultérieurs par des références de hash récupérables via `bloodwall recall <hash>`. Votre configuration uniquement : un `.bloodwall.toml` de projet ne peut ni l'activer ni le désactiver |
| `hook.injection_mode` | `"flag"` | `"flag"` avertit sur une sortie d'allure d'injection, contenu inchangé ; `"wrap"` marque en plus les valeurs signalées ; `"off"` désactive le contrôle. La configuration de projet ne peut que le durcir |
| `state.retention_days` | `30` | Jours d'événements de garde et de journaux de boucle par session conservés ; `0` désactive l'élagage. Votre configuration uniquement |
| `allow_paths` | `[]` | Chemins que vous autorisez explicitement (votre configuration uniquement, jamais celle du projet) |

La rédaction des clés de fournisseur (Tier A) ne peut pas être désactivée ; une ligne de configuration qui essaie est signalée par `doctor` et sans effet. Votre `~/.bloodwall/prices.toml` utilise des montants en micro-USD entiers par 1M de tokens, avec des lignes `[[price]]` datées par `effective_from` ; aucune table de prix n'est livrée avec bloodwall. Une ligne malformée avertit avec un numéro de ligne et est ignorée, jamais mise à zéro en silence.

## Préréglages de configuration

`bloodwall setup --target opencode --preset 9routerx --model <id>` génère la configuration de l'agent. Les préréglages sont à égalité et en opt-in : 9RouterX local (`http://127.0.0.1:20128/v1`), SUPERTOKEN ([supertoken.id](https://supertoken.id)), un autre fournisseur compatible OpenAI, ou manuel. Passez toujours `--target` (`opencode` ou `claude-code`) : c'est ce qui décide la configuration de quel agent est écrite. Les schémas OpenCode V1/V2 sont détectés et fusionnés avec sauvegarde ; les clés d'API ne sont écrites que comme références `{env:...}`. Pour Claude Code, il affiche des lignes d'environnement à exécuter vous-même. Aucun endpoint ne change en silence et il n'y a pas de récupération de liste de modèles dans cette compilation.

Divulgation : maintenu par Muhammad Dian ([@yanstd888](https://github.com/yanstd888)), qui construit aussi 9RouterX et SUPERTOKEN. Ces préréglages siègent à côté des autres options, à égalité avec le préréglage autre fournisseur et le manuel ; bloodwall fonctionne avec n'importe quel fournisseur.

## FAQ

**Comportement réseau.** Il n'y a pas de code réseau dans cette compilation pour appeler la maison, une affirmation plus forte qu'un réglage auquel vous devez faire confiance. Aucun compte, aucune télémétrie.

**Comportement en cas d'échec.** Par défaut, le hook échoue ouvert et l'agent fonctionne normalement ; une garde qui casse votre session se désinstalle, elle est donc conçue pour disparaître en cas d'erreur. Deux exceptions : les payloads de plus de 64 Mio sont retenus au lieu de passer sans scan, et `fail_closed = true` fait bloquer les payloads malformés.

**Assouplir un chemin.** Dans votre propre `~/.bloodwall/config.toml` (`allow_paths`). Un `.bloodwall.toml` de projet ne peut que durcir la politique ; il ne peut pas assouplir le refus d'identifiants. La rédaction Tier A ne peut pas être désactivée.

**Agents pris en charge.** D'abord les hooks de Claude Code, là où le contrat est prouvé en CI (Claude Code 2.1.358 contre un mock local). OpenCode exécute le même moteur via le plugin de `adapters/opencode/`, vérifié contre OpenCode 1.19.6 avec un fournisseur mock local. Codex l'exécute via l'adaptateur command-hook de `adapters/codex/`, vérifié contre codex-cli 0.164.0-alpha.9 avec un fournisseur Responses mock local et un serveur MCP local ; comme Codex n'a pas d'`updatedToolOutput`, la sortie rédigée arrive comme feedback de blocage. Dans les deux adaptateurs, le niveau « demander » bloque au lieu de demander, et aucun n'est encore en CI. Cursor a un prototype dans `adapters/cursor/`, prouvé uniquement contre un mock de la sémantique documentée, pas encore contre une vraie installation. Les autres agents ne sont pas encore pris en charge.

## Contribuer

Si vous tombez sur un faux positif en travail réel, ce rapport compte plus qu'une demande de fonction : apportez un fixture synthétique qui le reproduit, dites quel travail légitime il a interrompu, et ne collez jamais une vraie clé dans une issue pour prouver un point sur la rédaction. Les rapports de sécurité passent par le signalement privé de vulnérabilités de GitHub ; voir [SECURITY.md](SECURITY.md). Il n'y a pas de bug bounty.

Projet indépendant, non affilié à Anomaly. Licence MIT.
