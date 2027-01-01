![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | **🇰🇷 한국어** | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

웹사이트: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall은 Claude Code 훅을 위한 에이전트 보안 방화벽입니다** — 코딩 에이전트와 모델 사이에 위치합니다. [Blood 프로그래밍 언어](https://github.com/anomalyco/blood)로 작성되었으며, 시크릿 마스킹, 자격 증명 가드, MCP 보안 스캔, 토큰 비용 가드를 하나의 로컬 바이너리에 결합합니다.

로컬 단일 바이너리 훅입니다. 도구 출력의 시크릿은 모델이 읽기 전에 마스킹되고, 자격 증명 파일은 도구가 열기 전에 거부되며, 폭주 루프와 세션 토큰 지출에는 제동이 걸리고, MCP 서버와 스킬은 설치 전에 스캔되어 해시로 고정됩니다. 계정도, 텔레메트리도 없으며, 이 빌드는 네트워크 호출을 전혀 하지 않습니다.

**Claude Code가 우선이며, OpenCode와 Codex는 어댑터를 통해 지원합니다.** 훅 계약은 Claude Code에서 입증되었습니다. OpenCode(`adapters/opencode/`)와 Codex(`adapters/codex/`)는 동일한 엔진을 실행하며, 각각 로컬 목(mock) 프로바이더로 실제 런타임에서 검증되었습니다. Cursor 어댑터 프로토타입(`adapters/cursor/`)은 목으로만 검증되었고 실제 Cursor 설치에서는 아직 검증되지 않았습니다. 다른 에이전트는 아직 지원되지 않습니다(FAQ 참조).

> 상태: **v0.3.5** (2027-01-01). Codex 어댑터, 되돌릴 수 있는 중복 제거(옵트인, 기본 꺼짐), 셸/스캔 강화. 패키지 테스트 190개로 커버됩니다. `bloodwall version`은 `0.3.5`를 보고합니다. 소스에서 빌드하려면 Blood 0.0.30과 Clang 16+ (Linux/macOS arm64에서는 Clang 18+, macOS arm64에서는 Apple Clang 17+도 가능)가 필요합니다. `verify` 코퍼스는 54개 케이스입니다.

| 플랫폼 | 검증 |
|---|---|
| Linux x86_64 | 로컬 목 Anthropic 서버에 대해 실제 Claude Code 2.1.358 |
| Linux arm64 | CI에서 빌드, 테스트, 스모크 실행 통과 |
| macOS arm64 | CI에서 빌드, 테스트, 스모크 실행 통과 |
| Windows x86_64 | CI에서 빌드, 테스트, 스모크 실행 통과(Blood는 Windows 타깃을 업스트림에서 실험적이라고 함) |

릴리스 바이너리는 해당 CI 아티팩트입니다. OpenCode 1.19.6과 Codex 0.164.0-alpha.9도 로컬 목 프로바이더로 실제 런타임에서 검증되었습니다. Cursor는 목으로만 검증되었습니다.

## Install (설치)

Linux/macOS, 한 줄. 스크립트는 플랫폼용 릴리스 바이너리를 다운로드하고, 릴리스 `SHA256SUMS.txt`와 대조해 검증한 뒤(불일치하면 아무것도 설치하지 않음) `~/.local/bin/bloodwall`에 넣습니다. 셸에 파이프하기 전에 읽어보세요. 이 저장소의 `install.sh`이며, 버전 고정 형태는 `sh install.sh v0.3.5`입니다. 업그레이드는 설치 프로그램을 다시 실행하면 됩니다. 바이너리를 제자리에서 교체하고 훅과 설정은 건드리지 않습니다. 훅 병합과 `doctor` 실행까지 원하면 `--init`을 추가하세요.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # check everything is wired up (also prunes expired state)
```

Windows(PowerShell): 이 저장소의 `install.ps1`이 체크섬을 먼저 확인한 뒤 `%LOCALAPPDATA%\Programs\bloodwall`에 동일하게 설치합니다. 다운로드하고, 읽은 뒤 `.\install.ps1`을 실행하세요.

수동 설치를 선호하시나요? 릴리스 페이지에서 플랫폼용 바이너리(`linux-x86_64`, `linux-arm64`, `macos-arm64`, `windows-x86_64.exe`)와 `SHA256SUMS.txt`를 다운로드하고, 다운로드한 파일을 검증하세요. v0.3.1부터의 릴리스에는 각 바이너리에 대한 GitHub 빌드 출처 증명(attestation)도 포함됩니다. GitHub CLI가 있으면 실행 전에 파일이 어디서 빌드되었는지 확인하세요.

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

그다음 `PATH`에 일반 이름 `bloodwall`로 옮기고(그래야 `init`이 버전이 붙은 다운로드 파일명이 아닌 그 안정적인 이름을 훅 설정에 기록합니다) 훅을 설치하세요.

```sh
grep 'bloodwall-v0.3.5-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.5-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.5-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

macOS는 같은 흐름에서 `sha256sum` 대신 `shasum -a 256 -c -`를 사용합니다. Windows에서는 `(Get-FileHash .\bloodwall-v0.3.5-windows-x86_64.exe -Algorithm SHA256).Hash`를 `SHA256SUMS.txt`의 해당 줄과 비교한 뒤, `PATH`에 있는 폴더에 `bloodwall.exe`로 이름을 바꾸세요. `~/.local/bin`(또는 Windows 폴더)이 아직 `PATH`에 없으면 먼저 추가하거나, 이름을 바꾼 바이너리의 전체 경로로 `init`을 실행하세요.

모든 빌드는 일반적인 CPU 하한을 사용하므로 오래된 x86_64 및 arm64 머신이 AVX2나 Graviton2 요구 사항으로 배제되지 않습니다. `init`은 멱등하며, 다른 훅은 건드리지 않고, 잘못된 JSON 설정을 덮어쓰지 않고 거부합니다. `bloodwall init --remove`는 bloodwall 항목만 제거합니다. 소스에서 빌드: `blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## What it does (기능): 시크릿 마스킹, 자격 증명 가드, MCP 스캔

**마스킹.** 규칙셋 v1은 AI 프로바이더 키(Anthropic, OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate, Fireworks), 개발/인프라 토큰(GitHub, GitLab, npm, PyPI, AWS, Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean, 웹훅 시크릿), 그리고 구조적 케이스(개인 키 블록, JWT, 연결 문자열 비밀번호, 베어러 헤더, 고엔트로피 환경 변수 할당)를 다룹니다. 공개 가능한 키와 `hf_model_name` 같은 식별자는 건드리지 않습니다. 고정된 합성 코퍼스에서 재현율은 티어 전체 35/35, 깨끗한 줄 10k당 오탐 0건이었습니다. 이것이 증명하는 것과 증명하지 않는 것은 [BENCHMARK.md](BENCHMARK.md)를 참조하세요.

**실행 전 가드.** `.env*`(`.env.example` 제외), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*`, 알려진 토큰 저장소 읽기는 Read 도구와 명백한 셸 읽기를 통해 모두 거부됩니다. 파괴적인 명령은 먼저 묻습니다: 빌드 디렉터리 밖의 재귀 삭제, `git reset --hard`, `git push --force`(`--force-with-lease`는 아님), 재귀 `chmod 777`, 파괴적인 SQL, 다운로드를 셸에 파이프하기. bloodwall이 확신을 갖고 토큰화할 수 없는 명령은 보지 못한 채 실행되지 않고 묻습니다. 동일한 인수로 같은 도구를 결과 변화 없이 4회 초과 호출하면 루프로 중단됩니다. 선택적인 예산 상한은 측정된 토큰 기준, 또는 직접 작성한 날짜가 있는 `prices.toml` 요율에 따른 USD 기준으로 80%에서 경고하고 상한을 넘으면 거부합니다. 기본적으로 상한은 없습니다. USD 상한은 세션의 모든 모델 사용량을 사용 날짜별로 가격 책정할 수 있을 때만 적용되며, 그렇지 않으면 적용되지 않는다고 보고될 뿐 추측으로 가격을 매기지 않습니다.

**아웃바운드 시크릿 가드 (v0.3.5).** 마스킹이 시크릿이 모델에 도달하는 것을 막는다면, 아웃바운드 계층은 에이전트가 시크릿을 다시 넣는 것을 막습니다: 파일에 리터럴 시크릿 쓰기(Write/Edit/apply_patch)는 거부되고, 네트워크 명령(curl/wget/ssh/rsync 등)으로 보내는 것은 거부되며, WebFetch/MCP split-payload 인수에 든 시크릿은 먼저 묻습니다. 환경 변수 참조와 플레이스홀더는 통과합니다. `.env` 같은 자격 증명 파일에 쓰는 것은 그 파일의 목적이므로 묻기만 합니다. 루프 감지는 동일한 반복뿐 아니라 A-B-A-B 진동도 잡습니다(v0.3.5). `bloodwall explain -- rm -rf src`는 아무것도 실행하지 않고 결정, 규칙 종류, 더 안전한 대안을 출력합니다(v0.3.5). `bloodwall verify`는 내장 가드 코퍼스(공격 + 깨끗한 케이스 54개)를 동일한 결정으로 실행합니다(v0.3.5). destructive_command_guard, Guardrails AI, caveman, headroom과의 비교(그들이 더 강한 부분 포함)는 [COMPARISON.md](COMPARISON.md)에 있습니다.

**v0.3.5의 새 기능.** 아래 내용은 모두 v0.3.5 바이너리에 포함됩니다:

- **v0.3.5의 추가 감사/가드:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, 지속성 쓰기 가드(에이전트 메모리, 설정, shell rc, git config), 환각 패키지 방지 신규 의존성 설치 가드, 자격 증명 파일의 명시적 `git add` 거부. `verify` 코퍼스는 54개 케이스입니다.

**세션 수준 가드 (v0.3.5).** 세션이 비공개 데이터를 읽고 인젝션으로 표시된 콘텐츠를 모두 받은 뒤에는 아웃바운드 호출(WebFetch, MCP, 네트워크 명령)이 거부됩니다 — 치명적 삼중 요소(lethal trifecta) 유출 형태입니다. 파괴적인 명령에 대한 묻기(ask)는 먼저 `~/.bloodwall/snapshots/` 아래에 제한된 워크트리 스냅샷을 저장합니다(자격 증명 이름은 건너뜀, 깊이 2, 파일 최대 200개, 최대 8 MiB; 파일 복사이며 git stash가 아닙니다). `init`은 붙여넣은 리터럴 시크릿이 트랜스크립트에 남기 전에 차단하는 UserPromptSubmit 훅도 설치합니다(종류(kind)만 기록). `blood pkg add`와 `blood toolchain install`은 Blood에 중앙 레지스트리가 없으므로 먼저 묻습니다. `bloodwall scan --cap-diff OLD NEW`는 매니페스트 업데이트가 추가하는 기능을 나열하고, `doctor`는 매니페스트 툴체인 핀을 확인합니다(실행하지 않음). MCP 스캔은 도구 설명을 결합해 여러 설명에 나뉜 지시 문구도 잡습니다.

**스캔과 보고.** `bloodwall scan`은 설치 전에 MCP 설정, `SKILL.md`, `AGENTS.md`, 에이전트 설정, Blood 패키지(`package.blood` / `workspace.blood` / `.blood` 소스: 누락된 `caps` — Blood에서 caps를 생략하면 로컬에서 모든 호스트 접근이 허용됨 — 넓은 Net/Process/Db caps와 Grants, 고정되지 않았거나 브랜치로 고정된 Git 의존성, `allow_ffi`/`allow_callbacks`, 감사되지 않은 암호화/TLS 의존성, 초기 MCP 스위트 의존성, 고정되지 않은 툴체인, 소스의 `std.Unsafe`/FFI)를 확인합니다(패키지 스캔은 v0.3.5): 내장된 시크릿(종류와 위치만, 값은 절대 아님), 지시 무시 텍스트, 자격 증명 요청, 유출 가능성, 다운로드-셸 실행, 숨겨진 제로 너비 지시, 넓은 권한, 보이는 인증 없는 원격 MCP. 깨끗한 항목은 해시로 고정되며, 나중에 설명이 바뀌면 높은 심각도의 `pin-changed` 발견이 되고, `--accept-pins`만이 이를 승인하는 방법입니다. 고정된 심볼릭 링크의 대상 변경도 해당됩니다. `bloodwall report`는 Claude Code 트랜스크립트에서 모델 및 캐시 클래스별 측정 토큰과 가드 이벤트 수를 집계합니다. 비용은 직접 제공하는 날짜가 있는 가격표(`~/.bloodwall/prices.toml`)에서만 나오며, 그렇지 않으면 보고서는 토큰을 보여주고 그렇다고 말합니다. 가격 책정은 사용 날짜별입니다: 각 날짜의 사용량은 `effective_from`이 그 날짜 이하인 가장 최근 행을 사용하므로, 더 새로운 행을 추가해도 오래된 사용량이 오늘 요율로 다시 책정되지 않습니다.

**되돌릴 수 있는 중복 제거(옵트인, 기본 꺼짐).** 자신의 설정(`~/.bloodwall/config.toml`)에서 다음을 설정하세요.

```toml
[hook]
dedup_mode = "on"
```

활성화하면 도구 출력의 큰 블록 — 최소 1024바이트인 빈 줄로 구분된 문단 — 은 처음에는 전체가 통과하고 마스킹된 텍스트가 `~/.bloodwall/dedup/` 아래에 해시로 로컬 저장됩니다(소유자 전용). 나중에 동일한 블록은 짧은 `[bloodwall dedup: repeated block <hash> ...]` 참조로 교체되며, `bloodwall recall <hash>`는 저장된 마스킹 원본을 정확히 출력합니다. 마스킹된 텍스트만 저장되므로 recall로 시크릿을 되살릴 수 없습니다. 인젝션으로 표시된 출력은 절대 중복 제거되지 않으며, 프로젝트 `.bloodwall.toml`은 이를 활성화도 비활성화도 할 수 없습니다. 정확한 반복만 해당됩니다: 한 글자라도 바뀐 블록, 작은 반복, 고유한 블록은 절약이 없습니다. 그래서 중복 제거는 **기본 꺼짐**으로 유지됩니다. 실제 세션 절약률은 주장하지 않습니다.

## How it works (작동 방식)

bloodwall은 프록시가 아니라 훅입니다. Claude Code가 각 도구 전후에 호출하며, 결정 또는 같은 형태의 교체로 응답합니다. 기본적으로 깨끗하거나, 잘못되었거나, 알 수 없는 모든 것에 대해 열림 실패(fail open, 종료 0, 출력 없음)합니다. 두 가지 의도적인 예외가 있습니다: 64 MiB를 넘는 페이로드는 스캔 없이 통과하지 않고 보류되며, 옵트인 `fail_closed = true` 설정은 잘못된 페이로드를 통과 대신 차단합니다. Blood는 프리알파이며 TLS와 암호화는 감사되지 않았으므로, bloodwall은 TLS를 종료하지 않고 API 키를 보유하지 않습니다. 게이트웨이 라우팅은 [9RouterX](https://github.com/yanstd888/9routerx) 같은 로컬 게이트웨이의 몫입니다. 상태는 `~/.bloodwall/`에 있으며 `BLOODWALL_HOME`이 이를 재정의합니다. `state.retention_days`(기본 30)보다 오래된 가드 이벤트와 세션별 루프 로그는 자동으로 정리됩니다.

## Honest limitations (솔직한 한계)

- 실패한 도구 호출의 출력은 훅을 통해 다시 쓸 수 없습니다. PreToolUse 차단이 그 경우의 주요 방어입니다.
- 인젝션 감지는 휴리스틱입니다. 가중 신호(지시 무시, 자격 증명 요청, 유출, 역할 사칭, 숨겨진 유니코드)에서 5점 이상인 도구 출력은 모델에 신뢰할 수 없는 콘텐츠 경고와 `quarantine` 이벤트를 받습니다. 기본 `hook.injection_mode = "flag"`는 콘텐츠를 바꾸지 않습니다. 옵트인 `"wrap"`은 표시된 출력을 추가로 스포트라이트합니다. 놓친 인젝션은 모든 모드에서 표시 없이 통과하며, 여기서 모든 인젝션을 차단하는 것은 없습니다.
- SUPERTOKEN `st-` 키에는 아직 전용 패턴이 없습니다: 정확한 키 형태가 검증되지 않아 추측하지 않습니다. 출력에 있는 맨 `st-...` 토큰은 통과하지만, 자격 증명처럼 보이는 할당(`SUPERTOKEN_API_KEY=st-...`)에 있는 것은 일반 시크릿 규칙에 걸립니다.
- 예산 상한은 측정된 토큰, 또는 직접 작성한 날짜가 있는 `prices.toml`(`budget.session_cap_usd`) 요율에 따른 USD를 셉니다. 세션의 모델에 사용할 수 있는 가격 행이 없으면 USD 상한은 적용되지 않으며 `doctor`/`report`가 그렇다고 말합니다. 가격표를 지어내지 않고, 절약률도 주장하지 않습니다.
- 심볼릭 링크 대상은 Read/Edit/Write와 셸 리더 명령에 대해 확인되며, 아직 존재하지 않는 경로는 어휘적으로 판단됩니다.
- 64 MiB를 넘는 훅 페이로드는 스캔 없이 통과하지 않고 플레이스홀더 뒤에 보류됩니다. 더 작은 출력으로 다시 실행하세요.
- 디스크의 오래된 트랜스크립트에는 bloodwall 이전 도구 출력이 여전히 있을 수 있습니다. `doctor`가 경고하며, bloodwall은 역사를 다시 쓰지 않습니다.

## Configuration (설정)

모두 선택 사항입니다. 기본값은 안전합니다. 자신의 `~/.bloodwall/config.toml`은 완화하거나 강화할 수 있지만, 프로젝트 `.bloodwall.toml`은 강화만 할 수 있고 자격 증명 거부를 절대 완화할 수 없습니다. 클론된 저장소가 그 파일을 제공할 수 있으므로, `.env` 거부를 해제할 권한은 없습니다.

| 키 | 기본값 | 의미 |
|---|---|---|
| `budget.session_cap_tokens` | `0`(상한 없음) | 세션당 측정 토큰 상한. 넘으면 호출 거부 |
| `budget.session_cap_usd` | `0`(상한 없음) | `prices.toml` 요율에 따른 세션당 USD 상한, 사용 날짜별 가격 책정. 세션의 사용량 중 하나라도 날짜별로 가격 책정할 수 없으면 적용 안 됨 |
| `budget.warn_at_percent` | `80` | 상한의 이 퍼센트에서 한 번 경고 |
| `report.tz_offset_hours` | 미설정(UTC) | 보고서 날짜 경계 오프셋, 정수 시간 `-12..+14`(예: `+7`). `--tz` 플래그가 재정의 |
| `loop.max_identical_calls` | `4` | 루프 중단 전 결과 변화 없는 동일 도구 호출 수 |
| `hook.fail_closed` | `false` | 잘못된 훅 페이로드를 통과 대신 차단 |
| `dedup_mode`(`[hook]` 아래) | `"off"` | `"on"`은 마스킹된 큰 블록(최소 1024바이트 문단)을 `~/.bloodwall/dedup/`에 저장하고 나중의 동일 블록을 `bloodwall recall <hash>`로 불러올 수 있는 해시 참조로 교체. 자신의 설정만 가능 |
| `hook.injection_mode` | `"flag"` | `"flag"`는 인젝션 같은 도구 출력에 경고, 콘텐츠는 변경 없음. `"wrap"`은 표시된 문자열 값을 신뢰할 수 없는 콘텐츠 마커 사이에 스포트라이트. `"off"`는 검사 비활성화. 프로젝트 설정은 강화만 가능 |
| `state.retention_days` | `30` | 가드 이벤트와 세션별 루프 로그 보관 일수. `0`은 정리 비활성화. 자신의 설정만 가능 |
| `allow_paths` | `[]` | 명시적으로 허용하는 경로(자신의 설정만, 프로젝트 설정은 절대 아님) |

프로바이더 키(Tier A) 마스킹은 끌 수 없습니다. 시도하는 설정 줄은 `doctor`가 표시하며 효과가 없습니다.

자신의 `~/.bloodwall/prices.toml`(금액은 100만 토큰당 정수 마이크로 USD. 프로바이더의 날짜가 있는 요율을 복사하세요. bloodwall에는 가격표가 포함되지 않습니다).

```toml
[[price]]
model = "claude-sonnet-4-5"
effective_from = "2026-01-01"
source = "https://example.com/pricing"
input_micro_usd_per_1m = 3_000_000
cache_write_5m_micro_usd_per_1m = 3_750_000
cache_write_1h_micro_usd_per_1m = 6_000_000
cache_read_micro_usd_per_1m = 300_000
output_micro_usd_per_1m = 15_000_000
```

요율이 바뀌면 더 늦은 `effective_from`을 가진 `[[price]]` 행을 추가하세요. 그 날짜 이전 사용량은 오래된 행을 유지합니다.

셸 자동완성과 매뉴얼 페이지: `bloodwall completions bash|zsh|fish|powershell`로 생성하고, 매뉴얼 페이지는 저장소의 `man/bloodwall.1`에 있습니다.

## Setup presets (설정 프리셋)

`bloodwall setup --target opencode --preset 9routerx --model <id>`는 에이전트 설정을 생성합니다. 프리셋은 동등한 위치이며 옵트인입니다: 9RouterX 로컬(`http://127.0.0.1:20128/v1`), SUPERTOKEN, 다른 OpenAI 호환 프로바이더, 또는 수동(manual). 항상 `--target`(`opencode` 또는 `claude-code`)을 전달하세요. 어떤 에이전트의 설정을 쓸지 결정하는 것이 그것입니다. OpenCode V1/V2 스키마는 감지되어 백업과 함께 병합됩니다. API 키는 `{env:...}` 참조로만 쓰입니다. Claude Code의 경우 직접 실행할 환경 변수 줄을 출력합니다. 엔드포인트가 조용히 바뀌지 않으며, 이 빌드에는 모델 목록 가져오기가 없습니다.

공개: 9RouterX와 [SUPERTOKEN](https://supertoken.id)도 만드는 Muhammad Dian([@yanstd888](https://github.com/yanstd888))이 유지 관리합니다. 해당 프리셋은 다른 옵션 옆에 있으며, bloodwall은 어떤 프로바이더와도 작동합니다.

## FAQ

**네트워크 동작.** 이 빌드에는 집으로 전화할 네트워크 코드가 없습니다. 이는 신뢰해야 하는 설정보다 강한 진술입니다.

**충돌 동작.** 기본적으로 훅은 열림 실패하고 에이전트는 정상 실행됩니다. 두 가지 예외: 64 MiB를 넘는 페이로드는 스캔 없이 통과하지 않고 보류되며, 설정에서 `fail_closed = true`로 두면 잘못된 페이로드가 통과 대신 차단됩니다.

**경로 완화.** 자신의 `~/.bloodwall/config.toml`(`allow_paths`)에서 하세요. 프로젝트 `.bloodwall.toml`은 정책 강화만 할 수 있고 자격 증명 거부를 완화할 수 없습니다. 프로바이더 키(Tier A) 마스킹은 끌 수 없습니다.

**지원 에이전트.** Claude Code 훅이 우선입니다. OpenCode는 `adapters/opencode/` 플러그인을 통해 동일한 엔진을 실행하며, 2026-12-29에 로컬 목 프로바이더로 OpenCode 1.19.6에 대해 검증되었습니다. Codex는 `adapters/codex/`의 명령 훅 어댑터를 통해 실행되며, 2026-12-30에 로컬 목 Responses 프로바이더와 로컬 MCP 서버로 codex-cli 0.164.0-alpha.9에 대해 검증되었습니다. 두 어댑터 모두 묻기 티어는 프롬프트 대신 차단하며, 아직 CI에 연결되지 않았습니다. Cursor는 `adapters/cursor/`에 게이트 0 프로토타입이 있으며, 문서화된 의미의 목 디스패치로만 입증되었고 실제 Cursor 설치는 아직 아닙니다. 다른 에이전트는 아직 지원되지 않습니다.

## Contributing (기여)

실제 작업에서 오탐을 만나면, 그 보고가 기능 요청보다 중요합니다: 재현하는 합성 픽스처를 가져오고, 어떤 정상 작업을 방해했는지 말하며, 마스킹에 대한 주장을 증명하려고 실제 키를 이슈에 절대 붙여넣지 마세요. 보안 보고는 GitHub 비공개 취약점 보고를 통해 하세요. [SECURITY.md](SECURITY.md)를 참조하세요. 버그 바운티는 없습니다.

독립 프로젝트이며 Anomaly와 제휴하지 않았습니다. MIT 라이선스.
