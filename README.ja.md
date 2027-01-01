![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | **🇯🇵 日本語** | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall は Claude Code フック向けの agent セキュリティ
ファイアウォールです** — coding agent とモデルの間のファイアウォール
です。[Blood プログラミング言語](https://github.com/anomalyco/blood)
で書かれ、secret の秘匿化、credential ガード、MCP セキュリティ
スキャン、token コストガードを 1 つのローカルバイナリにまとめます。

ツール出力中の secret はモデルが読む前に秘匿化され、credential
ファイルはツールが開く前に拒否され、暴走ループとセッションの token
支出にはブレーキがかかり、MCP サーバーと skill はインストール前に
スキャンされ hash で固定されます。アカウントなし、テレメトリなし、
この build はネットワーク呼び出しを一切行いません。

**Claude Code が第一で、OpenCode と Codex は adapter 経由です。**
フック契約は Claude Code で実証済みです。OpenCode
（`adapters/opencode/`）と Codex（`adapters/codex/`）は同じエンジン
を実行し、それぞれローカルの mock provider で実際の runtime に対して
検証済みです。Cursor adapter（`adapters/cursor/`）はまだ
プロトタイプで、mock のみの検証であり、実際の Cursor インストールに
対してはまだ検証されていません。他の agent はまだ未対応です。

> ステータス：**v0.3.5、2027-01-01 リリース。** Codex adapter、
> 可逆 dedup（opt-in、デフォルト無効）、shell/scan の強化を v0.3.3
> の上に重ねたものです。190 package tests でカバーされています。
> `bloodwall version` は `0.3.5` を報告します。ソースからの build
> には Blood 0.0.30 と Clang 16+ (Linux/macOS arm64 では Clang 18+、macOS arm64 では Apple Clang 17+ も可) が必要です。

| プラットフォーム | 検証 |
|---|---|
| Linux x86_64 | 実際の Claude Code 2.1.358 をローカルの mock Anthropic サーバーに対して検証 |
| Linux arm64 | CI で build、test、smoke-run がグリーン |
| macOS arm64 | CI で build、test、smoke-run がグリーン |
| Windows x86_64 | CI で build、test、smoke-run がグリーン（Blood は上流で Windows ターゲットを実験的としています） |

リリースバイナリはこれらの CI 成果物です。

## Install

Linux/macOS では 1 行です。スクリプトはあなたのプラットフォーム向け
リリースバイナリをダウンロードし、リリースの `SHA256SUMS.txt` で
検証し（checksum が合わなければ何もインストールしません）、
`~/.local/bin/bloodwall` に置きます。shell に pipe する前に読んで
ください。その助言はこれを含むすべてのインストーラーに当てはまります。
スクリプトはこの repo に `install.sh` としてあり、バージョン固定形は
`sh install.sh v0.3.5` です。アップグレードするにはインストーラーを
再実行してください。バイナリはその場で置き換わり、フックと config は
そのままです。

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # フックを Claude Code settings にマージ（バックアップ付き）
bloodwall doctor  # すべて接続されているか確認（期限切れ state の整理も行う）
```

Windows（PowerShell）：この repo の `install.ps1` が同じことを
`%LOCALAPPDATA%\Programs\bloodwall` に対して行います。checksum が先
です。ダウンロードして読み、`.\install.ps1` を実行してください。

手動の場合：リリースページからプラットフォームのバイナリ
（`linux-x86_64`、`linux-arm64`、`macos-arm64`、
`windows-x86_64.exe` のいずれか）と `SHA256SUMS.txt` を
ダウンロードし、ダウンロードしたファイルを検証してください。
v0.3.1 以降のリリースには各バイナリの GitHub build-provenance
attestation も付きます。GitHub CLI があれば、実行前にファイルが
どこで build されたか確認できます。

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

その後、素の名前 `bloodwall` で `PATH` に置き（`init` がフック
settings にバージョン付きダウンロード名ではなく安定したその名前を
記録するため）、`bloodwall init` と `bloodwall doctor` でフックを
インストールしてください。

`init` は冪等で、他のフックには触れず、不正な JSON settings は
上書きせずに拒否します。`bloodwall init --remove` は bloodwall の
エントリだけをアンインストールします。ソースからは
`blood test && BLOOD_CPU=generic blood build -o bloodwall` です。

## 機能：secret 秘匿化、credential ガード、MCP スキャン

**秘匿化。** Ruleset v1 は AI provider の key（Anthropic、OpenAI、
OpenRouter、Groq、Google、Hugging Face、xAI、Replicate、
Fireworks）、dev/infra token（GitHub、GitLab、npm、PyPI、AWS、
Stripe、Slack、SendGrid、Twilio、Telegram、Shopify、DigitalOcean、
webhook secret）、そして構造的ケース（private-key ブロック、JWT、
接続文字列のパスワード、bearer ヘッダー、高エントロピーな env 代入）
をカバーします。Publishable key や `hf_model_name` のような
identifier には触れません。凍結された合成 corpus では、tier 全体で
recall 35/35、クリーンな 10k 行あたり false positive 0 でした。
この主張の限界は [BENCHMARK.md](BENCHMARK.md) を参照してください。

**実行前ガード。** `.env*`（`.env.example` を除く）、`~/.ssh/`、
`~/.aws/credentials`、`*.pem`、`id_*`、既知の token store の読み取り
は、Read ツール経由でも明白な shell 読み取り経由でも拒否されます。
破壊的コマンドは先に確認します。build ディレクトリ外の再帰削除、
`git reset --hard`、`git push --force`（`--force-with-lease` では
ない）、再帰 `chmod 777`、破壊的 SQL、ダウンロードを shell に pipe
することなどです。確信を持って tokenize できないコマンドは、見えない
まま実行される代わりに確認します。同じツールが同一引数で結果も変わら
ず 4 回を超えて呼ばれると、ループとして止められます。任意の予算上限
（計測 token、またはあなた自身の日付付き `prices.toml` のレートに
よる USD）は 80% で警告し、上限を超えると拒否します。デフォルトでは
上限は設定されません。

**スキャンと report。** `bloodwall scan` はインストール前に MCP
config、`SKILL.md`、`AGENTS.md`、agent settings を確認します。
埋め込まれた secret（種類と場所のみ、値は決して出しません）、
instruction-override テキスト、credential の要求、exfiltration の
疑い、download-to-shell、隠れた zero-width 指示、広い権限、auth が
見えないリモート MCP などです。クリーンな項目は hash で固定され、
後で説明が変わると高い `pin-changed` 所見となり、承認する方法は
`--accept-pins` だけです。`bloodwall report` は Claude Code の
transcript からモデルと cache クラスごとの計測 token と
guard-event 数を集計します。コストはあなたが用意した日付付き価格表
（`~/.bloodwall/prices.toml`）からのみ表示され、なければ report は
token を表示してその旨を述べます。

**可逆 dedup（opt-in、デフォルト無効）。** あなた自身の config
（`~/.bloodwall/config.toml`）の `[hook]` の下で
`dedup_mode = "on"` を設定してください。ツール出力中の大きなブロック
（少なくとも 1024 バイトの、空行で区切られた段落）は初回はそのまま
通り、その秘匿化テキストが hash により `~/.bloodwall/dedup/` に
ローカル保存されます。後で同一ブロックが現れると短い hash 参照に
置き換わり、`bloodwall recall <hash>` が秘匿化された原文を正確に
表示します。保存されるのは秘匿化テキストだけなので、recall で secret
が復活することはありません。injection らしくフラグされた出力は決して
dedup されません。プロジェクトの `.bloodwall.toml` はこれを有効にも
無効にもできません。節約は安定した大きな段落を持つ繰り返しの多い作業
に集中するため、dedup はデフォルト無効です。実セッションでの節約率
は主張しません（合成 corpus の数値は [BENCHMARK.md](BENCHMARK.md)
にあります）。

**v0.3.5 の新機能。**

以下はすべて v0.3.5 バイナリに含まれます：

- Outbound secret guard：ファイルへの literal secret の書き込み
  （Write/Edit/apply_patch）は拒否され、ネットワークコマンド
  （curl/wget/ssh/rsync など）での送信も拒否され、WebFetch/MCP 引数
  中の secret は先に確認します。env-var 参照とプレースホルダーは通り
  ます。`.env` のような credential ファイルへの書き込みは引き続き
  確認のみです。
- ループ検出は同一の繰り返しだけでなく A-B-A-B の振動も捕捉します。
- `bloodwall explain -- rm -rf src` は何も実行せずに、判断、ルール
  の種類、より安全な代替案を表示します。
- `bloodwall verify` は組み込み guard corpus（54 件の攻撃 + クリーン
  ケース）を同じ判断で実行します。
- Blood パッケージのスキャン監査（`package.blood` /
  `workspace.blood` / `.blood` ソース：`caps` の欠落、広い
  Net/Process/Db caps と Grants、pin されていない、または branch
  pin の Git 依存、`allow_ffi`/`allow_callbacks`、未監査の
  crypto/TLS 依存、pin されていない toolchain、ソース中の
  `std.Unsafe`/FFI）。
- `bloodwall scan --cap-diff OLD NEW` は manifest 更新で追加される
  capability を列挙します。
- `blood pkg add` と `blood toolchain install` は先に確認します。
  Blood には中央 registry がないためです。
- `doctor` は manifest の toolchain pin を確認します（バイナリは
  実行されません）。
- MCP スキャンはツール説明を結合し、説明間に分割された指示フレーズ
  も捕捉します（split-payload）。
- Lethal-trifecta：セッションが private データを読み、かつ
  injection フラグ付きコンテンツを受け取った後は、outbound 呼び出し
  （WebFetch、MCP、ネットワークコマンド）が拒否されます。
- 破壊的コマンドの ask の前に、制限付き worktree snapshot を
  `~/.bloodwall/snapshots/` に保存します（深さ 2、最大 200
  ファイル、最大 8 MiB、credential 名はスキップ。ファイルコピーで
  あり、git stash ではありません）。
- UserPromptSubmit フックは、貼り付けられた literal secret が
  transcript に入る前にブロックします（報告されるのは secret の種類
  のみで、値は決して出しません）。
- **v0.3.5 の追加 audit/guard：** `scan --skills`、`--false-green`、`--ci`、`--caps-json`、`--as-consumer`、永続化書き込み guard（agent memory、settings、shell rc、git config）、幻覚パッケージ対策の新規依存 install guard、credential ファイルの明示的 `git add` の拒否。

destructive_command_guard、Guardrails AI、caveman、headroom との
比較（それらが優れている点を含みます）は
[COMPARISON.md](COMPARISON.md) にあります。

## Claude Code フックファイアウォールの仕組み

bloodwall は proxy ではなくフックです。Claude Code が各ツールの前後
に呼び出し、判断または同じ形状の置き換えで応答します。デフォルトでは
クリーンなもの、malformed なもの、未知のものすべてに対して fail
open（exit 0、出力なし）ですが、意図的な例外が 2 つあります。
64 MiB を超える payload は未スキャンのまま通さずに保留され、opt-in
の `fail_closed = true` config は malformed payload を通す代わりに
ブロックします。Blood は pre-alpha で、その TLS と crypto は未監査
のため、bloodwall は TLS を終端せず、あなたの API key を保持する
こともありません。Gateway ルーティングは
[9RouterX](https://github.com/yanstd888/9routerx) のようなローカル
gateway の仕事です。bloodwall はモデルが読むものと、次に実行できる
ものを守ります。State は `~/.bloodwall/`（config、secret を含まない
`events.jsonl`、`pins.json`）にあり、`BLOODWALL_HOME` で上書き
できます。`state.retention_days`（デフォルト 30）より古い
guard-event とセッションごとのループログは自動で整理されます。

## 正直な限界（prompt injection、予算、レイテンシ）

- 失敗したツール呼び出しの出力はフック経由で書き換えられません。
  そこでは PreToolUse ブロックが主な防御です。
- Injection 検出はヒューリスティックです。デフォルトの
  `hook.injection_mode = "flag"` は内容を変更せず、モデルに信頼
  できないコンテンツの警告を与えます。opt-in の `"wrap"` はフラグ
  された出力を信頼できないコンテンツのマーカー間にも置き、JSON 形状
  を保持します。Wrap は scorer がすでに捕捉したものだけを印付け
  します。見逃された injection はすべてのモードで印なしに通り、ここ
  にあるものがすべての injection をブロックすることはありません。
  実セッションの false-positive 率はまだ計測されていません。
- SUPERTOKEN の `st-` key にはまだ専用 pattern がありません。key の
  正確な形状が未検証のため、推測はしません。出力中の素の `st-...`
  token は通りますが、credential らしい代入
  （`SUPERTOKEN_API_KEY=st-...`）の中にあるものは generic-secret
  ルールで捕捉されます。
- 予算上限は計測 token、またはあなた自身の日付付き `prices.toml` の
  レートによる USD（`budget.session_cap_usd`）を数えます。セッション
  内のモデルに使える価格行がなければ USD 上限は適用されず、
  `doctor`/`report` がその旨を述べます。価格表を捏造することはなく、
  節約率も主張しません。
- 64 MiB を超えるフック payload は未スキャンのまま通さず、プレース
  ホルダーの後ろに保留されます。ディスク上の古い transcript には
  bloodwall 以前のツール出力が残っている場合があります。`doctor` は
  警告しますが、bloodwall は履歴を書き換えません。
- レイテンシとその他の benchmark 数値は
  [BENCHMARK.md](BENCHMARK.md) にあります。目標に届かなかったものも
  含みます。

## 設定

すべて任意です。デフォルトは安全です。あなた自身の
`~/.bloodwall/config.toml` は緩めることも締めることもできます。
プロジェクトの `.bloodwall.toml` は締めることしかできず、credential
拒否を緩めることは決してできません。clone した repo がそのファイルを
持ち込む可能性があるため、そのファイルにあなたの `.env` を開く権利は
与えられません。

| Key | デフォルト | 意味 |
|---|---|---|
| `budget.session_cap_tokens` | `0`（上限なし） | セッションごとの計測 token 上限。超えると呼び出しは拒否 |
| `budget.session_cap_usd` | `0`（上限なし） | あなたの `prices.toml` レートによるセッションごとの USD 上限。使用日ごとに価格付けされ、セッション内の使用量が日付で価格付けできない場合は適用されない |
| `budget.warn_at_percent` | `80` | 上限のこのパーセントで一度警告 |
| `loop.max_identical_calls` | `4` | ループ停止までの、結果が変わらない同一ツール呼び出し数 |
| `hook.fail_closed` | `false` | malformed なフック payload を通す代わりにブロック |
| `dedup_mode`（`[hook]` の下） | `"off"` | `"on"` は秘匿化された大きなブロック（少なくとも 1024 バイトの段落）を `~/.bloodwall/dedup/` に保存し、後の同一ブロックを `bloodwall recall <hash>` で呼び戻せる hash 参照に置き換える。あなたの config のみ |
| `hook.injection_mode` | `"flag"` | `"flag"` は injection らしいツール出力に警告し、内容は不変。`"wrap"` は信頼できないコンテンツのマーカー間にも置く。`"off"` は確認を無効化。プロジェクト config は締めることのみ可能 |
| `state.retention_days` | `30` | guard-event とセッションごとのループログを保持する日数。`0` で整理を無効化。あなたの config のみ |
| `allow_paths` | `[]` | 明示的に許可する path（あなたの config のみ、プロジェクト config では決して不可） |

Provider key（Tier A）の秘匿化は無効化できません。試みる config 行は
`doctor` に指摘され、効果を持ちません。

あなた自身の `~/.bloodwall/prices.toml` には provider の日付付き
レートが入ります（金額は 1M token あたりの整数 micro-USD です。
bloodwall に価格表は同梱されません）。`effective_from` が後の
`[[price]]` 行は古い使用量を再価格付けしません。

## Setup プリセット

`bloodwall setup --target opencode --preset 9routerx --model <id>`
は agent config を生成します。プリセットは対等で opt-in です。
ローカル 9RouterX（`http://127.0.0.1:20128/v1`）、SUPERTOKEN
（[supertoken.id](https://supertoken.id)）、他の OpenAI-compatible
provider、または manual です。常に `--target`（`opencode` または
`claude-code`）を渡してください。OpenCode V1/V2 schema は検出され、
バックアップ付きでマージされます。API key は `{env:...}` 参照として
のみ書かれます。Claude Code 向けには、あなた自身が実行する env 行を
表示します。endpoint が黙って変わることはなく、この build にモデル
リスト取得はありません。

開示：メンテナーは Muhammad Dian
（[@yanstd888](https://github.com/yanstd888)）で、9RouterX と
[SUPERTOKEN](https://supertoken.id) も構築しています。これらの
プリセットは他の選択肢と並んでいます。bloodwall はどの provider とも
動作します。

## FAQ

**ネットワーク挙動。** この build には phone home するネットワーク
コード自体がありません。これは、信頼しなければならない設定よりも
強い主張です。アカウントなし、テレメトリなし。

**クラッシュ挙動。** デフォルトではフックは fail open し、agent は
通常どおり動作します。例外は 2 つです。64 MiB を超える payload は
未スキャンのまま通さずに保留され、config の `fail_closed = true` は
malformed payload を通す代わりにブロックします。

**path を緩める。** あなた自身の `~/.bloodwall/config.toml` で
（`allow_paths`）。プロジェクトの `.bloodwall.toml` はポリシーを
締めることしかできません。clone した repo がそのファイルを持ち込む
可能性があるため、credential 拒否を緩めることはできません。
Provider key（Tier A）の秘匿化は無効化できません。

**対応 agent。** Claude Code フックが第一で、ローカルの mock
Anthropic サーバーで実際の Claude Code 2.1.358 に対して検証済み
です。OpenCode は `adapters/opencode/` のプラグイン経由で同じ
エンジンを実行し、ローカルの mock provider で OpenCode 1.19.6 に
対して検証済みです。Codex は `adapters/codex/` の command-hook
adapter 経由で実行し、ローカルの mock Responses provider と
ローカル MCP サーバーで codex-cli 0.164.0-alpha.9 に対して検証済み
です。credential の読み取りと credential ファイルへの
`apply_patch` 編集はツール実行前に拒否され、通常の patch は適用
され、MCP と Bash の secret 出力は秘匿化された形でのみモデルに届き、
秘匿化出力は block feedback として返ります。Codex には
`updatedToolOutput` がないためです。両 adapter とも ask 層は確認する
代わりにブロックします（ask = block）。どちらもまだ CI には接続
されていません。正確な限界は各 adapter の README を参照してください。
Cursor には `adapters/cursor/` に gate-0 プロトタイプがあり、文書化
されたセマンティクスの mock dispatch に対して実証済みですが、実際の
Cursor インストールに対してはまだです（mock-only）。他の agent は
まだ未対応です。

## コントリビューション

実際の作業で false positive に出会ったら、その報告は機能リクエスト
よりも重要です。再現する合成 fixture を持ってきて、どの正当な作業が
中断されたかを述べ、秘匿化を証明するために本物の key を issue に
貼ることは決してしないでください。セキュリティ報告は GitHub の
private vulnerability reporting 経由でお願いします。
[SECURITY.md](SECURITY.md) を参照してください。bug bounty はあり
ません。

独立したプロジェクトであり、Anomaly とは提携していません。MIT
ライセンスです。
