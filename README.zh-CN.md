![bloodwall](assets/banner.png)

[English](README.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md) | **简体中文** | [Português](README.pt-BR.md) | [日本語](README.ja.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

网站：[yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall 是面向 Claude Code hooks 的 agent security firewall（智能体安全防火墙）**——
位于你的 coding agent 与模型之间的防火墙。它使用
[Blood programming language](https://github.com/anomalyco/blood) 编写，
将 secret redaction、credential guard、MCP security
scanning 和 token cost guard 结合在一个本地 binary 中。

bloodwall 是一个本地的、单 binary 的 coding agent hook。Tool output
中的 secrets 会在模型读取之前被 redacted，credential
files 会在 tool 打开它们之前被拒绝，失控的 loops 和
session token 花费会得到一道刹车，而 MCP servers 和 skills 会在你
安装之前被扫描并 hash-pinned。没有账号，没有
telemetry，而且这个 build 完全不发起任何 network calls。

> 状态：**v0.3.1，四个平台。** 一个小版本：
> 经过验证的 install scripts、release provenance
> attestation、一个 demo GIF，以及每周在 CI 中运行的
> Claude Code harness；这些都建立在 v0.3.0 中交付的五轮 re-audit
> repetitions 之上（报告为 `REAUDIT-1.md`
> 到 `REAUDIT-5.md`）。`bloodwall version` 报告
> `0.3.1`。Linux x86_64 已通过
> 真实的 Claude Code 2.1.358 加一个本地 mock Anthropic
> server 验证。Linux arm64、macOS arm64 和 Windows x86_64 在 CI 中
> build、test 和 smoke-run 均为 green，release binaries 就是
> 那些 CI artifacts。Blood 在 upstream 将 Windows target
> 称为 experimental。从 source build 需要 Blood
> 0.0.25 和 Clang 16+。

## 目录

- [看它如何工作](#see-it-work)
- [安装](#install)
- [它做什么](#what-it-does-secret-redaction-credential-guard-mcp-scan)
- [它如何工作](#how-the-claude-code-hook-firewall-works)
- [诚实的局限性](#honest-limitations-prompt-injection-budget-latency)
- [配置预设](#setup-presets)
- [FAQ](#faq)
- [贡献](#contributing)

<a id="see-it-work"></a>

## 看它如何工作

![bloodwall demo](assets/demo.gif)

`./demo.sh` 会在几秒钟内用 synthetic fixtures 运行整个流程
（POSIX shell；在 Windows 上，改为将下面的示例 pipe 到
`bloodwall.exe hook`）。核心时刻如下：

```text
$ echo '{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_response":{"stdout":"API_KEY: Xk9mQ2wZ8rT5vN3bY7cL4dF6 done","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' | bloodwall hook
{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"bloodwall redacted 1 secret(s) from this tool output before you read it: generic-secret. ...","updatedToolOutput":{"stdout":"API_KEY: [bloodwall: redacted generic-secret] done", ...}}}
```

这种 replacement 就是全部诀窍，它也是约束所在：shape 必须与
agent runtime 发送的内容相匹配，结构上要 byte for byte 一致，否则 Claude Code
会忽略它，模型就会读到原文；这就是为什么每一种受支持的 shape 都有一个
记录下来的真实 payload 作为依据，而不仅仅是 documentation，也是为什么未知的 plain shapes 会以 shape-preserving 的方式被 redacted，而只有
bloodwall 无法安全重写的 shapes（image payloads）才会
pass through；oversized payloads 会被 withheld，而不是被放行。

<a id="install"></a>

## 安装

Linux/macOS，一行命令。该 script 会下载适合你的平台的 release
binary，用 release 的
`SHA256SUMS.txt` 对它进行验证（不匹配则什么都不安装），并将它
放入 `~/.local/bin/bloodwall`。在将它 pipe 到
shell 之前先阅读它；这个建议适用于每一个 installer，包括这一个。它以
`install.sh` 的形式位于这个 repo 中，
pinned-version 形式是 `sh install.sh v0.3.1`。加上 `--init`，
如果你还想让它 merge hooks 并运行 `doctor`。

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

Windows（PowerShell）：这个 repo 中的 `install.ps1` 会做
同样的事，将它安装到 `%LOCALAPPDATA%\Programs\bloodwall`，并先做 checksum。
下载它，阅读它，然后运行 `.\install.ps1`。

更喜欢手动操作？从 release page 下载适合你的
平台的 binary（`linux-x86_64`、
`linux-arm64`、`macos-arm64` 或 `windows-x86_64.exe`）以及
`SHA256SUMS.txt`。验证你下载的那一个文件。从 v0.3.1 起的 releases
还为每个 binary 附带 GitHub
build-provenance attestation；如果安装了 GitHub
CLI，在运行该文件之前先检查它是在哪里 build 的：

```sh
gh attestation verify bloodwall-v0.3.1-linux-x86_64 --repo yanstd888/bloodwall
```

然后将它移到你的 `PATH` 上，使用普通名称
`bloodwall`（这样 `init` 会在你的 hook
settings 中记录那个稳定的名称，而不是带版本号的下载文件名），然后安装
hook。

Linux：

```sh
grep 'bloodwall-v0.3.1-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.1-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

macOS（同样的流程，用 `shasum` 代替 `sha256sum`）：

```sh
grep 'bloodwall-v0.3.1-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.1-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows（PowerShell；将打印出的 hash 与
`bloodwall-v0.3.1-windows-x86_64.exe` 那一行（在 `SHA256SUMS.txt` 中）进行比较，
然后将文件重命名为 `bloodwall.exe`，放在你的
`PATH` 上的一个文件夹中）：

```powershell
(Get-FileHash .\bloodwall-v0.3.1-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.1-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
bloodwall init; bloodwall doctor
```

如果 `~/.local/bin`（或你的 Windows 文件夹）还不在 `PATH`
上，先将它加上，或者用重命名后的 binary 的完整路径运行 `init`。

所有 builds 都使用 generic CPU floor，因此较旧的 x86_64 和 arm64
机器不会被 AVX2 或 Graviton2 要求拒之门外。
Windows 会处理 `%USERPROFILE%` home resolution、backslash
credential paths 和 `bloodwall.exe` hook entries。

`init` 是 idempotent 的，不会动你的其他 hooks，并且会拒绝
invalid JSON settings，而不是覆盖它们。
`bloodwall init --remove` 只卸载 bloodwall 的 entries。
从 source build：`blood test && BLOOD_CPU=generic blood build -o bloodwall`
（release binaries 使用的 generic CPU floor；没有它，
build 可能会要求比你复制到的机器更新的 CPU）。

<a id="what-it-does-secret-redaction-credential-guard-mcp-scan"></a>

## 它做什么：secret redaction、credential guard、MCP scan

**Redaction。** Ruleset v1 覆盖 AI-provider keys（Anthropic、
OpenAI、OpenRouter、Groq、Google、Hugging Face、xAI、Replicate、
Fireworks）、dev/infra tokens（GitHub、GitLab、npm、PyPI、AWS、
Stripe、Slack、SendGrid、Twilio、Telegram、Shopify、DigitalOcean、
webhook secrets），以及结构性情况：private-key blocks、JWTs、
connection-string passwords、bearer headers、high-entropy env
assignments。Publishable keys 和像 `hf_model_name` 这样的 identifiers
不会被动。在 frozen synthetic corpus 上，recall 是
35/35（跨 tiers），有 0 false positives（每 10k clean lines）；
见 [BENCHMARK.md](BENCHMARK.md)，了解这能证明什么、不能证明什么。

**执行前防护。** 读取 `.env*`（`.env.example` 除外）、
`~/.ssh/`、`~/.aws/credentials`、`*.pem`、`id_*`
或已知的 token stores，会通过 Read tool 和
明显的 shell reads 两条路径被拒绝。Destructive commands 会先询问：在 build directories
之外 recursive
delete、`git reset --hard`、
`git push --force`（不是 `--force-with-lease`）、recursive
`chmod 777`、destructive SQL、将下载内容 pipe 到 shell。一个
bloodwall 无法有把握地 tokenize 的 command 会先询问，而不是在
无人看见的情况下运行。同一个 tool 以相同 arguments 运行超过 4 次、
且 result 没有变化，会被作为 loop 停止。一个可选的、以
measured tokens 计的 budget
cap 会在 80% 时警告，并在超过你的 cap 后拒绝；默认
不设置任何 cap。

**扫描与报告。** `bloodwall scan` 会在安装之前检查 MCP configs、
`SKILL.md`、`AGENTS.md` 和 agent settings：
embedded secrets（kind 和 location，绝不显示 value）、
instruction-override text、credential requests、可能的
exfiltration、download-to-shell、hidden zero-width instructions、
broad permissions、没有 visible auth 的 remote MCP。Clean items
会被 hash-pinned；之后 description 发生变化是一个 high
`pin-changed` finding，而 `--accept-pins` 是
批准它的唯一方式。Retargeting 一个 pinned symlink 也算在内。
`bloodwall report` 会从 Claude Code transcripts 中汇总每个
model 和 cache class 的 measured tokens，外加
guard-event counts。Cost 只会来自你提供的带日期的 price table；
否则 report 显示 tokens，并明确说明这一点。

<a id="how-the-claude-code-hook-firewall-works"></a>

## Claude Code hook firewall 如何工作

bloodwall 是一个 hook，而不是一个 proxy。Claude Code 会在每个 tool
之前和之后调用它；它以一个 decision 或一个 same-shape
replacement 作答。默认情况下，它对任何 clean、malformed 或 unknown 的内容
都会 fail open（exit 0，没有 output），但有两个刻意的
例外：超过 64 MiB 的 payloads 会被 withheld，而不是
未经扫描就放行；opt-in 的 `fail_closed = true` config 会让
malformed payloads 被 block，而不是 pass。Blood 是 pre-alpha 的，其 TLS 和
crypto 未经审计，因此 bloodwall 从不 terminate TLS，也从不
持有你的 API keys。Gateway routing 属于像
[9RouterX](https://github.com/yanstd888/9routerx) 这样的 local gateway；
bloodwall 守护模型读取什么，以及接下来什么可以运行。
State 位于 `~/.bloodwall/`（config、不含
secrets 的 `events.jsonl`、`pins.json`）；`BLOODWALL_HOME` 可以 override 它。

<a id="honest-limitations-prompt-injection-budget-latency"></a>

## 诚实的局限性（prompt injection、budget、latency）

- 来自失败的 tool call 的 output 无法通过
  hook 重写。那里的主要防线是 PreToolUse blocking。
- Injection detection 是 heuristic 的，hook quarantine 还没有
  build。这里没有任何东西能 block 每一次 injection。
- SUPERTOKEN `st-` keys 还没有 dedicated pattern：
  确切的 key shape 未经验证，因此不会去猜。一个裸的
  `st-...` token 在 output 中会 pass through；一个位于
  credential-looking assignment 中的（`SUPERTOKEN_API_KEY=st-...`）
  仍会被 generic-secret rule 捕获。
- Budget cap 计算的是 measured tokens，而不是 dollars。不会
  编造 price table，也不会声称任何 savings percentage；
  cost-delta 和 task-success benchmarks 还没有被测量。
- Symlink targets 会为 Read/Edit/Write 和
  shell reader commands 进行 resolve；一个
  还不存在的 path 会按 lexically 判断。Loop fingerprints
  使用 canonical argument JSON，因此 key order 和 formatting
  whitespace 不会 reset count。
- Grep/WebFetch 和其他 unknown tool shapes，在 response 是 plain object、array
  或 string 时，会以 shape-preserving 的方式被 redacted；
  image payloads 无论如何都不会被动。
  `report --days` boundaries 是 UTC。
- 超过 64 MiB 的 hook payloads 会被 withheld 在一个 placeholder
  之后，而不是未经扫描就 pass through；请用更小的 output 重新运行。Cookie headers 会从
  第一个 credential-looking pair 开始 redacted 到 header 的末尾，
  而 pagination cursors（`page_token` 等）会被
  刻意保持 readable，这样 paging 才能继续工作。
- 磁盘上的 old transcripts 可能仍保存着 pre-bloodwall tool
  output；`doctor` 会警告，bloodwall 不会重写 history。
- 256 KiB 的 large output 测得 p50 约为 58–73 ms
  （在 v0.1.0 中），未达到 50 ms p95 target。v0.3.0 binary
  在同一 corpus 上重新运行的结果是 p50 16.30 ms / p95 21.05 ms
  （一次运行，shared VM——这是报告的结果，不是保证）。在 1 MiB 时，
  word-shaped output 的 probes 约为 58 ms median；不声称任何 1 MiB
  target。数字和方法见
  [BENCHMARK.md](BENCHMARK.md)。

<a id="setup-presets"></a>

## 配置预设

`bloodwall setup --target opencode --preset 9routerx --model <id>`
会生成 agent config。这些 presets 地位平等，且为
opt-in：9RouterX local (`http://127.0.0.1:20128/v1`)、
SUPERTOKEN、另一个 OpenAI-compatible provider，或 manual。
始终传入 `--target`（`opencode` 或 `claude-code`）。正是它
决定写入哪个 agent 的 config。
OpenCode V1/V2 schemas 会被检测并在 backup 后 merge；API
keys 只会以 `{env:...}` references 的形式写入。对于 Claude Code，
它会打印 env lines 让你自己运行。没有任何 endpoint 会
悄悄改变，这个 build 中也没有 model-list fetching。

披露：由 Muhammad Dian
（[@yanstd888](https://github.com/yanstd888)）维护，他同时也 build
9RouterX 和 [SUPERTOKEN](https://supertoken.id)。那些 presets
与其他 options 并列；bloodwall 可以与任何 provider 一起工作。

<a id="faq"></a>

## FAQ

**网络行为。** 这个 build 中没有 network code 可以用来 phone home，这是一个比一个你必须信任的 setting 更强的陈述。

**Crash 行为。** 默认情况下 hook 会 fail open，
agent 正常运行；一个会破坏你的 session 的 guard 会被
卸载，因此它被 build 成在 error 时消失。有两个
例外：超过 64 MiB 的 payloads 会被 withheld，
而不是未经扫描就放行；并且在你的 config 中设置
`fail_closed = true` 会让 malformed payloads
被 block，而不是 pass。

**放宽一个 path。** 在你自己的 `~/.bloodwall/config.toml`
（`allow_paths`）中。一个 project `.bloodwall.toml` 只能收紧
policy（lower loop/budget limits、fail-closed）；它不能放宽
credential denial，因为一个 cloned repository 可以附带那个
文件。Provider-key（Tier A）redaction 无法被关闭；一行
试图这样做的 config 会被 `doctor` 标记为 problem，
并且没有任何效果。

**受支持的 agents。** 首先是 Claude Code hooks，因为那里的 hook contract 已被证明；OpenCode 今天得到 config generation，而连接它的 hook surface 要等到它能以同样方式被验证，而不是从 spec sheet 上作出承诺。

<a id="contributing"></a>

## 贡献

如果你在真实工作中遇到了 false positive，那份报告比 feature request 更重要：带一个能复现它的 synthetic fixture，说明它打断了什么 legitimate work，并且绝不要为了证明关于 redaction 的某一点而将真实的 key paste 到 issue 中。Security reports 通过 GitHub private
vulnerability reporting 提交；见 [SECURITY.md](SECURITY.md)。没有
bug bounty。

Independent project，与 Anomaly 无关。MIT licensed。
