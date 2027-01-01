![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | **🇳🇱 Nederlands**

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall is een beveiligingsfirewall voor agents, voor Claude Code-hooks** —
de firewall tussen je coding-agent en het model. Geschreven in de
[programmeertaal Blood](https://github.com/anomalyco/blood), combineert
het in één lokale binary secret-redactie, een credential guard,
MCP-beveiligingsscan en een tokenkostenguard.

bloodwall is een lokale hook in één binary voor coding-agents. Secrets
in tool-output worden geredigeerd voordat het model ze leest,
credential-bestanden worden geweigerd voordat een tool ze opent,
ontspoorde loops en tokenuitgaven van de sessie krijgen een rem, en
MCP-servers en skills worden gescand en met een hash vastgepind voordat
je ze installeert. Geen account, geen telemetrie, en deze build doet
helemaal geen netwerkaanroepen.

**Eerst Claude Code, OpenCode en Codex via adapters.** Het hookcontract
is bewezen op Claude Code; OpenCode (`adapters/opencode/`) en Codex
(`adapters/codex/`) gebruiken dezelfde engine en zijn elk geverifieerd
tegen hun echte runtime met een lokale mock-provider. Een
Cursor-adapterprototype (`adapters/cursor/`) is alleen mock-geverifieerd,
nog niet tegen een echte Cursor-installatie. Andere agents worden nog
niet ondersteund (zie FAQ).

> Status: **v0.3.5** (2027-01-01). Codex-adapter, omkeerbare dedup
> (opt-in, standaard uit) en shell/scan-verharding, bovenop v0.3.3.
> Gedekt door 190 package-tests.
> **Nieuw in v0.3.5:** outbound secret guard,
> loop-cyclusdetectie, `explain`/`verify`, Blood-manifestscan en de
> zeven sessieguards hieronder.
> `bloodwall version` meldt `0.3.5`.
> Vanuit bron bouwen vereist Blood 0.0.30 en Clang 16+ (Clang 18+ op Linux/macOS arm64 of Apple Clang 17+ op macOS arm64).

| Platform | Verificatie |
|---|---|
| Linux x86_64 | Echte Claude Code 2.1.358 tegen een lokale mock Anthropic-server |
| Linux arm64 | Build, tests en smoke-run groen in CI |
| macOS arm64 | Build, tests en smoke-run groen in CI |
| Windows x86_64 | Build, tests en smoke-run groen in CI (Blood noemt het Windows-target experimenteel upstream) |

Release-binaries zijn die CI-artefacten.

## Installatie

Linux/macOS, één regel. Het script downloadt de release-binary voor je
platform, verifieert die tegen de `SHA256SUMS.txt` van de release (een
mismatch installeert niets) en zet hem in `~/.local/bin/bloodwall`. Lees
het voordat je het naar een shell stuurt; dat advies geldt voor elke
installer, ook deze. Het staat in deze repo als `install.sh`, en de vorm
met vastgepinde versie is `sh install.sh v0.3.5`. Voer de installer
opnieuw uit om te upgraden; hij vervangt de binary ter plaatse en laat
je hooks en configuratie met rust. Voeg `--init` toe als hij ook de
hooks moet samenvoegen en `doctor` moet draaien.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # voegt hooks samen in Claude Code-instellingen, met backup
bloodwall doctor  # controleert of alles is aangesloten (snoeit ook verlopen state)
```

Windows (PowerShell): `install.ps1` in deze repo doet hetzelfde naar
`%LOCALAPPDATA%\Programs\bloodwall`, eerst checksum. Download het, lees
het, dan `.\install.ps1`.

Liever handmatig? Download de binary voor je platform (`linux-x86_64`,
`linux-arm64`, `macos-arm64` of `windows-x86_64.exe`) plus
`SHA256SUMS.txt` van de releasepagina. Verifieer dat ene gedownloade
bestand. Releases vanaf v0.3.1 hebben ook een GitHub
build-provenance-attestatie voor elke binary; controleer met de GitHub
CLI geïnstalleerd waar het bestand is gebouwd voordat je het draait:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Verplaats hem daarna naar je `PATH` onder de gewone naam `bloodwall`
(zodat `init` die stabiele naam in je hookinstellingen vastlegt, niet de
versienaam van de download) en installeer dan de hook.

Linux:

```sh
grep 'bloodwall-v0.3.5-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.5-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.5-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init
bloodwall doctor
```

macOS (zelfde stroom, `shasum` in plaats van `sha256sum`):

```sh
grep 'bloodwall-v0.3.5-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.5-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.5-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows (PowerShell; vergelijk de afgedrukte hash met de regel
`bloodwall-v0.3.5-windows-x86_64.exe` in `SHA256SUMS.txt`, hernoem het
bestand dan naar `bloodwall.exe` in een map op je `PATH`):

```powershell
(Get-FileHash .\bloodwall-v0.3.5-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.5-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
bloodwall init; bloodwall doctor
```

Als `~/.local/bin` (of je Windows-map) nog niet op `PATH` staat, voeg
die eerst toe, of draai `init` met het volledige pad naar de hernoemde
binary. Alle builds gebruiken een generieke CPU-vloer, dus oudere
x86_64- en arm64-machines worden niet buitengesloten door een AVX2- of
Graviton2-eis. Windows behandelt `%USERPROFILE%`-home-resolutie,
credential-paden met backslash en `bloodwall.exe`-hookregels.

`init` is idempotent, laat je andere hooks met rust en weigert
ongeldige JSON-instellingen in plaats van ze te overschrijven.
`bloodwall init --remove` verwijdert alleen de regels van bloodwall.
Vanuit bron: `blood test && BLOOD_CPU=generic blood build -o bloodwall`
(de generieke CPU-vloer die de release-binaries gebruiken; zonder die
kan de build een nieuwere CPU vereisen dan de machine waar je hem naar
kopieert).

## Wat het doet: secret-redactie, credential guard, MCP-scan

**Redactie.** Ruleset v1 dekt AI-providerkeys (Anthropic, OpenAI,
OpenRouter, Groq, Google, Hugging Face, xAI, Replicate, Fireworks),
dev/infra-tokens (GitHub, GitLab, npm, PyPI, AWS, Stripe, Slack,
SendGrid, Twilio, Telegram, Shopify, DigitalOcean, webhook-secrets) en
structurele gevallen: private-keyblokken, JWT's,
connection-string-wachtwoorden, bearer-headers, env-toewijzingen met hoge
entropie. Publishable keys en identifiers zoals `hf_model_name` blijven
onaangeroerd. Op het bevroren synthetische corpus was de recall 35/35
over de tiers met 0 false positives per 10k schone regels; zie
[BENCHMARK.md](BENCHMARK.md) voor wat dat wel en niet bewijst.

**Guard vóór uitvoering.** Lezen van `.env*` (behalve `.env.example`),
`~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` of bekende
tokenopslag wordt geweigerd via zowel de Read-tool als voor de hand
liggende shell-reads. Destructieve commando's vragen eerst: recursief
verwijderen buiten buildmappen, `git reset --hard`,
`git push --force` (niet `--force-with-lease`), recursieve
`chmod 777`, destructieve SQL, een download naar een shell sturen. Een
commando dat bloodwall niet met vertrouwen kan tokeniseren vraagt in
plaats van ongezien te draaien. Dezelfde tool met identieke argumenten
meer dan 4 keer zonder veranderd resultaat wordt gestopt als loop. Een
optioneel budgetplafond in gemeten tokens, of in USD tegen tarieven uit
je eigen gedateerde `prices.toml`, waarschuwt bij 80% en weigert voorbij
je plafond; standaard is geen plafond ingesteld. Een USD-plafond wordt
alleen gehandhaafd wanneer het gebruik van elk model in de sessie op
gebruiksdatum kan worden geprijsd — anders wordt het gemeld als niet
gehandhaafd, nooit geprijsd op giswerk.

**Outbound secret guard (v0.3.5).** Redactie stopt een secret dat
het model bereikt; de outbound-laag stopt de agent die er een
terugplaatst: een letterlijke secret in een bestand schrijven
(Write/Edit/apply_patch) wordt geweigerd, er een via een
netwerkcommando sturen (curl/wget/ssh/rsync en vrienden) wordt
geweigerd, en een secret in WebFetch/MCP-argumenten vraagt eerst.
Env-var-verwijzingen en placeholders gaan door; schrijven naar een
credential-bestand zoals `.env` vraagt nog steeds alleen, omdat dat het
doel van dat bestand is. Loopdetectie vangt ook A-B-A-B-oscillatie, niet
alleen identieke herhalingen. `bloodwall explain -- rm -rf src` drukt de
beslissing, regelsoort en een veiliger alternatief af zonder iets uit te
voeren; `bloodwall verify` draait het ingebouwde guard-corpus (54
aanval- + schone gevallen) door dezelfde beslissingen. Hoe dit zich
verhoudt tot destructive_command_guard, Guardrails AI, caveman en
headroom — inclusief waar zij sterker zijn — staat in
[COMPARISON.md](COMPARISON.md).
- **Meer audits en guards in v0.3.5:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, persistence-write guard (agentgeheugen, instellingen, shell rc, git config), install-guard tegen gehallucineerde pakketten en weigering van expliciete `git add` van credential-bestanden; verify-corpus 54 cases.

**Sessieguards (v0.3.5).** Nadat een sessie zowel private data
leest als injection-gemarkeerde inhoud ontvangt, worden uitgaande
aanroepen (WebFetch, MCP, netwerkcommando's) geweigerd — de
lethal-trifecta-exfiltratievorm. Een vraag over een destructief commando
slaat eerst een begrensde worktree-snapshot op onder
`~/.bloodwall/snapshots/` (diepte 2, <=200 bestanden, <=8 MiB,
credential-namen overgeslagen; een bestandskopie, geen git stash).
`init` installeert ook een UserPromptSubmit-hook die een geplakte
letterlijke secret blokkeert voordat die in een transcript belandt;
alleen soorten (kinds) worden gemeld, de waarde wordt niet vastgelegd.
`blood pkg add` en `blood toolchain install` vragen eerst, omdat Blood
geen centraal register heeft. `bloodwall scan --cap-diff OLD NEW` somt
capabilities op die een manifestupdate toevoegt; `doctor` controleert de
toolchain-pin van het manifest zonder de binary uit te voeren (no-exec:
geen Process-capability). MCP-scan voegt ook toolbeschrijvingen samen om
instructiezinnen te vangen die erover verdeeld zijn (split-payload).

**Scan en rapport.** `bloodwall scan` controleert vóór installatie
MCP-configuraties, `SKILL.md`, `AGENTS.md`, agentinstellingen en
Blood-packages (`package.blood` / `workspace.blood` / `.blood`-bronnen:
ontbrekende `caps` — weggelaten caps staan lokaal alle hosttoegang toe
in Blood — brede Net/Process/Db-caps en Grants, niet-vastgepinde of
branch-vastgepinde Git-deps, `allow_ffi`/`allow_callbacks`,
niet-geauditeerde crypto/TLS-deps, vroege MCP-suite-deps,
niet-vastgepinde toolchain, `std.Unsafe` / FFI in bronnen): ingebedde
secrets (soort en locatie, nooit de waarde), tekst die instructies
overschrijft, credential-verzoeken, waarschijnlijke exfiltratie,
download-naar-shell, verborgen zero-width-instructies, brede
permissies, remote MCP zonder zichtbare auth. Schone items worden met
een hash vastgepind; een later veranderde beschrijving is een hoge
`pin-changed`-bevinding, en `--accept-pins` is de enige manier om die
goed te keuren. Het omleiden van een vastgepinde symlink telt ook. Een
binary bestand dat door een oudere versie is vastgepind vanuit zijn
lossy tekst (vóór exact-byte pins) is ook een `pin-changed`-bevinding,
geen stille upgrade: de exacte bytes zijn nooit goedgekeurd, dus
beoordeel het en draai opnieuw met `--accept-pins` om de pin te
upgraden. `bloodwall report` aggregeert gemeten tokens per model en
cacheklasse uit Claude Code-transcripts plus guard-eventtellingen.
Kosten verschijnen alleen uit een gedateerde prijstabel die jij levert
(`~/.bloodwall/prices.toml`); anders toont het rapport tokens en zegt
dat. Prijzen zijn per gebruiksdatum: het gebruik van elke dag neemt de
laatste rij waarvan `effective_from` op of vóór die dag ligt, dus een
nieuwere rij toevoegen herprijst ouder gebruik nooit tegen het tarief
van vandaag. Gebruik vóór de eerste rij, of zonder tijdstempel, is
kosten-onbekend in plaats van geprijsd tegen de nieuwste rij.
Daggrenzen zijn standaard UTC; `report --tz +7` (of
`report.tz_offset_hours = +7` in configuratie) verplaatst ze naar je
lokale dag, gelabeld in de output; de gebruiksdatum volgt dezelfde
grens.

**Omkeerbare dedup (opt-in, standaard uit).** Zet in je eigen
configuratie (`~/.bloodwall/config.toml`):

```toml
[hook]
dedup_mode = "on"
```

Met dedup ingeschakeld gaat een groot blok in tool-output — een door een
lege regel gescheiden alinea van minstens 1024 bytes — de eerste keer
volledig door en wordt de geredigeerde tekst lokaal op hash opgeslagen
onder `~/.bloodwall/dedup/` (alleen eigenaar). Een later identiek blok,
in dezelfde of een latere output, wordt vervangen door een korte
verwijzing `[bloodwall dedup: repeated block <hash> ...]`, en
`bloodwall recall <hash>` drukt het opgeslagen geredigeerde origineel
exact af. Alleen geredigeerde tekst wordt opgeslagen, dus recall kan
geen secret terugbrengen; gemarkeerde injection-achtige output wordt
nooit gededupliceerd; een project-`.bloodwall.toml` kan het noch in-,
noch uitschakelen. Alleen exacte herhalingen: een blok dat met één teken
is veranderd, een kleine herhaling of een uniek blok bespaart niets en
unieke grote blokken kosten nog steeds opslagschijf. De opslag wordt
niet gesnoeid door `state.retention_days` (een al getoonde verwijzing
moet terughaalbaar blijven); verwijder `~/.bloodwall/dedup/` om hem te
wissen. Gemeten op het synthetische corpus in
`benchmark/dedup_corpus.py` (voor het model zichtbare bytes, geen
tokens; volledige tabel in [BENCHMARK.md](BENCHMARK.md)): herhalingen
waarvan de grote alinea's byte-identiek blijven besparen 65–76%, en één
gemengde sessie van 40 aanroepen bespaarde 45.860 van 161.371 bytes
(28,4%) terwijl 100.920 bytes werd opgeslagen. Het realistische verlies
is de bijna-herhaling — duurjitter in `go test -v` of een log met
tijdstempel op elke regel verandert bytes in elke grote alinea, dus
~99%-identieke output bespaart exact 0 en elke variant wordt nog steeds
opgeslagen, net als elk uniek groot blok. Daarom blijft dedup
**standaard uit**: de besparing concentreert zich in herhalingsrijk
werk, terwijl de schijf- en retentiekosten door iedereen worden
betaald, en echte herhalings-/recallcijfers van sessies zijn nog niet
gemeten. Zet het aan als je dezelfde build, test of read opnieuw draait
met stabiele grote alinea's. Er wordt geen besparingspercentage voor
echte sessies geclaimd.

## Hoe de Claude Code-hookfirewall werkt

bloodwall is een hook, geen proxy. Claude Code roept hem vóór en na elke
tool aan; hij antwoordt met een beslissing of een vervanging in dezelfde
vorm. Standaard faalt hij open (exit 0, geen output) bij alles dat
schoon, misvormd of onbekend is, met twee bewuste uitzonderingen:
payloads boven 64 MiB worden ingehouden in plaats van ongescand door te
gaan, en de opt-in `fail_closed = true`-configuratie laat misvormde
payloads blokkeren in plaats van doorgaan. Blood is pre-alpha en de TLS
en crypto ervan zijn niet geauditeerd, dus bloodwall beëindigt nooit TLS
en houdt nooit je API-keys vast. Gateway-routing hoort bij een lokale
gateway zoals [9RouterX](https://github.com/yanstd888/9routerx);
bloodwall bewaakt wat het model leest en wat hierna mag draaien. State
leeft in `~/.bloodwall/` (configuratie, `events.jsonl` zonder secrets,
`pins.json`); `BLOODWALL_HOME` overschrijft die. Guard-events en
loop-logs per sessie ouder dan `state.retention_days` (standaard 30)
worden automatisch gesnoeid: de hook snoeit hoogstens één keer per dag,
`init` (alleen installatie) en `doctor` snoeien bij elke run en melden
de aantallen. Zet `retention_days = 0` in je eigen configuratie om alles
te bewaren; een project-`.bloodwall.toml` kan retentie in geen van beide
richtingen veranderen, dus een gekloonde repo kan je guard-geschiedenis
noch voor altijd bewaren noch wissen. Snoeien raakt nooit configuratie,
pins, prijzen of Claude Code-transcripts, en alles wat niet gedateerd of
veilig vervangen kan worden (corrupte regels, symlinks, onleesbare
configuratie) blijft bewaard. Guard-eventgeschiedenis in `report` is
daarom begrensd door retentie; tokenhistorie van transcripts niet.

## Eerlijke beperkingen (prompt injection, budget, latentie)

- Output van een mislukte toolaanroep kan niet via de hook worden
  herschreven. PreToolUse-blokkering is daar de belangrijkste verdediging.
- Injectiondetectie is heuristisch. Tool-output die 5+ scoort op
  gewogen signalen (instructie-overschrijving, credential-verzoek,
  exfiltratie, rol-imitatie, verborgen unicode) krijgt een waarschuwing
  over onbetrouwbare inhoud aan het model en een `quarantine`-event. De
  standaard `hook.injection_mode = "flag"` laat de inhoud ongewijzigd.
  Opt-in `"wrap"` markeert de gemarkeerde output extra: elke niet-lege
  stringwaarde wordt tussen
  `[BEGIN UNTRUSTED TOOL OUTPUT bloodwall:<nonce> ...]`- en
  `[END UNTRUSTED TOOL OUTPUT bloodwall:<nonce>]`-markers geplaatst, met
  behoud van de JSON-vorm van `tool_response` (sleutels, waardetypes).
  De nonce wordt deterministisch uit de inhoud afgeleid en geverifieerd
  als afwezig daarin (ruw en JSON-gedecodeerd, hoofdletterongevoelig),
  dus de inhoud kan haar eigen sluitmarker niet bevatten, in gewone of
  `\u`-escaped spelling; als zo'n grens niet kan worden vastgesteld,
  wordt de gemarkeerde output ingehouden achter een placeholder in
  dezelfde vorm in plaats van ongewrapt door te gaan. Bekende structurele
  waarden (`type: "text"`, een gangbare `mimeType`, image/audio
  base64-`data`) blijven letterlijk zodat de harness haar blokken blijft
  herkennen, en objectsleutels worden niet gewrapt. Wrap markeert alleen
  wat de scorer al ving: een gemiste injection gaat in elke modus
  ongemarkeerd door, en niets hier blokkeert elke injection. Gemeten op
  het synthetische corpus in `benchmark/injection_corpus.py`: 24/24
  positieven gemarkeerd en gewrapt met behouden vorm, 0/24 negatieven
  gemarkeerd, en 1/240 false positives in een gezaaide synthetische
  schone sessie, plus 0/36 alinea's van deze README gemarkeerd. Het
  false-positive-cijfer in echte sessies is niet gemeten: 0 in aanmerking
  komende echte sessies op de machine van de maintainer (geauditeerd
  2026-12-29, opnieuw 2026-12-30 over Claude Code/Codex/OpenCode-stores),
  dus het cijfer is null, niet 0. De kit voor verzamelen met toestemming
  (`benchmark/consented_collection_kit.py`, gids:
  `benchmark/COLLECTION_KIT.md`) meet het alleen geaggregeerd op de
  machine van de sessie-eigenaar achter een expliciete toestemmingsgate;
  ongelabelde gemarkeerde outputs zijn FP-kandidaten, alleen als FP
  geteld bij een door de eigenaar als schoon verklaarde run. Een
  project-`.bloodwall.toml` kan de modus aanscherpen (`flag` naar
  `wrap`) maar nooit verzwakken. Schakel uit met
  `hook.injection_mode = "off"` in je eigen configuratie; `doctor` noemt
  dat een verzwakking.
- SUPERTOKEN `st-`-keys hebben nog geen specifiek patroon: de exacte
  keyvorm is niet geverifieerd, dus er wordt geen geraden. Een los
  `st-...`-token in output gaat door; een in een credential-achtige
  toewijzing (`SUPERTOKEN_API_KEY=st-...`) wordt nog steeds gevangen
  door de generic-secret-regel.
- Budgetplafonds tellen gemeten tokens, of USD tegen tarieven uit je
  eigen gedateerde `prices.toml` (`budget.session_cap_usd`). Zonder
  bruikbare prijsrij voor een model in de sessie wordt het USD-plafond
  niet gehandhaafd en zeggen `doctor`/`report` dat. Er wordt geen
  prijstabel verzonnen en geen besparingspercentage geclaimd;
  kosten-delta- en taaksucces-benchmarks zijn nog niet gemeten.
- Symlinkdoelen worden opgelost voor Read/Edit/Write en voor
  shell-leescommando's; een pad dat nog niet bestaat wordt lexicaal
  beoordeeld. Loop-vingerafdrukken gebruiken canonieke argument-JSON,
  dus sleutelvolgorde en opmaakwitruimte resetten de telling niet.
- Grep/WebFetch en andere onbekende toolvormen worden vormbehoudend
  geredigeerd wanneer het antwoord een gewoon object, array of string
  is; image-payloads worden hoe dan ook met rust gelaten.
  `report --days`-grenzen zijn UTC tenzij `--tz` of
  `report.tz_offset_hours` een lokale offset instelt (hele uren).
- Hook-payloads boven 64 MiB worden ingehouden achter een placeholder in
  plaats van ongescand door te gaan; draai opnieuw met kleinere output.
  Cookie-headers worden geredigeerd vanaf het eerste credential-achtige
  paar tot het einde van de header, en paginatiecursors (`page_token` en
  vrienden) worden bewust leesbaar gelaten zodat pagineren blijft werken.
- Oude transcripts op schijf kunnen nog tool-output van vóór bloodwall
  bevatten; `doctor` waarschuwt, bloodwall herschrijft geen geschiedenis.
- Grote output van 256 KiB mat p50 ongeveer 58–73 ms in v0.1.0 en miste
  het p95-doel van 50 ms. De v0.3.0-binary draaide hetzelfde corpus
  opnieuw op p50 16,30 ms / p95 21,05 ms (één run, gedeelde VM —
  gerapporteerd, niet gegarandeerd). Bij 1 MiB meet output in woordvorm
  ongeveer 58 ms mediaan; er wordt geen 1 MiB-doel geclaimd. Cijfers en
  methode in [BENCHMARK.md](BENCHMARK.md). Die cijfers zijn gemeten op de
  v0.3.0-binary. v0.3.2 vertraagde naar p50 31,02 ms (variantdetectie
  draaide altijd); v0.3.3 bracht het terug naar p50 14,02 ms / p95
  24,99 ms bij 256 KiB, en de v0.3.4-binary draaide hetzelfde corpus
  opnieuw op p50 14,99 ms / p95 24,93 ms (één run, gedeelde VM). Alle
  cijfers blijven gepubliceerd in BENCHMARK.md.

## Configuratie

Alles optioneel. Standaardwaarden zijn veilig. Je eigen
`~/.bloodwall/config.toml` mag versoepelen of aanscherpen; een
project-`.bloodwall.toml` kan alleen aanscherpen, nooit de
credential-weigering versoepelen. Een gekloonde repo zou dat bestand
kunnen meeleveren, dus het mag je `.env` niet ont-weigeren.

| Sleutel | Standaard | Betekenis |
|---|---|---|
| `budget.session_cap_tokens` | `0` (geen plafond) | Plafond van gemeten tokens per sessie; daarboven worden aanroepen geweigerd |
| `budget.session_cap_usd` | `0` (geen plafond) | USD-plafond per sessie tegen je `prices.toml`-tarieven, geprijsd per gebruiksdatum; niet gehandhaafd wanneer enig gebruik in de sessie niet op datum kan worden geprijsd |
| `budget.warn_at_percent` | `80` | Waarschuw één keer bij dit percentage van het plafond |
| `report.tz_offset_hours` | niet ingesteld (UTC) | Offset van de daggrens van het rapport, hele uren `-12..+14` (bijv. `+7`); `--tz`-vlag overschrijft |
| `loop.max_identical_calls` | `4` | Identieke toolaanroepen zonder veranderd resultaat vóór de loopstop |
| `hook.fail_closed` | `false` | Blokkeer misvormde hook-payloads in plaats van ze door te laten |
| `dedup_mode` (onder `[hook]`) | `"off"` | `"on"` slaat geredigeerde grote blokken (alinea's van minstens 1024 bytes) op onder `~/.bloodwall/dedup/` en vervangt latere identieke blokken door hash-verwijzingen die terughaalbaar zijn via `bloodwall recall <hash>`; `"off"` (standaard) slaat niets op en vervangt niets. Alleen jouw configuratie: een project-`.bloodwall.toml` kan het noch in-, noch uitschakelen |
| `hook.injection_mode` | `"flag"` | `"flag"` waarschuwt bij injection-achtige tool-output, inhoud ongewijzigd; `"wrap"` markeert gemarkeerde stringwaarden ook tussen markers voor onbetrouwbare inhoud, vorm behouden; `"off"` schakelt de controle uit. Projectconfiguratie kan alleen aanscherpen |
| `state.retention_days` | `30` | Dagen guard-events (`events.jsonl` + geroteerde `.1`) en loop-logs per sessie bewaard; oudere regels worden gesnoeid door de hook (hoogstens één keer per dag), `init` en `doctor`. `0` schakelt snoeien uit (onbegrensde ophoping). Alleen jouw configuratie: een project-`.bloodwall.toml` kan het niet verlengen, verkorten of uitschakelen |
| `allow_paths` | `[]` | Paden die je expliciet toestaat (alleen jouw configuratie, nooit projectconfiguratie) |

Redactie van providerkeys (Tier A) kan niet worden uitgeschakeld; een
configuratieregel die dat probeert wordt door `doctor` gemarkeerd en
heeft geen effect.

Je eigen `~/.bloodwall/prices.toml` (bedragen zijn gehele micro-USD per
1M tokens; kopieer de gedateerde tarieven van je provider, er wordt geen
prijstabel meegeleverd met bloodwall):

```toml
[[price]]
model = "claude-sonnet-4-5"
effective_from = "2026-01-01"   # of de TOML-datum 2026-01-01
source = "https://example.com/pricing"
input_micro_usd_per_1m = 3_000_000
cache_write_5m_micro_usd_per_1m = 3_750_000
cache_write_1h_micro_usd_per_1m = 6_000_000
cache_read_micro_usd_per_1m = 300_000
output_micro_usd_per_1m = 15_000_000
```

Voeg nog een `[[price]]`-rij toe met een latere `effective_from` wanneer
tarieven veranderen; gebruik vóór die datum behoudt de oudere rij. Een
enkele `[price]`-tabel, `price = { ... }` en
`price = [ { ... }, { ... } ]` worden ook geaccepteerd, met gangbare
TOML-syntax (commentaren, letterlijke/meerregelige strings, geciteerde
of gestippelde sleutels, gehele getallen met underscores). Misvormde
rijen, dubbele sleutels/tabellen en verkeerde types (een float- of
stringbedrag, een niet-string model) waarschuwen met een regelnummer en
de rij wordt genegeerd — nooit stil op nul gezet. Een rij zonder
bedragveld laat die tokenklasse kosten-onbekend.

Shell-completions en manpagina:

```sh
bloodwall completions bash > ~/.local/share/bash-completion/completions/bloodwall
bloodwall completions zsh > "${fpath[1]}/_bloodwall"
bloodwall completions fish > ~/.config/fish/completions/bloodwall.fish
bloodwall completions powershell >> $PROFILE
```

Een manpagina staat in de repository op `man/bloodwall.1`; installeer
hem met `install -Dm644 man/bloodwall.1 ~/.local/share/man/man1/bloodwall.1`
en lees hem met `man bloodwall`.

## Setup-presets

`bloodwall setup --target opencode --preset 9routerx --model <id>`
genereert agentconfiguratie. De presets zijn gelijkwaardig en opt-in:
lokale 9RouterX (`http://127.0.0.1:20128/v1`), SUPERTOKEN, een andere
OpenAI-compatibele provider, of handmatig. Geef altijd `--target` mee
(`opencode` of `claude-code`). Dat bepaalt van welke agent de
configuratie wordt geschreven. OpenCode V1/V2-schema's worden gedetecteerd
en samengevoegd met backup; API-keys worden alleen als
`{env:...}`-verwijzingen geschreven. Voor Claude Code drukt het env-regels
af die je zelf uitvoert. Geen endpoint verandert stilzwijgend, en er is
geen ophalen van modellenlijsten in deze build.

Openbaarmaking: onderhouden door Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), die ook 9RouterX en
[SUPERTOKEN](https://supertoken.id) bouwt. Die presets staan naast de
andere opties; bloodwall werkt met elke provider.

## FAQ

**Netwerkgedrag.** Er is geen netwerkcode in deze build om mee naar huis
te bellen, wat een sterkere uitspraak is dan een instelling die je moet
vertrouwen.

**Crashgedrag.** Standaard faalt de hook open en draait de agent
normaal; een guard die je sessie breekt wordt verwijderd, dus hij is
gebouwd om bij een fout te verdwijnen. Twee uitzonderingen: payloads
boven 64 MiB worden ingehouden in plaats van ongescand door te gaan, en
`fail_closed = true` in je configuratie laat misvormde payloads
blokkeren in plaats van doorgaan.

**Een pad versoepelen.** In je eigen `~/.bloodwall/config.toml`
(`allow_paths`). Een project-`.bloodwall.toml` kan beleid alleen
aanscherpen (lagere loop-/budgetlimieten, fail-closed); het kan de
credential-weigering niet versoepelen, omdat een gekloonde repository
dat bestand zou kunnen meeleveren. Redactie van providerkeys (Tier A)
kan niet worden uitgeschakeld; een configuratieregel die dat probeert
wordt door `doctor` als probleem gemarkeerd en heeft geen effect.

**Ondersteunde agents.** Eerst Claude Code-hooks, omdat daar het
hookcontract in CI is bewezen. OpenCode gebruikt dezelfde engine via de
plugin in `adapters/opencode/`, geverifieerd 2026-12-29 tegen OpenCode
1.19.6 met een lokale mock-provider. Codex gebruikt hem via de
command-hook-adapter in `adapters/codex/`, geverifieerd 2026-12-30 tegen
codex-cli 0.164.0-alpha.9 met een lokale mock Responses-provider en een
lokale MCP-server: credential-reads en `apply_patch`-bewerkingen van
credential-bestanden worden geweigerd voordat de tool draait, een
gewone patch landt nog steeds, MCP- en Bash-secret-output bereiken het
model alleen geredigeerd, en geredigeerde output komt aan als
blokkeerfeedback omdat Codex geen `updatedToolOutput` heeft. In beide
adapters blokkeert de ask-tier in plaats van te vragen, en geen van
beide is nog aangesloten op CI — zie de README van elke adapter voor de
exacte limieten. Cursor heeft een gate-0-prototype in
`adapters/cursor/`: de gedocumenteerde hook-API ondersteunt deny vóór
shell/file/MCP-acties en echte output-redactie alleen voor MCP
(`updated_mcp_tool_output`), dus shell/file-bescherming is
deny-plus-flag, bewezen tegen een mock-dispatch van de gedocumenteerde
semantiek, nog niet een echte Cursor-installatie. Andere agents worden
nog niet ondersteund.

## Bijdragen

Als je in echt werk een false positive tegenkomt, telt die melding meer
dan een functieverzoek: breng een synthetische fixture die het
reproduceert, zeg welk legitiem werk het onderbrak, en plak nooit een
echte key in een issue om een punt over redactie te bewijzen.
Beveiligingsmeldingen gaan via GitHub private vulnerability reporting;
zie [SECURITY.md](SECURITY.md). Er is geen bug bounty.

Onafhankelijk project, niet gelieerd aan Anomaly. MIT-licentie.
