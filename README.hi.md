![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | **🇮🇳 हिन्दी** | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall Claude Code hooks के लिए एक agent security firewall है** —
आपके coding agent और model के बीच की firewall। यह
[Blood programming language](https://github.com/anomalyco/blood) में
लिखा है और secret redaction, credential guard, MCP security scanning
और token cost guard को एक ही local binary में जोड़ता है।

Tool output में मौजूद secrets model के पढ़ने से पहले redact हो जाते
हैं, credential files tool के खोलने से पहले deny हो जाती हैं, बेकाबू
loops और session token खर्च पर रोक लगती है, और MCP servers व skills
install करने से पहले scan और hash-pin होते हैं। कोई account नहीं,
कोई telemetry नहीं, और यह build कोई network call नहीं करता।

**Claude Code पहले, OpenCode और Codex adapters के ज़रिए।** Hook
contract Claude Code पर सिद्ध है; OpenCode (`adapters/opencode/`) और
Codex (`adapters/codex/`) वही engine चलाते हैं, हर एक अपने असली
runtime के विरुद्ध local mock provider से सत्यापित है। Cursor adapter
(`adapters/cursor/`) अभी prototype है, केवल mock-verified है, असली
Cursor install के विरुद्ध अभी नहीं। अन्य agents अभी समर्थित नहीं हैं।

> स्थिति: **v0.3.5, रिलीज़ 2027-01-01।** Codex adapter, reversible
> dedup (opt-in, डिफ़ॉल्ट रूप से बंद) और shell/scan hardening,
> v0.3.3 के ऊपर। 190 package tests से कवर। `bloodwall version`
> `0.3.5` बताता है। Source से build करने के लिए Blood 0.0.30 और
> Clang 16+ (Linux/macOS arm64 पर Clang 18+, या macOS arm64 पर Apple Clang 17+) चाहिए।

| Platform | सत्यापन |
|---|---|
| Linux x86_64 | असली Claude Code 2.1.358, local mock Anthropic server के विरुद्ध |
| Linux arm64 | CI में build, test और smoke-run हरे |
| macOS arm64 | CI में build, test और smoke-run हरे |
| Windows x86_64 | CI में build, test और smoke-run हरे (Blood upstream में Windows target को experimental कहता है) |

Release binaries वही CI artifacts हैं।

## Install

Linux/macOS, एक line। Script आपके platform का release binary
download करती है, उसे release के `SHA256SUMS.txt` से सत्यापित करती
है (checksum न मिले तो कुछ install नहीं होता) और
`~/.local/bin/bloodwall` में रखती है। Shell में pipe करने से पहले
उसे पढ़ें; यह सलाह हर installer पर लागू होती है, इस पर भी। Script
इस repo में `install.sh` है, और pinned-version रूप
`sh install.sh v0.3.5` है। Upgrade के लिए installer फिर चलाएँ;
binary जगह पर बदल जाता है और आपके hooks व config अछूते रहते हैं।

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # hooks को Claude Code settings में merge करता है, backup के साथ
bloodwall doctor  # जाँचता है कि सब जुड़ा है (expired state भी साफ़ करता है)
```

Windows (PowerShell): इस repo की `install.ps1` वही काम
`%LOCALAPPDATA%\Programs\bloodwall` में करती है, पहले checksum।
Download करें, पढ़ें, फिर `.\install.ps1` चलाएँ।

हाथ से: release page से अपने platform का binary (`linux-x86_64`,
`linux-arm64`, `macos-arm64` या `windows-x86_64.exe`) और
`SHA256SUMS.txt` download करके अपनी file सत्यापित करें। v0.3.1 से
हर release में हर binary के लिए GitHub build-provenance attestation
भी है; GitHub CLI हो तो चलाने से पहले जाँचें कि file कहाँ बनी थी:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

फिर उसे `PATH` पर साधारण नाम `bloodwall` से रखें (ताकि `init`
hook settings में वही स्थिर नाम दर्ज करे, version वाला download नाम
नहीं), फिर `bloodwall init` और `bloodwall doctor` से hook लगाएँ।

`init` idempotent है, आपके अन्य hooks को नहीं छूता, और invalid
JSON settings को overwrite करने के बजाय मना कर देता है।
`bloodwall init --remove` केवल bloodwall की entries हटाता है।
Source से: `blood test && BLOOD_CPU=generic blood build -o bloodwall`।

## यह क्या करता है: secret redaction, credential guard, MCP scan

**Redaction।** Ruleset v1 में AI-provider keys (Anthropic, OpenAI,
OpenRouter, Groq, Google, Hugging Face, xAI, Replicate, Fireworks),
dev/infra tokens (GitHub, GitLab, npm, PyPI, AWS, Stripe, Slack,
SendGrid, Twilio, Telegram, Shopify, DigitalOcean, webhook secrets)
और structural मामले हैं: private-key blocks, JWTs, connection-string
passwords, bearer headers, high-entropy env assignments। Publishable
keys और `hf_model_name` जैसे identifiers अछूते रहते हैं। Frozen
synthetic corpus पर recall सभी tiers में 35/35 रहा और प्रति 10k साफ़
lines पर 0 false positives; इस दावे की सीमाएँ
[BENCHMARK.md](BENCHMARK.md) में हैं।

**Execution से पहले guard।** `.env*` (`.env.example` छोड़कर),
`~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` या ज्ञात token
stores पढ़ना Read tool और स्पष्ट shell reads दोनों से deny होता है।
विनाशकारी commands पहले पूछते हैं: build directories के बाहर
recursive delete, `git reset --hard`, `git push --force`
(`--force-with-lease` नहीं), recursive `chmod 777`, विनाशकारी SQL,
download को shell में pipe करना। जो command भरोसे से tokenize न हो,
वह बिना दिखे चलने के बजाय पूछता है। एक ही tool समान arguments के
साथ बिना बदले result के 4 से ज़्यादा बार चले तो loop मानकर रोक दिया
जाता है। वैकल्पिक budget cap — मापे गए tokens में, या आपके अपने
dated `prices.toml` की दरों पर USD में — 80% पर चेतावनी देता है और
cap से आगे deny करता है; डिफ़ॉल्ट रूप से कोई cap नहीं है।

**Scan और report।** `bloodwall scan` install से पहले MCP configs,
`SKILL.md`, `AGENTS.md` और agent settings जाँचता है: embedded
secrets (प्रकार और स्थान, कभी value नहीं), instruction-override
text, credential requests, संभावित exfiltration, download-to-shell,
छिपे zero-width instructions, व्यापक permissions, बिना दिखने वाले
auth वाला remote MCP। साफ़ items hash-pin होते हैं; बाद में बदला
description उच्च `pin-changed` finding है, और `--accept-pins` ही
उसे स्वीकार करने का एकमात्र तरीका है। `bloodwall report` Claude
Code transcripts से प्रति model और cache class मापे गए tokens और
guard-event counts जोड़ता है। लागत केवल आपके दिए dated price table
(`~/.bloodwall/prices.toml`) से आती है; वरना report tokens दिखाकर
यही कहता है।

**Reversible dedup (opt-in, डिफ़ॉल्ट रूप से बंद)।** अपने config
(`~/.bloodwall/config.toml`) में `[hook]` के नीचे
`dedup_mode = "on"` रखें। Tool output का बड़ा block — खाली line से
अलग कम से कम 1024 bytes का paragraph — पहली बार पूरा जाता है और
उसका redacted text hash के तहत `~/.bloodwall/dedup/` में local रखा
जाता है। बाद का समान block छोटे hash reference से बदल जाता है, और
`bloodwall recall <hash>` redacted मूल ठीक वैसा ही छापता है। केवल
redacted text रखा जाता है, इसलिए recall कोई secret वापस नहीं ला
सकता; injection-जैसा flagged output कभी dedup नहीं होता; project
की `.bloodwall.toml` इसे न चालू कर सकती है न बंद। बचत स्थिर बड़े
paragraphs वाले दोहराव-भरे काम में केंद्रित है, इसीलिए dedup
डिफ़ॉल्ट रूप से बंद है; असली sessions की बचत का कोई प्रतिशत दावा
नहीं किया जाता (synthetic corpus के आँकड़े
[BENCHMARK.md](BENCHMARK.md) में हैं)।

**v0.3.5 में नया।**

निम्नलिखित सब v0.3.5 binary का हिस्सा हैं:

- Outbound secret guard: file में literal secret लिखना
  (Write/Edit/apply_patch) deny होता है, network command
  (curl/wget/ssh/rsync आदि) से भेजना deny होता है, और WebFetch/MCP
  arguments में secret पहले पूछता है। Env-var references और
  placeholders निकल जाते हैं; `.env` जैसी credential file में
  लिखना फिर भी केवल पूछता है।
- Loop detection अब A-B-A-B oscillation भी पकड़ता है, केवल समान
  दोहराव नहीं।
- `bloodwall explain -- rm -rf src` बिना कुछ चलाए निर्णय, rule का
  प्रकार और सुरक्षित विकल्प छापता है।
- `bloodwall verify` अंतर्निहित guard corpus (54 attack + clean
  cases) उन्हीं निर्णयों से चलाता है।
- Blood package scan audit (`package.blood` / `workspace.blood` /
  `.blood` sources: गायब `caps`, व्यापक Net/Process/Db caps और
  Grants, unpinned या branch-pinned Git deps,
  `allow_ffi`/`allow_callbacks`, unaudited crypto/TLS deps,
  unpinned toolchain, sources में `std.Unsafe`/FFI)।
- `bloodwall scan --cap-diff OLD NEW` manifest update द्वारा जोड़ी
  गई capabilities सूचीबद्ध करता है।
- `blood pkg add` और `blood toolchain install` पहले पूछते हैं,
  क्योंकि Blood का कोई central registry नहीं है।
- `doctor` manifest toolchain pin जाँचता है (binary execute नहीं
  होता)।
- MCP scan tool descriptions को जोड़कर उनमें बँटे instruction
  वाक्यांश भी पकड़ता है (split-payload)।
- Lethal-trifecta: session के private data पढ़ने और
  injection-flagged content पाने के बाद outbound calls (WebFetch,
  MCP, network commands) deny होते हैं।
- विनाशकारी command का ask पहले `~/.bloodwall/snapshots/` में
  सीमित worktree snapshot रखता है (depth 2, अधिकतम 200 files,
  अधिकतम 8 MiB, credential नाम छोड़े जाते हैं; file copy है, git
  stash नहीं)।
- UserPromptSubmit hook चिपकाया गया literal secret transcript में
  जाने से पहले block करता है (केवल secret का प्रकार बताया जाता है,
  कभी value नहीं)।
- **v0.3.5 में और audits/guards:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, persistence-write guard (agent memory, settings, shell rc, git config), hallucinated packages के विरुद्ध new-dependency install guard, और credential file का explicit `git add` deny।

destructive_command_guard, Guardrails AI, caveman और headroom से
तुलना — वे कहाँ मज़बूत हैं समेत — [COMPARISON.md](COMPARISON.md)
में है।

## Claude Code hook firewall कैसे काम करता है

bloodwall एक hook है, proxy नहीं। Claude Code हर tool से पहले और
बाद में इसे बुलाता है; यह निर्णय या उसी आकार के replacement से जवाब
देता है। डिफ़ॉल्ट रूप से यह साफ़, malformed या अज्ञात किसी भी चीज़
पर fail open होता है (exit 0, कोई output नहीं), दो जानबूझकर
अपवादों के साथ: 64 MiB से बड़े payloads बिना scan हुए निकलने के
बजाय रोके जाते हैं, और opt-in `fail_closed = true` config malformed
payloads को निकलने के बजाय block करती है। Blood pre-alpha है और
उसके TLS व crypto unaudited हैं, इसलिए bloodwall कभी TLS समाप्त
नहीं करता और कभी आपकी API keys नहीं रखता। Gateway routing
[9RouterX](https://github.com/yanstd888/9routerx) जैसे local
gateway का काम है; bloodwall यह guard करता है कि model क्या पढ़ता
है और आगे क्या चल सकता है। State `~/.bloodwall/` में रहता है
(config, secrets रहित `events.jsonl`, `pins.json`);
`BLOODWALL_HOME` उसे बदलता है। `state.retention_days` (डिफ़ॉल्ट 30)
से पुराने guard events और प्रति-session loop logs अपने आप साफ़ हो
जाते हैं।

## ईमानदार सीमाएँ (prompt injection, budget, latency)

- असफल tool call का output hook के ज़रिए दोबारा नहीं लिखा जा सकता।
  वहाँ PreToolUse blocking ही मुख्य बचाव है।
- Injection detection heuristic है। डिफ़ॉल्ट
  `hook.injection_mode = "flag"` content को अपरिवर्तित छोड़कर model
  को untrusted-content चेतावनी देता है। Opt-in `"wrap"` flagged
  output को untrusted-content markers के बीच भी रखता है, JSON आकार
  सुरक्षित रहता है। Wrap केवल वही चिह्नित करता है जो scorer पहले ही
  पकड़ चुका हो: छूटा हुआ injection हर mode में बिना चिह्न निकल जाता
  है, और यहाँ कुछ भी हर injection को block नहीं करता। असली
  sessions की false-positive दर अभी मापी नहीं गई है।
- SUPERTOKEN `st-` keys का अभी कोई dedicated pattern नहीं है: key
  का ठीक आकार सत्यापित नहीं है, इसलिए कोई अनुमान नहीं लगाया जाता।
  Output में सादा `st-...` token निकल जाता है; credential-जैसा
  assignment (`SUPERTOKEN_API_KEY=st-...`) में बैठा token फिर भी
  generic-secret rule से पकड़ा जाता है।
- Budget caps मापे गए tokens गिनते हैं, या आपके अपने dated
  `prices.toml` की दरों पर USD (`budget.session_cap_usd`)। Session
  के किसी model के लिए उपयोगी price row न हो तो USD cap लागू नहीं
  होता और `doctor`/`report` यही कहते हैं। कोई price table गढ़ा
  नहीं जाता और बचत का कोई प्रतिशत दावा नहीं किया जाता।
- 64 MiB से बड़े hook payloads बिना scan हुए निकलने के बजाय
  placeholder के पीछे रोके जाते हैं। Disk पर पुराने transcripts में
  bloodwall से पहले का tool output अभी भी हो सकता है; `doctor`
  चेतावनी देता है, bloodwall इतिहास दोबारा नहीं लिखता।
- Latency और अन्य benchmark आँकड़े [BENCHMARK.md](BENCHMARK.md)
  में हैं, लक्ष्य से चूके हुए समेत।

## Configuration

सब वैकल्पिक है। डिफ़ॉल्ट सुरक्षित हैं। आपका अपना
`~/.bloodwall/config.toml` ढील दे या कड़ा कर सकता है; project की
`.bloodwall.toml` केवल कड़ा कर सकती है, credential denial कभी ढीला
नहीं कर सकती। Clone किया repo वह file ला सकता है, इसलिए उसे आपकी
`.env` खोलने का अधिकार नहीं मिलता।

| Key | डिफ़ॉल्ट | अर्थ |
|---|---|---|
| `budget.session_cap_tokens` | `0` (कोई cap नहीं) | प्रति session मापे गए tokens का cap; उससे आगे calls deny |
| `budget.session_cap_usd` | `0` (कोई cap नहीं) | आपके `prices.toml` दरों पर प्रति session USD cap, उपयोग-तिथि के अनुसार मूल्यांकित; session का कोई उपयोग तिथि से मूल्यांकित न हो सके तो लागू नहीं |
| `budget.warn_at_percent` | `80` | cap के इस प्रतिशत पर एक बार चेतावनी |
| `loop.max_identical_calls` | `4` | loop रोकने से पहले बिना बदले result के समान tool calls |
| `hook.fail_closed` | `false` | malformed hook payloads को निकलने के बजाय block करें |
| `dedup_mode` (`[hook]` के नीचे) | `"off"` | `"on"` बड़े redacted blocks (कम से कम 1024 bytes के paragraphs) `~/.bloodwall/dedup/` में रखता है और बाद के समान blocks को hash references से बदलता है जिन्हें `bloodwall recall <hash>` से वापस पाया जा सकता है; केवल आपका config |
| `hook.injection_mode` | `"flag"` | `"flag"` injection-जैसे tool output पर चेतावनी देता है, content अपरिवर्तित; `"wrap"` उसे untrusted-content markers के बीच भी रखता है; `"off"` जाँच बंद करता है। Project config केवल कड़ा कर सकता है |
| `state.retention_days` | `30` | guard events और प्रति-session loop logs कितने दिन रखे जाएँ; `0` सफ़ाई बंद करता है। केवल आपका config |
| `allow_paths` | `[]` | आपके स्पष्ट रूप से अनुमत paths (केवल आपका config, project config कभी नहीं) |

Provider-key (Tier A) redaction बंद नहीं किया जा सकता; कोशिश करने
वाली config line को `doctor` चिह्नित करता है और उसका कोई असर नहीं
होता।

आपके अपने `~/.bloodwall/prices.toml` में आपके provider की dated
दरें होती हैं (राशियाँ प्रति 1M tokens integer micro-USD हैं; कोई
price table bloodwall के साथ नहीं आता)। बाद के `effective_from`
वाली `[[price]]` row पुराने उपयोग का मूल्य नहीं बदलती।

## Setup presets

`bloodwall setup --target opencode --preset 9routerx --model <id>`
agent config बनाता है। Presets बराबर स्तर के और opt-in हैं: local
9RouterX (`http://127.0.0.1:20128/v1`), SUPERTOKEN
([supertoken.id](https://supertoken.id)), कोई अन्य
OpenAI-compatible provider, या manual। हमेशा `--target` दें
(`opencode` या `claude-code`)। OpenCode V1/V2 schemas पहचाने और
backup के साथ merge किए जाते हैं; API keys केवल `{env:...}`
references के रूप में लिखी जाती हैं। Claude Code के लिए यह env
lines छापता है जिन्हें आप स्वयं चलाएँ। कोई endpoint चुपचाप नहीं
बदलता, और इस build में model-list fetching नहीं है।

Disclosure: रखरखाव Muhammad Dian
([@yanstd888](https://github.com/yanstd888)) करते हैं, जो 9RouterX
और [SUPERTOKEN](https://supertoken.id) भी बनाते हैं। वे presets
अन्य विकल्पों के बराबर बैठते हैं; bloodwall किसी भी provider के साथ
काम करता है।

## FAQ

**Network व्यवहार।** इस build में phone home करने के लिए कोई
network code ही नहीं है, जो उस setting से मज़बूत कथन है जिस पर आपको
भरोसा करना पड़े। कोई account नहीं, कोई telemetry नहीं।

**Crash व्यवहार।** डिफ़ॉल्ट रूप से hook fail open होता है और agent
सामान्य रूप से चलता है। दो अपवाद: 64 MiB से बड़े payloads बिना scan
हुए निकलने के बजाय रोके जाते हैं, और आपके config में
`fail_closed = true` malformed payloads को निकलने के बजाय block
करता है।

**Path ढीला करना।** अपने `~/.bloodwall/config.toml` में
(`allow_paths`)। Project की `.bloodwall.toml` केवल policy कड़ी कर
सकती है; वह credential denial ढीला नहीं कर सकती, क्योंकि clone
किया repo वह file ला सकता है। Provider-key (Tier A) redaction बंद
नहीं किया जा सकता।

**समर्थित agents।** Claude Code hooks पहले, असली Claude Code
2.1.358 के विरुद्ध local mock Anthropic server से सत्यापित। OpenCode
`adapters/opencode/` के plugin से वही engine चलाता है, OpenCode
1.19.6 के विरुद्ध local mock provider से सत्यापित। Codex
`adapters/codex/` के command-hook adapter से चलाता है, codex-cli
0.164.0-alpha.9 के विरुद्ध local mock Responses provider और local
MCP server से सत्यापित: credential reads और credential-file
`apply_patch` edits tool चलने से पहले deny होते हैं, साधारण patch
फिर भी लग जाता है, MCP और Bash secret output model तक केवल
redacted पहुँचता है, और redacted output block feedback के रूप में
आता है क्योंकि Codex के पास `updatedToolOutput` नहीं है। दोनों
adapters में ask tier पूछने के बजाय block करता है (ask = block), और
दोनों अभी CI से नहीं जुड़े हैं — ठीक सीमाओं के लिए हर adapter का
README देखें। Cursor के पास `adapters/cursor/` में gate-0 prototype
है, दस्तावेज़ी semantics के mock dispatch के विरुद्ध सिद्ध, असली
Cursor install के विरुद्ध अभी नहीं (mock-only)। अन्य agents अभी
समर्थित नहीं हैं।

## योगदान

असली काम में false positive मिले तो वह report feature request से
ज़्यादा महत्वपूर्ण है: उसे दोहराने वाला synthetic fixture लाएँ,
बताएँ कि कौन-सा वैध काम रुका, और redaction साबित करने के लिए issue
में कभी असली key न चिपकाएँ। Security reports GitHub private
vulnerability reporting से भेजें; [SECURITY.md](SECURITY.md) देखें।
कोई bug bounty नहीं है।

स्वतंत्र project, Anomaly से संबद्ध नहीं। MIT licensed।
