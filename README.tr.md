![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | **🇹🇷 Türkçe** | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall, Claude Code hook'ları için bir agent güvenlik duvarıdır** —
kodlama agent'ınız ile model arasındaki güvenlik duvarı.
[Blood programlama dilinde](https://github.com/anomalyco/blood) yazılmıştır;
secret redaksiyonu, credential guard, MCP güvenlik taraması ve token
maliyet guard'ını tek bir yerel binary'de birleştirir.

bloodwall, kodlama agent'ları için yerel, tek binary'lik bir hook'tur.
Araç çıktısındaki secret'lar model okumadan önce redakte edilir,
credential dosyaları bir araç açmadan önce reddedilir, kontrolden çıkan
döngüler ve oturum token harcaması frenlenir, MCP sunucuları ve
skill'ler kurmadan önce taranıp hash ile pinlenir. Hesap yok, telemetri
yok ve bu build hiç ağ çağrısı yapmaz.

**Önce Claude Code; OpenCode ve Codex adaptörlerle.** Hook sözleşmesi
Claude Code'da kanıtlanmıştır; OpenCode (`adapters/opencode/`) ve Codex
(`adapters/codex/`) aynı motoru çalıştırır, her biri yerel bir mock
sağlayıcıyla gerçek runtime'ına karşı doğrulanmıştır. Bir Cursor
adaptör prototipi (`adapters/cursor/`) yalnızca mock ile doğrulanmıştır,
henüz gerçek bir Cursor kurulumuna karşı değil. Diğer agent'lar henüz
desteklenmiyor (bkz. SSS).

> Durum: **v0.3.5** (2027-01-01). Codex adaptörü, geri alınabilir dedup
> (opt-in, varsayılan kapalı) ve shell/scan sertleştirmesi, v0.3.3'ün
> üzerine. 190 paket testiyle kapsanır. `bloodwall version`, `0.3.5`
> raporlar. Kaynaktan derlemek Blood 0.0.30 ve Clang 16+ (Linux/macOS arm64 için Clang 18+ veya macOS arm64 için Apple Clang 17+) gerektirir.

| Platform | Doğrulama |
|---|---|
| Linux x86_64 | Yerel mock Anthropic sunucusuna karşı gerçek Claude Code 2.1.358 |
| Linux arm64 | CI'da derleme, test ve smoke-run yeşil |
| macOS arm64 | CI'da derleme, test ve smoke-run yeşil |
| Windows x86_64 | CI'da derleme, test ve smoke-run yeşil (Blood, Windows hedefini upstream'de deneysel sayar) |

OpenCode 1.19.6 ve codex-cli 0.164.0-alpha.9, yerel mock sağlayıcılarla
doğrulanmıştır; Cursor yalnızca mock ile doğrulanmıştır. Sürüm
binary'leri bu CI artifact'larıdır.

## Kurulum

Linux/macOS, tek satır. Script, platformunuz için sürüm binary'sini
indirir, sürümün `SHA256SUMS.txt` dosyasına karşı checksum doğrular
(uyumsuzluk hiçbir şey kurmaz) ve `~/.local/bin/bloodwall` konumuna
koyar. Bir shell'e pipe etmeden önce okuyun; bu tavsiye her installer
için geçerlidir, bu dahil. Bu repo'da `install.sh` olarak bulunur;
sabitlenmiş sürüm biçimi `sh install.sh v0.3.5`. Yükseltmek için
installer'ı yeniden çalıştırın; binary'yi yerinde değiştirir, hook ve
config'inize dokunmaz. Hook'ları birleştirip `doctor` da çalıştırmasını
isterseniz `--init` ekleyin.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # check everything is wired up (also prunes expired state)
```

Windows (PowerShell): bu repo'daki `install.ps1`, aynısını önce checksum
ile `%LOCALAPPDATA%\Programs\bloodwall` konumuna yapar. İndirin, okuyun,
sonra `.\install.ps1`.

Elle yapmayı mı tercih edersiniz? Platformunuzun binary'sini
(`linux-x86_64`, `linux-arm64`, `macos-arm64` veya
`windows-x86_64.exe`) ve `SHA256SUMS.txt` dosyasını sürüm sayfasından
indirin, indirdiğiniz tek dosyayı checksum ile doğrulayın. v0.3.1'den
itibaren sürümler, her binary için bir GitHub build-provenance
attestation'ı da taşır; GitHub CLI kuruluysa, çalıştırmadan önce dosyanın
nerede derlendiğini kontrol edin:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Sonra onu `PATH` üzerinde sade `bloodwall` adıyla taşıyın (böylece
`init`, hook ayarlarınıza sürümlü indirme dosya adını değil o kararlı adı
kaydeder), sonra hook'u kurun. `init` idempotent'tir, diğer hook'larınıza
dokunmaz ve geçersiz JSON ayarlarını üzerine yazmak yerine reddeder.
`bloodwall init --remove`, yalnızca bloodwall girdilerini kaldırır.
Kaynaktan: `blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## Ne yapar: secret redaksiyonu, credential guard, MCP taraması

**Redaksiyon.** Ruleset v1; AI sağlayıcı key'lerini (Anthropic, OpenAI,
OpenRouter, Groq, Google, Hugging Face, xAI, Replicate, Fireworks),
dev/infra token'larını (GitHub, GitLab, npm, PyPI, AWS, Stripe, Slack,
SendGrid, Twilio, Telegram, Shopify, DigitalOcean, webhook secret'ları)
ve yapısal durumları kapsar: private-key blokları, JWT'ler,
connection-string parolaları, bearer header'ları, yüksek entropili env
atamaları. Yayınlanabilir key'ler ve `hf_model_name` gibi tanımlayıcılar
dokunulmadan kalır. Dondurulmuş sentetik corpus'ta recall, katmanlar
boyunca 35/35, 10k temiz satır başına 0 false positive idi; bunun neyi
kanıtlayıp neyi kanıtlamadığı için [BENCHMARK.md](BENCHMARK.md) dosyasına
bakın.

