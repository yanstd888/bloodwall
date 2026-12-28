![bloodwall](assets/banner.png)

[English](README.md) | [Bahasa Indonesia](README.id.md) | **हिन्दी** | [简体中文](README.zh-CN.md) | [Português](README.pt-BR.md) | [日本語](README.ja.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall Claude Code hooks के लिए एक agent security firewall है** —
आपके coding agent और model के बीच की firewall। यह
[Blood programming language](https://github.com/anomalyco/blood) में लिखा गया है,
और secret redaction, credential guard, MCP security
scanning तथा token cost guard को एक ही local binary में जोड़ता है।

bloodwall coding agents के लिए एक local, single-binary hook है। Tool
output में मौजूद secrets model के पढ़ने से पहले redact कर दिए जाते हैं,
credential files को tool के खोलने से पहले ही deny कर दिया जाता है,
बेकाबू loops और session token खर्च पर brake लगता है, और MCP servers
तथा skills को install करने से पहले scan करके hash-pin किया जाता है।
कोई account नहीं, कोई telemetry नहीं, और यह build बिल्कुल कोई
network call नहीं करता।

> Status: **v0.3.1, चार platforms.** एक छोटा release:
> verified install scripts, release provenance
> attestation, एक demo GIF, और CI में हर हफ़्ते चलने वाला
> Claude Code harness, v0.3.0 में shipped पाँच re-audit
> repetitions के ऊपर (reports `REAUDIT-1.md`
> से `REAUDIT-5.md`)। `bloodwall version` रिपोर्ट करता है
> `0.3.1`। Linux x86_64 असली Claude Code 2.1.358 के विरुद्ध
> एक local mock Anthropic server के साथ verified है।
> Linux arm64, macOS arm64, और Windows x86_64 CI में
> build, test, और smoke-run green हैं, और release binaries
> वही CI artifacts हैं। Blood Windows target को upstream
> experimental कहता है। Source से build करने के लिए Blood
> 0.0.25 और Clang 16+ चाहिए।

## विषय-सूची

- [इसे काम करते देखें](#see-it-work)
- [स्थापना](#install)
- [यह क्या करता है](#what-it-does-secret-redaction-credential-guard-mcp-scan)
- [यह कैसे काम करता है](#how-the-claude-code-hook-firewall-works)
- [ईमानदार सीमाएँ](#honest-limitations-prompt-injection-budget-latency)
- [Setup presets](#setup-presets)
- [FAQ](#faq)
- [योगदान](#contributing)

## इसे काम करते देखें

![bloodwall demo](assets/demo.gif)

`./demo.sh` synthetic fixtures पर पूरा flow कुछ ही
seconds में चलाता है (POSIX shell; Windows पर, इसके बजाय नीचे
दिया example `bloodwall.exe hook` में pipe करें)। मुख्य क्षण:

```text
$ echo '{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_response":{"stdout":"API_KEY: Xk9mQ2wZ8rT5vN3bY7cL4dF6 done","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' | bloodwall hook
{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"bloodwall redacted 1 secret(s) from this tool output before you read it: generic-secret. ...","updatedToolOutput":{"stdout":"API_KEY: [bloodwall: redacted generic-secret] done", ...}}}
```

वही replacement पूरी trick है, और वही constraint भी है: shape को
agent runtime द्वारा भेजे गए shape से, structure में byte for byte,
मेल खाना चाहिए, वरना Claude Code उसे ignore कर देता है और model
original पढ़ लेता है; इसीलिए हर supported shape केवल documentation
पर नहीं, बल्कि recorded real payload पर आधारित है, और इसीलिए
unknown plain shapes को shape-preserving तरीके से redact किया जाता है, और केवल
वे shapes जिन्हें bloodwall सुरक्षित रूप से rewrite नहीं कर सकता (image payloads)
pass through होते हैं; oversized payloads को pass नहीं किया जाता, withheld रखा जाता है।

## स्थापना

Linux/macOS, एक line। Script आपके platform के लिए release
binary download करती है, उसे release के
`SHA256SUMS.txt` से verify करती है (mismatch होने पर कुछ भी install नहीं होता), और उसे
`~/.local/bin/bloodwall` में रखती है। उसे shell में pipe करने से पहले
पढ़ें; यह सलाह हर installer पर लागू होती है, इस पर भी।
यह इस repo में `install.sh` के रूप में है, और
pinned-version रूप है `sh install.sh v0.3.1`। `--init` जोड़ें
यदि आप चाहते हैं कि यह hooks को merge भी करे और `doctor` चलाए।

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

Windows (PowerShell): इस repo में `install.ps1` वही काम
`%LOCALAPPDATA%\Programs\bloodwall` में करता है, पहले
checksum के साथ। उसे download करें, पढ़ें, फिर `.\install.ps1` चलाएँ।

हाथ से करना पसंद है? अपने platform के लिए binary
(`linux-x86_64`,
`linux-arm64`, `macos-arm64`, या `windows-x86_64.exe`) और
release page से `SHA256SUMS.txt` download करें। जो एक file आपने
download की है उसे verify करें। v0.3.1 से आगे के releases में हर binary के लिए
GitHub build-provenance attestation भी होता है; GitHub
CLI installed हो तो, file को चलाने से पहले जाँचें कि वह कहाँ built हुई थी:

```sh
gh attestation verify bloodwall-v0.3.1-linux-x86_64 --repo yanstd888/bloodwall
```

फिर उसे अपने `PATH` पर साधारण नाम
`bloodwall` से रखें (ताकि `init` आपकी hook
settings में वही stable नाम record करे, versioned download filename नहीं), फिर
hook install करें।

Linux:

```sh
grep 'bloodwall-v0.3.1-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.1-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

macOS (वही flow, `shasum` के साथ, `sha256sum` के बजाय):

```sh
grep 'bloodwall-v0.3.1-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.1-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows (PowerShell; printed hash की तुलना
`bloodwall-v0.3.1-windows-x86_64.exe` वाली line से करें, जो `SHA256SUMS.txt` में है,
फिर file को `bloodwall.exe` नाम से rename करें, अपने `PATH` पर मौजूद किसी folder में):

```powershell
(Get-FileHash .\bloodwall-v0.3.1-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.1-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
bloodwall init; bloodwall doctor
```

यदि `~/.local/bin` (या आपका Windows folder) अभी `PATH`
पर नहीं है, तो पहले उसे जोड़ें, या renamed
binary के full path के साथ `init` चलाएँ।

सभी builds एक generic CPU floor का उपयोग करते हैं, इसलिए पुरानी x86_64 और arm64
machines AVX2 या Graviton2 requirement के कारण बाहर नहीं रह जातीं।
Windows `%USERPROFILE%` home resolution, backslash
credential paths, और `bloodwall.exe` hook entries को handle करता है।

`init` idempotent है, आपके अन्य hooks को अछूता छोड़ता है, और
invalid JSON settings को overwrite करने के बजाय refuse कर देता है।
`bloodwall init --remove` केवल bloodwall की entries uninstall करता है।
Source से: `blood test && BLOOD_CPU=generic blood build -o bloodwall`
(वही generic CPU floor जो release binaries उपयोग करते हैं; इसके बिना
build उस machine से नए CPU की माँग कर सकता है जिस पर आप
उसे copy करते हैं)।

## यह क्या करता है: secret redaction, credential guard, MCP scan

**Redaction.** Ruleset v1 AI-provider keys (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), dev/infra tokens (GitHub, GitLab, npm, PyPI, AWS,
Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean,
webhook secrets), और structural cases को cover करता है: private-key blocks, JWTs,
connection-string passwords, bearer headers, high-entropy env
assignments। Publishable keys और `hf_model_name` जैसे identifiers
अछूते रहते हैं। Frozen synthetic corpus पर, recall
tiers में 35/35 था, 0 false positives के साथ प्रति 10k clean lines पर;
यह क्या साबित करता है और क्या नहीं, इसके लिए
[BENCHMARK.md](BENCHMARK.md) देखें।

**Execution से पहले guard.** `.env*` (`.env.example` को छोड़कर),
`~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*`,
या ज्ञात token stores को पढ़ना Read tool और
स्पष्ट shell reads, दोनों के माध्यम से deny किया जाता है। Destructive commands पहले पूछते हैं: build directories के बाहर recursive
delete, `git reset --hard`,
`git push --force` (`--force-with-lease` नहीं), recursive
`chmod 777`, destructive SQL, download को shell में pipe करना। ऐसा command
जिसे bloodwall आत्मविश्वास के साथ tokenize नहीं कर सकता, वह unseen चलने के बजाय पूछता है।
एक ही tool, identical arguments के साथ, बदले हुए result के बिना
4 से अधिक बार चलने पर loop के रूप में रोक दिया जाता है। Measured tokens में एक optional budget
cap 80% पर warn करता है और आपके cap से आगे deny कर देता है; default रूप से कोई
cap set नहीं होता।

**Scan और report.** `bloodwall scan` install से पहले MCP configs,
`SKILL.md`, `AGENTS.md`, और agent settings की जाँच करता है:
embedded secrets (kind और location, कभी value नहीं),
instruction-override text, credential requests, संभावित
exfiltration, download-to-shell, छिपी हुई zero-width instructions,
broad permissions, visible auth के बिना remote MCP। Clean items
hash-pin किए जाते हैं; बाद में बदला हुआ description एक high
`pin-changed` finding होता है, और `--accept-pins` उसे
approve करने का एकमात्र तरीका है। Pinned symlink को retarget करना भी गिना जाता है।
`bloodwall report` Claude Code transcripts से model और cache class के अनुसार
measured tokens, साथ ही guard-event counts, aggregate करता है।
Cost केवल आपके द्वारा दिए गए dated price table से आता है;
अन्यथा report tokens दिखाता है और यही कहता है।

## Claude Code hook firewall कैसे काम करता है

bloodwall एक hook है, proxy नहीं। Claude Code उसे हर tool से पहले और
बाद में call करता है; वह एक decision या same-shape
replacement के साथ जवाब देता है। Default रूप से वह clean, malformed, या unknown
किसी भी चीज़ पर fail open होता है (exit 0, कोई output नहीं), दो जानबूझकर रखे गए
exceptions के साथ: 64 MiB से बड़े payloads unscanned pass होने के बजाय withheld रखे जाते हैं, और
opt-in `fail_closed = true` config malformed payloads को
pass होने के बजाय block कर देता है। Blood pre-alpha है और उसके TLS तथा
crypto unaudited हैं, इसलिए bloodwall कभी TLS terminate नहीं करता और कभी
आपकी API keys नहीं रखता। Gateway routing किसी local gateway का काम है,
जैसे [9RouterX](https://github.com/yanstd888/9routerx);
bloodwall इस बात की guard करता है कि model क्या पढ़ता है और आगे क्या चल सकता है।
State `~/.bloodwall/` में रहता है (config, secrets के बिना
`events.jsonl`, `pins.json`); `BLOODWALL_HOME` उसे override करता है।

## ईमानदार सीमाएँ (prompt injection, budget, latency)

- Failed tool call के output को hook के माध्यम से rewrite नहीं किया जा सकता।
  वहाँ PreToolUse blocking ही मुख्य defense है।
- Injection detection heuristic है, और hook quarantine अभी
  बना नहीं है। यहाँ कुछ भी हर injection को नहीं रोकता।
- SUPERTOKEN `st-` keys के लिए अभी कोई dedicated pattern नहीं है:
  exact key shape unverified है, इसलिए कोई guess नहीं किया जाता। Output में एक bare
  `st-...` token pass through हो जाता है; credential जैसा दिखने वाले
  assignment (`SUPERTOKEN_API_KEY=st-...`) में बैठा token
  फिर भी generic-secret rule द्वारा पकड़ा जाता है।
- Budget cap measured tokens गिनता है, dollars नहीं। कोई price
  table invent नहीं किया जाता, और कोई savings percentage claim नहीं किया जाता;
  cost-delta और task-success benchmarks अभी measured नहीं हैं।
- Symlink targets Read/Edit/Write के लिए और
  shell reader commands के लिए resolve किए जाते हैं; जो path
  अभी मौजूद नहीं है उसका निर्णय lexically किया जाता है। Loop fingerprints
  canonical argument JSON का उपयोग करते हैं, इसलिए key order और formatting
  whitespace count को reset नहीं करते।
- Grep/WebFetch और अन्य unknown tool shapes तब shape-preserving
  redact किए जाते हैं जब response एक plain object, array,
  या string हो; image payloads हर स्थिति में अछूते छोड़ दिए जाते हैं।
  `report --days` boundaries UTC हैं।
- 64 MiB से बड़े hook payloads unscanned pass through होने के बजाय
  एक placeholder के पीछे withheld रखे जाते हैं; छोटे output के साथ फिर चलाएँ। Cookie headers पहले credential जैसे दिखने वाले pair से header के अंत तक
  redact किए जाते हैं,
  और pagination cursors (`page_token` और साथी) जानबूझकर
  readable छोड़ दिए जाते हैं ताकि paging काम करता रहे।
- Disk पर पुराने transcripts में अभी भी pre-bloodwall tool
  output हो सकता है; `doctor` warn करता है, bloodwall history rewrite नहीं करता।
- 256 KiB पर large output p50 लगभग 58–73 ms
  measured हुआ v0.1.0 में, 50 ms p95 target से चूकते हुए। v0.3.0 binary ने
  उसी corpus को फिर चलाया p50 16.30 ms / p95 21.05 ms पर
  (एक run, shared VM — reported, guaranteed नहीं)। 1 MiB पर,
  word-shaped output लगभग 58 ms median पर probe होता है; कोई 1 MiB
  target claim नहीं किया जाता। Numbers और method
  [BENCHMARK.md](BENCHMARK.md) में हैं।

## Setup presets

`bloodwall setup --target opencode --preset 9routerx --model <id>`
agent config generate करता है। Presets equal-footing और
opt-in हैं: 9RouterX local (`http://127.0.0.1:20128/v1`),
SUPERTOKEN, कोई अन्य OpenAI-compatible provider, या manual।
हमेशा `--target` दें (`opencode` या `claude-code`)। यही
तय करता है कि किस agent की config लिखी जाएगी।
OpenCode V1/V2 schemas detect किए जाते हैं और backup के साथ merge किए जाते हैं; API
keys केवल `{env:...}` references के रूप में लिखी जाती हैं। Claude Code के लिए
यह env lines print करता है जिन्हें आप स्वयं चलाएँ। कोई endpoint चुपचाप नहीं बदलता,
और इस build में कोई model-list fetching नहीं है।

Disclosure: Muhammad Dian
([@yanstd888](https://github.com/yanstd888)) द्वारा maintained, जो
9RouterX और [SUPERTOKEN](https://supertoken.id) भी बनाते हैं। वे presets
अन्य options के बगल में बैठते हैं; bloodwall किसी भी provider के साथ काम करता है।

## FAQ

**Network behaviour.** इस build में phone home करने के लिए कोई network code ही नहीं है, जो उस setting से मज़बूत कथन है जिस पर आपको भरोसा करना पड़े।

**Crash behaviour.** Default रूप से hook fail open होता है और
agent सामान्य रूप से चलता है; जो guard आपके session को तोड़ दे वह
uninstall हो जाता है, इसलिए वह error पर गायब हो जाने के लिए बना है। दो
exceptions: 64 MiB से बड़े payloads unscanned pass होने के बजाय
withheld रखे जाते हैं, और आपकी config में
`fail_closed = true` set करने से malformed payloads
pass होने के बजाय block हो जाते हैं।

**किसी path को relax करना.** आपकी अपनी `~/.bloodwall/config.toml`
(`allow_paths`) में। Project `.bloodwall.toml` policy को केवल tighten
कर सकता है (loop/budget limits कम करना, fail-closed); वह
credential denial को relax नहीं कर सकता, क्योंकि कोई cloned repository वह
file साथ भेज सकती है। Provider-key (Tier A) redaction बंद नहीं किया जा सकता; ऐसा करने की कोशिश करने वाली
config line को `doctor` एक problem के रूप में flag करता है
और उसका कोई effect नहीं होता।

**Supported agents.** पहले Claude Code hooks, क्योंकि वहीं hook contract proven है; OpenCode को आज config generation मिलता है, और उसकी hook surface को जोड़ना तब तक प्रतीक्षा करता है जब तक उसे उसी तरह verify न किया जा सके, बजाय इसके कि spec sheet से वादा किया जाए।

## योगदान

यदि असली काम में आपको कोई false positive मिले, तो वह report किसी feature request से अधिक महत्वपूर्ण है: उसे reproduce करने वाला एक synthetic fixture लाएँ, बताएँ कि उसने किस legitimate work में बाधा डाली, और redaction पर बात साबित करने के लिए कभी किसी issue में असली key paste न करें। Security reports GitHub private
vulnerability reporting के माध्यम से जाते हैं; [SECURITY.md](SECURITY.md) देखें। कोई
bug bounty नहीं है।

Independent project, Anomaly से affiliated नहीं। MIT licensed।
