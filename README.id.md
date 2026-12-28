![bloodwall](assets/banner.png)

[English](README.md) | **Bahasa Indonesia** | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | [Português](README.pt-BR.md) | [日本語](README.ja.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall adalah firewall keamanan agent untuk hook Claude Code** —
firewall antara coding agent Anda dan modelnya. Ditulis dalam
[bahasa pemrograman Blood](https://github.com/anomalyco/blood),
bloodwall menggabungkan redaksi secret, credential guard, pemindaian
keamanan MCP, dan penjaga biaya token dalam satu binary lokal.

bloodwall adalah hook lokal satu binary untuk coding agent. Secret
di output tool diredaksi sebelum model membacanya, file credential
ditolak sebelum tool membukanya, loop yang lepas kendali dan
pengeluaran token sesi diberi rem, dan server MCP serta skill
dipindai dan di-hash-pin sebelum Anda memasangnya. Tanpa akun, tanpa
telemetri, dan build ini sama sekali tidak melakukan panggilan jaringan.

**Hanya Claude Code saat ini.** Kontrak hook-nya terbukti di sana;
OpenCode mendapat pembuatan konfigurasi, dan agent lain belum
didukung (lihat FAQ).

> Status: **v0.3.1.** Script instalasi yang terverifikasi, atestasi
> provenance rilis, GIF demo, dan harness Claude Code yang berjalan
> mingguan di CI, di atas lima pengulangan re-audit yang dikirim
> dalam v0.3.0 (laporan `REAUDIT-1.md` sampai
> `REAUDIT-5.md`). `bloodwall version` melaporkan `0.3.1`.
> Build dari source membutuhkan Blood 0.0.26 dan Clang 16+.

| Platform | Verifikasi |
|---|---|
| Linux x86_64 | Claude Code 2.1.358 asli melawan server mock Anthropic lokal |
| Linux arm64 | Build, test, dan smoke-run hijau di CI |
| macOS arm64 | Build, test, dan smoke-run hijau di CI |
| Windows x86_64 | Build, test, dan smoke-run hijau di CI (Blood menyebut target Windows eksperimental di upstream) |

Binary rilis adalah artefak CI tersebut.

## Isi

- [Lihat cara kerjanya](#lihat-cara-kerjanya)
- [Instalasi](#instalasi)
- [Apa yang dilakukannya](#apa-yang-dilakukannya-redaksi-secret-credential-guard-pemindaian-mcp)
- [Cara kerja firewall hook Claude Code](#cara-kerja-firewall-hook-claude-code)
- [Keterbatasan yang jujur](#keterbatasan-yang-jujur-prompt-injection-budget-latensi)
- [Konfigurasi](#konfigurasi)
- [Preset setup](#preset-setup)
- [FAQ](#faq)
- [Kontribusi](#kontribusi)

## Lihat cara kerjanya

![bloodwall demo](assets/demo.gif)

`./demo.sh` menjalankan seluruh alur pada fixture sintetis dalam
beberapa detik (shell POSIX; di Windows, pipe contoh di bawah ke
`bloodwall.exe hook` sebagai gantinya). Momen intinya:

<details>
<summary>Pertukaran hook mentah (untuk yang penasaran)</summary>

```text
$ echo '{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_response":{"stdout":"API_KEY: Xk9mQ2wZ8rT5vN3bY7cL4dF6 done","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' | bloodwall hook
{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"bloodwall redacted 1 secret(s) from this tool output before you read it: generic-secret. ...","updatedToolOutput":{"stdout":"API_KEY: [bloodwall: redacted generic-secret] done", ...}}}
```

</details>

Penggantian itu adalah keseluruhan triknya, dan juga batasannya: bentuknya harus cocok dengan yang dikirim runtime agent, byte demi byte dalam struktur, atau Claude Code mengabaikannya dan model membaca yang asli; itulah mengapa setiap bentuk yang didukung didukung oleh payload asli yang direkam, bukan hanya dokumentasi, dan mengapa bentuk polos yang tidak dikenal diredaksi dengan mempertahankan bentuk, dan hanya
bentuk yang tidak dapat ditulis ulang bloodwall dengan aman (payload gambar) yang diteruskan; payload berukuran terlalu besar ditahan, tidak diteruskan.

## Instalasi

Linux/macOS, satu baris. Script mengunduh binary rilis
untuk platform Anda, memverifikasinya terhadap
`SHA256SUMS.txt` rilis (ketidakcocokan tidak memasang apa pun), dan menaruhnya
di `~/.local/bin/bloodwall`. Baca sebelum mem-pipe-nya ke
shell; saran itu berlaku untuk setiap installer, termasuk yang ini. Script itu
ada di repo ini sebagai `install.sh`, dan
bentuk versi yang di-pin adalah `sh install.sh v0.3.1`. Untuk upgrade,
jalankan ulang installer; ia mengganti binary di tempat dan
membiarkan hook serta konfigurasi Anda. Tambahkan `--init`
jika Anda juga ingin script menggabungkan hook dan menjalankan `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

Windows (PowerShell): `install.ps1` di repo ini melakukan hal yang
sama ke `%LOCALAPPDATA%\Programs\bloodwall`, checksum
terlebih dahulu. Unduh, baca, lalu `.\install.ps1`.

Lebih suka melakukannya manual? Unduh binary untuk
platform Anda (`linux-x86_64`,
`linux-arm64`, `macos-arm64`, atau `windows-x86_64.exe`) plus
`SHA256SUMS.txt` dari halaman rilis. Verifikasi satu file
yang Anda unduh. Rilis mulai v0.3.1 juga membawa atestasi
build-provenance GitHub untuk setiap binary; dengan GitHub
CLI terpasang, periksa di mana file itu di-build sebelum menjalankannya:

```sh
gh attestation verify bloodwall-v0.3.1-linux-x86_64 --repo yanstd888/bloodwall
```

Lalu pindahkan ke `PATH` Anda dengan nama polos
`bloodwall` (agar `init` mencatat nama stabil itu di pengaturan hook
Anda, bukan nama file unduhan berversi), lalu pasang
hook-nya.

Linux:

```sh
grep 'bloodwall-v0.3.1-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.1-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

macOS (alur yang sama, `shasum` alih-alih `sha256sum`):

```sh
grep 'bloodwall-v0.3.1-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.1-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows (PowerShell; bandingkan hash yang tercetak dengan baris
`bloodwall-v0.3.1-windows-x86_64.exe` di `SHA256SUMS.txt`,
lalu ganti nama file menjadi `bloodwall.exe` di folder pada
`PATH` Anda):

```powershell
(Get-FileHash .\bloodwall-v0.3.1-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.1-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
bloodwall init; bloodwall doctor
```

Jika `~/.local/bin` (atau folder Windows Anda) belum ada di `PATH`,
tambahkan terlebih dahulu, atau jalankan `init` dengan path penuh ke
binary yang sudah diganti namanya.

Semua build menggunakan lantai CPU generik, sehingga mesin x86_64 dan arm64 yang lebih lama
tidak terkunci oleh persyaratan AVX2 atau Graviton2.
Windows menangani resolusi home `%USERPROFILE%`, path credential
backslash, dan entri hook `bloodwall.exe`.

`init` bersifat idempotent, membiarkan hook Anda yang lain, dan menolak
pengaturan JSON yang tidak valid alih-alih menimpanya.
`bloodwall init --remove` hanya mencopot entri bloodwall.
Dari source: `blood test && BLOOD_CPU=generic blood build -o bloodwall`
(lantai CPU generik yang digunakan binary rilis; tanpanya
build mungkin membutuhkan CPU yang lebih baru daripada mesin tujuan
penyalinan Anda).

## Apa yang dilakukannya: redaksi secret, credential guard, pemindaian MCP

**Redaksi.** Ruleset v1 mencakup key penyedia AI (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), token dev/infra (GitHub, GitLab, npm, PyPI, AWS,
Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean,
secret webhook), dan kasus struktural: blok private-key, JWT,
password connection-string, header bearer, assignment env berentropi
tinggi. Key yang dapat dipublikasikan dan identifier seperti `hf_model_name`
tetap tidak disentuh. Pada korpus sintetis yang dibekukan, recall-nya
35/35 di semua tier dengan 0 false positive per 10k baris bersih;
lihat [BENCHMARK.md](BENCHMARK.md) untuk apa yang dibuktikan dan tidak
dibuktikan oleh hal itu.

**Guard sebelum eksekusi.** Membaca `.env*` (kecuali
`.env.example`), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*`,
atau penyimpanan token yang dikenal ditolak melalui tool Read maupun
pembacaan shell yang jelas. Perintah destruktif bertanya terlebih dahulu: penghapusan
rekursif di luar direktori build, `git reset --hard`,
`git push --force` (bukan `--force-with-lease`), `chmod 777` rekursif,
SQL destruktif, mem-pipe unduhan ke shell. Perintah yang
tidak dapat ditokenisasi bloodwall dengan yakin akan bertanya alih-alih berjalan
tanpa terlihat. Tool yang sama dengan argumen identik lebih dari 4 kali
tanpa hasil yang berubah dihentikan sebagai loop. Batas budget
opsional dalam token terukur memperingatkan pada 80% dan menolak melewati batas Anda; tidak ada
batas yang ditetapkan secara default.

**Pindai dan laporkan.** `bloodwall scan` memeriksa konfigurasi MCP,
`SKILL.md`, `AGENTS.md`, dan pengaturan agent sebelum instalasi:
secret yang tertanam (jenis dan lokasi, tidak pernah nilainya),
teks instruction-override, permintaan credential, kemungkinan
eksfiltrasi, download-to-shell, instruksi zero-width tersembunyi,
izin yang luas, MCP remote tanpa auth yang terlihat. Item yang bersih
di-hash-pin; deskripsi yang berubah kemudian adalah temuan `pin-changed`
bertingkat tinggi, dan `--accept-pins` adalah satu-satunya cara untuk
menyetujuinya. Mengalihkan symlink yang di-pin juga dihitung.
`bloodwall report` mengagregasi token terukur per
model dan kelas cache dari transkrip Claude Code plus
jumlah kejadian guard. Biaya hanya muncul dari tabel harga bertanggal
yang Anda sediakan; jika tidak, laporan menampilkan token dan menyatakannya.

## Cara kerja firewall hook Claude Code

bloodwall adalah hook, bukan proxy. Claude Code memanggilnya sebelum dan
sesudah setiap tool; ia menjawab dengan keputusan atau pengganti
berbentuk sama. Secara default ia fail open (exit 0, tanpa output) pada
apa pun yang bersih, malformed, atau tidak dikenal, dengan dua pengecualian
yang disengaja: payload di atas 64 MiB ditahan alih-alih diteruskan
tanpa dipindai, dan konfigurasi opt-in `fail_closed = true` membuat
payload malformed memblokir alih-alih diteruskan. Blood masih pre-alpha dan TLS serta
crypto-nya belum diaudit, sehingga bloodwall tidak pernah mengakhiri TLS dan tidak pernah
memegang API key Anda. Routing gateway adalah milik gateway lokal
seperti [9RouterX](https://github.com/yanstd888/9routerx);
bloodwall menjaga apa yang dibaca model dan apa yang boleh berjalan berikutnya.
State berada di `~/.bloodwall/` (konfigurasi, `events.jsonl` tanpa
secret, `pins.json`); `BLOODWALL_HOME` menimpanya.

## Keterbatasan yang jujur (prompt injection, budget, latensi)

- Output dari pemanggilan tool yang gagal tidak dapat ditulis ulang melalui
  hook. Pemblokiran PreToolUse adalah pertahanan utama di sana.
- Deteksi injection bersifat heuristik, dan karantina hook belum
  dibangun. Tidak ada di sini yang memblokir setiap injection.
- Key `st-` SUPERTOKEN belum memiliki pola khusus: bentuk
  key pastinya belum terverifikasi, sehingga tidak ada yang ditebak. Token
  `st-...` polos di output akan diteruskan; yang berada dalam
  assignment yang tampak seperti credential (`SUPERTOKEN_API_KEY=st-...`)
  tetap tertangkap oleh aturan generic-secret.
- Batas budget menghitung token terukur, bukan dolar. Tidak ada tabel
  harga yang dikarang, dan tidak ada persentase penghematan yang diklaim;
  benchmark cost-delta dan task-success belum diukur.
- Target symlink diresolusi untuk Read/Edit/Write dan untuk
  perintah pembaca shell; path yang
  belum ada dinilai secara leksikal. Fingerprint loop
  menggunakan JSON argumen kanonis, sehingga urutan key dan whitespace
  pemformatan tidak mereset hitungan.
- Grep/WebFetch dan bentuk tool tidak dikenal lainnya diredaksi
  dengan mempertahankan bentuk ketika responsnya adalah objek polos, array,
  atau string; payload gambar dibiarkan saja dalam kedua kasus.
  Batas `report --days` adalah UTC.
- Payload hook di atas 64 MiB ditahan di balik placeholder
  alih-alih diteruskan tanpa dipindai; jalankan ulang dengan output yang lebih kecil. Header Cookie diredaksi dari
  pasangan pertama yang tampak seperti credential sampai akhir header,
  dan cursor pagination (`page_token` dan sejenisnya) sengaja
  dibiarkan terbaca agar paging tetap bekerja.
- Transkrip lama di disk mungkin masih menyimpan output tool
  pra-bloodwall; `doctor` memperingatkan, bloodwall tidak menulis ulang sejarah.
- Output besar pada 256 KiB terukur p50 sekitar 58–73 ms di
  v0.1.0, melewatkan target 50 ms p95. Binary v0.3.0
  menjalankan ulang korpus yang sama pada p50 16.30 ms / p95 21.05 ms
  (satu kali jalan, VM bersama — dilaporkan, tidak dijamin). Pada 1 MiB,
  output berbentuk kata terprobe sekitar 58 ms median; tidak ada target
  1 MiB yang diklaim. Angka dan metode di
  [BENCHMARK.md](BENCHMARK.md). Angka-angka itu diukur
  pada binary v0.3.0; v0.3.1 mengubah instalasi dan
  plumbing rilis, bukan hook-nya, sehingga angka itu terbawa.

## Konfigurasi

Semua opsional. Default-nya aman. `~/.bloodwall/config.toml`
Anda sendiri dapat melonggarkan atau memperketat; `.bloodwall.toml`
proyek hanya dapat memperketat, tidak pernah melonggarkan penolakan
credential. Repo yang di-clone dapat mengirim file itu, sehingga ia tidak dapat
membatalkan penolakan atas `.env` Anda.

| Kunci | Default | Arti |
|---|---|---|
| `budget.session_cap_tokens` | `0` (tanpa batas) | Batas token terukur per sesi; melewatinya, pemanggilan ditolak |
| `budget.warn_at_percent` | `80` | Peringatkan sekali pada persen batas ini |
| `loop.max_identical_calls` | `4` | Pemanggilan tool identik tanpa hasil yang berubah sebelum penghentian loop |
| `hook.fail_closed` | `false` | Blokir payload hook malformed alih-alih meneruskannya |
| `allow_paths` | `[]` | Path yang secara eksplisit Anda izinkan (hanya konfigurasi Anda, tidak pernah konfigurasi proyek) |

Redaksi key penyedia (Tier A) tidak dapat dimatikan; baris
konfigurasi yang mencobanya ditandai oleh `doctor` dan tidak
berpengaruh.

Seperti inilah tampilan keberhasilannya:

```text
$ bloodwall doctor
bloodwall 0.3.1 (ruleset 1)
[ok] global hooks installed once each in ~/.claude/settings.json
[ok] hook binary exists and is executable: ~/.local/bin/bloodwall
[ok] state dir ~/.bloodwall
[ok] config readable: ~/.bloodwall/config.toml
[warn] no events yet at ~/.bloodwall/events.jsonl
[warn] no pins yet (scan creates them)
doctor: healthy (0 problem(s))

$ bloodwall report
bloodwall report (all recorded time)
tokens: measured from Claude Code transcripts (1 file(s), 1 with usage in window)
  claude-sonnet-4-5: 1 response(s)
    input 1200 | cache write 5m 0 | cache write 1h 0 | cache write unsplit 300 | cache read 45000 | output 850
    cost unknown: no dated price row for this model in ~/.bloodwall/prices.toml (tokens only, no price invented)
  total measured tokens: 47350
guard events (measured): 0 total
```


## Preset setup

`bloodwall setup --target opencode --preset 9routerx --model <id>`
menghasilkan konfigurasi agent. Preset-preset itu setara dan
opt-in: 9RouterX lokal (`http://127.0.0.1:20128/v1`),
SUPERTOKEN, penyedia lain yang kompatibel dengan OpenAI, atau manual.
Selalu lewatkan `--target` (`opencode` atau `claude-code`). Itulah
yang menentukan konfigurasi agent mana yang ditulis.
Skema OpenCode V1/V2 dideteksi dan digabungkan dengan backup; API
key hanya ditulis sebagai referensi `{env:...}`. Untuk Claude Code
ia mencetak baris env untuk Anda jalankan sendiri. Tidak ada endpoint yang berubah
secara diam-diam, dan tidak ada pengambilan daftar model dalam build ini.

Pengungkapan: dipelihara oleh Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), yang juga membangun
9RouterX dan [SUPERTOKEN](https://supertoken.id). Preset-preset itu
berada di samping opsi lainnya; bloodwall bekerja dengan penyedia apa pun.

## FAQ

**Perilaku jaringan.** Tidak ada kode jaringan dalam build ini untuk phone home, yang merupakan pernyataan yang lebih kuat daripada pengaturan yang harus Anda percayai.

**Perilaku crash.** Secara default hook fail open dan
agent berjalan normal; guard yang merusak sesi Anda akan
dicopot, sehingga ia dibangun untuk menghilang saat error. Dua
pengecualian: payload di atas 64 MiB ditahan
alih-alih diteruskan tanpa dipindai, dan menetapkan
`fail_closed = true` dalam konfigurasi Anda membuat payload malformed
memblokir alih-alih diteruskan.

**Melonggarkan path.** Dalam `~/.bloodwall/config.toml` Anda sendiri
(`allow_paths`). `.bloodwall.toml` proyek hanya dapat memperketat
kebijakan (batas loop/budget lebih rendah, fail-closed); ia tidak dapat melonggarkan
penolakan credential, karena repositori yang di-clone dapat mengirim
file itu. Redaksi key penyedia (Tier A) tidak dapat dimatikan; baris
konfigurasi yang mencobanya ditandai oleh `doctor` sebagai masalah
dan tidak berpengaruh.

**Agent yang didukung.** Hook Claude Code terlebih dahulu, karena di sanalah kontrak hook terbukti; OpenCode mendapat pembuatan konfigurasi saat ini, dan penyambungan permukaan hook-nya menunggu hingga dapat diverifikasi dengan cara yang sama alih-alih dijanjikan dari lembar spesifikasi.

## Kontribusi

Jika Anda menemukan false positive dalam pekerjaan nyata, laporan itu lebih penting daripada permintaan fitur: bawa fixture sintetis yang mereproduksinya, katakan pekerjaan sah apa yang diganggunya, dan jangan pernah menempelkan key asli ke issue untuk membuktikan poin tentang redaksi. Laporan keamanan melalui pelaporan kerentanan privat
GitHub; lihat [SECURITY.md](SECURITY.md). Tidak ada
bug bounty.

Proyek independen, tidak berafiliasi dengan Anomaly. Berlisensi MIT.