**Çalıştırmadan önce guard.** `.env*` (`.env.example` hariç), `~/.ssh/`,
`~/.aws/credentials`, `*.pem`, `id_*` veya bilinen token depolarını
okumak, hem Read aracı hem bariz shell okumaları üzerinden reddedilir.
Yıkıcı komutlar önce sorar: build dizinleri dışında özyinelemeli silme,
`git reset --hard`, `git push --force` (`--force-with-lease` değil),
özyinelemeli `chmod 777`, yıkıcı SQL, bir indirmeyi shell'e pipe etmek.
bloodwall'un güvenle tokenize edemediği bir komut, görülmeden çalışmak
yerine sorar. Aynı araç, değişmiş bir sonuç olmadan özdeş argümanlarla
4 defadan fazla çağrılırsa döngü olarak durdurulur. Ölçülen token
cinsinden veya kendi tarihli `prices.toml` dosyanızdaki oranlarla USD
cinsinden isteğe bağlı bir bütçe sınırı, %80'de uyarır ve sınırınızı
aşınca reddeder; varsayılan olarak sınır yoktur.

**Geri alınabilir dedup (opt-in, varsayılan kapalı).** Kendi
config'inizde (`~/.bloodwall/config.toml`) `[hook]` altında
`dedup_mode = "on"` ayarlayın. Araç çıktısındaki büyük bir blok —
en az 1024 baytlık, boş satırla ayrılmış bir paragraf — ilk seferinde
tam geçer ve redakte edilmiş metni `~/.bloodwall/dedup/` altında hash ile
yerel olarak saklanır (yalnızca sahip). Daha sonraki özdeş bir blok,
`[bloodwall dedup: repeated block <hash> ...]` referansıyla değiştirilir
ve `bloodwall recall <hash>`, saklanan redakte edilmiş orijinali tam
olarak yazdırır. Yalnızca redakte edilmiş metin saklanır, bu yüzden recall
bir secret'ı geri getiremez; injection benzeri işaretlenmiş çıktı asla
dedup edilmez; bir proje `.bloodwall.toml` dosyası bunu ne etkinleştirebilir
ne devre dışı bırakabilir. Yalnızca tam tekrarlar tasarruf sağlar.

**v0.3.5'te yeni.**

Aşağıdakilerin tümü v0.3.5 binary'sinin parçasıdır:

- **Outbound secret guard.** Bir literal secret'ı dosyaya yazmak
  (Write/Edit/apply_patch) reddedilir, ağ komutuyla göndermek
  (curl/wget/ssh/rsync vb.) reddedilir, WebFetch/MCP argümanlarındaki
  secret önce sorar. Env-var referansları ve placeholder'lar geçer;
  `.env` gibi bir credential dosyasına yazmak yine yalnızca sorar.
  Döngü algılama, özdeş tekrarların yanı sıra A-B-A-B salınımını da yakalar.
