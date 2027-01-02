![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | **🇮🇩 Bahasa Indonesia** | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall adalah firewall keamanan agent untuk hook Claude Code** —
firewall antara coding agent Anda dan modelnya. Ditulis dalam
[bahasa pemrograman Blood](https://github.com/anomalyco/blood),
bloodwall menggabungkan redaksi secret, credential guard, pemindaian
keamanan MCP, dan penjaga biaya token dalam satu binary lokal.

Secret di output tool diredaksi sebelum model membacanya, file
credential ditolak sebelum tool membukanya, loop yang lepas kendali
dan pengeluaran token sesi diberi rem, dan server MCP serta skill
dipindai dan di-hash-pin sebelum Anda memasangnya. Tanpa akun,
tanpa telemetri, dan build ini tidak melakukan panggilan jaringan
sama sekali.

**Claude Code yang utama, OpenCode dan Codex lewat adapter.**
Kontrak hook terbukti di Claude Code; OpenCode
(`adapters/opencode/`) dan Codex (`adapters/codex/`) menjalankan
engine yang sama, masing-masing terverifikasi terhadap runtime
aslinya dengan mock provider lokal. Adapter Cursor
(`adapters/cursor/`) masih prototipe mock-only, belum terverifikasi
terhadap instalasi Cursor asli. Agent lain belum didukung.

> Status: **v0.3.5, rilis 2027-01-01.** Rilis guard: outbound
> secret guard, deteksi loop-cycle, `explain`/`verify`,
> audit manifest Blood dan bundle skill, session guard,
> persistence-write dan install guard dependensi baru, di
> atas v0.3.4. Binary v0.3.5 dicakup 190 package tests; corpus
> verify 54 kasus. Main (unreleased) di 200 tests;
> corpus verify 108 kasus.
> `bloodwall version` melaporkan `0.3.5`. Build dari source
> membutuhkan Blood 0.0.30 dan Clang 16+ (Clang 18+ di Linux arm64, atau Apple Clang 17+ di macOS arm64).
> Unreleased di main (belum di binary v0.3.5): toolchain
> Blood 0.0.30, gate ask-first `blood update`/`blood
> rewrite --apply`, audit launch-surface MCP (tag mutable,
> digest Docker, root terlalu luas, tumpukan secret-env),
> ask edit in-place beralamat baris yang bisa basi
> (`sed -i '5d'`, `perl -i` dengan kondisi `$. == N`; edit
> beralamat konten `sed -i 's/old/new/'` lewat), deny
> self-truncation (`cat f > f`; append dan file berbeda
> lewat), mismatch versi Blood vs pin toolchain
> `package.blood` di `scan --ci` (heuristik), dan guard
> perintah pencetak secret: `terraform output -json`,
> `gh auth token`, `docker inspect`,
> `kubectl config view --raw`, perintah cetak token cloud
> dan baca secret-manager ask dulu (`terraform output`
"> biasa, `docker ps`, `kubectl get pods` lewat), guard
> script tidak langsung (tulis/jalankan script lokal yang
> mereferensikan path credential ask dulu; inline
> julia/Rscript/tsx/swift/osascript dan awk getline
> dinilai), ask sapuan rekursif (`grep -r .`,
> `rg --hidden .`, `tar -cf out.tar .`, `git add -A`,
> `git commit -am`; subtree terarah lewat), ask
> NotebookEdit `notebook_path`, `BLOODWALL_HOME` relatif
> ditolak, dan fix redaksi many-secret (dump env 1 MiB
> ~1,8 dtk -> ~0,17 dtk p50 di VM audit).

| Platform | Verifikasi |
|---|---|
| Linux x86_64 | Claude Code 2.1.358 asli melawan mock server Anthropic lokal |
| Linux arm64 | Build, test, dan smoke-run hijau di CI |
| macOS arm64 | Build, test, dan smoke-run hijau di CI |
| Windows x86_64 | Build, test, dan smoke-run hijau di CI (Blood menyebut target Windows eksperimental di upstream) |

Binary rilis adalah artefak CI tersebut.

## Install

Linux/macOS, satu baris. Skrip mengunduh binary rilis untuk
platform Anda, memverifikasinya terhadap `SHA256SUMS.txt` rilis
(checksum tidak cocok = tidak ada yang terpasang), dan menaruhnya
di `~/.local/bin/bloodwall`. Baca skripnya sebelum mem-pipe ke
shell; saran itu berlaku untuk semua installer, termasuk yang ini.
Skripnya ada di repo ini sebagai `install.sh`, dan bentuk versi
terpin adalah `sh install.sh v0.3.5`. Untuk upgrade, jalankan lagi
installernya; binary diganti di tempat dan hook serta config Anda
tidak disentuh.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # menggabungkan hook ke settings Claude Code, dengan backup
bloodwall doctor  # memeriksa semuanya terhubung (juga memangkas state kedaluwarsa)
```

Windows (PowerShell): `install.ps1` di repo ini melakukan hal yang
sama ke `%LOCALAPPDATA%\Programs\bloodwall`, checksum lebih dulu.
Unduh, baca, lalu `.\install.ps1`.

Manual: unduh binary platform Anda (`linux-x86_64`, `linux-arm64`,
`macos-arm64`, atau `windows-x86_64.exe`) plus `SHA256SUMS.txt`
dari halaman rilis dan verifikasi file yang Anda unduh. Rilis
sejak v0.3.1 juga membawa attestation build-provenance GitHub untuk
setiap binary; dengan GitHub CLI, periksa asal build file sebelum
menjalankannya:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Lalu pindahkan ke `PATH` dengan nama polos `bloodwall` (agar
`init` mencatat nama stabil itu di settings hook, bukan nama file
unduhan berversi), lalu pasang hook-nya dengan `bloodwall init`
dan `bloodwall doctor`.

`init` idempoten, tidak mengganggu hook lain Anda, dan menolak
settings JSON yang tidak valid alih-alih menimpanya.
`bloodwall init --remove` hanya mencopot entri bloodwall. Dari
source: `blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## Apa yang dilakukan: redaksi secret, credential guard, scan MCP

**Redaksi.** Ruleset v1 mencakup key provider AI (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), token dev/infra (GitHub, GitLab, npm, PyPI, AWS,
Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean,
webhook secret), dan kasus struktural: blok private-key, JWT,
password connection-string, header bearer, assignment env
berentropi tinggi. Key publishable dan identifier seperti
`hf_model_name` tidak disentuh. Pada corpus sintetis beku,
recall-nya 35/35 lintas tier dengan 0 false positive per 10k baris
bersih; lihat [BENCHMARK.md](BENCHMARK.md) untuk batas klaimnya.

**Guard sebelum eksekusi.** Membaca `.env*` (kecuali
`.env.example`), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*`,
atau token store yang dikenal ditolak lewat Read tool maupun
pembacaan shell yang jelas. Perintah destruktif bertanya dulu:
hapus rekursif di luar direktori build, `git reset --hard`,
`git push --force` (bukan `--force-with-lease`), `chmod 777`
rekursif, SQL destruktif, mem-pipe unduhan ke shell. Perintah yang
tidak bisa ditokenisasi dengan yakin akan bertanya, bukan berjalan
tanpa terlihat. Tool yang sama dengan argumen identik lebih dari
4 kali tanpa hasil berubah dihentikan sebagai loop. Cap budget
opsional dalam token terukur, atau USD pada tarif dari
`prices.toml` bertanggal milik Anda sendiri, memperingatkan di
80% dan menolak melewati cap; tidak ada cap secara default.

**Scan dan report.** `bloodwall scan` memeriksa config MCP,
`SKILL.md`, `AGENTS.md`, dan settings agent sebelum dipasang:
secret tertanam (jenis dan lokasi, tidak pernah nilainya), teks
instruction-override, permintaan credential, dugaan eksfiltrasi,
download-to-shell, instruksi zero-width tersembunyi, izin luas,
MCP remote tanpa auth yang terlihat. Item bersih di-hash-pin;
deskripsi yang berubah kemudian adalah temuan `pin-changed`
tinggi, dan `--accept-pins` satu-satunya cara menyetujuinya.
`bloodwall report` mengagregasi token terukur per model dan kelas
cache dari transkrip Claude Code plus hitungan guard-event. Biaya
hanya muncul dari tabel harga bertanggal yang Anda sediakan
(`~/.bloodwall/prices.toml`); tanpa itu report menampilkan token
dan menyatakannya.

**Dedup reversible (opt-in, mati secara default).** Di config Anda
sendiri (`~/.bloodwall/config.toml`), atur `dedup_mode = "on"` di
bawah `[hook]`. Blok besar di output tool — paragraf terpisah
baris kosong berukuran minimal 1024 byte — lewat utuh pertama
kali dan teks teredaksinya disimpan lokal berdasarkan hash di
`~/.bloodwall/dedup/`. Blok identik berikutnya diganti referensi
hash pendek, dan `bloodwall recall <hash>` mencetak aslinya yang
teredaksi persis. Hanya teks teredaksi yang disimpan, jadi recall
tidak bisa membangkitkan secret; output yang terflag mirip
injection tidak pernah di-dedup; `.bloodwall.toml` proyek tidak
bisa mengaktifkan maupun mematikannya. Penghematan terkonsentrasi
di pekerjaan berulang dengan paragraf besar yang stabil, itulah
sebabnya dedup mati secara default; tidak ada persentase
penghematan sesi asli yang diklaim (angka corpus sintetis di
[BENCHMARK.md](BENCHMARK.md)).

**Baru di v0.3.5.** Berikut ini masuk rilis v0.3.5:

- Outbound secret guard: menulis secret literal ke file
  (Write/Edit/apply_patch) ditolak, mengirimnya lewat perintah
  jaringan (curl/wget/ssh/rsync dan sejenisnya) ditolak, dan
  secret di argumen WebFetch/MCP bertanya dulu. Referensi env-var
  dan placeholder lewat; menulis ke file credential seperti
  `.env` tetap hanya bertanya.
- Deteksi loop juga menangkap osilasi A-B-A-B, bukan hanya
  pengulangan identik.
- `bloodwall explain -- rm -rf src` mencetak keputusan, jenis
  rule, dan alternatif yang lebih aman tanpa mengeksekusi apa pun.
- `bloodwall verify` menjalankan corpus guard bawaan (54 kasus di v0.3.5, 108 di main, termasuk apply_patch/WebFetch/NotebookEdit/perintah unparseable dan persistence-write;
  serangan + bersih) lewat keputusan yang sama.
- Audit scan paket Blood (`package.blood` / `workspace.blood` /
  source `.blood`: `caps` hilang, caps Net/Process/Db dan Grants
  yang luas, dependensi Git tidak terpin atau terpin branch,
  `allow_ffi`/`allow_callbacks`, dependensi crypto/TLS belum
  teraudit, toolchain tidak terpin, `std.Unsafe`/FFI di source).
- `bloodwall scan --cap-diff OLD NEW` mendaftar capability yang
  ditambahkan update manifest.
- `blood pkg add` dan `blood toolchain install` bertanya dulu,
  karena Blood tidak punya registry pusat.
- `doctor` memeriksa pin toolchain manifest (binary tidak
  dieksekusi).
- Scan MCP juga menggabungkan deskripsi tool untuk menangkap
  frasa instruksi yang terpecah antar-deskripsi (split-payload).
- Lethal-trifecta: setelah sesi membaca data privat dan menerima
  konten terflag injection, panggilan outbound (WebFetch, MCP,
  perintah jaringan) ditolak.
- Ask perintah destruktif lebih dulu menyimpan snapshot worktree
  terbatas di `~/.bloodwall/snapshots/` (kedalaman 2, maksimal
  200 file, maksimal 8 MiB, nama credential dilewati; salinan
  file, bukan git stash).
- Hook UserPromptSubmit memblokir secret literal yang ditempel
  sebelum masuk transkrip (hanya jenis secret yang dilaporkan,
  tidak pernah nilainya).
- Audit integritas file instruksi (AGENTS/CLAUDE/GEMINI/cursor
  rules/settings agen) di scan yang sama: unicode tersembunyi
  (bidi/tag/zero-width), penonaktifan sandbox/approval,
  pengalihan base URL dari endpoint resmi, dan bentuk hook/MCP
  berbahaya.
- `scan --false-green [PATH...]`: audit statis heuristik
  pelemahan test (file test tanpa test/assertion, skip/xfail/
  todo, `exit(0)` di test, batch test `.blood` tak diklaim di
  luar `src/`, assertion tautologi). `scan --ci [PATH...]`:
  lint heuristik GitHub Actions (`pull_request_target`/
  `workflow_run` checkout kode PR, interpolasi title/body/
  head_ref event ke `run:`, `permissions: write-all`, action
  terpin tag/branch bukan SHA penuh, `secrets: inherit`, path
  cache Blood usang, cache/download toolchain tanpa
  pin/checksum). Keduanya berlabel heuristik, tidak menulis
  pin/state, mendukung `--json`, exit 1 pada temuan medium ke
  atas atau bila tidak ada yang terpindai.
- `doctor` kini juga memvalidasi binary hook UserPromptSubmit,
  menandai key/section config tak dikenal, membaca
  `.bloodwall.toml` proyek (merge tighten-only; key yang
  diabaikan disebutkan), dan melaporkan status dedup store
  (mode, blok, byte, verifikasi hash). `explain` menyatakan
  guard stateful (loop/budget/trifecta termasuk persistence
  deny-nya, state pin bundle skill, snapshot) dan config
  tidak dievaluasi, serta memperingatkan tool tak dikenal.
  Completion shell (bash/zsh/fish/powershell) mencakup flag
  yang sama. Suite: 192 test.
- `scan --skills [PATH...]`: audit heuristik bundle skill
  utuh (SKILL.md plus semua script, `node_modules` dibaca,
  symlink dinilai dari target resolusinya, ringkasan
  capability) dan hash-pin tiap bundle sebagai satu unit;
  bundle yang berubah adalah temuan high `pin-changed`
  sampai `--accept-pins`, dan bundle pertama kali terlihat
  dengan temuan high tidak pernah di-pin. Hook bertanya
  sebelum menjalankan script Bash dari bundle yang belum
  terpin, berubah sejak pin, atau membawa temuan audit high.
- Persistence-write guard: menulis file memori/instruksi/
  settings agen, shell rc, dan git config/hooks bertanya
  dulu; konten pemasangan hook, base URL non-resmi, atau
  penonaktifan sandbox/approval di dalamnya ditolak, begitu
  juga persistence write apa pun saat lethal trifecta aktif.
- `scan --as-consumer [PATH...]`: membandingkan heuristik
  `needs` pub fn terhadap caps manifest per cap (needs
  melebihi caps, needs luas, caps tak terpakai) dan
  menyebutkan edge `allow_ffi`/`allow_callbacks`; tanpa
  pin/state.
- Guard install dependency baru: install paket registry/
  URL yang disebut agen (npm/pip/cargo/go/gem/composer dll)
  dan edit deklarasi dependency di manifest bertanya dulu,
  karena nama paket halusinasi didaftarkan penyerang
  (slopsquatting); install frozen/lockfile, path lokal, dan
  paket yang sudah ada di lockfile lokal lolos. Bloodwall
  tanpa network, jadi tidak mengklaim paket ada/aman.
  `[guard] install = "off"` (config user) menonaktifkan.
  `git add`/`commit` eksplisit file kredensial ditolak.
  Semuanya berlabel heuristik, tidak
  mengeksekusi apa pun, exit 1 pada temuan medium ke atas
  atau bila tidak ada yang terpindai.

Perbandingan dengan destructive_command_guard, Guardrails AI,
caveman, dan headroom — termasuk di mana mereka lebih kuat — ada
di [COMPARISON.md](COMPARISON.md).

## Cara kerja firewall hook Claude Code

bloodwall adalah hook, bukan proxy. Claude Code memanggilnya
sebelum dan sesudah tiap tool; ia menjawab dengan keputusan atau
pengganti berbentuk sama. Secara default ia fail open (exit 0,
tanpa output) pada apa pun yang bersih, malformed, atau tidak
dikenal, dengan dua pengecualian disengaja: payload di atas
64 MiB ditahan alih-alih lewat tanpa dipindai, dan config opt-in
`fail_closed = true` membuat payload malformed memblokir alih-alih
lewat. Blood masih pre-alpha dan TLS serta crypto-nya belum
teraudit, jadi bloodwall tidak pernah mengakhiri TLS dan tidak
pernah memegang API key Anda. Routing gateway adalah tugas
gateway lokal seperti
[9RouterX](https://github.com/yanstd888/9routerx); bloodwall
menjaga apa yang model baca dan apa yang boleh berjalan
berikutnya. State ada di `~/.bloodwall/` (config, `events.jsonl`
tanpa secret, `pins.json`); `BLOODWALL_HOME` menimpanya. Guard
event dan log loop per-sesi yang lebih tua dari
`state.retention_days` (default 30) dipangkas otomatis.

## Keterbatasan yang jujur (prompt injection, budget, latensi)

- Output dari tool call yang gagal tidak bisa ditulis ulang lewat
  hook. Pemblokiran PreToolUse adalah pertahanan utamanya di sana.
- Deteksi injection bersifat heuristik. Default
  `hook.injection_mode = "flag"` membiarkan konten tidak berubah
  dan memberi peringatan konten tidak tepercaya ke model. Opt-in
  `"wrap"` juga menyorot output terflag di antara marker
  untrusted-content, bentuk JSON terjaga. Membungkus hanya menandai
  yang sudah ditangkap scorer: injection yang lolos lewat tanpa
  tanda di semua mode, dan tidak ada di sini yang memblokir semua
  injection. Rate false-positive sesi asli belum terukur.
- Key `st-` SUPERTOKEN belum punya pattern khusus: bentuk key
  pastinya belum terverifikasi, jadi tidak ada yang ditebak. Token
  `st-...` polos di output lewat begitu saja; yang duduk di
  assignment mirip credential (`SUPERTOKEN_API_KEY=st-...`) tetap
  ditangkap rule generic-secret.
- Cap budget menghitung token terukur, atau USD pada tarif dari
  `prices.toml` bertanggal milik Anda sendiri
  (`budget.session_cap_usd`). Tanpa baris harga yang bisa dipakai
  untuk model di sesi, cap USD tidak ditegakkan dan
  `doctor`/`report` menyatakannya. Tidak ada tabel harga yang
  dikarang, dan tidak ada persentase penghematan yang diklaim.
- Payload hook di atas 64 MiB ditahan di balik placeholder alih-alih
  lewat tanpa dipindai. Transkrip lama di disk mungkin masih
  memegang output tool pra-bloodwall; `doctor` memperingatkan,
  bloodwall tidak menulis ulang sejarah.
- Latensi dan angka benchmark lain ada di
  [BENCHMARK.md](BENCHMARK.md), termasuk yang tidak mencapai
  target.

## Konfigurasi

Semua opsional. Default-nya aman. `~/.bloodwall/config.toml` Anda
sendiri boleh melonggarkan atau memperketat; `.bloodwall.toml`
proyek hanya boleh memperketat, tidak pernah melonggarkan
penolakan credential. Repo hasil clone bisa membawa file itu,
jadi file itu tidak berhak membuka `.env` Anda.

| Key | Default | Arti |
|---|---|---|
| `budget.session_cap_tokens` | `0` (tanpa cap) | Cap token terukur per sesi; melewatinya, panggilan ditolak |
| `budget.session_cap_usd` | `0` (tanpa cap) | Cap USD per sesi pada tarif `prices.toml` Anda, dihargai per tanggal pemakaian; tidak ditegakkan bila ada pemakaian sesi yang tidak bisa dihargai per tanggal |
| `budget.warn_at_percent` | `80` | Peringatkan sekali pada persen cap ini |
| `loop.max_identical_calls` | `4` | Panggilan tool identik tanpa hasil berubah sebelum loop dihentikan |
| `hook.fail_closed` | `false` | Blokir payload hook malformed alih-alih melewatkannya |
| `dedup_mode` (di bawah `[hook]`) | `"off"` | `"on"` menyimpan blok besar teredaksi (paragraf minimal 1024 byte) di `~/.bloodwall/dedup/` dan mengganti blok identik berikutnya dengan referensi hash yang bisa di-recall lewat `bloodwall recall <hash>`; config Anda saja |
| `hook.injection_mode` | `"flag"` | `"flag"` memperingatkan output tool mirip injection, konten tidak berubah; `"wrap"` juga menyorotnya di antara marker untrusted-content; `"off"` mematikan pemeriksaan. Config proyek hanya boleh memperketat |
| `state.retention_days` | `30` | Hari guard event dan log loop per-sesi disimpan; `0` mematikan pemangkasan. Config Anda saja |
| `allow_paths` | `[]` | Path yang Anda izinkan eksplisit (config Anda saja, tidak pernah config proyek) |

Redaksi key provider (Tier A) tidak bisa dimatikan; baris config
yang mencoba ditandai `doctor` dan tidak berpengaruh.

`~/.bloodwall/prices.toml` Anda sendiri berisi tarif bertanggal
dari provider Anda (jumlah integer micro-USD per 1M token; tidak
ada tabel harga yang dikirim bersama bloodwall). Baris
`[[price]]` dengan `effective_from` lebih baru tidak menghargai
ulang pemakaian lama.

## Preset setup

`bloodwall setup --target opencode --preset 9routerx --model <id>`
menghasilkan config agent. Presetnya setara dan opt-in: 9RouterX
lokal (`http://127.0.0.1:20128/v1`), SUPERTOKEN
([supertoken.id](https://supertoken.id)), provider
OpenAI-compatible lain, atau manual. Selalu berikan `--target`
(`opencode` atau `claude-code`). Skema OpenCode V1/V2 dideteksi
dan digabung dengan backup; API key hanya ditulis sebagai
referensi `{env:...}`. Untuk Claude Code ia mencetak baris env
untuk Anda jalankan sendiri. Tidak ada endpoint yang berubah
diam-diam, dan tidak ada pengambilan daftar model di build ini.

Disclosure: dikelola oleh Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), yang juga membangun
9RouterX dan [SUPERTOKEN](https://supertoken.id). Preset-preset
itu duduk sejajar opsi lain; bloodwall bekerja dengan provider
apa pun.

## FAQ

**Perilaku jaringan.** Tidak ada kode jaringan di build ini untuk
phone home, pernyataan yang lebih kuat daripada setting yang
harus Anda percaya. Tanpa akun, tanpa telemetri.

**Perilaku crash.** Secara default hook fail open dan agent
berjalan normal. Dua pengecualian: payload di atas 64 MiB ditahan
alih-alih lewat tanpa dipindai, dan `fail_closed = true` di
config Anda membuat payload malformed memblokir alih-alih lewat.

**Melonggarkan path.** Di `~/.bloodwall/config.toml` Anda sendiri
(`allow_paths`). `.bloodwall.toml` proyek hanya boleh memperketat
kebijakan; ia tidak bisa melonggarkan penolakan credential, karena
repo hasil clone bisa membawa file itu. Redaksi key provider
(Tier A) tidak bisa dimatikan.

**Agent yang didukung.** Hook Claude Code yang utama, terverifikasi
terhadap Claude Code 2.1.358 asli dengan mock server Anthropic
lokal. OpenCode menjalankan engine yang sama lewat plugin di
`adapters/opencode/`, terverifikasi terhadap OpenCode 1.19.6
dengan mock provider lokal. Codex menjalankannya lewat adapter
command-hook di `adapters/codex/`, terverifikasi terhadap
codex-cli 0.164.0-alpha.9 dengan mock provider Responses lokal dan
server MCP lokal: pembacaan credential dan edit `apply_patch` file
credential ditolak sebelum tool berjalan, patch biasa tetap
mendarat, output secret MCP dan Bash hanya sampai ke model dalam
keadaan teredaksi, dan output teredaksi tiba sebagai
block feedback karena Codex tidak punya `updatedToolOutput`. Di kedua
adapter, tier ask memblokir alih-alih bertanya (ask = block), dan
keduanya belum terhubung ke CI — lihat README tiap adapter untuk
batas pastinya. Cursor punya prototipe gate-0 di
`adapters/cursor/`, terbukti terhadap mock dispatch semantik
terdokumentasi, belum terhadap instalasi Cursor asli (mock-only).
Agent lain belum didukung.

## Berkontribusi

Jika Anda menemukan false positive di pekerjaan asli, laporan itu
lebih penting daripada permintaan fitur: bawa fixture sintetis
yang mereproduksinya, sebut pekerjaan sah apa yang terganggu, dan
jangan pernah menempel key asli ke issue untuk membuktikan soal
redaksi. Laporan keamanan lewat private vulnerability reporting
GitHub; lihat [SECURITY.md](SECURITY.md). Tidak ada bug bounty.

Proyek independen, tidak berafiliasi dengan Anomaly. Berlisensi MIT.
