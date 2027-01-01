![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | **🇩🇪 Deutsch** | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall ist eine Agent-Sicherheits-Firewall für Claude-Code-Hooks** — die Firewall zwischen Ihrem Coding-Agenten und dem Modell. Geschrieben in der [Programmiersprache Blood](https://github.com/anomalyco/blood), vereint sie Secret-Redaktion, eine Credential-Guard, MCP-Sicherheitsscans und eine Token-Kostenguard in einem lokalen Binary.

Secrets in Tool-Ausgaben werden redigiert, bevor das Modell sie liest, Credential-Dateien werden verweigert, bevor ein Tool sie öffnet, ausufernde Schleifen und Token-Ausgaben der Sitzung bekommen eine Bremse, und MCP-Server und Skills werden vor der Installation gescannt und per Hash gepinnt. Kein Konto, keine Telemetrie und in diesem Build überhaupt keine Netzwerkaufrufe.

**Claude Code zuerst, OpenCode und Codex über Adapter.** Der Hook-Vertrag ist auf Claude Code bewiesen; OpenCode (`adapters/opencode/`) und Codex (`adapters/codex/`) führen dieselbe Engine aus, jeweils gegen ihre echte Runtime mit einem lokalen Mock-Provider verifiziert. Der Cursor-Adapter (`adapters/cursor/`) ist ein Prototyp, nur per Mock verifiziert, noch nicht gegen eine echte Cursor-Installation. Andere Agenten werden noch nicht unterstützt (siehe FAQ).

> Status: **v0.3.5** (2027-01-01). Codex-Adapter, reversible Deduplizierung (Opt-in, standardmäßig aus) und Shell-/Scan-Härtung, auf v0.3.3 aufbauend. Abgedeckt durch 190 Package-Tests. `bloodwall version` meldet `0.3.5`. Bauen aus dem Quellcode braucht Blood 0.0.30 und Clang 16+ (Clang 18+ unter Linux/macOS arm64 oder Apple Clang 17+ unter macOS arm64).

| Plattform | Verifikation |
|---|---|
| Linux x86_64 | Echtes Claude Code 2.1.358 gegen einen lokalen Mock-Anthropic-Server |
| Linux arm64 | Build, Tests und Smoke-Run grün in CI |
| macOS arm64 | Build, Tests und Smoke-Run grün in CI |
| Windows x86_64 | Build, Tests und Smoke-Run grün in CI (Blood nennt das Windows-Target upstream experimentell) |

Die Release-Binaries sind diese CI-Artefakte. OpenCode 1.19.6 und Codex 0.164.0-alpha.9 wurden gegen ihre echte Runtime mit lokalen Mock-Providern verifiziert; Cursor nur per Mock.

## Installation

Linux/macOS, eine Zeile. Das Skript lädt das Release-Binary für Ihre Plattform, verifiziert es gegen die `SHA256SUMS.txt` des Releases (bei Abweichung installiert es nichts) und legt es in `~/.local/bin/bloodwall`. Lesen Sie es, bevor Sie es in eine Shell pipen; dieser Rat gilt für jeden Installer, auch für diesen. Es liegt in diesem Repo als `install.sh`, und die Form mit gepinnter Version ist `sh install.sh v0.3.5`. Zum Aktualisieren den Installer erneut ausführen; er ersetzt das Binary an Ort und Stelle und lässt Ihre Hooks und Konfiguration in Ruhe. Mit `--init` führt er zusätzlich die Hooks zusammen und lässt `doctor` laufen.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # führt Hooks in die Claude-Code-Einstellungen zusammen, mit Backup
bloodwall doctor  # prüft, ob alles verdrahtet ist (räumt auch abgelaufenen Zustand auf)
```

Windows (PowerShell): `install.ps1` in diesem Repo macht dasselbe nach `%LOCALAPPDATA%\Programs\bloodwall`, Checksumme zuerst. Herunterladen, lesen, dann `.\install.ps1` ausführen.

Lieber von Hand? Laden Sie das Binary für Ihre Plattform (`linux-x86_64`, `linux-arm64`, `macos-arm64` oder `windows-x86_64.exe`) plus `SHA256SUMS.txt` von der Release-Seite und verifizieren Sie die heruntergeladene Datei. Releases ab v0.3.1 tragen außerdem eine GitHub-Build-Provenance-Attestierung für jedes Binary; mit installierter GitHub-CLI prüfen Sie, wo die Datei gebaut wurde, bevor Sie sie ausführen:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Verschieben Sie es danach unter dem schlichten Namen `bloodwall` in Ihren `PATH` (damit `init` diesen stabilen Namen in Ihren Hook-Einstellungen einträgt, nicht den versionierten Download-Dateinamen) und führen Sie `bloodwall init` und `bloodwall doctor` aus. Ist `~/.local/bin` (oder Ihr Windows-Ordner) noch nicht im `PATH`, fügen Sie ihn zuerst hinzu oder führen Sie `init` mit dem vollständigen Pfad zum umbenannten Binary aus. Alle Builds nutzen eine generische CPU-Untergrenze, ohne AVX2- oder Graviton2-Anforderung. `init` ist idempotent, lässt Ihre anderen Hooks in Ruhe und verweigert ungültige JSON-Einstellungen, statt sie zu überschreiben. `bloodwall init --remove` deinstalliert nur die Einträge von bloodwall. Aus dem Quellcode: `blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## Was es tut

**Redaktion.** Ruleset v1 deckt KI-Provider-Keys ab (Anthropic, OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate, Fireworks), Dev-/Infra-Tokens (GitHub, GitLab, npm, PyPI, AWS, Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean, Webhook-Secrets) und strukturelle Fälle: Private-Key-Blöcke, JWTs, Passwörter in Connection-Strings, Bearer-Header, hochentropische Env-Zuweisungen. Publishable Keys und Identifikatoren wie `hf_model_name` bleiben unberührt. Auf dem eingefrorenen synthetischen Korpus lag der Recall bei 35/35 über alle Stufen, mit 0 False Positives pro 10k sauberer Zeilen; siehe [BENCHMARK.md](BENCHMARK.md), was das beweist und was nicht.

**Guard vor der Ausführung.** Das Lesen von `.env*` (außer `.env.example`), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` oder bekannten Token-Stores wird sowohl über das Read-Tool als auch über offensichtliche Shell-Lesezugriffe verweigert. Destruktive Befehle fragen zuerst: rekursives Löschen außerhalb von Build-Verzeichnissen, `git reset --hard`, `git push --force` (nicht `--force-with-lease`), rekursives `chmod 777`, destruktives SQL, ein Download in eine Shell gepiped. Ein Befehl, den bloodwall nicht sicher tokenisieren kann, fragt, statt ungesehen zu laufen. Dasselbe Tool mit identischen Argumenten mehr als 4-mal ohne geändertes Ergebnis wird als Schleife gestoppt. Ein optionales Budgetlimit, in gemessenen Tokens oder in USD zu Sätzen aus Ihrer eigenen datierten `prices.toml`, warnt bei 80 % und verweigert jenseits Ihres Limits; standardmäßig ist kein Limit gesetzt. Ein USD-Limit wird nur durchgesetzt, wenn die Nutzung jedes Modells der Sitzung nach Nutzungsdatum bepreist werden kann; sonst wird es als nicht durchgesetzt gemeldet, nie per Schätzung bepreist.

**Scan und Report.** `bloodwall scan` prüft MCP-Konfigurationen, `SKILL.md`, `AGENTS.md`, Agent-Einstellungen und Blood-Packages (`package.blood` / `workspace.blood` / `.blood`-Quellen) vor der Installation: eingebettete Secrets (Art und Ort, nie der Wert), Instruction-Override-Text, Credential-Anfragen, wahrscheinliche Exfiltration, Download-zu-Shell, versteckte Zero-Width-Anweisungen, breite Berechtigungen, entferntes MCP ohne sichtbare Authentifizierung. Sauberes wird per Hash gepinnt; eine später geänderte Beschreibung ist ein hoher `pin-changed`-Befund, und `--accept-pins` ist der einzige Weg, ihn zu genehmigen. `bloodwall report` aggregiert gemessene Tokens pro Modell und Cache-Klasse aus Claude-Code-Transkripten plus Guard-Event-Zählungen. Kosten erscheinen nur aus einer datierten Preistabelle, die Sie liefern (`~/.bloodwall/prices.toml`); sonst zeigt der Report Tokens und sagt das. Bepreist wird nach Nutzungsdatum: Jeder Tag nimmt die neueste Zeile, deren `effective_from` an oder vor diesem Tag liegt, sodass eine neuere Zeile ältere Nutzung nie neu bepreist.

**Reversible Deduplizierung (Opt-in, standardmäßig aus).** Mit `dedup_mode = "on"` unter `[hook]` in Ihrer `~/.bloodwall/config.toml` passiert ein großer Block in Tool-Ausgabe — ein durch Leerzeilen abgetrennter Absatz von mindestens 1024 Bytes — beim ersten Mal vollständig, und sein redigierter Text wird lokal per Hash unter `~/.bloodwall/dedup/` gespeichert (nur für den Eigentümer). Ein späterer identischer Block wird durch eine kurze Referenz `[bloodwall dedup: repeated block <hash> ...]` ersetzt, und `bloodwall recall <hash>` gibt das gespeicherte redigierte Original exakt aus. Nur redigierter Text wird gespeichert, Recall kann also kein Secret wiederbeleben; als injektionsartig markierte Ausgabe wird nie dedupliziert; eine Projekt-`.bloodwall.toml` kann sie weder ein- noch ausschalten. Nur exakte Wiederholungen: Ein um ein Zeichen geänderter Block, eine kleine Wiederholung oder ein einzigartiger Block spart nichts. Standardmäßig aus, weil sich die Ersparnis auf wiederholungsreiche Arbeit konzentriert und echte Wiederholungs-/Recall-Raten noch ungemessen sind; kein Ersparnis-Prozentsatz für echte Sitzungen wird behauptet.

### Neu in v0.3.5

Die folgenden Funktionen sind Teil von v0.3.5:

- **Outbound-Guard.** Ein literales Secret in eine Datei zu schreiben (Write/Edit/apply_patch) wird verweigert, es über einen Netzwerkbefehl zu senden (curl/wget/ssh/rsync und Verwandte) wird verweigert, und ein Secret in WebFetch-/MCP-Argumenten fragt zuerst. Env-Var-Referenzen und Platzhalter passieren; in eine Credential-Datei wie `.env` zu schreiben fragt weiterhin nur, denn das ist der Zweck der Datei.
- **A-B-A-B-Schleife.** Die Schleifenerkennung fängt auch A-B-A-B-Oszillation, nicht nur identische Wiederholungen.
- **`bloodwall explain`.** `bloodwall explain -- rm -rf src` gibt Entscheidung, Regelart und eine sicherere Alternative aus, ohne etwas auszuführen.
- **`bloodwall verify`.** Lässt den eingebauten Guard-Korpus (54 Angriffs- + saubere Fälle) durch dieselben Entscheidungen laufen.
- **Scan von `package.blood`.** `scan` deckt Blood-Packages ab: fehlende `caps` (ausgelassene Caps erlauben lokal in Blood allen Host-Zugriff), breite Net-/Process-/Db-Caps und Grants, ungepinnte oder branch-gepinnte Git-Abhängigkeiten, `allow_ffi`/`allow_callbacks`, ungeprüfte Crypto-/TLS-Abhängigkeiten, frühe MCP-Suite-Abhängigkeiten, ungepinnte Toolchain, `std.Unsafe`/FFI in Quellen.
- **Sieben weitere Guards:**
  1. `bloodwall scan --cap-diff OLD NEW` listet Fähigkeiten auf, die ein Manifest-Update hinzufügt.
  2. `blood pkg add` und `blood toolchain install` fragen zuerst, da Blood keine zentrale Registry hat.
  3. `doctor` prüft den Toolchain-Pin des Manifests, ohne das Binary auszuführen.
  4. Der MCP-Scan verbindet Tool-Beschreibungen, um über sie verteilte Anweisungsphrasen zu fangen (split-payload).
  5. Lethal-Trifecta (lethal-trifecta): Nach einer Sitzung, die private Daten liest und als Injektion markierten Inhalt erhält, werden ausgehende Aufrufe (WebFetch, MCP, Netzwerkbefehle) verweigert.
  6. Eine Rückfrage zu einem destruktiven Befehl speichert zuerst einen begrenzten Worktree-Snapshot unter `~/.bloodwall/snapshots/` (Tiefe 2, höchstens 200 Dateien, höchstens 8 MiB; Credential-Namen übersprungen; eine Dateikopie, kein Git-Stash).
  7. `init` installiert einen UserPromptSubmit-Hook, der ein eingefügtes literales Secret blockiert, bevor es in einem Transkript landet, nur für bekannte Secret-Arten.
- **Weitere Audits und Guards in v0.3.5:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, Persistence-Write-Guard (Agenten-Memory, Settings, Shell-rc, git config), Install-Guard gegen halluzinierte Pakete und Verweigerung expliziter `git add` von Credential-Dateien.

## Wie es funktioniert

bloodwall ist ein Hook, kein Proxy. Claude Code ruft es vor und nach jedem Tool auf; es antwortet mit einer Entscheidung oder einem Ersatz gleicher Form. Standardmäßig fällt es offen aus (Exit 0, keine Ausgabe) bei allem Sauberen, Fehlerhaften oder Unbekannten, mit zwei bewussten Ausnahmen: Payloads über 64 MiB werden zurückgehalten, statt ungescannt zu passieren, und die Opt-in-Konfiguration `fail_closed = true` lässt fehlerhafte Payloads blockieren statt passieren. Blood ist Pre-Alpha und sein TLS und seine Krypto sind ungeprüft, also terminiert bloodwall nie TLS und hält nie Ihre API-Keys. Gateway-Routing gehört zu einem lokalen Gateway wie [9RouterX](https://github.com/yanstd888/9routerx); bloodwall bewacht, was das Modell liest und was als Nächstes laufen darf. Der Zustand lebt in `~/.bloodwall/` (Konfiguration, `events.jsonl` ohne Secrets, `pins.json`); `BLOODWALL_HOME` überschreibt das. Guard-Events und Schleifen-Logs pro Sitzung, älter als `state.retention_days` (standardmäßig 30), werden automatisch aufgeräumt; eine Projekt-`.bloodwall.toml` kann die Aufbewahrung in keine Richtung ändern.

## Ehrliche Einschränkungen

- Ausgabe eines fehlgeschlagenen Tool-Aufrufs kann über den Hook nicht umgeschrieben werden. PreToolUse-Blockieren ist dort die Hauptabwehr.
- Injektionserkennung ist heuristisch. Tool-Ausgabe mit 5+ Punkten auf gewichteten Signalen (Instruction-Override, Credential-Anfrage, Exfiltration, Rollenimitation, verstecktes Unicode) erhält eine Warnung vor nicht vertrauenswürdigem Inhalt an das Modell und ein `quarantine`-Event. Der Standardmodus `hook.injection_mode = "flag"` lässt den Inhalt unverändert; das Opt-in `"wrap"` markiert zusätzlich markierte String-Werte zwischen Markern für nicht vertrauenswürdigen Inhalt, formbewahrend. Eine verpasste Injektion passiert in jedem Modus unmarkiert; nichts hier blockiert jede Injektion. Die False-Positive-Rate in echten Sitzungen ist ungemessen.
- SUPERTOKEN-`st-`-Keys haben noch kein eigenes Muster: Die exakte Key-Form ist unverifiziert, also wird keine geraten. Ein bloßes `st-...`-Token in Ausgabe passiert; eines in einer credentialartig aussehenden Zuweisung (`SUPERTOKEN_API_KEY=st-...`) wird weiterhin von der generischen Secret-Regel gefangen.
- Budgetlimits zählen gemessene Tokens oder USD zu Sätzen aus Ihrer eigenen datierten `prices.toml` (`budget.session_cap_usd`). Ohne brauchbare Preiszeile für ein Modell der Sitzung wird das USD-Limit nicht durchgesetzt, und `doctor`/`report` sagen das. Keine Preistabelle wird erfunden und kein Ersparnis-Prozentsatz behauptet.
- Symlink-Ziele werden für Read/Edit/Write und für Shell-Lesebefehle aufgelöst; ein noch nicht existierender Pfad wird lexikalisch beurteilt. Schleifen-Fingerabdrücke nutzen kanonisches Argument-JSON.
- Hook-Payloads über 64 MiB werden hinter einem Platzhalter zurückgehalten, statt ungescannt zu passieren. Alte Transkripte auf der Platte können noch Ausgabe von vor bloodwall enthalten; `doctor` warnt, bloodwall schreibt Geschichte nicht um.

## Konfiguration

Alles optional. Die Standards sind sicher. Ihre eigene `~/.bloodwall/config.toml` darf lockern oder verschärfen; eine Projekt-`.bloodwall.toml` kann nur verschärfen, nie die Credential-Verweigerung lockern: Ein geklontes Repo könnte diese Datei mitliefern, sie darf also Ihr `.env` nicht ent-verweigern.

| Schlüssel | Standard | Bedeutung |
|---|---|---|
| `budget.session_cap_tokens` | `0` (kein Limit) | Limit gemessener Tokens pro Sitzung; darüber werden Aufrufe verweigert |
| `budget.session_cap_usd` | `0` (kein Limit) | USD-Limit pro Sitzung zu Ihren `prices.toml`-Sätzen, bepreist nach Nutzungsdatum; nicht durchgesetzt, wenn eine Nutzung nicht nach Datum bepreist werden kann |
| `budget.warn_at_percent` | `80` | Einmal bei diesem Prozentsatz des Limits warnen |
| `report.tz_offset_hours` | nicht gesetzt (UTC) | Versatz der Report-Tagesgrenze, ganze Stunden `-12..+14`; die `--tz`-Flag überschreibt ihn |
| `loop.max_identical_calls` | `4` | Identische Aufrufe ohne geändertes Ergebnis vor dem Schleifenstopp |
| `hook.fail_closed` | `false` | Fehlerhafte Hook-Payloads blockieren statt passieren lassen |
| `dedup_mode` (unter `[hook]`) | `"off"` | `"on"` speichert große redigierte Blöcke (Absätze von mindestens 1024 Bytes) unter `~/.bloodwall/dedup/` und ersetzt spätere identische Blöcke durch Hash-Referenzen, abrufbar per `bloodwall recall <hash>`. Nur Ihre Konfiguration: Eine Projekt-`.bloodwall.toml` kann es weder ein- noch ausschalten |
| `hook.injection_mode` | `"flag"` | `"flag"` warnt bei injektionsartig aussehender Ausgabe, Inhalt unverändert; `"wrap"` markiert zusätzlich markierte Werte; `"off"` schaltet die Prüfung aus. Projektkonfiguration kann ihn nur verschärfen |
| `state.retention_days` | `30` | Tage aufbewahrter Guard-Events und Schleifen-Logs pro Sitzung; `0` schaltet das Aufräumen aus. Nur Ihre Konfiguration |
| `allow_paths` | `[]` | Pfade, die Sie ausdrücklich erlauben (nur Ihre Konfiguration, nie die des Projekts) |

Provider-Key-Redaktion (Tier A) kann nicht ausgeschaltet werden; eine Konfigurationszeile, die es versucht, wird von `doctor` markiert und hat keine Wirkung. Ihre `~/.bloodwall/prices.toml` nutzt ganzzahlige Mikro-USD-Beträge pro 1M Tokens, mit per `effective_from` datierten `[[price]]`-Zeilen; keine Preistabelle wird mit bloodwall ausgeliefert. Eine fehlerhafte Zeile warnt mit Zeilennummer und wird ignoriert, nie still auf null gesetzt.

## Setup-Presets

`bloodwall setup --target opencode --preset 9routerx --model <id>` erzeugt Agent-Konfiguration. Die Presets stehen gleichberechtigt nebeneinander und sind Opt-in: 9RouterX lokal (`http://127.0.0.1:20128/v1`), SUPERTOKEN ([supertoken.id](https://supertoken.id)), ein anderer OpenAI-kompatibler Provider oder manuell. Geben Sie immer `--target` an (`opencode` oder `claude-code`): Das entscheidet, wessen Konfiguration geschrieben wird. OpenCode-V1-/V2-Schemata werden erkannt und mit Backup zusammengeführt; API-Keys werden nur als `{env:...}`-Referenzen geschrieben. Für Claude Code gibt es Env-Zeilen aus, die Sie selbst ausführen. Kein Endpoint ändert sich still, und in diesem Build gibt es kein Abrufen von Modelllisten.

Offenlegung: Gepflegt von Muhammad Dian ([@yanstd888](https://github.com/yanstd888)), der auch 9RouterX und SUPERTOKEN baut. Diese Presets stehen neben den anderen Optionen, gleichberechtigt mit dem Anderen-Provider- und dem manuellen Preset; bloodwall funktioniert mit jedem Provider.

## FAQ

**Netzwerkverhalten.** In diesem Build gibt es keinen Netzwerkcode, mit dem nach Hause telefoniert werden könnte — eine stärkere Aussage als eine Einstellung, der Sie vertrauen müssen. Kein Konto, keine Telemetrie.

**Verhalten bei Fehlern.** Standardmäßig fällt der Hook offen aus und der Agent läuft normal; eine Guard, die Ihre Sitzung bricht, wird deinstalliert, also ist sie gebaut, um bei Fehlern zu verschwinden. Zwei Ausnahmen: Payloads über 64 MiB werden zurückgehalten statt ungescannt zu passieren, und `fail_closed = true` lässt fehlerhafte Payloads blockieren.

**Einen Pfad lockern.** In Ihrer eigenen `~/.bloodwall/config.toml` (`allow_paths`). Eine Projekt-`.bloodwall.toml` kann die Policy nur verschärfen; sie kann die Credential-Verweigerung nicht lockern. Tier-A-Redaktion kann nicht ausgeschaltet werden.

**Unterstützte Agenten.** Zuerst Claude-Code-Hooks, wo der Vertrag in CI bewiesen ist (Claude Code 2.1.358 gegen einen lokalen Mock). OpenCode führt dieselbe Engine über das Plugin in `adapters/opencode/` aus, verifiziert gegen OpenCode 1.19.6 mit einem lokalen Mock-Provider. Codex führt sie über den Command-Hook-Adapter in `adapters/codex/` aus, verifiziert gegen codex-cli 0.164.0-alpha.9 mit einem lokalen Mock-Responses-Provider und einem lokalen MCP-Server; da Codex kein `updatedToolOutput` hat, kommt redigierte Ausgabe als Block-Feedback an. In beiden Adaptern blockiert die Frage-Stufe statt zu fragen, und keiner ist noch in CI verdrahtet. Cursor hat einen Prototyp in `adapters/cursor/`, nur gegen einen Mock der dokumentierten Semantik bewiesen, noch nicht gegen eine echte Installation. Andere Agenten werden noch nicht unterstützt.

## Mitwirken

Wenn Sie in echter Arbeit auf ein False Positive stoßen, zählt dieser Bericht mehr als ein Feature-Wunsch: Bringen Sie ein synthetisches Fixture mit, das es reproduziert, sagen Sie, welche legitime Arbeit es unterbrochen hat, und fügen Sie nie einen echten Key in ein Issue ein, um einen Punkt über Redaktion zu beweisen. Sicherheitsberichte gehen über GitHubs private Schwachstellenmeldung; siehe [SECURITY.md](SECURITY.md). Es gibt kein Bug-Bounty.

Unabhängiges Projekt, nicht mit Anomaly verbunden. MIT-lizenziert.