- `bloodwall explain -- rm -rf src`, hiçbir şey çalıştırmadan kararı,
  kural türünü ve daha güvenli bir alternatifi yazdırır;
  `bloodwall verify`, yerleşik guard corpus'unu (54 saldırı + temiz vaka)
  aynı kararlardan geçirir.
- **Scan**, Blood paketlerini de kontrol eder (`package.blood` /
  `workspace.blood` / `.blood` kaynakları: eksik `caps` — atlanan caps,
  Blood'da yerel olarak tüm host erişimine izin verir — geniş
  Net/Process/Db caps ve Grants, pinlenmemiş veya branch-pinli Git
  bağımlılıkları, `allow_ffi`/`allow_callbacks`, denetlenmemiş crypto/TLS
  bağımlılıkları, erken MCP-suite bağımlılıkları, pinlenmemiş toolchain,
  kaynaklarda `std.Unsafe` / FFI).
- **Yedi guard derinleştirmesi:** `bloodwall scan --cap-diff OLD NEW`,
  bir manifest güncellemesinin eklediği yetenekleri listeler;
  `blood pkg add` ve `blood toolchain install` önce sorar (Blood'un
  merkezi registry'si yoktur); `doctor`, manifest toolchain pin'ini
  kontrol eder (binary çalıştırılmaz: no-exec); MCP taraması, aralarına
  bölünmüş instruction ifadelerini yakalamak için araç açıklamalarını
  birleştirir (split-payload); bir oturum hem özel veri okuyup hem
  injection işaretli içerik aldıktan sonra outbound çağrılar reddedilir
  (lethal-trifecta sızdırma biçimi); yıkıcı komut sorusu önce
  `~/.bloodwall/snapshots/` altında sınırlı bir worktree snapshot'ı
  kaydeder (derinlik 2, <=200 dosya, <=8 MiB, credential adları atlanır;
  bir dosya kopyasıdır, git stash değildir); `init`, yapıştırılmış bir
  literal secret'ı transcript'e girmeden engelleyen bir UserPromptSubmit
  hook'u kurar (yalnızca türler kaydedilir, değer asla).
- **v0.3.5'te başka audit/guard'lar:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, kalıcılık-yazma guard'ı (ajan belleği, ayarlar, shell rc, git config), halüsinasyon paketlere karşı yeni bağımlılık kurulum guard'ı ve kimlik dosyalarının açık `git add`'inin reddi.

**Tarama ve rapor.** `bloodwall scan`; MCP config'lerini, `SKILL.md`,
`AGENTS.md`, agent ayarlarını ve Blood paketlerini kurmadan önce kontrol
eder: gömülü secret'lar (tür ve konum, asla değer), instruction-override
metni, credential istekleri, olası sızdırma, download-to-shell, gizli
sıfır genişlikli instruction'lar, geniş izinler, görünür auth olmadan
uzak MCP. Temiz öğeler hash ile pinlenir; daha sonra değişen bir açıklama
yüksek önemde bir `pin-changed` bulgusudur ve `--accept-pins` bunu
onaylamanın tek yoludur. `bloodwall report`, Claude Code transcript'lerinden
model ve cache sınıfına göre ölçülen token'ları ve guard-event sayılarını
toplar. Maliyet yalnızca sizin sağladığınız tarihli bir fiyat tablosundan
gelir (`~/.bloodwall/prices.toml`); aksi halde rapor token'ları gösterir
ve bunu söyler. Fiyatlandırma kullanım tarihine göredir.

## Claude Code hook güvenlik duvarı nasıl çalışır

bloodwall bir hook'tur, proxy değildir. Claude Code onu her araçtan önce
ve sonra çağırır; o da bir kararla veya aynı biçimde bir değiştirmeyle
yanıt verir. Varsayılan olarak temiz, bozuk veya bilinmeyen her şeyde
fail open davranır (exit 0, çıktı yok); iki kasıtlı istisna vardır:
64 MiB üzeri payload'lar taranmadan geçmek yerine tutulur ve opt-in
`fail_closed = true` config'i, bozuk payload'ların geçmek yerine
bloklamasını sağlar. Blood pre-alpha'dır ve TLS ile crypto'su
denetlenmemiştir, bu yüzden bloodwall asla TLS sonlandırmaz ve API
key'lerinizi asla tutmaz. Gateway yönlendirmesi
[9RouterX](https://github.com/yanstd888/9routerx) gibi yerel bir
gateway'e aittir; bloodwall, modelin ne okuduğunu ve sıradaki neyin
çalışabileceğini korur. Durum `~/.bloodwall/` içinde yaşar (config,
secret'sız `events.jsonl`, `pins.json`); `BLOODWALL_HOME` bunu override
eder.

## Dürüst sınırlamalar (prompt injection, bütçe, gecikme)

- Başarısız bir araç çağrısının çıktısı hook üzerinden yeniden
  yazılamaz. Orada ana savunma PreToolUse bloklamasıdır.
- Injection algılama sezgiseldir. Ağırlıklı sinyallerde 5+ puan alan araç
  çıktısı, modele güvenilmez içerik uyarısı ve bir `quarantine` olayı
  alır. Varsayılan `hook.injection_mode = "flag"`, içeriği değiştirmez;
  opt-in `"wrap"` ayrıca işaretlenen çıktıyı spotlight eder. Kaçırılan
  bir injection her modda işaretsiz geçer; buradaki hiçbir şey her
  injection'ı bloklamaz.
- SUPERTOKEN `st-` key'lerinin henüz özel bir deseni yoktur: tam key
  biçimi doğrulanmamıştır, bu yüzden hiçbiri tahmin edilmez. Çıktıdaki
  çıplak bir `st-...` token'ı geçer; credential görünümlü bir atamada
  duran biri (`SUPERTOKEN_API_KEY=st-...`) yine generic-secret kuralınca
  yakalanır.
- Bütçe sınırları ölçülen token'ları veya kendi tarihli `prices.toml`
  dosyanızdaki oranlarla USD'yi sayar (`budget.session_cap_usd`).
  Oturumdaki bir model için kullanılabilir bir fiyat satırı yoksa USD
  sınırı uygulanmaz ve `doctor`/`report` bunu söyler. Hiçbir fiyat
  tablosu uydurulmaz ve hiçbir tasarruf yüzdesi iddia edilmez.
- 64 MiB üzeri hook payload'ları, taranmadan geçmek yerine bir
  placeholder arkasında tutulur. Diskteki eski transcript'ler hâlâ
  bloodwall öncesi araç çıktısı tutabilir; `doctor` uyarır, bloodwall
  geçmişi yeniden yazmaz.

## Yapılandırma

Hepsi isteğe bağlı. Varsayılanlar güvenlidir. Kendi
`~/.bloodwall/config.toml` dosyanız gevşetebilir veya sıkılaştırabilir;
bir proje `.bloodwall.toml` dosyası yalnızca sıkılaştırabilir, credential
reddini asla gevşetemez. Klonlanmış bir repo o dosyayı gönderebilir, bu
yüzden `.env` dosyanızın reddini kaldıramaz.

| Anahtar | Varsayılan | Anlamı |
|---|---|---|
| `budget.session_cap_tokens` | `0` (sınır yok) | Oturum başına ölçülen token sınırı; aşılınca çağrılar reddedilir |
| `budget.session_cap_usd` | `0` (sınır yok) | `prices.toml` oranlarınızla, kullanım tarihine göre fiyatlanan oturum başına USD sınırı; oturumdaki herhangi bir kullanım tarihe göre fiyatlanamıyorsa uygulanmaz |
| `budget.warn_at_percent` | `80` | Sınırın bu yüzdesinde bir kez uyar |
| `loop.max_identical_calls` | `4` | Döngü durdurmasından önce, değişmiş sonuç olmadan özdeş araç çağrıları |
| `hook.fail_closed` | `false` | Bozuk hook payload'larını geçirmek yerine blokla |
| `dedup_mode` (`[hook]` altında) | `"off"` | `"on"`, redakte edilmiş büyük blokları (en az 1024 baytlık paragraflar) saklar ve sonraki özdeş blokları `bloodwall recall <hash>` ile geri çağrılabilen hash referanslarıyla değiştirir; yalnızca sizin config'iniz |
| `hook.injection_mode` | `"flag"` | `"flag"` injection benzeri çıktıda uyarır; `"wrap"` ayrıca işaretler; `"off"` kontrolü devre dışı bırakır. Proje config'i yalnızca sıkılaştırabilir |
| `state.retention_days` | `30` | Saklanan guard olayı ve oturum döngü logu günleri; `0` budamayı devre dışı bırakır. Yalnızca sizin config'iniz |
| `allow_paths` | `[]` | Açıkça izin verdiğiniz yollar (yalnızca sizin config'iniz, asla proje config'i) |

Sağlayıcı key'i (Tier A) redaksiyonu kapatılamaz; bunu deneyen bir config
satırı `doctor` tarafından işaretlenir ve etkisi yoktur. Kendi
`~/.bloodwall/prices.toml` dosyanız: tutarlar 1M token başına tam sayı
micro-USD'dir; sağlayıcınızın tarihli oranlarını kopyalayın, bloodwall ile
hiçbir fiyat tablosu gelmez.

## Kurulum preset'leri

`bloodwall setup --target opencode --preset 9routerx --model <id>`,
agent config'i üretir. Preset'ler eşit konumdadır ve opt-in'dir: 9RouterX
yerel (`http://127.0.0.1:20128/v1`), SUPERTOKEN, başka bir
OpenAI-uyumlu sağlayıcı veya manuel. Her zaman `--target` geçin
(`opencode` veya `claude-code`); hangi agent'ın config'inin yazılacağını
belirleyen budur. OpenCode V1/V2 şemaları algılanır ve yedekle
birleştirilir; API key'leri yalnızca `{env:...}` referansları olarak
yazılır. Claude Code için, kendiniz çalıştırmanız için env satırları
yazdırır. Hiçbir endpoint sessizce değişmez ve bu build'de model listesi
çekme yoktur.

Açıklama: Muhammad Dian ([@yanstd888](https://github.com/yanstd888))
tarafından sürdürülür; kendisi 9RouterX ve
[SUPERTOKEN](https://supertoken.id) de geliştirir. Bu preset'ler diğer
seçeneklerin yanında durur; bloodwall her sağlayıcıyla çalışır.

## SSS (FAQ)

**Ağ davranışı.** Bu build'de eve telefon edecek ağ kodu yoktur; bu,
güvenmeniz gereken bir ayardan daha güçlü bir ifadedir.

**Çökme davranışı.** Varsayılan olarak hook fail open davranır ve agent
normal çalışır. İki istisna: 64 MiB üzeri payload'lar taranmadan geçmek
yerine tutulur ve config'inizde `fail_closed = true` ayarlamak, bozuk
payload'ların geçmek yerine bloklamasını sağlar.

**Bir yolu gevşetmek.** Kendi `~/.bloodwall/config.toml` dosyanızda
(`allow_paths`). Bir proje `.bloodwall.toml` dosyası yalnızca politikayı
sıkılaştırabilir; credential reddini gevşetemez, çünkü klonlanmış bir repo
o dosyayı gönderebilir.

**Desteklenen agent'lar.** Önce Claude Code hook'ları, çünkü hook
sözleşmesinin CI'da kanıtlandığı yer orasıdır. OpenCode aynı motoru
`adapters/opencode/` içindeki plugin üzerinden çalıştırır, 2026-12-29'da
OpenCode 1.19.6'ya karşı yerel mock sağlayıcıyla doğrulanmıştır. Codex
onu `adapters/codex/` içindeki command-hook adaptörü üzerinden çalıştırır,
2026-12-30'da codex-cli 0.164.0-alpha.9'a karşı yerel mock Responses
sağlayıcısı ve yerel bir MCP sunucusuyla doğrulanmıştır. Cursor'ın
`adapters/cursor/` içinde bir gate-0 prototipi vardır; belgelenmiş hook
API'sinin mock dispatch'ine karşı kanıtlanmıştır, henüz gerçek bir Cursor
kurulumuna karşı değil. Diğer agent'lar henüz desteklenmiyor.

## Katkı

Gerçek çalışmada bir false positive'e rastlarsanız, bu rapor bir özellik
isteğinden daha önemlidir: onu yeniden üreten sentetik bir fixture getirin,
hangi meşru işi böldüğünü söyleyin ve redaksiyon hakkında bir noktayı
kanıtlamak için asla bir issue'ya gerçek bir key yapıştırmayın. Güvenlik
raporları GitHub private vulnerability reporting üzerinden gider; bkz.
[SECURITY.md](SECURITY.md). Bug bounty yoktur.

Bağımsız proje, Anomaly ile bağlantılı değildir. MIT lisanslıdır.
