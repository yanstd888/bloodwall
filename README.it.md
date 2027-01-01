![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | **🇮🇹 Italiano** | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall è un firewall di sicurezza per agent, per gli hook di
Claude Code** — il firewall tra il tuo coding agent e il modello. Scritto
nel [linguaggio di programmazione Blood](https://github.com/anomalyco/blood),
combina redazione dei secret, credential guard, scansione di sicurezza
MCP e guard dei costi in token in un unico binario locale.

bloodwall è un hook locale, un singolo binario, per coding agent. I
secret nell'output dei tool vengono redatti prima che il modello li
legga, i file di credenziali vengono negati prima che un tool li apra,
loop fuori controllo e spesa in token della sessione ricevono un freno,
e server MCP e skill vengono scansionati e pinnati con hash prima
dell'installazione. Nessun account, nessuna telemetria, e questa build
non fa alcuna chiamata di rete.

**Prima Claude Code, OpenCode e Codex tramite adapter.** Il contratto
hook è provato su Claude Code; OpenCode (`adapters/opencode/`) e Codex
(`adapters/codex/`) eseguono lo stesso motore, ciascuno verificato contro
il suo runtime reale con un mock provider locale. Un prototipo di adapter
Cursor (`adapters/cursor/`) è verificato solo con mock, non ancora contro
un'installazione Cursor reale. Altri agent non sono ancora supportati
(vedi FAQ).

> Stato: **v0.3.5** (2027-01-01). Adapter Codex, dedup reversibile
> (opt-in, disattivata per impostazione predefinita) e hardening di
> shell/scan, sopra v0.3.3. Coperto da 190 test di pacchetto.
> `bloodwall version` riporta `0.3.5`.
> Compilare dai sorgenti richiede Blood 0.0.30 e Clang 16+ (Clang 18+ su Linux/macOS arm64 o Apple Clang 17+ su macOS arm64).

| Piattaforma | Verifica |
|---|---|
| Linux x86_64 | Claude Code 2.1.358 reale contro un mock server Anthropic locale |
| Linux arm64 | Build, test e smoke-run verdi in CI |
| macOS arm64 | Build, test e smoke-run verdi in CI |
| Windows x86_64 | Build, test e smoke-run verdi in CI (Blood chiama il target Windows sperimentale a monte) |

OpenCode 1.19.6 e codex-cli 0.164.0-alpha.9 sono verificati con mock
provider locali; Cursor solo con mock. I binari di release sono quegli
artefatti CI.

## Installazione

Linux/macOS, una riga. Lo script scarica il binario di release per la tua
piattaforma, ne verifica il checksum contro `SHA256SUMS.txt` della
release (una mancata corrispondenza non installa nulla) e lo mette in
`~/.local/bin/bloodwall`. Leggilo prima di passarlo a una shell; quel
consiglio vale per ogni installer, questo incluso. Vive in questo repo
come `install.sh`, e la forma con versione pinnata è
`sh install.sh v0.3.5`. Per aggiornare, riesegui l'installer; sostituisce
il binario sul posto e lascia stare hook e config. Aggiungi `--init` se
vuoi anche che unisca gli hook ed esegua `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # check everything is wired up (also prunes expired state)
```

Windows (PowerShell): `install.ps1` in questo repo fa lo stesso in
`%LOCALAPPDATA%\Programs\bloodwall`, checksum prima. Scaricalo, leggilo,
poi `.\install.ps1`.

Preferisci farlo a mano? Scarica il binario per la tua piattaforma
(`linux-x86_64`, `linux-arm64`, `macos-arm64` o `windows-x86_64.exe`)
più `SHA256SUMS.txt` dalla pagina della release, e verifica il checksum
del file scaricato. Dalla v0.3.1 le release portano anche
un'attestazione GitHub di build-provenance per ogni binario; con la CLI
di GitHub installata, controlla dove il file è stato compilato prima di
eseguirlo:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Poi spostalo sul `PATH` con il nome semplice `bloodwall` (così `init`
registra quel nome stabile nelle impostazioni hook, non il nome del file
scaricato con versione), poi installa l'hook. `init` è idempotente,
lascia stare gli altri hook e rifiuta impostazioni JSON non valide invece
di sovrascriverle. `bloodwall init --remove` disinstalla solo le voci di
bloodwall. Dai sorgenti:
`blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## Cosa fa: redazione dei secret, credential guard, scansione MCP

**Redazione.** Il ruleset v1 copre chiavi di provider AI (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), token dev/infra (GitHub, GitLab, npm, PyPI, AWS, Stripe,
Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean, webhook
secret) e casi strutturali: blocchi di chiave privata, JWT, password in
connection-string, header bearer, assegnazioni env ad alta entropia.
Chiavi pubblicabili e identificatori come `hf_model_name` restano
intatti. Sul corpus sintetico congelato, il recall è stato 35/35 tra i
tier con 0 falsi positivi per 10k righe pulite; vedi
[BENCHMARK.md](BENCHMARK.md) per cosa questo prova e non prova.

**Guard prima dell'esecuzione.** Leggere `.env*` (tranne
`.env.example`), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` o
archivi di token noti viene negato sia tramite il tool Read sia tramite
letture shell evidenti. I comandi distruttivi chiedono prima: cancellazione
ricorsiva fuori dalle directory di build, `git reset --hard`,
`git push --force` (non `--force-with-lease`), `chmod 777` ricorsivo,
SQL distruttivo, passare un download a una shell. Un comando che
bloodwall non può tokenizzare con fiducia chiede invece di eseguire senza
essere visto. Lo stesso tool con argomenti identici più di 4 volte senza
un risultato cambiato viene fermato come loop. Un limite di budget
opzionale in token misurati, o in USD alle tariffe del tuo
`prices.toml` datato, avvisa all'80% e nega oltre il limite; nessun
limite è impostato per impostazione predefinita.

**Dedup reversibile (opt-in, disattivata per impostazione predefinita).**
Nella tua config (`~/.bloodwall/config.toml`), imposta
`dedup_mode = "on"` sotto `[hook]`. Un blocco grande nell'output di un
tool — un paragrafo separato da righe vuote di almeno 1024 byte — passa
per intero la prima volta e il suo testo redatto viene archiviato
localmente per hash sotto `~/.bloodwall/dedup/` (solo proprietario). Un
blocco identico successivo viene sostituito da un riferimento
`[bloodwall dedup: repeated block <hash> ...]`, e
`bloodwall recall <hash>` stampa esattamente l'originale redatto
archiviato. Viene archiviato solo testo redatto, quindi recall non può
resuscitare un secret; l'output segnalato come simile a injection non
viene mai deduplicato; un `.bloodwall.toml` di progetto non può né
abilitarla né disabilitarla. Solo ripetizioni esatte fanno risparmiare.

**Novità in v0.3.5.**

Quanto segue fa parte del binario v0.3.5:

- **Guard dei secret in uscita (outbound).** Scrivere un secret letterale
  in un file (Write/Edit/apply_patch) viene negato, inviarlo tramite un
  comando di rete (curl/wget/ssh/rsync e simili) viene negato, e un
  secret negli argomenti WebFetch/MCP chiede prima. Riferimenti a
  variabili d'ambiente e placeholder passano; scrivere in un file di
  credenziali come `.env` chiede comunque soltanto. Il rilevamento dei
  loop cattura anche l'oscillazione A-B-A-B, non solo ripetizioni
  identiche.
- `bloodwall explain -- rm -rf src` stampa la decisione, il tipo di
  regola e un'alternativa più sicura senza eseguire nulla;
  `bloodwall verify` esegue il corpus guard integrato (54 casi di attacco
  + puliti) attraverso le stesse decisioni.
- **Scan** controlla anche i pacchetti Blood (`package.blood` /
  `workspace.blood` / sorgenti `.blood`: `caps` mancanti — caps omesse
  consentono tutto l'accesso host localmente in Blood — caps
  Net/Process/Db ampie e Grants, dipendenze Git non pinnate o pinnate a
  branch, `allow_ffi`/`allow_callbacks`, dipendenze crypto/TLS non
  verificate, dipendenze MCP-suite precoci, toolchain non pinnata,
  `std.Unsafe` / FFI nei sorgenti).
- **Sette approfondimenti guard:** `bloodwall scan --cap-diff OLD NEW`
  elenca le capability che un aggiornamento di manifest aggiunge;
  `blood pkg add` e `blood toolchain install` chiedono prima (Blood non
  ha un registry centrale); `doctor` controlla il pin della toolchain
  del manifest (il binario non viene eseguito: no-exec); la scansione MCP
  unisce le descrizioni dei tool per catturare frasi di istruzione divise
  tra loro (split-payload); dopo che una sessione ha sia letto dati
  privati sia ricevuto contenuto segnalato come injection, le chiamate in
  uscita vengono negate (la forma di esfiltrazione lethal-trifecta); una
  richiesta su comando distruttivo salva prima uno snapshot limitato del
  worktree sotto `~/.bloodwall/snapshots/` (profondità 2, <=200 file,
  <=8 MiB, nomi di credenziali saltati; una copia di file, non un git
  stash); `init` installa un hook UserPromptSubmit che blocca un secret
  letterale incollato prima che finisca in una trascrizione (solo i
  tipi, mai il valore).
- **Altri audit e guard in v0.3.5:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, guard di scrittura persistente (memoria dell'agente, impostazioni, shell rc, git config), guard di installazione contro pacchetti allucinati e rifiuto del `git add` esplicito di file di credenziali.

**Scansione e report.** `bloodwall scan` controlla config MCP,
`SKILL.md`, `AGENTS.md`, impostazioni dell'agent e pacchetti Blood prima
dell'installazione: secret incorporati (tipo e posizione, mai il valore),
testo di override delle istruzioni, richieste di credenziali, probabile
esfiltrazione, download-to-shell, istruzioni nascoste a larghezza zero,
permessi ampi, MCP remoto senza auth visibile. Gli elementi puliti
vengono pinnati con hash; una descrizione cambiata in seguito è un
riscontro `pin-changed` alto, e `--accept-pins` è l'unico modo per
approvarla. `bloodwall report` aggrega token misurati per modello e
classe di cache dalle trascrizioni Claude Code più i conteggi di
guard-event. Il costo appare solo da una tabella prezzi datata che
fornisci tu (`~/.bloodwall/prices.toml`); altrimenti il report mostra i
token e lo dice. Il pricing è per data di utilizzo.

## Come funziona il firewall hook di Claude Code

bloodwall è un hook, non un proxy. Claude Code lo chiama prima e dopo
ogni tool; risponde con una decisione o una sostituzione della stessa
forma. Per impostazione predefinita fa fail open (exit 0, nessun output)
su tutto ciò che è pulito, malformato o sconosciuto, con due eccezioni
deliberate: payload sopra 64 MiB vengono trattenuti invece di passare
senza scansione, e la config opt-in `fail_closed = true` fa bloccare i
payload malformati invece di farli passare. Blood è pre-alpha e i suoi
TLS e crypto non sono verificati, quindi bloodwall non termina mai TLS e
non detiene mai le tue chiavi API. L'instradamento gateway appartiene a
un gateway locale come [9RouterX](https://github.com/yanstd888/9routerx);
bloodwall protegge ciò che il modello legge e ciò che può eseguire dopo.
Lo stato vive in `~/.bloodwall/` (config, `events.jsonl` senza secret,
`pins.json`); `BLOODWALL_HOME` lo sovrascrive.

## Limiti onesti (prompt injection, budget, latenza)

- L'output di una chiamata tool fallita non può essere riscritto tramite
  l'hook. Il blocco PreToolUse è la difesa principale lì.
- Il rilevamento injection è euristico. L'output di tool con punteggio
  5+ su segnali pesati riceve un avviso di contenuto non fidato al
  modello e un evento `quarantine`. Il predefinito
  `hook.injection_mode = "flag"` lascia il contenuto invariato; l'opt-in
  `"wrap"` mette anche in evidenza l'output segnalato. Un'injection
  mancata passa senza marchio in ogni modalità; nulla qui blocca ogni
  injection.
- Le chiavi `st-` di SUPERTOKEN non hanno ancora un pattern dedicato: la
  forma esatta della chiave non è verificata, quindi nessuna viene
  indovinata. Un token `st-...` nudo nell'output passa; uno in
  un'assegnazione dall'aspetto di credenziale
  (`SUPERTOKEN_API_KEY=st-...`) viene comunque catturato dalla regola
  generic-secret.
- I limiti di budget contano token misurati, o USD alle tariffe del tuo
  `prices.toml` datato (`budget.session_cap_usd`). Senza una riga di
  prezzo utilizzabile per un modello nella sessione, il limite USD non
  viene applicato e `doctor`/`report` lo dicono. Nessuna tabella prezzi
  viene inventata e nessuna percentuale di risparmio viene dichiarata.
- I payload hook sopra 64 MiB vengono trattenuti dietro un placeholder
  invece di passare senza scansione. Vecchie trascrizioni su disco
  possono ancora contenere output di tool pre-bloodwall; `doctor` avvisa,
  bloodwall non riscrive la storia.

## Configurazione

Tutto opzionale. I predefiniti sono sicuri. Il tuo
`~/.bloodwall/config.toml` può allentare o stringere; un
`.bloodwall.toml` di progetto può solo stringere, mai allentare il
diniego delle credenziali. Un repo clonato potrebbe includere quel file,
quindi non può annullare il diniego del tuo `.env`.

| Chiave | Predefinito | Significato |
|---|---|---|
| `budget.session_cap_tokens` | `0` (nessun limite) | Limite di token misurati per sessione; oltre, le chiamate vengono negate |
| `budget.session_cap_usd` | `0` (nessun limite) | Limite USD per sessione alle tariffe del tuo `prices.toml`, con prezzo per data di utilizzo; non applicato quando qualsiasi utilizzo nella sessione non può essere prezzato per data |
| `budget.warn_at_percent` | `80` | Avvisa una volta a questa percentuale del limite |
| `loop.max_identical_calls` | `4` | Chiamate tool identiche senza risultato cambiato prima dello stop del loop |
| `hook.fail_closed` | `false` | Blocca payload hook malformati invece di farli passare |
| `dedup_mode` (sotto `[hook]`) | `"off"` | `"on"` archivia blocchi grandi redatti (paragrafi di almeno 1024 byte) e sostituisce blocchi identici successivi con riferimenti hash richiamabili via `bloodwall recall <hash>`; solo la tua config |
| `hook.injection_mode` | `"flag"` | `"flag"` avvisa su output simile a injection; `"wrap"` lo contrassegna anche; `"off"` disabilita il controllo. La config di progetto può solo stringere |
| `state.retention_days` | `30` | Giorni di guard event e log loop di sessione conservati; `0` disabilita la potatura. Solo la tua config |
| `allow_paths` | `[]` | Percorsi che consenti esplicitamente (solo la tua config, mai quella di progetto) |

La redazione delle chiavi provider (Tier A) non può essere disattivata;
una riga di config che ci prova viene segnalata da `doctor` e non ha
effetto. Il tuo `~/.bloodwall/prices.toml`: gli importi sono micro-USD
interi per 1M token; copia le tariffe datate del tuo provider, nessuna
tabella prezzi viene fornita con bloodwall.

## Preset di configurazione

`bloodwall setup --target opencode --preset 9routerx --model <id>`
genera la config dell'agent. I preset sono alla pari e opt-in: 9RouterX
locale (`http://127.0.0.1:20128/v1`), SUPERTOKEN, un altro provider
compatibile OpenAI, o manuale. Passa sempre `--target` (`opencode` o
`claude-code`); è ciò che decide la config di quale agent viene scritta.
Gli schemi OpenCode V1/V2 vengono rilevati e uniti con backup; le chiavi
API vengono scritte solo come riferimenti `{env:...}`. Per Claude Code
stampa righe env da eseguire tu stesso. Nessun endpoint cambia in
silenzio, e in questa build non c'è recupero di liste di modelli.

Divulgazione: mantenuto da Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), che sviluppa anche 9RouterX
e [SUPERTOKEN](https://supertoken.id). Quei preset stanno accanto alle
altre opzioni; bloodwall funziona con qualsiasi provider.

## FAQ

**Comportamento di rete.** In questa build non c'è codice di rete con cui
chiamare casa, che è un'affermazione più forte di un'impostazione di cui
devi fidarti.

**Comportamento in caso di crash.** Per impostazione predefinita l'hook
fa fail open e l'agent gira normalmente. Due eccezioni: payload sopra
64 MiB vengono trattenuti invece di passare senza scansione, e impostare
`fail_closed = true` nella config fa bloccare i payload malformati
invece di farli passare.

**Allentare un percorso.** Nel tuo `~/.bloodwall/config.toml`
(`allow_paths`). Un `.bloodwall.toml` di progetto può solo stringere la
policy; non può allentare il diniego delle credenziali, perché un repo
clonato potrebbe includere quel file.

**Agent supportati.** Prima gli hook Claude Code, perché è lì che il
contratto hook è provato in CI. OpenCode esegue lo stesso motore tramite
il plugin in `adapters/opencode/`, verificato il 2026-12-29 contro
OpenCode 1.19.6 con un mock provider locale. Codex lo esegue tramite
l'adapter command-hook in `adapters/codex/`, verificato il 2026-12-30
contro codex-cli 0.164.0-alpha.9 con un mock provider Responses locale e
un server MCP locale. Cursor ha un prototipo gate-0 in
`adapters/cursor/`; provato contro un mock dispatch della semantica hook
documentata, non ancora un'installazione Cursor reale. Altri agent non
sono ancora supportati.

## Contribuire

Se incontri un falso positivo nel lavoro reale, quel report conta più di
una richiesta di funzionalità: porta una fixture sintetica che lo
riproduce, dì quale lavoro legittimo ha interrotto, e non incollare mai
una chiave reale in una issue per provare un punto sulla redazione. I
report di sicurezza passano dal private vulnerability reporting di
GitHub; vedi [SECURITY.md](SECURITY.md). Non c'è bug bounty.

Progetto indipendente, non affiliato ad Anomaly. Licenza MIT.
