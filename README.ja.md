![bloodwall](assets/banner.png)

[English](README.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | [Português](README.pt-BR.md) | **日本語**

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall は Claude Code hooks 向けの agent security firewall です** —
コーディングエージェントとモデルの間に入るファイアウォールです。
[Blood programming language](https://github.com/anomalyco/blood)
で書かれており、secret redaction、credential guard、MCP security
scanning、token cost guard を一つのローカルバイナリにまとめています。

bloodwall はコーディングエージェント向けのローカルな単一バイナリの
hook です。ツール出力中のシークレットはモデルが読む前にマスキングされ、
認証情報ファイルはツールが開く前に拒否され、暴走ループとセッションの
トークン消費にはブレーキがかかり、MCP サーバーとスキルはインストール
前にスキャンされ hash-pinning されます。アカウントは不要、telemetry
はなく、このビルドはネットワーク呼び出しを一切行いません。

> ステータス: **v0.3.1、四プラットフォーム対応。** 小規模なリリースです:
> 検証済みインストールスクリプト、release provenance
> attestation、デモ GIF、CI で毎週実行される Claude Code harness。
> これらは v0.3.0 で出荷された 五回の再監査（レポート `REAUDIT-1.md`
> から `REAUDIT-5.md`）の上に積み重なっています。`bloodwall version` は
> `0.3.1` を報告します。Linux x86_64 はローカルのモック Anthropic
> サーバーを用いて実際の Claude Code 2.1.358 に対して検証済みです。
> Linux arm64、macOS arm64、Windows x86_64 は CI でビルド、テスト、
> スモーク実行がすべてグリーンであり、リリースバイナリはその CI
> アーティファクトです。Blood は Windows ターゲットを upstream で
> experimental と位置づけています。ソースからのビルドには Blood
> 0.0.26 と Clang 16+ が必要です。

## 目次

- [動作確認](#動作確認)
- [インストール](#インストール)
- [機能](#機能-シークレットマスキング-認証情報ガード-mcpスキャン)
- [仕組み](#claude-code-hook-firewall-の仕組み)
- [正直な制限事項](#正直な制限事項-プロンプトインジェクション-予算-レイテンシ)
- [セットアッププリセット](#セットアッププリセット)
- [FAQ](#faq)
- [コントリビューション](#コントリビューション)

## 動作確認

![bloodwall demo](assets/demo.gif)

`./demo.sh` は合成フィクスチャでフロー全体を数秒で実行します
（POSIX shell。Windows では代わりに以下の例を
`bloodwall.exe hook` にパイプしてください）。核となる瞬間は次のとおりです:

```text
$ echo '{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_response":{"stdout":"API_KEY: Xk9mQ2wZ8rT5vN3bY7cL4dF6 done","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' | bloodwall hook
{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"bloodwall redacted 1 secret(s) from this tool output before you read it: generic-secret. ...","updatedToolOutput":{"stdout":"API_KEY: [bloodwall: redacted generic-secret] done", ...}}}
```

この置き換えこそが仕掛けのすべてであり、同時に制約でもあります:
形状がエージェントランタイムの送ったものと構造上バイト単位で一致しなければ、
Claude Code はそれを無視し、モデルは元の内容を読みます。だからこそ
サポートするすべての形状はドキュメントだけでなく記録済みの実際の
ペイロードに裏付けられており、未知のプレーンな形状は形状を保持したまま
マスキングされ、安全に書き換えられない形状（画像ペイロード）だけが
そのまま通過し、大きすぎるペイロードは通過させずに差し止められます。

## インストール

Linux/macOS、一行です。スクリプトはお使いのプラットフォーム向けの
リリースバイナリをダウンロードし、リリースの
`SHA256SUMS.txt` に対して検証し（不一致の場合は何もインストール
されません）、`~/.local/bin/bloodwall` に配置します。シェルにパイプする
前に読んでください。その助言はあらゆるインストーラーに当てはまり、
これも例外ではありません。スクリプトはこのリポジトリに `install.sh`
として置かれており、バージョン固定の形式は `sh install.sh v0.3.1`
です。hooks のマージと `doctor` の実行も行わせたい場合は `--init` を
追加してください。

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

Windows（PowerShell）: このリポジトリの `install.ps1` が同じことを
`%LOCALAPPDATA%\Programs\bloodwall` に対して行います。チェックサムが
先です。ダウンロードして、読んでから、`.\install.ps1` を実行してください。

手作業の方が好みですか？ お使いのプラットフォーム向けのバイナリ
（`linux-x86_64`、`linux-arm64`、`macos-arm64`、または
`windows-x86_64.exe`）と `SHA256SUMS.txt` をリリースページから
ダウンロードしてください。ダウンロードした一つのファイルを検証してください。
v0.3.1 以降のリリースには各バイナリに対する GitHub
build-provenance attestation も付属します。GitHub CLI がインストール
されていれば、実行前にファイルがどこでビルドされたかを確認できます:

```sh
gh attestation verify bloodwall-v0.3.1-linux-x86_64 --repo yanstd888/bloodwall
```

次に、それを素の名前 `bloodwall` で `PATH` 上に移動し
（`init` がバージョン付きのダウンロードファイル名ではなく、その安定した
名前を hook 設定に記録するようにするためです）、その後 hook を
インストールしてください。

Linux:

```sh
grep 'bloodwall-v0.3.1-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.1-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

macOS（同じ流れで、`sha256sum` の代わりに `shasum` を使います）:

```sh
grep 'bloodwall-v0.3.1-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.1-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows（PowerShell。表示されたハッシュを
`bloodwall-v0.3.1-windows-x86_64.exe` の行（`SHA256SUMS.txt` 内）と比較し、次にファイルを
`PATH` 上のフォルダー内で `bloodwall.exe` にリネームしてください）:

```powershell
(Get-FileHash .\bloodwall-v0.3.1-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.1-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
bloodwall init; bloodwall doctor
```

`~/.local/bin`（または Windows のフォルダー）がまだ `PATH` 上に
ない場合は、先に追加するか、リネームしたバイナリへのフルパスで
`init` を実行してください。

すべてのビルドは汎用的な CPU 下限を使用するため、古い x86_64 および
arm64 マシンが AVX2 や Graviton2 の要件によって締め出されることは
ありません。Windows では `%USERPROFILE%` のホーム解決、バックスラッシュの
認証情報パス、`bloodwall.exe` の hook エントリに対応しています。

`init` は冪等で、他の hooks には手を触れず、不正な JSON 設定は
上書きせずに拒否します。`bloodwall init --remove` は bloodwall の
エントリだけをアンインストールします。ソースからは:
`blood test && BLOOD_CPU=generic blood build -o bloodwall`
（リリースバイナリが使う汎用 CPU 下限です。これがないと、ビルドが
コピー先マシンよりも新しい CPU を要求する可能性があります）。

## 機能 シークレットマスキング 認証情報ガード MCPスキャン

**Redaction。** Ruleset v1 は AI プロバイダーのキー（Anthropic、
OpenAI、OpenRouter、Groq、Google、Hugging Face、xAI、Replicate、
Fireworks）、dev/infra トークン（GitHub、GitLab、npm、PyPI、AWS、
Stripe、Slack、SendGrid、Twilio、Telegram、Shopify、DigitalOcean、
webhook secrets）、そして構造的なケースをカバーします: private-key
ブロック、JWT、接続文字列のパスワード、bearer ヘッダー、高エントロピーの
env 代入。公開可能なキーや `hf_model_name` のような識別子は手つかずの
ままです。凍結された合成コーパスでは、recall は全 tier 通して 35/35、
false positive はクリーンな行あたり 0 でした（10k 行あたり）。これが何を証明し、
何を証明しないかは [BENCHMARK.md](BENCHMARK.md) を参照してください。

**実行前ガード。** `.env*`（`.env.example` を除く）、`~/.ssh/`、
`~/.aws/credentials`、`*.pem`、`id_*`、既知のトークンストアの読み取りは、
Read ツール経由でも明らかなシェル読み取り経由でも拒否されます。破壊的な
コマンドはまず確認を求めます: ビルドディレクトリ外の再帰削除、
`git reset --hard`、`git push --force`（`--force-with-lease` は除く）、
再帰的な `chmod 777`、破壊的な SQL、ダウンロードをシェルにパイプする
こと。bloodwall が自信を持ってトークン化できないコマンドは、見えない
まま実行されるのではなく確認を求めます。同じツールが同一引数で、
結果が変わらないまま 4 回を超えて使われると、ループとして停止されます。
任意の予算上限は実測トークンで、80% で警告し、上限を超えると拒否します。
デフォルトでは上限は設定されていません。

**スキャンとレポート。** `bloodwall scan` はインストール前に MCP 設定、
`SKILL.md`、`AGENTS.md`、エージェント設定をチェックします:
埋め込まれたシークレット（種類と場所のみ、値は決して表示しません）、
instruction-override テキスト、認証情報の要求、流出の可能性、
download-to-shell、隠れた zero-width の指示、広範な権限、目に見える
認証のない remote MCP。クリーンな項目は hash-pinning され、後で
description が変わると high の `pin-changed` finding となり、
`--accept-pins` がそれを承認する唯一の方法です。ピン留めされた symlink の
付け替えも対象になります。`bloodwall report` は Claude Code の
transcript からモデルごと・キャッシュクラスごとの実測トークンと
guard-event の件数を集計します。コストは、あなたが提供する日付付き
価格表からのみ表示されます。そうでなければレポートはトークンを表示し、
その旨を明記します。

## Claude Code hook firewall の仕組み

bloodwall は proxy ではなく hook です。Claude Code が各ツールの前後に
呼び出し、判定か、同じ形状の置き換えで応答します。デフォルトでは、
クリーンなもの、不正なもの、未知のものに対しては fail open
（exit 0、出力なし）しますが、意図的な例外が二つあります: 64 MiB を
超えるペイロードは未スキャンのまま通過させずに差し止められ、opt-in の
`fail_closed = true` 設定では不正なペイロードが通過ではなくブロック
されます。Blood は pre-alpha で、その TLS と crypto は未監査のため、
bloodwall は TLS を終端せず、あなたの API キーを保持することも決して
ありません。ゲートウェイのルーティングは
[9RouterX](https://github.com/yanstd888/9routerx) のようなローカル
ゲートウェイの担当です。bloodwall はモデルが読むものと、次に実行して
よいものを守ります。状態は `~/.bloodwall/`（config、シークレットを
含まない `events.jsonl`、`pins.json`）に置かれ、`BLOODWALL_HOME` で
上書きできます。

## 正直な制限事項 プロンプトインジェクション 予算 レイテンシ

- 失敗したツール呼び出しの出力は hook 経由では書き換えられません。
  そこでは PreToolUse によるブロックが主な防御です。
- Injection 検出はヒューリスティックであり、hook quarantine はまだ
  構築されていません。ここにあるものであらゆる injection をブロック
  できるものはありません。
- SUPERTOKEN の `st-` キーにはまだ専用パターンがありません:
  正確なキーの形状が未検証のため、推測はしません。出力中の素の
  `st-...` トークンはそのまま通過します。認証情報らしく見える代入
  （`SUPERTOKEN_API_KEY=st-...`）の中にあるものは、generic-secret
  ルールで依然として捕捉されます。
- 予算上限はドルではなく実測トークンを数えます。価格表を捏造することは
  なく、節約率を主張することもありません。cost-delta と task-success の
  ベンチマークはまだ測定されていません。
- Symlink のターゲットは Read/Edit/Write とシェルの reader コマンドに
  ついて解決されます。まだ存在しないパスは字句的に判定されます。
  ループの fingerprint は正規化された引数 JSON を使うため、キー順序や
  整形の空白でカウントがリセットされることはありません。
- Grep/WebFetch やその他の未知のツール形状は、レスポンスがプレーンな
  オブジェクト、配列、文字列である場合、形状を保持したままマスキング
  されます。画像ペイロードはいずれにせよ手つかずのままです。
  `report --days` の境界は UTC です。
- 64 MiB を超える hook ペイロードは未スキャンのまま通過させる代わりに
  プレースホルダーの背後に差し止められます。より小さい出力で再実行
  してください。Cookie ヘッダーは、認証情報らしく見える最初のペアから
  ヘッダーの末尾までマスキングされ、ページネーションカーソル
  （`page_token` など）は、ページングが機能し続けるよう意図的に
  読めるまま残されます。
- ディスク上の古い transcript には bloodwall 以前のツール出力が
  残っている可能性があります。`doctor` は警告しますが、bloodwall は
  履歴を書き換えません。
- 256 KiB の大きな出力は p50 約 58–73 ms と測定され
  （v0.1.0）、50 ms の p95 目標を逃しました。v0.3.0 バイナリは同じコーパスを
  p50 16.30 ms / p95 21.05 ms で再実行しました
  （一回の実行、共有 VM — 報告値であり、保証ではありません）。
  1 MiB では、単語形状の出力は中央値約 58 ms で探査されます。
  1 MiB の目標は主張しません。数値と方法は
  [BENCHMARK.md](BENCHMARK.md) にあります。

## セットアッププリセット

`bloodwall setup --target opencode --preset 9routerx --model <id>`
はエージェント設定を生成します。プリセットは対等な立場で opt-in です:
9RouterX local（`http://127.0.0.1:20128/v1`）、SUPERTOKEN、
別の OpenAI-compatible プロバイダー、または manual。常に `--target`
（`opencode` または `claude-code`）を渡してください。それが、どの
エージェントの設定を書き込むかを決めます。OpenCode V1/V2 スキーマは
検出され、バックアップ付きでマージされます。API キーは `{env:...}`
参照としてのみ書き込まれます。Claude Code 向けには、あなた自身で実行する
env 行を表示します。エンドポイントが黙って変わることはなく、このビルドには
model-list の取得機能はありません。

開示: メンテナーは Muhammad Dian
（[@yanstd888](https://github.com/yanstd888)）で、9RouterX と
[SUPERTOKEN](https://supertoken.id) も開発しています。これらの
プリセットは他の選択肢の隣に並んでいます。bloodwall はどのプロバイダー
でも動作します。

## FAQ

**ネットワーク挙動。** このビルドには phone home するためのネットワーク
コードが存在しません。これは、信頼しなければならない設定よりも強い
主張です。

**クラッシュ時の挙動。** デフォルトでは hook は fail open し、エージェントは
通常どおり動作します。セッションを壊すガードはアンインストールされて
しまうため、エラー時には姿を消すよう構築されています。例外は二つです:
64 MiB を超えるペイロードは未スキャンのまま通過させずに差し止められ、
config で `fail_closed = true` を設定すると、不正なペイロードは通過
ではなくブロックされます。

**パスの緩和。** あなた自身の `~/.bloodwall/config.toml`
（`allow_paths`）で行います。プロジェクトの `.bloodwall.toml` は
ポリシーを厳しくすることしかできません（ループ/予算上限の引き下げ、
fail-closed）。認証情報の拒否を緩和することはできません。クローンした
リポジトリがそのファイルを同梱できてしまうからです。プロバイダーキー
（Tier A）のマスキングは無効化できません。それを試みる config 行は
`doctor` によって問題としてフラグが立てられ、効果はありません。

**対応エージェント。** まず Claude Code hooks です。hook 契約が証明
されているのがそこだからです。OpenCode は今日のところ設定生成が可能で、
その hook surface の配線は、仕様書から約束されるのではなく同じ方法で
検証できるようになるまで待ちます。

## コントリビューション

実際の作業で false positive に遭遇したら、その報告は機能リクエストよりも
重要です: それを再現する合成フィクスチャを持参し、どんな正当な作業が
中断されたかを述べ、redaction についての主張を証明するために本物のキーを
issue に貼ることは決してしないでください。セキュリティ報告は GitHub の
private vulnerability reporting 経由で行ってください。
[SECURITY.md](SECURITY.md) を参照してください。bug bounty はありません。

独立したプロジェクトであり、Anomaly とは提携していません。MIT ライセンスです。
