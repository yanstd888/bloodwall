![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | **🇧🇷 Português** | [🇯🇵 日本語](README.ja.md) | [🇪🇸 Español](README.es.md) | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall é um firewall de segurança de agente para hooks do
Claude Code** — o firewall entre seu coding agent e o modelo.
Escrito na [linguagem de programação Blood](https://github.com/anomalyco/blood),
combina redação de secrets, guarda de credenciais, varredura de
segurança MCP e guarda de custo de tokens em um único binário local.

Secrets na saída de ferramentas são redigidos antes de o modelo
lê-los, arquivos de credencial são negados antes de uma ferramenta
abri-los, loops descontrolados e o gasto de tokens da sessão ganham
um freio, e servidores MCP e skills são varridos e fixados por hash
antes de você instalá-los. Sem conta, sem telemetria, e este build
não faz nenhuma chamada de rede.

**Claude Code primeiro, OpenCode e Codex via adapters.** O contrato
de hook é comprovado no Claude Code; OpenCode (`adapters/opencode/`)
e Codex (`adapters/codex/`) rodam o mesmo motor, cada um verificado
contra seu runtime real com um mock provider local. Um adapter do
Cursor (`adapters/cursor/`) é protótipo, verificado só com mock,
ainda não contra uma instalação real do Cursor. Outros agentes ainda
não são suportados.

> Status: **v0.3.5, lançada em 2027-01-01.** Adapter do Codex, dedup
> reversível (opt-in, desligado por padrão) e endurecimento de
> shell/scan, sobre a v0.3.3. Coberto por 190 package tests.
> `bloodwall version` reporta `0.3.5`. Build a partir do código-fonte
> precisa de Blood 0.0.30 e Clang 16+ (Clang 18+ no Linux/macOS arm64 ou Apple Clang 17+ no macOS arm64).

| Plataforma | Verificação |
|---|---|
| Linux x86_64 | Claude Code 2.1.358 real contra um mock server Anthropic local |
| Linux arm64 | Build, test e smoke-run verdes no CI |
| macOS arm64 | Build, test e smoke-run verdes no CI |
| Windows x86_64 | Build, test e smoke-run verdes no CI (o Blood chama o alvo Windows de experimental no upstream) |

Os binários de release são esses artefatos do CI.

## Install

Linux/macOS, uma linha. O script baixa o binário de release da sua
plataforma, verifica contra o `SHA256SUMS.txt` da release (checksum
divergente não instala nada) e coloca em `~/.local/bin/bloodwall`.
Leia antes de fazer pipe para um shell; esse conselho vale para todo
instalador, incluindo este. O script está neste repo como
`install.sh`, e a forma com versão fixada é `sh install.sh v0.3.5`.
Para atualizar, rode o instalador de novo; ele substitui o binário no
lugar e não mexe nos seus hooks nem na config.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # mescla hooks nas settings do Claude Code, com backup
bloodwall doctor  # verifica se está tudo ligado (também poda state expirado)
```

Windows (PowerShell): o `install.ps1` deste repo faz o mesmo em
`%LOCALAPPDATA%\Programs\bloodwall`, checksum primeiro. Baixe, leia e
rode `.\install.ps1`.

Manual: baixe o binário da sua plataforma (`linux-x86_64`,
`linux-arm64`, `macos-arm64` ou `windows-x86_64.exe`) mais o
`SHA256SUMS.txt` da página de release e verifique o arquivo que você
baixou. Releases desde a v0.3.1 também trazem uma attestation de
build-provenance do GitHub para cada binário; com o GitHub CLI,
verifique onde o arquivo foi buildado antes de executá-lo:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Depois mova para o `PATH` com o nome simples `bloodwall` (para o
`init` registrar esse nome estável nas settings de hook, não o nome
versionado do download) e instale o hook com `bloodwall init` e
`bloodwall doctor`.

O `init` é idempotente, não mexe nos seus outros hooks e recusa
settings JSON inválidas em vez de sobrescrevê-las.
`bloodwall init --remove` desinstala só as entradas do bloodwall. Do
código-fonte: `blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## O que ele faz: redação de secrets, guarda de credenciais, scan MCP

**Redação.** O ruleset v1 cobre keys de provedores de IA (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), tokens dev/infra (GitHub, GitLab, npm, PyPI, AWS, Stripe,
Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean, webhook
secrets) e casos estruturais: blocos de private-key, JWTs, senhas em
connection strings, headers bearer, atribuições de env de alta
entropia. Keys publicáveis e identificadores como `hf_model_name`
ficam intactos. No corpus sintético congelado, o recall foi 35/35
entre tiers com 0 falsos positivos por 10k linhas limpas; veja
[BENCHMARK.md](BENCHMARK.md) para os limites dessa afirmação.

**Guarda antes da execução.** Ler `.env*` (exceto `.env.example`),
`~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` ou token stores
conhecidos é negado tanto pela ferramenta Read quanto por leituras
óbvias via shell. Comandos destrutivos perguntam antes: delete
recursivo fora de diretórios de build, `git reset --hard`,
`git push --force` (não `--force-with-lease`), `chmod 777` recursivo,
SQL destrutivo, pipe de download para shell. Um comando que o
bloodwall não consegue tokenizar com confiança pergunta em vez de
rodar sem ser visto. A mesma ferramenta com argumentos idênticos mais
de 4 vezes sem resultado alterado é parada como loop. Um teto de
orçamento opcional, em tokens medidos ou em USD às taxas do seu
próprio `prices.toml` datado, avisa aos 80% e nega além do teto;
nenhum teto vem definido por padrão.

**Scan e report.** `bloodwall scan` verifica configs MCP, `SKILL.md`,
`AGENTS.md` e settings de agente antes da instalação: secrets
embutidos (tipo e local, nunca o valor), texto de
instruction-override, pedidos de credencial, provável exfiltração,
download-to-shell, instruções zero-width ocultas, permissões amplas,
MCP remoto sem auth visível. Itens limpos são fixados por hash; uma
descrição alterada depois é um achado alto `pin-changed`, e
`--accept-pins` é a única forma de aprová-la. `bloodwall report`
agrega tokens medidos por modelo e classe de cache dos transcripts do
Claude Code mais contagens de guard-events. Custo só aparece a partir
de uma tabela de preços datada que você fornece
(`~/.bloodwall/prices.toml`); senão o report mostra tokens e diz isso.

**Dedup reversível (opt-in, desligado por padrão).** Na sua própria
config (`~/.bloodwall/config.toml`), defina `dedup_mode = "on"` sob
`[hook]`. Um bloco grande na saída de ferramenta — parágrafo separado
por linha em branco de pelo menos 1024 bytes — passa inteiro na
primeira vez e seu texto redigido é guardado localmente por hash em
`~/.bloodwall/dedup/`. Um bloco idêntico depois é substituído por uma
referência curta de hash, e `bloodwall recall <hash>` imprime o
original redigido exatamente. Só texto redigido é guardado, então o
recall não pode ressuscitar um secret; saída marcada como parecida
com injection nunca é deduplicada; um `.bloodwall.toml` de projeto não
pode ativar nem desativar. A economia se concentra em trabalho
repetitivo com parágrafos grandes estáveis, por isso o dedup fica
desligado por padrão; nenhum percentual de economia em sessões reais é
afirmado (números do corpus sintético em [BENCHMARK.md](BENCHMARK.md)).

**Novo na v0.3.5.**

O seguinte faz parte do binário v0.3.5:

- Outbound secret guard: escrever um secret literal em arquivo
  (Write/Edit/apply_patch) é negado, enviá-lo por comando de rede
  (curl/wget/ssh/rsync e afins) é negado, e secret em argumentos de
  WebFetch/MCP pergunta antes. Referências a env-vars e placeholders
  passam; escrever em arquivo de credencial como `.env` continua só
  perguntando.
- A detecção de loop também pega oscilação A-B-A-B, não só repetições
  idênticas.
- `bloodwall explain -- rm -rf src` imprime a decisão, o tipo de
  regra e uma alternativa mais segura sem executar nada.
- `bloodwall verify` roda o corpus de guard embutido (54 casos de
  ataque + limpos) pelas mesmas decisões.
- Auditoria de scan de pacotes Blood (`package.blood` /
  `workspace.blood` / fontes `.blood`: `caps` ausente, caps
  Net/Process/Db e Grants amplos, deps Git sem pin ou com pin de
  branch, `allow_ffi`/`allow_callbacks`, deps de crypto/TLS não
  auditadas, toolchain sem pin, `std.Unsafe`/FFI nas fontes).
- `bloodwall scan --cap-diff OLD NEW` lista capabilities que uma
  atualização de manifest adiciona.
- `blood pkg add` e `blood toolchain install` perguntam antes, pois o
  Blood não tem registry central.
- `doctor` verifica o pin de toolchain do manifest (o binário não é
  executado).
- O scan MCP também junta descrições de ferramentas para pegar frases
  de instrução divididas entre elas (split-payload).
- Lethal-trifecta: depois que uma sessão lê dados privados e recebe
  conteúdo marcado como injection, chamadas outbound (WebFetch, MCP,
  comandos de rede) são negadas.
- O ask de comando destrutivo antes salva um snapshot limitado do
  worktree em `~/.bloodwall/snapshots/` (profundidade 2, no máximo
  200 arquivos, no máximo 8 MiB, nomes de credencial ignorados; cópia
  de arquivos, não um git stash).
- Um hook UserPromptSubmit bloqueia secret literal colado antes de ele
  entrar no transcript (só o tipo do secret é reportado, nunca o
  valor).
- **Mais auditorias e guardas na v0.3.5:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, guarda de escrita persistente (memória do agente, configurações, shell rc, git config), guarda de instalação contra pacotes alucinados e recusa do `git add` explícito de arquivos de credenciais.

A comparação com destructive_command_guard, Guardrails AI, caveman e
headroom — incluindo onde eles são mais fortes — está em
[COMPARISON.md](COMPARISON.md).

## Como funciona o firewall de hook do Claude Code

O bloodwall é um hook, não um proxy. O Claude Code o chama antes e
depois de cada ferramenta; ele responde com uma decisão ou uma
substituição do mesmo formato. Por padrão ele faz fail open (exit 0,
sem saída) em qualquer coisa limpa, malformada ou desconhecida, com
duas exceções deliberadas: payloads acima de 64 MiB são retidos em vez
de passar sem varredura, e a config opt-in `fail_closed = true` faz
payloads malformados bloquearem em vez de passar. O Blood é
pre-alpha e seu TLS e crypto não são auditados, então o bloodwall
nunca termina TLS e nunca guarda suas API keys. Roteamento de gateway
é trabalho de um gateway local como o
[9RouterX](https://github.com/yanstd888/9routerx); o bloodwall guarda
o que o modelo lê e o que pode rodar em seguida. O state fica em
`~/.bloodwall/` (config, `events.jsonl` sem secrets, `pins.json`);
`BLOODWALL_HOME` o substitui. Guard-events e logs de loop por sessão
mais velhos que `state.retention_days` (padrão 30) são podados
automaticamente.

## Limitações honestas (prompt injection, orçamento, latência)

- A saída de uma chamada de ferramenta que falhou não pode ser
  reescrita pelo hook. O bloqueio PreToolUse é a defesa principal ali.
- A detecção de injection é heurística. O padrão
  `hook.injection_mode = "flag"` deixa o conteúdo inalterado e dá ao
  modelo um aviso de conteúdo não confiável. O opt-in `"wrap"` também
  coloca a saída marcada entre marcadores de conteúdo não confiável,
  com o formato JSON preservado. Wrap só marca o que o scorer já pegou:
  uma injection perdida passa sem marca em todos os modos, e nada aqui
  bloqueia toda injection. A taxa de falsos positivos em sessões reais
  ainda não foi medida.
- Keys `st-` da SUPERTOKEN ainda não têm pattern dedicado: o formato
  exato da key não é verificado, então nenhum é adivinhado. Um token
  `st-...` solto na saída passa; um em atribuição com cara de
  credencial (`SUPERTOKEN_API_KEY=st-...`) ainda é pego pela regra
  generic-secret.
- Tetos de orçamento contam tokens medidos, ou USD às taxas do seu
  próprio `prices.toml` datado (`budget.session_cap_usd`). Sem uma
  linha de preço utilizável para um modelo da sessão, o teto em USD
  não é aplicado e `doctor`/`report` dizem isso. Nenhuma tabela de
  preços é inventada e nenhum percentual de economia é afirmado.
- Payloads de hook acima de 64 MiB são retidos atrás de um placeholder
  em vez de passar sem varredura. Transcripts antigos em disco podem
  ainda guardar saída de ferramenta anterior ao bloodwall; o `doctor`
  avisa, o bloodwall não reescreve histórico.
- Latência e outros números de benchmark estão em
  [BENCHMARK.md](BENCHMARK.md), incluindo os que não atingiram a meta.

## Configuração

Tudo opcional. Os padrões são seguros. Seu próprio
`~/.bloodwall/config.toml` pode afrouxar ou apertar; um
`.bloodwall.toml` de projeto só pode apertar, nunca afrouxar a negação
de credenciais. Um repo clonado poderia trazer esse arquivo, então ele
não ganha o direito de abrir seu `.env`.

| Key | Padrão | Significado |
|---|---|---|
| `budget.session_cap_tokens` | `0` (sem teto) | Teto de tokens medidos por sessão; além dele, chamadas são negadas |
| `budget.session_cap_usd` | `0` (sem teto) | Teto em USD por sessão às taxas do seu `prices.toml`, precificado por data de uso; não aplicado quando algum uso da sessão não pode ser precificado por data |
| `budget.warn_at_percent` | `80` | Avisar uma vez neste percentual do teto |
| `loop.max_identical_calls` | `4` | Chamadas idênticas sem resultado alterado antes da parada por loop |
| `hook.fail_closed` | `false` | Bloquear payloads de hook malformados em vez de deixá-los passar |
| `dedup_mode` (sob `[hook]`) | `"off"` | `"on"` guarda blocos grandes redigidos (parágrafos de pelo menos 1024 bytes) em `~/.bloodwall/dedup/` e substitui blocos idênticos posteriores por referências de hash recuperáveis com `bloodwall recall <hash>`; só a sua config |
| `hook.injection_mode` | `"flag"` | `"flag"` avisa sobre saída parecida com injection, conteúdo inalterado; `"wrap"` também a coloca entre marcadores de conteúdo não confiável; `"off"` desliga a verificação. Config de projeto só pode apertar |
| `state.retention_days` | `30` | Dias que guard-events e logs de loop por sessão são mantidos; `0` desliga a poda. Só a sua config |
| `allow_paths` | `[]` | Paths que você permite explicitamente (só a sua config, nunca a de projeto) |

A redação de keys de provedor (Tier A) não pode ser desligada; uma
linha de config que tenta é marcada pelo `doctor` e não tem efeito.

Seu próprio `~/.bloodwall/prices.toml` guarda as taxas datadas do seu
provedor (valores são micro-USD inteiros por 1M tokens; nenhuma tabela
de preços acompanha o bloodwall). Uma linha `[[price]]` com
`effective_from` posterior não reprecifica uso antigo.

## Presets de setup

`bloodwall setup --target opencode --preset 9routerx --model <id>`
gera config de agente. Os presets têm o mesmo peso e são opt-in:
9RouterX local (`http://127.0.0.1:20128/v1`), SUPERTOKEN
([supertoken.id](https://supertoken.id)), outro provedor
OpenAI-compatible, ou manual. Sempre passe `--target` (`opencode` ou
`claude-code`). Schemas OpenCode V1/V2 são detectados e mesclados com
backup; API keys só são escritas como referências `{env:...}`. Para o
Claude Code ele imprime linhas de env para você rodar. Nenhum endpoint
muda silenciosamente e não há busca de lista de modelos neste build.

Disclosure: mantido por Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), que também constrói o
9RouterX e a [SUPERTOKEN](https://supertoken.id). Esses presets ficam
ao lado das outras opções; o bloodwall funciona com qualquer provedor.

## FAQ

**Comportamento de rede.** Não há código de rede neste build para
phone home, uma afirmação mais forte do que uma configuração em que
você precisa confiar. Sem conta, sem telemetria.

**Comportamento em crash.** Por padrão o hook faz fail open e o agente
roda normalmente. Duas exceções: payloads acima de 64 MiB são retidos
em vez de passar sem varredura, e `fail_closed = true` na sua config
faz payloads malformados bloquearem em vez de passar.

**Afrouxar um path.** No seu próprio `~/.bloodwall/config.toml`
(`allow_paths`). Um `.bloodwall.toml` de projeto só pode apertar a
política; ele não pode afrouxar a negação de credenciais, porque um
repo clonado poderia trazer esse arquivo. A redação de keys de
provedor (Tier A) não pode ser desligada.

**Agentes suportados.** Hooks do Claude Code primeiro, verificados
contra o Claude Code 2.1.358 real com um mock server Anthropic local.
O OpenCode roda o mesmo motor pelo plugin em `adapters/opencode/`,
verificado contra o OpenCode 1.19.6 com mock provider local. O Codex
roda pelo adapter de command-hook em `adapters/codex/`, verificado
contra codex-cli 0.164.0-alpha.9 com mock provider Responses local e
servidor MCP local: leituras de credencial e edições `apply_patch` em
arquivos de credencial são negadas antes de a ferramenta rodar, um
patch comum ainda é aplicado, saída com secret de MCP e Bash só chega
ao modelo redigida, e a saída redigida chega como block feedback
porque o Codex não tem `updatedToolOutput`. Nos dois adapters a camada
ask bloqueia em vez de perguntar (ask = block), e nenhum dos dois está
ligado ao CI ainda — veja o README de cada adapter para os limites
exatos. O Cursor tem um protótipo gate-0 em `adapters/cursor/`,
comprovado contra mock dispatch da semântica documentada, ainda não
contra uma instalação real do Cursor (mock-only). Outros agentes ainda
não são suportados.

## Contribuindo

Se você encontrar um falso positivo em trabalho real, esse relato
importa mais do que um pedido de feature: traga um fixture sintético
que o reproduza, diga que trabalho legítimo ele interrompeu e nunca
cole uma key real numa issue para provar um ponto sobre redação.
Relatos de segurança vão pelo private vulnerability reporting do
GitHub; veja [SECURITY.md](SECURITY.md). Não há bug bounty.

Projeto independente, sem afiliação com a Anomaly. Licença MIT.
