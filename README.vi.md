![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | **🇻🇳 Tiếng Việt** | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall là tường lửa bảo mật agent cho hook Claude Code** — tường lửa
giữa coding agent của bạn và model. Được viết bằng
[ngôn ngữ lập trình Blood](https://github.com/anomalyco/blood), nó kết
hợp redaction secret, credential guard, quét bảo mật MCP và guard chi
phí token trong một binary cục bộ duy nhất.

bloodwall là một hook cục bộ, một binary duy nhất cho coding agent.
Secret trong output của tool được redact trước khi model đọc, file
credential bị từ chối trước khi tool mở, vòng lặp mất kiểm soát và chi
tiêu token của session bị phanh lại, còn MCP server và skill được quét
và hash-pin trước khi bạn cài. Không tài khoản, không telemetry, và bản
build này không thực hiện bất kỳ lời gọi mạng nào.

**Claude Code trước, OpenCode và Codex qua adapter.** Hợp đồng hook được
chứng minh trên Claude Code; OpenCode (`adapters/opencode/`) và Codex
(`adapters/codex/`) chạy cùng engine, mỗi cái được xác minh với runtime
thật của nó bằng mock provider cục bộ. Một prototype adapter Cursor
(`adapters/cursor/`) chỉ được xác minh bằng mock, chưa phải với bản cài
Cursor thật. Các agent khác chưa được hỗ trợ (xem FAQ).

> Trạng thái: **v0.3.5** (2027-01-01). Adapter Codex, dedup có thể đảo
> ngược (opt-in, tắt theo mặc định) và tăng cứng shell/scan, trên nền
> v0.3.3. Được bao phủ bởi 190 test của package.
> `bloodwall version` báo `0.3.5`.
> Build từ source cần Blood 0.0.30 và Clang 16+ (Clang 18+ trên Linux/macOS arm64 hoặc Apple Clang 17+ trên macOS arm64).

| Nền tảng | Xác minh |
|---|---|
| Linux x86_64 | Claude Code 2.1.358 thật với mock Anthropic server cục bộ |
| Linux arm64 | Build, test và smoke-run xanh trong CI |
| macOS arm64 | Build, test và smoke-run xanh trong CI |
| Windows x86_64 | Build, test và smoke-run xanh trong CI (Blood gọi target Windows là experimental ở upstream) |

OpenCode 1.19.6 và codex-cli 0.164.0-alpha.9 được xác minh với mock
provider cục bộ; Cursor chỉ xác minh bằng mock. Binary phát hành là các
artifact CI đó.

## Cài đặt

Linux/macOS, một dòng. Script tải binary phát hành cho nền tảng của bạn,
xác minh checksum với `SHA256SUMS.txt` của bản phát hành (không khớp thì
không cài gì cả) và đặt vào `~/.local/bin/bloodwall`. Hãy đọc nó trước
khi pipe vào shell; lời khuyên đó áp dụng cho mọi installer, kể cả cái
này. Nó nằm trong repo này dưới tên `install.sh`, dạng ghim phiên bản là
`sh install.sh v0.3.5`. Để nâng cấp, chạy lại installer; nó thay binary
tại chỗ và không đụng hook hay config của bạn. Thêm `--init` nếu bạn cũng
muốn nó merge hook và chạy `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # check everything is wired up (also prunes expired state)
```

Windows (PowerShell): `install.ps1` trong repo này làm điều tương tự vào
`%LOCALAPPDATA%\Programs\bloodwall`, checksum trước. Tải xuống, đọc, rồi
`.\install.ps1`.

Muốn làm thủ công? Tải binary cho nền tảng của bạn (`linux-x86_64`,
`linux-arm64`, `macos-arm64` hoặc `windows-x86_64.exe`) cùng
`SHA256SUMS.txt` từ trang phát hành, xác minh checksum file bạn đã tải.
Từ v0.3.1, các bản phát hành còn kèm attestation build-provenance của
GitHub cho mỗi binary; nếu đã cài GitHub CLI, hãy kiểm tra file được
build ở đâu trước khi chạy:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Sau đó đưa nó lên `PATH` với tên đơn giản `bloodwall` (để `init` ghi tên
ổn định đó vào cài đặt hook, không phải tên file tải có phiên bản), rồi
cài hook. `init` là idempotent, không đụng các hook khác của bạn và từ
chối cài đặt JSON không hợp lệ thay vì ghi đè. `bloodwall init --remove`
chỉ gỡ các mục của bloodwall. Từ source:
`blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## Nó làm gì: redaction secret, credential guard, quét MCP

**Redaction.** Ruleset v1 bao phủ key của nhà cung cấp AI (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), token dev/infra (GitHub, GitLab, npm, PyPI, AWS, Stripe,
Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean, webhook
secret) và các trường hợp cấu trúc: block private-key, JWT, mật khẩu
connection-string, header bearer, phép gán env entropy cao. Key có thể
công bố và định danh như `hf_model_name` không bị đụng. Trên corpus tổng
hợp đóng băng, recall là 35/35 trên các tier với 0 false positive trên
10k dòng sạch; xem [BENCHMARK.md](BENCHMARK.md) để biết điều đó chứng
minh và không chứng minh điều gì.

**Guard trước khi thực thi.** Đọc `.env*` (trừ `.env.example`),
`~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` hoặc kho token đã biết
bị từ chối qua cả tool Read và các lệnh đọc shell rõ ràng. Lệnh phá hoại
hỏi trước: xóa đệ quy ngoài thư mục build, `git reset --hard`,
`git push --force` (không phải `--force-with-lease`), `chmod 777` đệ
quy, SQL phá hoại, pipe một bản tải vào shell. Lệnh mà bloodwall không
thể tokenize một cách tự tin sẽ hỏi thay vì chạy mà không được thấy.
Cùng một tool với đối số giống hệt nhau hơn 4 lần mà kết quả không đổi
sẽ bị dừng như vòng lặp. Giới hạn ngân sách tùy chọn theo token đo được,
hoặc theo USD với tỷ giá từ `prices.toml` có ngày tháng của chính bạn,
cảnh báo ở 80% và từ chối khi vượt giới hạn; mặc định không đặt giới hạn.

**Dedup có thể đảo ngược (opt-in, tắt theo mặc định).** Trong config của
bạn (`~/.bloodwall/config.toml`), đặt `dedup_mode = "on"` dưới `[hook]`.
Một block lớn trong output của tool — đoạn văn ngăn bằng dòng trống, ít
nhất 1024 byte — lần đầu đi qua đầy đủ và văn bản đã redact của nó được
lưu cục bộ theo hash dưới `~/.bloodwall/dedup/` (chỉ chủ sở hữu). Block
giống hệt sau đó được thay bằng tham chiếu
`[bloodwall dedup: repeated block <hash> ...]`, và
`bloodwall recall <hash>` in chính xác bản gốc đã redact đã lưu. Chỉ văn
bản đã redact được lưu, nên recall không thể hồi sinh secret; output bị
gắn cờ giống injection không bao giờ bị dedup; `.bloodwall.toml` của dự
án không thể bật hay tắt nó. Chỉ lặp lại chính xác mới tiết kiệm được.

**Mới trong v0.3.5.**

Những điều sau là một phần của binary v0.3.5:

- **Outbound secret guard.** Viết một secret literal vào file
  (Write/Edit/apply_patch) bị từ chối, gửi nó qua lệnh mạng
  (curl/wget/ssh/rsync và tương tự) bị từ chối, và secret trong đối số
  WebFetch/MCP hỏi trước. Tham chiếu env-var và placeholder được qua;
  viết vào file credential như `.env` vẫn chỉ hỏi. Phát hiện vòng lặp
  cũng bắt dao động A-B-A-B, không chỉ lặp giống hệt.
- `bloodwall explain -- rm -rf src` in quyết định, loại quy tắc và lựa
  chọn thay thế an toàn hơn mà không thực thi gì; `bloodwall verify`
  chạy corpus guard tích hợp (54 trường hợp tấn công + sạch) qua cùng
  các quyết định.
- **Scan** cũng kiểm tra package Blood (`package.blood` /
  `workspace.blood` / source `.blood`: thiếu `caps` — caps bị bỏ qua cho
  phép mọi truy cập host cục bộ trong Blood — caps Net/Process/Db rộng
  và Grants, dependency Git không pin hoặc pin theo branch,
  `allow_ffi`/`allow_callbacks`, dependency crypto/TLS chưa kiểm toán,
  dependency MCP-suite sớm, toolchain không pin, `std.Unsafe` / FFI
  trong source).
- **Bảy tăng cường guard:** `bloodwall scan --cap-diff OLD NEW` liệt kê
  capability mà bản cập nhật manifest thêm vào; `blood pkg add` và
  `blood toolchain install` hỏi trước (Blood không có registry trung
  tâm); `doctor` kiểm tra pin toolchain của manifest (binary không được
  thực thi: no-exec); quét MCP nối các mô tả tool để bắt cụm instruction
  bị chia giữa chúng (split-payload); sau khi một session vừa đọc dữ
  liệu riêng tư vừa nhận nội dung bị gắn cờ injection, các lời gọi ra
  ngoài bị từ chối (hình dạng rò rỉ lethal-trifecta); câu hỏi lệnh phá
  hoại trước tiên lưu snapshot worktree có giới hạn dưới
  `~/.bloodwall/snapshots/` (độ sâu 2, <=200 file, <=8 MiB, bỏ qua tên
  credential; là bản sao file, không phải git stash); `init` cài hook
  UserPromptSubmit chặn secret literal được dán trước khi nó vào
  transcript (chỉ ghi loại, không bao giờ ghi giá trị).
- **Thêm audit/guard trong v0.3.5:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, guard ghi bền vững (bộ nhớ agent, cài đặt, shell rc, git config), guard cài đặt chống package ảo giác và từ chối `git add` rõ ràng tệp thông tin xác thực.

**Quét và báo cáo.** `bloodwall scan` kiểm tra config MCP, `SKILL.md`,
`AGENTS.md`, cài đặt agent và package Blood trước khi cài: secret nhúng
(loại và vị trí, không bao giờ giá trị), văn bản instruction-override,
yêu cầu credential, khả năng rò rỉ, download-to-shell, instruction
zero-width ẩn, quyền rộng, MCP từ xa không có auth rõ ràng. Mục sạch
được hash-pin; mô tả thay đổi sau đó là phát hiện `pin-changed` mức cao,
và `--accept-pins` là cách duy nhất để phê duyệt. `bloodwall report`
tổng hợp token đo được theo model và lớp cache từ transcript Claude Code
cộng số lượng guard-event. Chi phí chỉ đến từ bảng giá có ngày tháng bạn
cung cấp (`~/.bloodwall/prices.toml`); nếu không, báo cáo hiển thị token
và nói rõ như vậy. Định giá theo ngày sử dụng.

## Tường lửa hook Claude Code hoạt động thế nào

bloodwall là hook, không phải proxy. Claude Code gọi nó trước và sau mỗi
tool; nó trả lời bằng một quyết định hoặc thay thế cùng hình dạng. Mặc
định nó fail open (exit 0, không output) với mọi thứ sạch, hỏng hoặc
không rõ, với hai ngoại lệ có chủ đích: payload trên 64 MiB bị giữ lại
thay vì qua mà không quét, và config opt-in `fail_closed = true` khiến
payload hỏng bị chặn thay vì qua. Blood là pre-alpha và TLS cùng crypto
của nó chưa được kiểm toán, nên bloodwall không bao giờ kết thúc TLS và
không bao giờ giữ API key của bạn. Định tuyến gateway thuộc về gateway
cục bộ như [9RouterX](https://github.com/yanstd888/9routerx); bloodwall
bảo vệ những gì model đọc và những gì có thể chạy tiếp theo. Trạng thái
nằm trong `~/.bloodwall/` (config, `events.jsonl` không có secret,
`pins.json`); `BLOODWALL_HOME` ghi đè nó.

## Hạn chế trung thực (prompt injection, ngân sách, độ trễ)

- Output từ lời gọi tool thất bại không thể viết lại qua hook. Chặn
  PreToolUse là phòng thủ chính ở đó.
- Phát hiện injection là heuristic. Output của tool đạt 5+ điểm trên các
  tín hiệu có trọng số nhận cảnh báo nội dung không đáng tin cho model
  và một sự kiện `quarantine`. Mặc định `hook.injection_mode = "flag"`
  giữ nguyên nội dung; opt-in `"wrap"` còn spotlight output bị gắn cờ.
  Injection bị bỏ sót sẽ qua không dấu trong mọi chế độ; không gì ở đây
  chặn mọi injection.
- Key `st-` của SUPERTOKEN chưa có pattern riêng: hình dạng key chính
  xác chưa được xác minh, nên không đoán cái nào. Token `st-...` trần
  trong output sẽ qua; cái nằm trong phép gán trông giống credential
  (`SUPERTOKEN_API_KEY=st-...`) vẫn bị quy tắc generic-secret bắt.
- Giới hạn ngân sách đếm token đo được, hoặc USD theo tỷ giá từ
  `prices.toml` có ngày tháng của chính bạn (`budget.session_cap_usd`).
  Không có dòng giá dùng được cho một model trong session thì giới hạn
  USD không được thực thi và `doctor`/`report` nói rõ. Không bảng giá
  nào bị bịa ra, và không phần trăm tiết kiệm nào được tuyên bố.
- Payload hook trên 64 MiB bị giữ sau placeholder thay vì qua mà không
  quét. Transcript cũ trên đĩa có thể vẫn giữ output tool trước
  bloodwall; `doctor` cảnh báo, bloodwall không viết lại lịch sử.

## Cấu hình

Tất cả tùy chọn. Mặc định an toàn. `~/.bloodwall/config.toml` của bạn có
thể nới lỏng hoặc siết chặt; `.bloodwall.toml` của dự án chỉ có thể siết
chặt, không bao giờ nới lỏng việc từ chối credential. Repo đã clone có
thể kèm file đó, nên nó không được bỏ từ chối `.env` của bạn.

| Khóa | Mặc định | Ý nghĩa |
|---|---|---|
| `budget.session_cap_tokens` | `0` (không giới hạn) | Giới hạn token đo được mỗi session; vượt qua, lời gọi bị từ chối |
| `budget.session_cap_usd` | `0` (không giới hạn) | Giới hạn USD mỗi session theo tỷ giá `prices.toml` của bạn, định giá theo ngày sử dụng; không thực thi khi bất kỳ mức sử dụng nào trong session không định giá được theo ngày |
| `budget.warn_at_percent` | `80` | Cảnh báo một lần ở phần trăm giới hạn này |
| `loop.max_identical_calls` | `4` | Lời gọi tool giống hệt không đổi kết quả trước khi dừng vòng lặp |
| `hook.fail_closed` | `false` | Chặn payload hook hỏng thay vì cho qua |
| `dedup_mode` (dưới `[hook]`) | `"off"` | `"on"` lưu block lớn đã redact (đoạn ít nhất 1024 byte) và thay block giống hệt sau đó bằng tham chiếu hash gọi lại được qua `bloodwall recall <hash>`; chỉ config của bạn |
| `hook.injection_mode` | `"flag"` | `"flag"` cảnh báo output giống injection; `"wrap"` còn đánh dấu; `"off"` tắt kiểm tra. Config dự án chỉ có thể siết chặt |
| `state.retention_days` | `30` | Số ngày giữ guard event và log vòng lặp session; `0` tắt việc cắt tỉa. Chỉ config của bạn |
| `allow_paths` | `[]` | Đường dẫn bạn cho phép rõ ràng (chỉ config của bạn, không bao giờ config dự án) |

Redaction key nhà cung cấp (Tier A) không thể tắt; dòng config cố làm
vậy bị `doctor` gắn cờ và không có tác dụng. `~/.bloodwall/prices.toml`
của bạn: số tiền là micro-USD nguyên trên 1M token; sao chép tỷ giá có
ngày tháng của nhà cung cấp, không bảng giá nào đi kèm bloodwall.

## Preset thiết lập

`bloodwall setup --target opencode --preset 9routerx --model <id>` tạo
config agent. Các preset ngang hàng và opt-in: 9RouterX cục bộ
(`http://127.0.0.1:20128/v1`), SUPERTOKEN, nhà cung cấp tương thích
OpenAI khác, hoặc thủ công. Luôn truyền `--target` (`opencode` hoặc
`claude-code`); đó là điều quyết định config của agent nào được viết.
Schema OpenCode V1/V2 được phát hiện và merge kèm backup; API key chỉ
được viết dưới dạng tham chiếu `{env:...}`. Với Claude Code, nó in các
dòng env để bạn tự chạy. Không endpoint nào thay đổi âm thầm, và bản
build này không lấy danh sách model.

Công bố: được duy trì bởi Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), người cũng xây 9RouterX và
[SUPERTOKEN](https://supertoken.id). Các preset đó nằm cạnh các lựa chọn
khác; bloodwall hoạt động với mọi nhà cung cấp.

## FAQ

**Hành vi mạng.** Bản build này không có code mạng để gọi về nhà, đó là
tuyên bố mạnh hơn một cài đặt bạn phải tin.

**Hành vi khi crash.** Mặc định hook fail open và agent chạy bình
thường. Hai ngoại lệ: payload trên 64 MiB bị giữ lại thay vì qua mà
không quét, và đặt `fail_closed = true` trong config khiến payload hỏng
bị chặn thay vì qua.

**Nới lỏng một đường dẫn.** Trong `~/.bloodwall/config.toml` của bạn
(`allow_paths`). `.bloodwall.toml` của dự án chỉ có thể siết chặt chính
sách; nó không thể nới lỏng việc từ chối credential, vì repo đã clone có
thể kèm file đó.

**Agent được hỗ trợ.** Hook Claude Code trước, vì đó là nơi hợp đồng
hook được chứng minh trong CI. OpenCode chạy cùng engine qua plugin
trong `adapters/opencode/`, xác minh ngày 2026-12-29 với OpenCode 1.19.6
bằng mock provider cục bộ. Codex chạy nó qua adapter command-hook trong
`adapters/codex/`, xác minh ngày 2026-12-30 với codex-cli 0.164.0-alpha.9
bằng mock Responses provider cục bộ và MCP server cục bộ. Cursor có
prototype gate-0 trong `adapters/cursor/`; được chứng minh với mock
dispatch của ngữ nghĩa hook đã tài liệu hóa, chưa phải bản cài Cursor
thật. Các agent khác chưa được hỗ trợ.

## Đóng góp

Nếu bạn gặp false positive trong công việc thật, báo cáo đó quan trọng
hơn yêu cầu tính năng: mang theo fixture tổng hợp tái tạo nó, nói công
việc hợp lệ nào bị gián đoạn, và không bao giờ dán key thật vào issue để
chứng minh điểm về redaction. Báo cáo bảo mật đi qua GitHub private
vulnerability reporting; xem [SECURITY.md](SECURITY.md). Không có bug
bounty.

Dự án độc lập, không liên kết với Anomaly. Giấy phép MIT.
