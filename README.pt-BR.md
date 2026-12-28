![bloodwall](assets/banner.png)

[English](README.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | **Português** | [日本語](README.ja.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Website: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**O bloodwall é um firewall de segurança para agentes, feito para hooks do Claude Code** —
o firewall entre o seu agente de código e o modelo. Escrito na
[linguagem de programação Blood](https://github.com/anomalyco/blood),
ele combina redação de segredos, uma proteção de credenciais, varredura
de segurança de MCP e uma proteção de custo em tokens em um único
binário local.

O bloodwall é um hook local, em um único binário, para agentes de
código. Segredos na saída das ferramentas são redigidos antes que o
modelo os leia, arquivos de credenciais são negados antes que uma
ferramenta os abra, loops descontrolados e o gasto de tokens da sessão
ganham um freio, e servidores MCP e skills são varridos e fixados por
hash antes de você instalá-los. Sem conta, sem telemetria, e esta build
não faz nenhuma chamada de rede.

> Status: **v0.3.1, quatro plataformas.** Uma release pequena:
> scripts de instalação verificados, atestação de
> proveniência da release, um GIF de demonstração e o harness do
> Claude Code rodando semanalmente no CI, sobre as cinco repetições
> de reauditoria lançadas na v0.3.0 (relatórios `REAUDIT-1.md`
> a `REAUDIT-5.md`). `bloodwall version` informa
> `0.3.1`. O Linux x86_64 é verificado
> contra o Claude Code 2.1.358 real, com um servidor Anthropic mock
> local. Linux arm64, macOS arm64 e Windows x86_64 compilam,
> testam e passam no smoke-run no CI, e os binários da release são
> esses artefatos do CI. O Blood chama o alvo Windows de
> experimental upstream. Compilar a partir do código-fonte exige Blood
> 0.0.25 e Clang 16+.

## Conteúdo

- [Veja funcionando](#veja-funcionando)
- [Instalação](#instalação)
- [O que ele faz](#o-que-ele-faz-redação-de-segredos-proteção-de-credenciais-varredura-de-mcp)
- [Como funciona](#como-funciona-o-firewall-de-hooks-do-claude-code)
- [Limitações honestas](#limitações-honestas-prompt-injection-orçamento-latência)
- [Presets de setup](#presets-de-setup)
- [FAQ](#faq)
- [Contribuindo](#contribuindo)

## Veja funcionando

![bloodwall demo](assets/demo.gif)

`./demo.sh` roda o fluxo inteiro sobre fixtures sintéticas em poucos
segundos (shell POSIX; no Windows, envie o exemplo abaixo para
`bloodwall.exe hook`). O momento central:

```text
$ echo '{"hook_event_name":"PostToolUse","tool_name":"Bash","tool_response":{"stdout":"API_KEY: Xk9mQ2wZ8rT5vN3bY7cL4dF6 done","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}' | bloodwall hook
{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"bloodwall redacted 1 secret(s) from this tool output before you read it: generic-secret. ...","updatedToolOutput":{"stdout":"API_KEY: [bloodwall: redacted generic-secret] done", ...}}}
```

Essa substituição é o truque inteiro, e também é a restrição: o formato precisa corresponder ao que o runtime do agente enviou, byte a byte na estrutura, ou o Claude Code o ignora e o modelo lê o original; é por isso que todo formato suportado é respaldado por um payload real registrado, e não apenas pela documentação, e por isso formatos simples desconhecidos são redigidos preservando o formato, e apenas
formatos que o bloodwall não consegue reescrever com segurança (payloads de imagem) passam
direto; payloads grandes demais são retidos, não repassados.

## Instalação

Linux/macOS, uma linha. O script baixa o binário da
release para a sua plataforma, verifica-o contra o
`SHA256SUMS.txt` da release (uma divergência não instala nada) e o coloca
em `~/.local/bin/bloodwall`. Leia-o antes de enviá-lo para um
shell; esse conselho vale para todo instalador, incluindo este. Ele vive neste repo como `install.sh`, e a
forma com versão fixada é `sh install.sh v0.3.1`. Adicione `--init`
se você também quiser que ele mescle os hooks e rode `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

Windows (PowerShell): `install.ps1` neste repo faz o
mesmo em `%LOCALAPPDATA%\Programs\bloodwall`, checksum
primeiro. Baixe-o, leia-o, depois `.\install.ps1`.

Prefere fazer na mão? Baixe o binário para a sua
plataforma (`linux-x86_64`,
`linux-arm64`, `macos-arm64` ou `windows-x86_64.exe`) mais o
`SHA256SUMS.txt` da página da release. Verifique o único arquivo
que você baixou. Releases a partir da v0.3.1 também trazem uma atestação de
proveniência de build do GitHub para cada binário; com a CLI do GitHub
instalada, verifique onde o arquivo foi compilado antes de executá-lo:

```sh
gh attestation verify bloodwall-v0.3.1-linux-x86_64 --repo yanstd888/bloodwall
```

Depois mova-o para o seu `PATH` com o nome simples
`bloodwall` (para que o `init` registre esse nome estável nas suas configurações
de hook, e não o nome versionado do download), e então instale
o hook.

Linux:

```sh
grep 'bloodwall-v0.3.1-linux-x86_64$' SHA256SUMS.txt | sha256sum -c -
chmod +x bloodwall-v0.3.1-linux-x86_64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-linux-x86_64 ~/.local/bin/bloodwall
bloodwall init    # merges hooks into Claude Code settings, with backup
bloodwall doctor  # read-only check that everything is wired up
```

macOS (mesmo fluxo, `shasum` em vez de `sha256sum`):

```sh
grep 'bloodwall-v0.3.1-macos-arm64$' SHA256SUMS.txt | shasum -a 256 -c -
chmod +x bloodwall-v0.3.1-macos-arm64
mkdir -p ~/.local/bin
mv bloodwall-v0.3.1-macos-arm64 ~/.local/bin/bloodwall
bloodwall init && bloodwall doctor
```

Windows (PowerShell; compare o hash impresso com a
linha `bloodwall-v0.3.1-windows-x86_64.exe` no `SHA256SUMS.txt`,
depois renomeie o arquivo para `bloodwall.exe` em uma pasta no seu
`PATH`):

```powershell
(Get-FileHash .\bloodwall-v0.3.1-windows-x86_64.exe -Algorithm SHA256).Hash
Move-Item .\bloodwall-v0.3.1-windows-x86_64.exe $env:USERPROFILE\bin\bloodwall.exe
bloodwall init; bloodwall doctor
```

Se `~/.local/bin` (ou a sua pasta no Windows) ainda não estiver no `PATH`,
adicione-a primeiro, ou rode `init` com o caminho completo do
binário renomeado.

Todas as builds usam um piso genérico de CPU, então máquinas x86_64 e arm64
mais antigas não ficam de fora por uma exigência de AVX2 ou Graviton2.
O Windows lida com a resolução do home em `%USERPROFILE%`, caminhos de
credenciais com barra invertida e entradas de hook `bloodwall.exe`.

O `init` é idempotente, deixa seus outros hooks em paz e recusa
configurações JSON inválidas em vez de sobrescrevê-las.
`bloodwall init --remove` desinstala apenas as entradas do bloodwall.
A partir do código-fonte: `blood test && BLOOD_CPU=generic blood build -o bloodwall`
(o piso genérico de CPU que os binários da release usam; sem ele
a build pode exigir uma CPU mais nova do que a máquina para a qual você a copia).

## O que ele faz: redação de segredos, proteção de credenciais, varredura de MCP

**Redação.** O ruleset v1 cobre chaves de provedores de IA (Anthropic,
OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate,
Fireworks), tokens de dev/infra (GitHub, GitLab, npm, PyPI, AWS,
Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean,
segredos de webhook) e casos estruturais: blocos de chave privada, JWTs,
senhas em connection strings, headers bearer, atribuições de env de alta entropia. Chaves publicáveis e identificadores como `hf_model_name`
permanecem intocados. No corpus sintético congelado, o recall foi de
35/35 entre os tiers, com 0 falsos positivos por 10k linhas limpas;
veja [BENCHMARK.md](BENCHMARK.md) para o que isso prova e o que não
prova.

**Proteção antes da execução.** Ler `.env*` (exceto
`.env.example`), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*`,
ou armazenamentos de tokens conhecidos é negado tanto pela ferramenta Read quanto por
leituras óbvias via shell. Comandos destrutivos pedem confirmação primeiro: exclusão
recursiva fora de diretórios de build, `git reset --hard`,
`git push --force` (não `--force-with-lease`), `chmod 777` recursivo,
SQL destrutivo, enviar um download para um shell. Um comando
que o bloodwall não consegue tokenizar com confiança pede confirmação em vez de rodar
sem ser visto. A mesma ferramenta com argumentos idênticos mais de 4 vezes
sem um resultado alterado é interrompida como loop. Um teto de orçamento
opcional em tokens medidos avisa aos 80% e nega além do seu teto; nenhum
teto é definido por padrão.

**Varredura e relatório.** `bloodwall scan` verifica configs de MCP,
`SKILL.md`, `AGENTS.md` e configurações de agente antes da instalação:
segredos embutidos (tipo e localização, nunca o valor),
texto de sobrescrita de instruções, pedidos de credenciais, provável
exfiltração, download-para-shell, instruções ocultas zero-width,
permissões amplas, MCP remoto sem auth visível. Itens limpos
são fixados por hash; uma descrição alterada depois é um achado alto
`pin-changed`, e `--accept-pins` é a única forma de
aprová-la. Redirecionar um symlink fixado também conta.
`bloodwall report` agrega tokens medidos por
modelo e classe de cache a partir de transcrições do Claude Code, mais
contagens de eventos de proteção. O custo aparece apenas a partir de uma tabela de preços datada
que você fornece; caso contrário, o relatório mostra tokens e diz isso.

## Como funciona o firewall de hooks do Claude Code

O bloodwall é um hook, não um proxy. O Claude Code o chama antes e
depois de cada ferramenta; ele responde com uma decisão ou uma substituição
no mesmo formato. Por padrão, ele falha aberto (exit 0, sem saída) em
qualquer coisa limpa, malformada ou desconhecida, com duas exceções
deliberadas: payloads acima de 64 MiB são retidos em vez de passarem
sem varredura, e a config opt-in `fail_closed = true` faz
payloads malformados bloquearem em vez de passarem. O Blood é pré-alpha e seu TLS e sua
criptografia não são auditados, então o bloodwall nunca termina TLS e nunca
guarda suas chaves de API. O roteamento de gateway pertence a um gateway local
como o [9RouterX](https://github.com/yanstd888/9routerx);
o bloodwall protege o que o modelo lê e o que pode rodar em seguida.
O estado vive em `~/.bloodwall/` (config, `events.jsonl` sem
segredos, `pins.json`); `BLOODWALL_HOME` o sobrescreve.

## Limitações honestas (prompt injection, orçamento, latência)

- A saída de uma chamada de ferramenta que falhou não pode ser reescrita pelo
  hook. O bloqueio no PreToolUse é a principal defesa ali.
- A detecção de injeção é heurística, e a quarentena no hook ainda não
  foi construída. Nada aqui bloqueia toda injeção.
- Chaves `st-` do SUPERTOKEN ainda não têm um padrão dedicado: o
  formato exato da chave não é verificado, então nenhum é adivinhado. Um token
  `st-...` isolado na saída passa direto; um que esteja em uma
  atribuição com cara de credencial (`SUPERTOKEN_API_KEY=st-...`)
  ainda é capturado pela regra generic-secret.
- O teto de orçamento conta tokens medidos, não dólares. Nenhuma tabela de preços
  é inventada, e nenhuma porcentagem de economia é afirmada;
  benchmarks de delta de custo e de sucesso de tarefa ainda não foram medidos.
- Alvos de symlink são resolvidos para Read/Edit/Write e para
  comandos de leitura via shell; um caminho que
  ainda não existe é julgado lexicalmente. Fingerprints de loop
  usam JSON canônico dos argumentos, então ordem das chaves e espaços de
  formatação não zeram a contagem.
- Grep/WebFetch e outros formatos de ferramenta desconhecidos são redigidos
  preservando o formato quando a resposta é um objeto simples, array
  ou string; payloads de imagem são deixados em paz de qualquer forma.
  Os limites de `report --days` são em UTC.
- Payloads de hook acima de 64 MiB são retidos atrás de um placeholder
  em vez de passarem sem varredura; rode de novo com uma saída menor. Headers Cookie são redigidos do
  primeiro par com cara de credencial até o fim do header,
  e cursores de paginação (`page_token` e afins) são
  deliberadamente deixados legíveis para a paginação continuar funcionando.
- Transcrições antigas no disco ainda podem guardar saída de ferramenta anterior ao bloodwall;
  o `doctor` avisa, o bloodwall não reescreve o histórico.
- Saída grande de 256 KiB mediu p50 de cerca de 58–73 ms na
  v0.1.0, perdendo a meta de 50 ms de p95. O binário da v0.3.0
  rodou de novo o mesmo corpus a p50 16.30 ms / p95 21.05 ms
  (uma execução, VM compartilhada — relatado, não garantido). A 1 MiB,
  saída em formato de palavras sonda a cerca de 58 ms de mediana; nenhuma meta de 1 MiB
  é afirmada. Números e método em
  [BENCHMARK.md](BENCHMARK.md).

## Presets de setup

`bloodwall setup --target opencode --preset 9routerx --model <id>`
gera a config do agente. Os presets estão em pé de igualdade e são
opt-in: 9RouterX local (`http://127.0.0.1:20128/v1`),
SUPERTOKEN, outro provedor compatível com OpenAI, ou manual.
Passe sempre `--target` (`opencode` ou `claude-code`). É isso
que decide a config de qual agente será escrita.
Schemas OpenCode V1/V2 são detectados e mesclados com backup; chaves de API
são escritas apenas como referências `{env:...}`. Para o Claude Code,
ele imprime linhas de env para você rodar por conta própria. Nenhum endpoint muda
silenciosamente, e não há busca de lista de modelos nesta build.

Divulgação: mantido por Muhammad Dian
([@yanstd888](https://github.com/yanstd888)), que também constrói o
9RouterX e o [SUPERTOKEN](https://supertoken.id). Esses presets
ficam ao lado das outras opções; o bloodwall funciona com qualquer provedor.

## FAQ

**Comportamento de rede.** Não há código de rede nesta build para ligar para casa, o que é uma afirmação mais forte do que uma configuração em que você precisa confiar.

**Comportamento em crash.** Por padrão, o hook falha aberto e o
agente roda normalmente; uma proteção que quebra sua sessão acaba
desinstalada, então ela é feita para desaparecer em caso de erro. Duas
exceções: payloads acima de 64 MiB são retidos
em vez de passarem sem varredura, e definir
`fail_closed = true` na sua config faz payloads malformados
bloquearem em vez de passarem.

**Relaxar um caminho.** No seu próprio `~/.bloodwall/config.toml`
(`allow_paths`). Um `.bloodwall.toml` de projeto só pode apertar a
política (limites menores de loop/orçamento, fail-closed); ele não pode relaxar a
negação de credenciais, porque um repositório clonado poderia trazer esse
arquivo. A redação de chaves de provedor (Tier A) não pode ser desligada; uma
linha de config que tenta é sinalizada pelo `doctor` como problema
e não tem efeito.

**Agentes suportados.** Hooks do Claude Code primeiro, porque é onde o contrato de hook é comprovado; o OpenCode ganha geração de config hoje, e ligar sua superfície de hook espera até que ela possa ser verificada da mesma forma, em vez de prometida a partir de uma folha de especificações.

## Contribuindo

Se você esbarrar em um falso positivo no trabalho real, esse relato importa mais do que um pedido de recurso: traga uma fixture sintética que o reproduza, diga qual trabalho legítimo ele interrompeu e nunca cole uma chave real em uma issue para provar um ponto sobre redação. Relatos de segurança vão pelo
relato privado de vulnerabilidades do GitHub; veja [SECURITY.md](SECURITY.md). Não há
bug bounty.

Projeto independente, sem afiliação com a Anomaly. Licença MIT.
