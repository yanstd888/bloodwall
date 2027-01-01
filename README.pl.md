![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | **🇵🇱 Polski** | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Strona: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall to zapora bezpieczeństwa agentów dla hooków Claude Code** —
zapora między agentem programistycznym a modelem. Napisany w
[języku programowania Blood](https://github.com/anomalyco/blood), łączy
w jednym lokalnym pliku binarnym redakcję sekretów, ochronę
poświadczeń, skanowanie bezpieczeństwa MCP oraz kontrolę kosztu tokenów.

bloodwall to lokalny hook w jednym pliku binarnym. Sekrety w wynikach
narzędzi są redagowane, zanim model je przeczyta, pliki poświadczeń są
blokowane, zanim narzędzie je otworzy, niekontrolowane pętle i wydatki
tokenów sesji mają hamulec, a serwery MCP i skille są skanowane i
przypinane hashem przed instalacją. Bez konta, bez telemetrii, a ta
wersja w ogóle nie wykonuje wywołań sieciowych.

**Najpierw Claude Code, OpenCode i Codex przez adaptery.** Kontrakt
hooka jest udowodniony na Claude Code; OpenCode (`adapters/opencode/`)
i Codex (`adapters/codex/`) używają tego samego silnika i zostały
zweryfikowane na prawdziwym runtime z lokalnym mock providerem.
Prototyp adaptera Cursor (`adapters/cursor/`) jest zweryfikowany tylko
na mocku, jeszcze nie na prawdziwej instalacji Cursor. Inne agenty nie
są jeszcze wspierane (zobacz FAQ).

> Status: **v0.3.5** (2027-01-01). Adapter Codex, odwracalna
> deduplikacja (opt-in, domyślnie wyłączona) oraz wzmocnienie shell/scan
> na bazie v0.3.3. Pokrycie: 190 testy pakietu.
> **Nowe w v0.3.5:** outbound secret guard,
> wykrywanie cykli pętli, `explain`/`verify`, skan manifestów Blood
> oraz siedem zabezpieczeń sesji opisanych poniżej.
> `bloodwall version` zgłasza `0.3.5`.
> Budowanie ze źródeł wymaga Blood 0.0.30 i Clang 16+ (Clang 18+ na Linux/macOS arm64 lub Apple Clang 17+ na macOS arm64).

| Platforma | Weryfikacja |
|---|---|
| Linux x86_64 | Prawdziwy Claude Code 2.1.358 wobec lokalnego mock serwera Anthropic |
| Linux arm64 | Build, testy i smoke-run zielone w CI |
| macOS arm64 | Build, testy i smoke-run zielone w CI |
| Windows x86_64 | Build, testy i smoke-run zielone w CI (Blood nazywa target Windows eksperymentalnym upstream) |

Pliki binarne release to te artefakty CI.

## Instalacja

Linux/macOS, jedna linia. Skrypt pobiera plik binarny release dla Twojej
platformy, weryfikuje go względem `SHA256SUMS.txt` release (niezgodność
niczego nie instaluje) i umieszcza w `~/.local/bin/bloodwall`. Przeczytaj
go przed wysłaniem do shella; ta rada dotyczy każdego instalatora,
także tego. W repo jest to `install.sh`, a forma z przypiętą wersją to
`sh install.sh v0.3.5`. Aby zaktualizować, uruchom instalator ponownie;
zastępuje plik binarny w miejscu i nie rusza hooków ani konfiguracji.
Dodaj `--init`, jeśli ma też scalić hooki i uruchomić `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # scala hooki z ustawieniami Claude Code, z backupem
bloodwall doctor  # sprawdza, czy wszystko jest podłączone (też przycina przeterminowany stan)
```

Windows (PowerShell): `install.ps1` w tym repo robi to samo do
`%LOCALAPPDATA%\Programs\bloodwall`, najpierw checksum. Pobierz,
przeczytaj, potem `.\install.ps1`.

Wolisz ręcznie? Pobierz plik binarny dla swojej platformy
(`linux-x86_64`, `linux-arm64`, `macos-arm64` albo
`windows-x86_64.exe`) oraz `SHA256SUMS.txt` ze strony release. Zweryfikuj
ten jeden pobrany plik. Release od v0.3.1 mają też atestację pochodzenia
buildu GitHub dla każdego pliku binarnego; z zainstalowanym GitHub CLI
sprawdź, gdzie plik został zbudowany, zanim go uruchomisz:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Potem przenieś go na `PATH` pod prostą nazwą `bloodwall` (aby `init`
zapisał tę stabilną nazwę w ustawieniach hooków, a nie wersjonowaną
nazwę pobrania) i zainstaluj hook.

Linux:

```sh
grep 'bloodwall-v0.3.5-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.5-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.5-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init
bloodwall doctor
```

macOS (ten sam przepływ, `shasum` zamiast `sha256sum`):

```sh
grep 'bloodwall-v0.3.5-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.5-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.5-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows (PowerShell; porównaj wypisany hash z linią
`bloodwall-v0.3.5-windows-x86_64.exe` w `SHA256SUMS.txt`, potem zmień
nazwę na `bloodwall.exe` w katalogu na `PATH`):

```powershell
(Get-FileHash .\bloodwall-v0.3.5-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.5-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
bloodwall init; bloodwall doctor
```

Jeśli `~/.local/bin` (albo katalog Windows) nie jest jeszcze na `PATH`,
dodaj go najpierw albo uruchom `init` z pełną ścieżką do pliku po
zmianie nazwy. Wszystkie buildy używają generycznego progu CPU, więc
starsze maszyny x86_64 i arm64 nie są wykluczane wymogiem AVX2 ani
Graviton2. Windows obsługuje home `%USERPROFILE%`, ścieżki poświadczeń
z backslashem i wpisy hooków `bloodwall.exe`.

`init` jest idempotentny, nie rusza innych hooków i odmawia
nieprawidłowych ustawień JSON zamiast je nadpisywać.
`bloodwall init --remove` usuwa tylko wpisy bloodwall. Ze źródeł:
`blood test && BLOOD_CPU=generic blood build -o bloodwall` (generyczny
próg CPU, którego używają pliki release; bez niego build może wymagać
nowszego CPU niż maszyna docelowa).

## Co robi: redakcja sekretów, ochrona poświadczeń, skan MCP

**Redakcja.** Ruleset v1 obejmuje klucze dostawców AI (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), tokeny dev/infra (GitHub, GitLab, npm, PyPI, AWS, Stripe,
Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean, sekrety
webhooków) oraz przypadki strukturalne: bloki kluczy prywatnych, JWT,
hasła w connection stringach, nagłówki bearer, przypisania env o wysokiej
entropii. Klucze publishable i identyfikatory jak `hf_model_name`
pozostają nietknięte. Na zamrożonym korpusie syntetycznym recall wyniósł
35/35 we wszystkich tierach przy 0 false positive na 10k czystych linii;
zobacz [BENCHMARK.md](BENCHMARK.md), co to dowodzi, a czego nie.

**Ochrona przed wykonaniem.** Odczyt `.env*` (oprócz `.env.example`),
`~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` albo znanych magazynów
tokenów jest odrzucany zarówno przez narzędzie Read, jak i oczywiste
odczyty shellowe. Polecenia destrukcyjne najpierw pytają: rekurencyjne
usuwanie poza katalogami build, `git reset --hard`,
`git push --force` (nie `--force-with-lease`), rekurencyjne
`chmod 777`, destrukcyjny SQL, wysyłanie pobrania do shella. Polecenie,
którego bloodwall nie umie pewnie tokenizować, pyta zamiast działać bez
kontroli. To samo narzędzie z identycznymi argumentami więcej niż 4 razy
bez zmienionego wyniku jest zatrzymywane jako pętla. Opcjonalny limit
budżetu w mierzonych tokenach albo w USD według stawek z Twojego
datowanego `prices.toml` ostrzega przy 80% i odrzuca po przekroczeniu;
domyślnie żaden limit nie jest ustawiony. Limit USD jest egzekwowany
tylko, gdy użycie każdego modelu w sesji da się wycenić według daty
użycia — inaczej jest zgłaszany jako nieegzekwowany, nigdy wyceniany
zgadywaniem.

**Outbound secret guard (v0.3.5).** Redakcja powstrzymuje sekret
przed dotarciem do modelu; warstwa outbound powstrzymuje agenta przed
wstawieniem go z powrotem: zapis literalnego sekretu do pliku
(Write/Edit/apply_patch) jest odrzucany, wysłanie go poleceniem
sieciowym (curl/wget/ssh/rsync i podobne) jest odrzucane, a sekret w
argumentach WebFetch/MCP najpierw pyta. Odwołania do zmiennych env i
placeholdery przechodzą; zapis do pliku poświadczeń, np. `.env`, nadal
tylko pyta, bo taki jest cel tego pliku. Wykrywanie pętli łapie też
oscylację A-B-A-B, nie tylko identyczne powtórzenia.
`bloodwall explain -- rm -rf src` wypisuje decyzję, rodzaj reguły i
bezpieczniejszą alternatywę bez wykonywania czegokolwiek;
`bloodwall verify` przepuszcza wbudowany korpus guard (54 przypadków
ataku + czystych) przez te same decyzje. Porównanie z
destructive_command_guard, Guardrails AI, caveman i headroom — także
tam, gdzie są silniejsze — jest w [COMPARISON.md](COMPARISON.md).
- **Więcej audytów i guardów w v0.3.5:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, guard zapisu trwałego (pamięć agenta, ustawienia, shell rc, git config), guard instalacji przeciw wyhalucynowanym pakietom i odmowa jawnego `git add` plików poświadczeń; korpus verify 54 przypadki.

**Zabezpieczenia poziomu sesji (v0.3.5).** Po tym, jak sesja
zarówno przeczyta dane prywatne, jak i otrzyma treść oznaczoną jako
injection, wywołania wychodzące (WebFetch, MCP, polecenia sieciowe) są
odrzucane — kształt eksfiltracji lethal-trifecta. Pytanie o polecenie
destrukcyjne najpierw zapisuje ograniczony snapshot worktree w
`~/.bloodwall/snapshots/` (głębokość 2, <=200 plików, <=8 MiB, nazwy
poświadczeń pomijane; kopia plików, nie git stash). `init` instaluje też
hook UserPromptSubmit, który blokuje wklejony literalny sekret, zanim
trafi do transkryptu; zgłaszane są tylko rodzaje (kinds), wartość nie
jest zapisywana. `blood pkg add` i `blood toolchain install` najpierw
pytają, bo Blood nie ma centralnego rejestru.
`bloodwall scan --cap-diff OLD NEW` wypisuje capability dodane przez
aktualizację manifestu; `doctor` sprawdza pin toolchaina w manifeście
bez wykonywania pliku binarnego (no-exec: brak capability Process).
Skan MCP łączy też opisy narzędzi, aby złapać frazy instrukcji
podzielone między nie (split-payload).

**Skan i raport.** `bloodwall scan` sprawdza przed instalacją
konfiguracje MCP, `SKILL.md`, `AGENTS.md`, ustawienia agentów oraz
pakiety Blood (`package.blood` / `workspace.blood` / źródła `.blood`:
brakujące `caps` — pominięte caps dopuszczają lokalnie cały dostęp do
hosta w Blood — szerokie caps Net/Process/Db i Granty, nieprzypięte lub
przypięte do brancha zależności Git, `allow_ffi`/`allow_callbacks`,
nieaudytowane zależności crypto/TLS, wczesne zależności MCP-suite,
nieprzypięty toolchain, `std.Unsafe` / FFI w źródłach): osadzone sekrety
(rodzaj i lokalizacja, nigdy wartość), tekst nadpisujący instrukcje,
prośby o poświadczenia, prawdopodobną eksfiltrację, download-to-shell,
ukryte instrukcje zero-width, szerokie uprawnienia, zdalne MCP bez
widocznego auth. Czyste elementy są przypinane hashem; późniejsza zmiana
opisu to wysokie znalezisko `pin-changed`, a `--accept-pins` to jedyny
sposób zatwierdzenia. Przekierowanie przypiętego symlinka też się liczy.
Plik binarny przypięty przez starszą wersję z jego stratnego tekstu
(przed pinami dokładnych bajtów) też jest znaleziskiem `pin-changed`,
nie cichą aktualizacją: jego dokładne bajty nigdy nie zostały
zatwierdzone, więc przejrzyj go i uruchom ponownie z `--accept-pins`,
aby zaktualizować pin. `bloodwall report` agreguje mierzone tokeny
według modelu i klasy cache z transkryptów Claude Code oraz liczby
zdarzeń guard. Koszt pojawia się tylko z datowanej tabeli cen, którą
dostarczysz (`~/.bloodwall/prices.toml`); inaczej raport pokazuje tokeny
i tak mówi. Wycena jest według daty użycia: użycie każdego dnia bierze
najnowszy wiersz, którego `effective_from` jest tego dnia lub wcześniej,
więc dodanie nowszego wiersza nigdy nie przewycenia starszego użycia
dzisiejszą stawką. Użycie przed pierwszym wierszem albo bez znacznika
czasu ma koszt nieznany zamiast wyceny najnowszym wierszem. Granice dni
są domyślnie UTC; `report --tz +7` (albo `report.tz_offset_hours = +7`
w konfiguracji) przesuwa je na Twój dzień lokalny, oznaczony w wyniku;
data użycia podąża za tą samą granicą.

**Odwracalna deduplikacja (opt-in, domyślnie wyłączona).** W swojej
konfiguracji (`~/.bloodwall/config.toml`) ustaw:

```toml
[hook]
dedup_mode = "on"
```

Przy włączonej deduplikacji duży blok w wyniku narzędzia — akapit
oddzielony pustą linią, co najmniej 1024 bajty — przechodzi w całości za
pierwszym razem, a jego zredagowany tekst jest przechowywany lokalnie
według hasha w `~/.bloodwall/dedup/` (tylko właściciel). Późniejszy
identyczny blok, w tym samym albo późniejszym wyniku, jest zastępowany
krótkim odwołaniem `[bloodwall dedup: repeated block <hash> ...]`, a
`bloodwall recall <hash>` wypisuje dokładnie przechowywany zredagowany
oryginał. Przechowywany jest tylko zredagowany tekst, więc recall nie
może wskrzesić sekretu; oznaczony wynik podobny do injection nigdy nie
jest deduplikowany; projektowy `.bloodwall.toml` nie może tego ani
włączyć, ani wyłączyć. Tylko dokładne powtórzenia: blok zmieniony o jeden
znak, małe powtórzenie albo unikalny blok nic nie oszczędzają, a
unikalne duże bloki nadal kosztują miejsce w magazynie. Magazyn nie jest
przycinany przez `state.retention_days` (już pokazane odwołanie musi
pozostać możliwe do przywołania); usuń `~/.bloodwall/dedup/`, aby go
wyczyścić. Pomiar na korpusie syntetycznym w
`benchmark/dedup_corpus.py` (bajty widoczne dla modelu, nie tokeny;
pełna tabela w [BENCHMARK.md](BENCHMARK.md)): ponowne uruchomienia,
których duże akapity pozostają identyczne bajt w bajt, oszczędzają
65–76%, a jedna mieszana sesja 40 wywołań oszczędziła 45 860 z 161 371
bajtów (28,4%) przy przechowaniu 100 920 bajtów. Realistyczną stratą jest
prawie-powtórzenie — jitter czasu w `go test -v` albo znacznik czasu w
każdej linii loga zmienia bajty w każdym dużym akapicie, więc wynik
identyczny w ~99% oszczędza dokładnie 0 i każdy wariant nadal jest
przechowywany, tak jak każdy unikalny duży blok. Dlatego deduplikacja
pozostaje **domyślnie wyłączona**: oszczędność skupia się w pracy pełnej
powtórzeń, a koszt dysku i retencji płacą wszyscy, a prawdziwe wskaźniki
powtórzeń/recall sesji są jeszcze niezmierzone. Włącz ją, jeśli ponownie
uruchamiasz ten sam build, test albo odczyt ze stabilnymi dużymi
akapitami. Nie twierdzimy żadnego procentu oszczędności dla prawdziwych
sesji.

## Jak działa zapora hooków Claude Code

bloodwall to hook, nie proxy. Claude Code wywołuje go przed i po każdym
narzędziu; odpowiada decyzją albo zamiennikiem o tym samym kształcie.
Domyślnie działa fail-open (exit 0, brak wyniku) dla wszystkiego
czystego, zniekształconego albo nieznanego, z dwoma celowymi wyjątkami:
payloady ponad 64 MiB są wstrzymywane zamiast przechodzić bez skanu, a
opt-in `fail_closed = true` sprawia, że zniekształcone payloady blokują
zamiast przechodzić. Blood jest pre-alpha, a jego TLS i crypto są
nieaudytowane, więc bloodwall nigdy nie kończy TLS i nigdy nie trzyma
Twoich kluczy API. Routing gateway należy do lokalnego gateway, np.
[9RouterX](https://github.com/yanstd888/9routerx); bloodwall chroni to,
co model czyta, i to, co może działać dalej. Stan mieszka w
`~/.bloodwall/` (konfiguracja, `events.jsonl` bez sekretów,
`pins.json`); `BLOODWALL_HOME` go nadpisuje. Zdarzenia guard i logi pętli
sesji starsze niż `state.retention_days` (domyślnie 30) są przycinane
automatycznie: hook przycina co najwyżej raz dziennie, `init` (tylko
instalacja) i `doctor` przycinają przy każdym uruchomieniu i zgłaszają
liczby. Ustaw `retention_days = 0` w swojej konfiguracji, aby zachować
wszystko; projektowy `.bloodwall.toml` nie może zmienić retencji w
żadną stronę, więc sklonowane repo nie może ani trzymać Twojej historii
guard w nieskończoność, ani jej wymazać. Przycinanie nigdy nie rusza
konfiguracji, pinów, cen ani transkryptów Claude Code, a wszystko, czego
nie da się datować albo bezpiecznie zastąpić (uszkodzone linie, symlinki,
nieczytelna konfiguracja), jest zachowywane. Historia zdarzeń guard w
`report` jest więc ograniczona retencją; historia tokenów transkryptów
nie.

## Uczciwe ograniczenia (prompt injection, budżet, opóźnienie)

- Wyniku nieudanego wywołania narzędzia nie da się przepisać przez
  hook. Blokowanie PreToolUse jest tam główną obroną.
- Wykrywanie injection jest heurystyczne. Wynik narzędzia punktujący 5+
  na ważonych sygnałach (nadpisanie instrukcji, prośba o poświadczenia,
  eksfiltracja, podszywanie się pod rolę, ukryty unicode) dostaje
  ostrzeżenie o niezaufanej treści dla modelu i zdarzenie `quarantine`.
  Domyślny `hook.injection_mode = "flag"` zostawia treść bez zmian.
  Opt-in `"wrap"` dodatkowo wyróżnia oznaczony wynik: każda niepusta
  wartość string jest umieszczana między markerami
  `[BEGIN UNTRUSTED TOOL OUTPUT bloodwall:<nonce> ...]` i
  `[END UNTRUSTED TOOL OUTPUT bloodwall:<nonce>]`, przy zachowanym
  kształcie JSON `tool_response` (klucze, typy wartości). Nonce jest
  wyprowadzany deterministycznie z treści i weryfikowany jako w niej
  nieobecny (surowy i po dekodowaniu JSON, bez rozróżniania wielkości
  liter), więc treść nie może zawierać własnego markera zamykającego,
  ani w pisowni jawnej, ani `\u`-escape; jeśli takiej granicy nie da się
  ustalić, oznaczony wynik jest wstrzymywany za placeholderem o tym
  samym kształcie zamiast przechodzić bez wrap. Znane wartości
  strukturalne (`type: "text"`, typowy `mimeType`, base64 `data`
  obrazu/audio) pozostają dosłowne, aby harness nadal rozpoznawał swoje
  bloki, a klucze obiektów nie są wrapowane. Wrap oznacza tylko to, co
  scorer już złapał: przeoczona injection przechodzi bez oznaczenia w
  każdym trybie i nic tutaj nie blokuje każdej injection. Pomiar na
  korpusie syntetycznym w `benchmark/injection_corpus.py`: 24/24
  pozytywów oznaczonych i wrapowanych przy zachowanym kształcie, 0/24
  negatywów oznaczonych oraz 1/240 false positive w zasianej
  syntetycznej czystej sesji, plus 0/36 akapitów tego README oznaczonych.
  Wskaźnik false positive w prawdziwych sesjach jest niezmierzony:
  0 kwalifikujących się prawdziwych sesji na maszynie opiekuna
  (audyt 2026-12-29, ponowny 2026-12-30 na magazynach
  Claude Code/Codex/OpenCode), więc wskaźnik jest null, nie 0. Zestaw
  zbierania za zgodą (`benchmark/consented_collection_kit.py`, przewodnik:
  `benchmark/COLLECTION_KIT.md`) mierzy go tylko agregatowo na maszynie
  właściciela sesji za jawną bramką zgody; nieoznaczone oznaczone wyniki
  są kandydatami FP, liczonymi jako FP tylko przy uruchomieniu
  poświadczonym przez właściciela jako czyste. Projektowy
  `.bloodwall.toml` może zaostrzyć tryb (`flag` do `wrap`), ale nigdy go
  osłabić. Wyłącz przez `hook.injection_mode = "off"` w swojej
  konfiguracji; `doctor` nazywa to osłabieniem.
- Klucze `st-` SUPERTOKEN nie mają jeszcze dedykowanego wzorca: dokładny
  kształt klucza jest niezweryfikowany, więc żaden nie jest zgadywany.
  Sam token `st-...` w wyniku przechodzi; taki w przypisaniu wyglądającym
  na poświadczenie (`SUPERTOKEN_API_KEY=st-...`) nadal łapie reguła
  generic-secret.
- Limity budżetu liczą mierzone tokeny albo USD według stawek z Twojego
  datowanego `prices.toml` (`budget.session_cap_usd`). Bez użytecznego
  wiersza ceny dla modelu w sesji limit USD nie jest egzekwowany, a
  `doctor`/`report` tak mówią. Żadna tabela cen nie jest wymyślana i nie
  twierdzimy żadnego procentu oszczędności; benchmarki delta kosztu i
  sukcesu zadania nie są jeszcze zmierzone.
- Cele symlinków są rozwiązywane dla Read/Edit/Write i poleceń
  czytających shella; ścieżka, która jeszcze nie istnieje, jest oceniana
  leksykalnie. Odciski pętli używają kanonicznego JSON argumentów, więc
  kolejność kluczy i białe znaki formatowania nie zerują licznika.
- Grep/WebFetch i inne nieznane kształty narzędzi są redagowane z
  zachowaniem kształtu, gdy odpowiedź jest prostym obiektem, tablicą albo
  stringiem; payloady obrazów są w obu przypadkach zostawiane. Granice
  `report --days` są UTC, chyba że `--tz` albo
  `report.tz_offset_hours` ustawi lokalny offset (pełne godziny).
- Payloady hooka ponad 64 MiB są wstrzymywane za placeholderem zamiast
  przechodzić bez skanu; uruchom ponownie z mniejszym wynikiem. Nagłówki
  Cookie są redagowane od pierwszej pary wyglądającej na poświadczenie
  do końca nagłówka, a kursory paginacji (`page_token` i podobne) są
  celowo zostawiane czytelne, aby paginacja nadal działała.
- Stare transkrypty na dysku mogą nadal trzymać wyniki narzędzi sprzed
  bloodwall; `doctor` ostrzega, bloodwall nie przepisuje historii.
- Duży wynik 256 KiB zmierzył p50 około 58–73 ms w v0.1.0, chybiając cel
  p95 50 ms. Plik binarny v0.3.0 ponownie uruchomił ten sam korpus przy
  p50 16,30 ms / p95 21,05 ms (jedno uruchomienie, współdzielona VM —
  zgłoszone, nie gwarantowane). Przy 1 MiB wynik w kształcie słów sonduje
  około 58 ms mediany; nie twierdzimy celu 1 MiB. Liczby i metoda w
  [BENCHMARK.md](BENCHMARK.md). Te liczby zmierzono na pliku v0.3.0.
  v0.3.2 zwolnił do p50 31,02 ms (wykrywanie wariantów zawsze działało);
  v0.3.3 przywrócił p50 14,02 ms / p95 24,99 ms przy 256 KiB, a plik
  v0.3.4 ponownie uruchomił ten sam korpus przy p50 14,99 ms / p95
  24,93 ms (jedno uruchomienie, współdzielona VM). Wszystkie liczby
  pozostają opublikowane w BENCHMARK.md.

## Konfiguracja

Wszystko opcjonalne. Domyślne ustawienia są bezpieczne. Twój
`~/.bloodwall/config.toml` może łagodzić albo zaostrzać; projektowy
`.bloodwall.toml` może tylko zaostrzać, nigdy łagodzić odrzucania
poświadczeń. Sklonowane repo mogłoby dostarczyć ten plik, więc nie może
odblokować Twojego `.env`.

| Klucz | Domyślnie | Znaczenie |
|---|---|---|
| `budget.session_cap_tokens` | `0` (bez limitu) | Limit mierzonych tokenów na sesję; po nim wywołania są odrzucane |
| `budget.session_cap_usd` | `0` (bez limitu) | Limit USD na sesję według stawek `prices.toml`, wyceniany według daty użycia; nieegzekwowany, gdy jakiegoś użycia w sesji nie da się wycenić według daty |
| `budget.warn_at_percent` | `80` | Ostrzeż raz przy tym procencie limitu |
| `report.tz_offset_hours` | nieustawione (UTC) | Offset granicy dnia raportu, pełne godziny `-12..+14` (np. `+7`); flaga `--tz` nadpisuje |
| `loop.max_identical_calls` | `4` | Identyczne wywołania narzędzia bez zmienionego wyniku przed zatrzymaniem pętli |
| `hook.fail_closed` | `false` | Blokuj zniekształcone payloady hooka zamiast je przepuszczać |
| `dedup_mode` (pod `[hook]`) | `"off"` | `"on"` przechowuje zredagowane duże bloki (akapity co najmniej 1024 bajty) w `~/.bloodwall/dedup/` i zastępuje późniejsze identyczne bloki odwołaniami hash, możliwymi do przywołania przez `bloodwall recall <hash>`; `"off"` (domyślnie) niczego nie przechowuje ani nie zastępuje. Tylko Twoja konfiguracja: projektowy `.bloodwall.toml` nie może tego ani włączyć, ani wyłączyć |
| `hook.injection_mode` | `"flag"` | `"flag"` ostrzega o wyniku podobnym do injection, treść bez zmian; `"wrap"` też wyróżnia oznaczone wartości string między markerami niezaufanej treści, kształt zachowany; `"off"` wyłącza sprawdzenie. Konfiguracja projektu może tylko zaostrzać |
| `state.retention_days` | `30` | Dni zdarzeń guard (`events.jsonl` + rotowany `.1`) i logów pętli sesji zachowywane; starsze wpisy przycina hook (co najwyżej raz dziennie), `init` i `doctor`. `0` wyłącza przycinanie (nieograniczona akumulacja). Tylko Twoja konfiguracja: projektowy `.bloodwall.toml` nie może tego wydłużyć, skrócić ani wyłączyć |
| `allow_paths` | `[]` | Ścieżki, które jawnie dopuszczasz (tylko Twoja konfiguracja, nigdy projektowa) |

Redakcji kluczy dostawców (Tier A) nie da się wyłączyć; linia
konfiguracji, która próbuje, jest oznaczana przez `doctor` i nie ma
skutku.

Twój `~/.bloodwall/prices.toml` (kwoty to całkowite mikro-USD na 1M
tokenów; skopiuj datowane stawki swojego dostawcy, żadna tabela cen nie
jest dostarczana z bloodwall):

```toml
[[price]]
model = "claude-sonnet-4-5"
effective_from = "2026-01-01"   # albo data TOML 2026-01-01
source = "https://example.com/pricing"
input_micro_usd_per_1m = 3_000_000
cache_write_5m_micro_usd_per_1m = 3_750_000
cache_write_1h_micro_usd_per_1m = 6_000_000
cache_read_micro_usd_per_1m = 300_000
output_micro_usd_per_1m = 15_000_000
```

Dodaj kolejny wiersz `[[price]]` z późniejszym `effective_from`, gdy
stawki się zmienią; użycie przed tą datą zachowuje starszy wiersz.
Pojedyncza tabela `[price]`, `price = { ... }` i
`price = [ { ... }, { ... } ]` też są akceptowane, z typową składnią
TOML (komentarze, stringi literalne/wieloliniowe, cytowane albo kropkowe
klucze, liczby całkowite z podkreśleniami). Zniekształcone wiersze,
zduplikowane klucze/tabele i złe typy (kwota float albo string,
niestringowy model) ostrzegają z numerem linii, a wiersz jest ignorowany
— nigdy cicho zerowany. Wiersz bez pola kwoty zostawia tę klasę tokenów
z kosztem nieznanym.

Uzupełnienia shella i strona man:

```sh
bloodwall completions bash > ~/.local/share/bash-completion/completions/bloodwall
bloodwall completions zsh > "${fpath[1]}/_bloodwall"
bloodwall completions fish > ~/.config/fish/completions/bloodwall.fish
bloodwall completions powershell >> $PROFILE
```

Strona man jest w repozytorium jako `man/bloodwall.1`; zainstaluj ją
przez `install -Dm644 man/bloodwall.1 ~/.local/share/man/man1/bloodwall.1`
i czytaj przez `man bloodwall`.

## Presety konfiguracji

`bloodwall setup --target opencode --preset 9routerx --model <id>`
generuje konfigurację agenta. Presety są równorzędne i opt-in: lokalny
9RouterX (`http://127.0.0.1:20128/v1`), SUPERTOKEN, inny dostawca
zgodny z OpenAI albo ręcznie. Zawsze przekazuj `--target` (`opencode`
albo `claude-code`). To decyduje, konfiguracja którego agenta zostanie
zapisana. Schematy OpenCode V1/V2 są wykrywane i scalane z backupem;
klucze API są zapisywane tylko jako odwołania `{env:...}`. Dla Claude
Code wypisuje linie env, abyś uruchomił je sam. Żaden endpoint nie
zmienia się cicho i w tej wersji nie ma pobierania listy modeli.

Ujawnienie: utrzymywane przez Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), który buduje też 9RouterX
i [SUPERTOKEN](https://supertoken.id). Te presety stoją obok innych
opcji; bloodwall działa z każdym dostawcą.

## FAQ

**Zachowanie sieciowe.** W tej wersji nie ma kodu sieciowego, który
mógłby dzwonić do domu, co jest mocniejszym twierdzeniem niż ustawienie,
któremu musisz ufać.

**Zachowanie przy awarii.** Domyślnie hook działa fail-open i agent
działa normalnie; zabezpieczenie, które psuje sesję, zostaje
odinstalowane, więc jest zbudowane tak, aby znikać przy błędzie. Dwa
wyjątki: payloady ponad 64 MiB są wstrzymywane zamiast przechodzić bez
skanu, a ustawienie `fail_closed = true` w konfiguracji sprawia, że
zniekształcone payloady blokują zamiast przechodzić.

**Łagodzenie ścieżki.** W swoim `~/.bloodwall/config.toml`
(`allow_paths`). Projektowy `.bloodwall.toml` może tylko zaostrzać
politykę (niższe limity pętli/budżetu, fail-closed); nie może łagodzić
odrzucania poświadczeń, bo sklonowane repozytorium mogłoby dostarczyć
ten plik. Redakcji kluczy dostawców (Tier A) nie da się wyłączyć; linia
konfiguracji, która próbuje, jest oznaczana przez `doctor` jako problem
i nie ma skutku.

**Wspierane agenty.** Najpierw hooki Claude Code, bo tam kontrakt hooka
jest udowodniony w CI. OpenCode używa tego samego silnika przez plugin w
`adapters/opencode/`, zweryfikowany 2026-12-29 wobec OpenCode 1.19.6 z
lokalnym mock providerem. Codex używa go przez adapter command-hook w
`adapters/codex/`, zweryfikowany 2026-12-30 wobec codex-cli
0.164.0-alpha.9 z lokalnym mock providerem Responses i lokalnym
serwerem MCP: odczyty poświadczeń i edycje plików poświadczeń przez
`apply_patch` są odrzucane, zanim narzędzie zadziała, zwykły patch nadal
wchodzi, wyniki sekretów MCP i Bash docierają do modelu tylko
zredagowane, a zredagowany wynik przychodzi jako feedback blokujący, bo
Codex nie ma `updatedToolOutput`. W obu adapterach tier ask blokuje
zamiast pytać i żaden nie jest jeszcze podłączony do CI — zobacz README
każdego adaptera dla dokładnych limitów. Cursor ma prototyp gate-0 w
`adapters/cursor/`: udokumentowane API hooków wspiera deny przed akcjami
shell/file/MCP i prawdziwą redakcję wyniku tylko dla MCP
(`updated_mcp_tool_output`), więc ochrona shell/file to deny-plus-flag,
udowodniona wobec mock dispatch udokumentowanej semantyki, jeszcze nie
prawdziwej instalacji Cursor. Inne agenty nie są jeszcze wspierane.

## Współpraca

Jeśli natrafisz na false positive w prawdziwej pracy, to zgłoszenie
znaczy więcej niż prośba o funkcję: przynieś syntetyczną fixture, która
je odtwarza, powiedz, jaką legalną pracę przerwało, i nigdy nie wklejaj
prawdziwego klucza do issue, aby udowodnić punkt o redakcji. Zgłoszenia
bezpieczeństwa idą przez prywatne zgłaszanie podatności GitHub; zobacz
[SECURITY.md](SECURITY.md). Nie ma bug bounty.

Projekt niezależny, niezwiązany z Anomaly. Licencja MIT.
