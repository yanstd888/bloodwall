![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | **🇨🇳 简体中文** | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall 是面向 Claude Code hook 的 agent 安全防火墙**——位于你的
coding agent 与模型之间的防火墙。它用
[Blood 编程语言](https://github.com/anomalyco/blood)编写，将 secret
脱敏、credential 守卫、MCP 安全扫描和 token 成本守卫合在一个本地
binary 中。

工具输出中的 secret 在模型读取前被脱敏，credential 文件在工具打开前
被拒绝，失控循环和会话 token 支出被刹住，MCP server 与 skill 在安装
前被扫描并 hash-pin。无账号、无遥测，此 build 完全不发起网络调用。

**Claude Code 优先，OpenCode 与 Codex 通过 adapter。** Hook 契约已在
Claude Code 上验证；OpenCode（`adapters/opencode/`）与 Codex
（`adapters/codex/`）运行同一引擎，各自用本地 mock provider 对真实
runtime 验证。Cursor adapter（`adapters/cursor/`）仍是原型，仅
mock 验证，尚未对真实 Cursor 安装验证。其他 agent 暂不支持。

> 状态：**v0.3.5，2027-01-01 发布。** Codex adapter、可逆 dedup
> （opt-in，默认关闭）以及 shell/scan 加固，基于 v0.3.3。由 190 个
> package tests 覆盖。`bloodwall version` 报告 `0.3.5`。从源码构建
> 需要 Blood 0.0.30 与 Clang 16+ (Linux/macOS arm64 需要 Clang 18+，macOS arm64 也可使用 Apple Clang 17+)。

| 平台 | 验证 |
|---|---|
| Linux x86_64 | 真实 Claude Code 2.1.358 对本地 mock Anthropic server |
| Linux arm64 | CI 中 build、test、smoke-run 全绿 |
| macOS arm64 | CI 中 build、test、smoke-run 全绿 |
| Windows x86_64 | CI 中 build、test、smoke-run 全绿（Blood 在上游称 Windows target 为实验性） |

发布 binary 即这些 CI 产物。

## Install

Linux/macOS，一行命令。脚本下载你平台的发布 binary，用发布的
`SHA256SUMS.txt` 验证（checksum 不符则什么都不安装），并放到
`~/.local/bin/bloodwall`。把它 pipe 进 shell 前先读一遍；这条建议适
用于所有 installer，包括这个。脚本在本仓库中为 `install.sh`，锁定版
本形式为 `sh install.sh v0.3.5`。升级时重跑 installer；binary 原地
替换，hook 与 config 不受影响。

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # 将 hook 合并进 Claude Code settings，带备份
bloodwall doctor  # 检查一切是否接好（也会清理过期 state）
```

Windows（PowerShell）：本仓库的 `install.ps1` 做同样的事，安装到
`%LOCALAPPDATA%\Programs\bloodwall`，先校验 checksum。下载、阅读，
然后运行 `.\install.ps1`。

手动安装：从发布页下载你平台的 binary（`linux-x86_64`、
`linux-arm64`、`macos-arm64` 或 `windows-x86_64.exe`）加
`SHA256SUMS.txt`，验证你下载的那个文件。自 v0.3.1 起的发布还为每个
binary 附带 GitHub build-provenance attestation；装有 GitHub CLI
时，可在运行前检查文件是在哪里构建的：

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

然后把它以普通名字 `bloodwall` 放到 `PATH` 上（这样 `init` 在 hook
settings 中记录的是这个稳定名字，而不是带版本的文件名），再用
`bloodwall init` 与 `bloodwall doctor` 安装 hook。

`init` 是幂等的，不动你的其他 hook，遇到无效 JSON settings 会拒绝
而不是覆盖。`bloodwall init --remove` 只卸载 bloodwall 的条目。从源
码构建：`blood test && BLOOD_CPU=generic blood build -o bloodwall`。

## 功能：secret 脱敏、credential 守卫、MCP 扫描

**脱敏。** Ruleset v1 覆盖 AI provider key（Anthropic、OpenAI、
OpenRouter、Groq、Google、Hugging Face、xAI、Replicate、
Fireworks）、dev/infra token（GitHub、GitLab、npm、PyPI、AWS、
Stripe、Slack、SendGrid、Twilio、Telegram、Shopify、DigitalOcean、
webhook secret），以及结构性情形：private-key 块、JWT、连接字符串
密码、bearer header、高熵 env 赋值。Publishable key 和
`hf_model_name` 之类的 identifier 不动。在冻结的合成 corpus 上，各
tier recall 为 35/35，每 10k 干净行 0 个 false positive；该结论的边
界见 [BENCHMARK.md](BENCHMARK.md)。

**执行前守卫。** 读取 `.env*`（`.env.example` 除外）、`~/.ssh/`、
`~/.aws/credentials`、`*.pem`、`id_*` 或已知 token store，会通过
Read 工具和明显的 shell 读取被拒绝。破坏性命令先询问：build 目录外
的递归删除、`git reset --hard`、`git push --force`（不是
`--force-with-lease`）、递归 `chmod 777`、破坏性 SQL、把下载 pipe
进 shell。无法有把握 tokenize 的命令会询问，而不是悄悄运行。同一工
具相同参数、结果不变超过 4 次，会作为循环被停止。可选 budget 上限
——以实测 token 计，或按你自己带日期的 `prices.toml` 费率以 USD 计
——在 80% 时警告，超过上限则拒绝；默认不设上限。

**扫描与报告。** `bloodwall scan` 在安装前检查 MCP config、
`SKILL.md`、`AGENTS.md` 和 agent settings：内嵌 secret（只报类型和
位置，永不报值）、instruction-override 文本、credential 索取、疑似外
泄、download-to-shell、隐藏的 zero-width 指令、过宽权限、无可见
auth 的远程 MCP。干净项被 hash-pin；之后描述变更是高等级
`pin-changed` 发现，`--accept-pins` 是批准它的唯一方式。
`bloodwall report` 从 Claude Code transcript 按模型与 cache 类别汇
总实测 token，并加上 guard-event 计数。成本只来自你提供的带日期价
格表（`~/.bloodwall/prices.toml`）；否则报告只显示 token 并明说。

**可逆 dedup（opt-in，默认关闭）。** 在你自己的 config
（`~/.bloodwall/config.toml`）的 `[hook]` 下设置
`dedup_mode = "on"`。工具输出中的大块——至少 1024 字节、空行分隔的
段落——第一次完整通过，其脱敏文本按 hash 存到本地
`~/.bloodwall/dedup/`。之后相同的块被替换为短 hash 引用，
`bloodwall recall <hash>` 精确打印脱敏原文。只存脱敏文本，所以
recall 无法复活 secret；被标记为疑似 injection 的输出永不 dedup；
项目 `.bloodwall.toml` 既不能启用也不能禁用它。节省集中在段落大而
稳定的重复型工作上，所以 dedup 默认关闭；不声称真实会话的节省百分
比（合成 corpus 数字见 [BENCHMARK.md](BENCHMARK.md)）。

**v0.3.5 新增。**

以下内容都属于 v0.3.5 发布：

- Outbound secret guard：把字面 secret 写进文件
  （Write/Edit/apply_patch）被拒绝，通过网络命令
  （curl/wget/ssh/rsync 等）发送被拒绝，WebFetch/MCP 参数中的
  secret 先询问。Env-var 引用和占位符放行；写 `.env` 这类
  credential 文件仍只询问。
- 循环检测也捕捉 A-B-A-B 振荡，不只是相同重复。
- `bloodwall explain -- rm -rf src` 打印决定、规则类型和更安全的
  替代方案，不执行任何东西。
- `bloodwall verify` 用同样的决定运行内置 guard corpus（54 个攻
  击 + 干净用例）。
- Blood 包扫描审计（`package.blood` / `workspace.blood` /
  `.blood` 源码：缺失 `caps`、过宽的 Net/Process/Db caps 与
  Grants、未 pin 或 branch-pin 的 Git 依赖、
  `allow_ffi`/`allow_callbacks`、未审计的 crypto/TLS 依赖、未 pin
  的 toolchain、源码中的 `std.Unsafe`/FFI）。
- `bloodwall scan --cap-diff OLD NEW` 列出 manifest 更新新增的
  capability。
- `blood pkg add` 与 `blood toolchain install` 先询问，因为 Blood
  没有中央 registry。
- `doctor` 检查 manifest 的 toolchain pin（不执行 binary）。
- MCP 扫描还会拼接 tool 描述，捕捉拆分在多条描述中的指令短语
  （split-payload）。
- Lethal-trifecta：会话既读过私有数据、又收到被标记 injection 的
  内容后，outbound 调用（WebFetch、MCP、网络命令）被拒绝。
- 破坏性命令的 ask 之前，先把受限的 worktree snapshot 存到
  `~/.bloodwall/snapshots/`（深度 2、最多 200 个文件、最多
  8 MiB、跳过 credential 名字；是文件拷贝，不是 git stash）。
- UserPromptSubmit hook 在粘贴的字面 secret 进入 transcript 前将其
  阻断（只报告 secret 类型，永不报告值）。
- **v0.3.5 的更多审计与守卫：** `scan --skills`、`--false-green`、`--ci`、`--caps-json`、`--as-consumer`、持久化写入守卫（agent 记忆、设置、shell rc、git config）、防幻觉包的新依赖安装守卫，以及拒绝显式 `git add` 凭据文件。

与 destructive_command_guard、Guardrails AI、caveman、headroom 的
对比——包括它们更强之处——见 [COMPARISON.md](COMPARISON.md)。

## Claude Code hook 防火墙如何工作

bloodwall 是 hook，不是 proxy。Claude Code 在每个工具前后调用它；
它以决定或同形状的替换作答。默认对干净、malformed 或未知的一切
fail open（exit 0、无输出），有两个刻意的例外：超过 64 MiB 的
payload 被扣留而不是未扫描放行，opt-in 的 `fail_closed = true`
config 使 malformed payload 被阻断而不是放行。Blood 仍是
pre-alpha，其 TLS 与 crypto 未经审计，所以 bloodwall 永不终止 TLS、
永不持有你的 API key。Gateway 路由属于
[9RouterX](https://github.com/yanstd888/9routerx) 这类本地
gateway；bloodwall 守卫模型读到什么、接下来什么可以运行。State 在
`~/.bloodwall/`（config、不含 secret 的 `events.jsonl`、
`pins.json`）；`BLOODWALL_HOME` 可覆盖。超过
`state.retention_days`（默认 30）的 guard event 与每会话 loop 日志
会被自动清理。

## 诚实的局限（prompt injection、budget、延迟）

- 失败的工具调用输出无法通过 hook 重写。那里 PreToolUse 阻断是主
  要防线。
- Injection 检测是启发式的。默认 `hook.injection_mode = "flag"` 不
  改内容，只给模型不可信内容警告。Opt-in 的 `"wrap"` 还把被标记输
  出放在不可信内容 marker 之间，JSON 形状保持。Wrap 只标记 scorer
  已捕捉到的：漏掉的 injection 在所有模式下都不带标记放行，这里没
  有什么能阻断所有 injection。真实会话的 false-positive 率尚未测
  量。
- SUPERTOKEN `st-` key 尚无专用 pattern：key 的确切形状未经验证，
  所以不猜测。输出中裸的 `st-...` token 会放行；位于类 credential
  赋值（`SUPERTOKEN_API_KEY=st-...`）中的仍会被 generic-secret 规
  则捕捉。
- Budget 上限计实测 token，或按你自己带日期的 `prices.toml` 费率计
  USD（`budget.session_cap_usd`）。会话中某模型没有可用价格行时，
  USD 上限不执行，`doctor`/`report` 会明说。不编造价格表，不声称
  节省百分比。
- 超过 64 MiB 的 hook payload 被扣留在占位符之后，而不是未扫描放
  行。磁盘上的旧 transcript 可能仍含 bloodwall 之前的工具输出；
  `doctor` 会警告，bloodwall 不重写历史。
- 延迟与其他 benchmark 数字见 [BENCHMARK.md](BENCHMARK.md)，包括
  未达目标的。

## 配置

全部可选。默认安全。你自己的 `~/.bloodwall/config.toml` 可放宽或收
紧；项目 `.bloodwall.toml` 只能收紧，永不能放宽 credential 拒绝。
克隆来的仓库可能带这个文件，所以它无权打开你的 `.env`。

| Key | 默认 | 含义 |
|---|---|---|
| `budget.session_cap_tokens` | `0`（无上限） | 每会话实测 token 上限；超过则拒绝调用 |
| `budget.session_cap_usd` | `0`（无上限） | 按你的 `prices.toml` 费率的每会话 USD 上限，按使用日期计价；会话中有用量无法按日期计价时不执行 |
| `budget.warn_at_percent` | `80` | 在上限的此百分比警告一次 |
| `loop.max_identical_calls` | `4` | 循环停止前、结果不变的相同工具调用次数 |
| `hook.fail_closed` | `false` | 阻断 malformed hook payload 而不是放行 |
| `dedup_mode`（在 `[hook]` 下） | `"off"` | `"on"` 把脱敏大块（至少 1024 字节的段落）存到 `~/.bloodwall/dedup/`，之后相同的块替换为可用 `bloodwall recall <hash>` 召回的 hash 引用；仅你的 config |
| `hook.injection_mode` | `"flag"` | `"flag"` 对疑似 injection 的工具输出警告，内容不变；`"wrap"` 还把它放在不可信内容 marker 之间；`"off"` 关闭检查。项目 config 只能收紧 |
| `state.retention_days` | `30` | guard event 与每会话 loop 日志保留天数；`0` 关闭清理。仅你的 config |
| `allow_paths` | `[]` | 你明确允许的路径（仅你的 config，永不是项目 config） |

Provider key（Tier A）脱敏无法关闭；试图关闭的 config 行会被
`doctor` 标记且无效。

你自己的 `~/.bloodwall/prices.toml` 存放你 provider 的带日期费率
（金额为每 1M token 的整数 micro-USD；bloodwall 不附带价格表）。
`effective_from` 更晚的 `[[price]]` 行不会给旧用量重新计价。

## Setup 预设

`bloodwall setup --target opencode --preset 9routerx --model <id>`
生成 agent config。预设地位平等且 opt-in：本地 9RouterX
（`http://127.0.0.1:20128/v1`）、SUPERTOKEN
（[supertoken.id](https://supertoken.id)）、其他 OpenAI-compatible
provider，或 manual。始终传 `--target`（`opencode` 或
`claude-code`）。OpenCode V1/V2 schema 会被检测并带备份合并；API
key 只写成 `{env:...}` 引用。对 Claude Code，它打印 env 行供你自己
运行。没有 endpoint 会被悄悄更改，此 build 也不拉取模型列表。

披露：维护者为 Muhammad Dian
（[@yanstd888](https://github.com/yanstd888)），他同时构建 9RouterX
与 [SUPERTOKEN](https://supertoken.id)。这些预设与其他选项并列；
bloodwall 可与任何 provider 配合。

## FAQ

**网络行为。** 此 build 中根本没有 phone home 的网络代码，这比一个
需要你信任的设置更强。无账号、无遥测。

**崩溃行为。** 默认 hook fail open，agent 正常运行。两个例外：超过
64 MiB 的 payload 被扣留而不是未扫描放行；config 中的
`fail_closed = true` 使 malformed payload 被阻断而不是放行。

**放宽路径。** 在你自己的 `~/.bloodwall/config.toml` 中
（`allow_paths`）。项目 `.bloodwall.toml` 只能收紧策略；它不能放宽
credential 拒绝，因为克隆的仓库可能带这个文件。Provider key
（Tier A）脱敏无法关闭。

**支持的 agent。** Claude Code hook 优先，已用本地 mock Anthropic
server 对真实 Claude Code 2.1.358 验证。OpenCode 通过
`adapters/opencode/` 的插件运行同一引擎，已用本地 mock provider
对 OpenCode 1.19.6 验证。Codex 通过 `adapters/codex/` 的
command-hook adapter 运行，已用本地 mock Responses provider 与本
地 MCP server 对 codex-cli 0.164.0-alpha.9 验证：credential 读取与
credential 文件的 `apply_patch` 编辑在工具运行前被拒绝，普通 patch
仍能落盘，MCP 与 Bash 的 secret 输出只以脱敏形式到达模型，脱敏输出
以 block feedback 形式返回，因为 Codex 没有 `updatedToolOutput`。
两个 adapter 中 ask 层都是阻断而不是询问（ask = block），且都尚未
接入 CI——确切边界见各 adapter 的 README。Cursor 在
`adapters/cursor/` 有 gate-0 原型，已对文档语义的 mock dispatch 验
证，尚未对真实 Cursor 安装验证（mock-only）。其他 agent 暂不支持。

## 贡献

如果你在真实工作中遇到 false positive，那份报告比功能请求更重要：
带上能复现的合成 fixture，说明它打断了什么正当工作，永不要为了证明
脱敏问题把真实 key 粘进 issue。安全报告走 GitHub private
vulnerability reporting；见 [SECURITY.md](SECURITY.md)。没有 bug
bounty。

独立项目，与 Anomaly 无关。MIT 许可。
