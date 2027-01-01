![bloodwall](assets/banner.png)

[🇬🇧 English](README.md) | [🇮🇩 Bahasa Indonesia](README.id.md) | [🇮🇳 हिन्दी](README.hi.md) | [🇨🇳 简体中文](README.zh-CN.md) | [🇧🇷 Português](README.pt-BR.md) | [🇯🇵 日本語](README.ja.md) | **🇪🇸 Español** | [🇫🇷 Français](README.fr.md) | [🇩🇪 Deutsch](README.de.md) | [🇷🇺 Русский](README.ru.md) | [🇰🇷 한국어](README.ko.md) | [🇸🇦 العربية](README.ar.md) | [🇧🇩 বাংলা](README.bn.md) | [🇵🇰 اردو](README.ur.md) | [🇹🇷 Türkçe](README.tr.md) | [🇻🇳 Tiếng Việt](README.vi.md) | [🇮🇹 Italiano](README.it.md) | [🇺🇦 Українська](README.uk.md) | [🇵🇱 Polski](README.pl.md) | [🇳🇱 Nederlands](README.nl.md)

# bloodwall

[![Release](https://img.shields.io/github/v/release/yanstd888/bloodwall)](https://github.com/yanstd888/bloodwall/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE) [![CI](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/ci.yml) [![Harness](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml/badge.svg)](https://github.com/yanstd888/bloodwall/actions/workflows/harness.yml)

Sitio web: [yanstd.dev/bloodwall](https://yanstd.dev/bloodwall/)

**bloodwall es un firewall de seguridad para agentes, pensado para los hooks de Claude Code**: el firewall entre tu agente de programación y el modelo. Escrito en el [lenguaje de programación Blood](https://github.com/anomalyco/blood), combina en un solo binario local la redacción de secretos, una guardia de credenciales, el escaneo de seguridad de MCP y una guardia de coste de tokens.

Los secretos en la salida de las herramientas se redactan antes de que el modelo los lea, los archivos de credenciales se deniegan antes de que una herramienta los abra, los bucles descontrolados y el gasto de tokens de la sesión tienen un freno, y los servidores MCP y las skills se escanean y se fijan por hash antes de instalarlos. Sin cuenta, sin telemetría y sin ninguna llamada de red en esta compilación.

**Claude Code primero; OpenCode y Codex mediante adaptadores.** El contrato de hooks está probado en Claude Code; OpenCode (`adapters/opencode/`) y Codex (`adapters/codex/`) ejecutan el mismo motor, verificados contra su runtime real con un proveedor mock local. El adaptador de Cursor (`adapters/cursor/`) es un prototipo verificado solo con mock, todavía no contra una instalación real de Cursor. Otros agentes aún no están soportados (ver FAQ).

> Estado: **v0.3.5** (2027-01-01). Adaptador de Codex, deduplicación reversible (opt-in, desactivada por defecto) y endurecimiento de shell/scan, sobre v0.3.3. Cubierto por 190 tests de paquete. `bloodwall version` informa `0.3.5`. Compilar desde el código fuente requiere Blood 0.0.30 y Clang 16+ (Clang 18+ en Linux/macOS arm64 o Apple Clang 17+ en macOS arm64).

| Plataforma | Verificación |
|---|---|
| Linux x86_64 | Claude Code 2.1.358 real contra un servidor Anthropic mock local |
| Linux arm64 | Compilación, tests y smoke-run en verde en CI |
| macOS arm64 | Compilación, tests y smoke-run en verde en CI |
| Windows x86_64 | Compilación, tests y smoke-run en verde en CI (Blood considera experimental el target de Windows) |

Los binarios de release son esos artefactos de CI. OpenCode 1.19.6 y Codex 0.164.0-alpha.9 fueron verificados contra su runtime real con proveedores mock locales; Cursor, solo con mock.

## Instalación

Linux/macOS, una línea. El script descarga el binario de release de tu plataforma, lo verifica contra el `SHA256SUMS.txt` de la release (si no coincide, no instala nada) y lo deja en `~/.local/bin/bloodwall`. Léelo antes de pasarlo a un shell; ese consejo vale para todo instalador, incluido este. Vive en este repo como `install.sh`, y la forma con versión fijada es `sh install.sh v0.3.5`. Para actualizar, vuelve a ejecutar el instalador: reemplaza el binario en su sitio y no toca tus hooks ni tu configuración. Añade `--init` si también quieres que fusione los hooks y ejecute `doctor`.

```sh
curl -fsSL https://raw.githubusercontent.com/yanstd888/bloodwall/main/install.sh | sh
bloodwall init    # fusiona los hooks en los ajustes de Claude Code, con copia de seguridad
bloodwall doctor  # comprueba que todo está conectado (también poda el estado caducado)
```

Windows (PowerShell): `install.ps1`, en este repo, hace lo mismo en `%LOCALAPPDATA%\Programs\bloodwall`, con checksum primero. Descárgalo, léelo y luego ejecuta `.\install.ps1`.

¿Prefieres hacerlo a mano? Descarga el binario de tu plataforma (`linux-x86_64`, `linux-arm64`, `macos-arm64` o `windows-x86_64.exe`) más `SHA256SUMS.txt` desde la página de la release y verifica el archivo descargado. Las releases desde v0.3.1 también incluyen una atestación de procedencia de compilación de GitHub para cada binario; con la CLI de GitHub instalada, comprueba dónde se compiló el archivo antes de ejecutarlo:

```sh
gh attestation verify bloodwall-v0.3.5-linux-x86_64 --repo yanstd888/bloodwall
```

Después muévelo a tu `PATH` con el nombre simple `bloodwall` (para que `init` registre ese nombre estable en tus hooks, no el nombre versionado de la descarga) y ejecuta `bloodwall init` y `bloodwall doctor`. Si `~/.local/bin` (o tu carpeta de Windows) aún no está en el `PATH`, añádela primero o ejecuta `init` con la ruta completa al binario renombrado. Todas las compilaciones usan un suelo de CPU genérico, sin requisito de AVX2 ni Graviton2. `init` es idempotente, deja tus otros hooks en paz y rechaza ajustes JSON inválidos en vez de sobrescribirlos. `bloodwall init --remove` desinstala solo las entradas de bloodwall. Desde el código fuente: `blood test && BLOOD_CPU=generic blood build -o bloodwall`.

## Qué hace

**Redacción.** El ruleset v1 cubre claves de proveedores de IA (Anthropic, OpenAI, OpenRouter, Groq, Google, Hugging Face, xAI, Replicate, Fireworks), tokens dev/infra (GitHub, GitLab, npm, PyPI, AWS, Stripe, Slack, SendGrid, Twilio, Telegram, Shopify, DigitalOcean, secretos de webhook) y casos estructurales: bloques de clave privada, JWT, contraseñas en cadenas de conexión, cabeceras bearer y asignaciones de entorno de alta entropía. Las claves publicables e identificadores como `hf_model_name` quedan intactos. En el corpus sintético congelado, la recuperación fue 35/35 entre niveles con 0 falsos positivos por cada 10k líneas limpias; ver [BENCHMARK.md](BENCHMARK.md) para lo que eso prueba y lo que no.

**Guardia antes de ejecutar.** Leer `.env*` (excepto `.env.example`), `~/.ssh/`, `~/.aws/credentials`, `*.pem`, `id_*` o almacenes de tokens conocidos se deniega tanto por la herramienta Read como por lecturas obvias de shell. Los comandos destructivos piden confirmación primero: borrado recursivo fuera de directorios de build, `git reset --hard`, `git push --force` (no `--force-with-lease`), `chmod 777` recursivo, SQL destructivo, pasar una descarga a un shell. Un comando que bloodwall no puede tokenizar con confianza pregunta en vez de ejecutarse sin verse. La misma herramienta con argumentos idénticos más de 4 veces sin un resultado cambiado se detiene como bucle. Un límite de presupuesto opcional, en tokens medidos o en USD según tu propio `prices.toml` fechado, avisa al 80% y deniega pasado tu límite; por defecto no hay límite. Un límite en USD solo se aplica cuando el uso de cada modelo de la sesión puede valorarse por fecha de uso; en caso contrario se informa como no aplicado, nunca se valora adivinando.

**Escaneo e informe.** `bloodwall scan` revisa configuraciones MCP, `SKILL.md`, `AGENTS.md`, ajustes de agente y paquetes Blood (`package.blood` / `workspace.blood` / fuentes `.blood`) antes de instalar: secretos incrustados (tipo y ubicación, nunca el valor), texto de anulación de instrucciones, peticiones de credenciales, exfiltración probable, descarga-a-shell, instrucciones ocultas de ancho cero, permisos amplios y MCP remoto sin autenticación visible. Lo limpio se fija por hash; una descripción cambiada después es un hallazgo alto `pin-changed`, y `--accept-pins` es la única forma de aprobarlo. `bloodwall report` agrega tokens medidos por modelo y clase de caché desde transcripciones de Claude Code, más conteos de eventos de guardia. El coste solo aparece desde una tabla de precios fechada que tú aportes (`~/.bloodwall/prices.toml`); si no, el informe muestra tokens y lo dice. La valoración es por fecha de uso: cada día toma la última fila cuyo `effective_from` sea ese día o anterior, así que añadir una fila nueva nunca revalora el uso antiguo.

**Deduplicación reversible (opt-in, desactivada por defecto).** Con `dedup_mode = "on"` bajo `[hook]` en tu `~/.bloodwall/config.toml`, un bloque grande de la salida de una herramienta —un párrafo separado por líneas en blanco de al menos 1024 bytes— pasa completo la primera vez y su texto redactado se guarda localmente por hash en `~/.bloodwall/dedup/` (solo para el propietario). Un bloque idéntico posterior se reemplaza por una referencia corta `[bloodwall dedup: repeated block <hash> ...]`, y `bloodwall recall <hash>` imprime el original redactado guardado, exacto. Solo se guarda texto redactado, así que recall no puede resucitar un secreto; la salida marcada como posible inyección nunca se deduplica; un `.bloodwall.toml` de proyecto no puede activarla ni desactivarla. Solo repeticiones exactas: un bloque cambiado en un carácter, una repetición pequeña o un bloque único no ahorra nada. Está desactivada por defecto porque el ahorro se concentra en trabajo con muchas repeticiones y las tasas reales de repetición/recall aún no están medidas; no se afirma ningún porcentaje de ahorro en sesiones reales.

### Nuevo en v0.3.5

Las siguientes funciones forman parte de v0.3.5:

- **Guardia de salida (outbound guard).** Escribir un secreto literal en un archivo (Write/Edit/apply_patch) se deniega, enviarlo por un comando de red (curl/wget/ssh/rsync y similares) se deniega, y un secreto en argumentos de WebFetch/MCP pide confirmación primero. Las referencias a variables de entorno y los placeholders pasan; escribir en un archivo de credenciales como `.env` sigue solo pidiendo confirmación, porque ese es el propósito del archivo.
- **Bucle A-B-A-B.** La detección de bucles también atrapa la oscilación A-B-A-B, no solo repeticiones idénticas.
- **`bloodwall explain`.** `bloodwall explain -- rm -rf src` imprime la decisión, el tipo de regla y una alternativa más segura sin ejecutar nada.
- **`bloodwall verify`.** Ejecuta el corpus de guardia integrado (54 casos de ataque + limpios) por las mismas decisiones.
- **Escaneo de `package.blood`.** `scan` cubre paquetes Blood: `caps` ausentes (omitir caps permite todo el acceso al host localmente en Blood), caps amplias Net/Process/Db y Grants, dependencias Git sin fijar o fijadas por rama, `allow_ffi`/`allow_callbacks`, dependencias crypto/TLS sin auditar, dependencias tempranas de la suite MCP, toolchain sin fijar y `std.Unsafe`/FFI en las fuentes.
- **Siete guardias más:**
  1. `bloodwall scan --cap-diff OLD NEW` lista las capacidades que añade una actualización de manifiesto.
  2. `blood pkg add` y `blood toolchain install` piden confirmación primero, porque Blood no tiene registro central.
  3. `doctor` comprueba el pin de toolchain del manifiesto sin ejecutar el binario.
  4. El escaneo MCP une las descripciones de herramientas para atrapar frases de instrucción divididas entre ellas (split-payload).
  5. Tríada letal (lethal-trifecta): tras una sesión que lee datos privados y recibe contenido marcado como inyección, las llamadas salientes (WebFetch, MCP, comandos de red) se deniegan.
  6. Una confirmación de comando destructivo guarda antes una instantánea acotada del worktree en `~/.bloodwall/snapshots/` (profundidad 2, máximo 200 archivos, máximo 8 MiB; nombres de credenciales omitidos; una copia de archivos, no un git stash).
  7. `init` instala un hook UserPromptSubmit que bloquea un secreto literal pegado antes de que llegue a una transcripción, solo para los tipos de secreto conocidos.
- **Más auditorías y guardias en v0.3.5:** `scan --skills`, `--false-green`, `--ci`, `--caps-json`, `--as-consumer`, guardia de escritura persistente (memoria del agente, ajustes, shell rc, git config), guardia de instalación contra paquetes alucinados y rechazo del `git add` explícito de archivos de credenciales.

## Cómo funciona

bloodwall es un hook, no un proxy. Claude Code lo llama antes y después de cada herramienta; responde con una decisión o un reemplazo con la misma forma. Por defecto falla abierto (exit 0, sin salida) ante cualquier cosa limpia, malformada o desconocida, con dos excepciones deliberadas: los payloads de más de 64 MiB se retienen en vez de pasar sin escanear, y la opción `fail_closed = true` hace que los payloads malformados bloqueen en vez de pasar. Blood es pre-alfa y su TLS y cripto no están auditados, así que bloodwall nunca termina TLS ni guarda tus claves de API. El enrutado a gateways pertenece a un gateway local como [9RouterX](https://github.com/yanstd888/9routerx); bloodwall guarda lo que el modelo lee y lo que puede ejecutarse después. El estado vive en `~/.bloodwall/` (configuración, `events.jsonl` sin secretos, `pins.json`); `BLOODWALL_HOME` lo sobrescribe. Los eventos de guardia y los logs de bucle por sesión más viejos que `state.retention_days` (30 por defecto) se podan automáticamente; un `.bloodwall.toml` de proyecto no puede cambiar la retención en ningún sentido.

## Limitaciones honestas

- La salida de una llamada a herramienta fallida no puede reescribirse a través del hook. El bloqueo en PreToolUse es la defensa principal ahí.
- La detección de inyección es heurística. La salida de herramienta con puntuación 5+ en señales ponderadas (anulación de instrucciones, petición de credenciales, exfiltración, suplantación de rol, unicode oculto) recibe un aviso de contenido no confiable para el modelo y un evento `quarantine`. El modo por defecto `hook.injection_mode = "flag"` deja el contenido intacto; el opt-in `"wrap"` además marca los valores de cadena señalados entre marcadores de contenido no confiable, preservando la forma. Una inyección no detectada pasa sin marcar en todos los modos; nada de esto bloquea toda inyección. La tasa de falsos positivos en sesiones reales no está medida.
- Las claves `st-` de SUPERTOKEN aún no tienen patrón dedicado: la forma exacta de la clave no está verificada, así que no se adivina ninguna. Un token `st-...` suelto en la salida pasa; uno dentro de una asignación con aspecto de credencial (`SUPERTOKEN_API_KEY=st-...`) sí lo atrapa la regla genérica de secretos.
- Los límites de presupuesto cuentan tokens medidos, o USD según tu propio `prices.toml` fechado (`budget.session_cap_usd`). Sin una fila de precio usable para un modelo de la sesión, el límite en USD no se aplica y `doctor`/`report` lo dicen. No se inventa ninguna tabla de precios ni se afirma ningún porcentaje de ahorro.
- Los destinos de symlink se resuelven para Read/Edit/Write y para comandos lectores de shell; una ruta que aún no existe se juzga léxicamente. Las huellas de bucle usan JSON canónico de argumentos.
- Los payloads de hook de más de 64 MiB se retienen tras un placeholder en vez de pasar sin escanear. Las transcripciones antiguas en disco pueden guardar salida anterior a bloodwall; `doctor` avisa, bloodwall no reescribe la historia.

## Configuración

Todo opcional. Los valores por defecto son seguros. Tu propio `~/.bloodwall/config.toml` puede relajar o endurecer; un `.bloodwall.toml` de proyecto solo puede endurecer, nunca relajar la denegación de credenciales: un repo clonado podría traer ese archivo, así que no puede des-denegar tu `.env`.

| Clave | Por defecto | Significado |
|---|---|---|
| `budget.session_cap_tokens` | `0` (sin límite) | Límite de tokens medidos por sesión; pasado, las llamadas se deniegan |
| `budget.session_cap_usd` | `0` (sin límite) | Límite en USD por sesión según tu `prices.toml`, valorado por fecha de uso; no se aplica si algún uso no puede valorarse por fecha |
| `budget.warn_at_percent` | `80` | Avisa una vez en este porcentaje del límite |
| `report.tz_offset_hours` | sin definir (UTC) | Desplazamiento del límite de día del informe, horas enteras `-12..+14`; la bandera `--tz` lo sobrescribe |
| `loop.max_identical_calls` | `4` | Llamadas idénticas sin resultado cambiado antes de parar el bucle |
| `hook.fail_closed` | `false` | Bloquea payloads de hook malformados en vez de dejarlos pasar |
| `dedup_mode` (bajo `[hook]`) | `"off"` | `"on"` guarda bloques grandes redactados (párrafos de al menos 1024 bytes) en `~/.bloodwall/dedup/` y reemplaza bloques idénticos posteriores por referencias de hash recuperables con `bloodwall recall <hash>`. Solo tu configuración: un `.bloodwall.toml` de proyecto no puede activarlo ni desactivarlo |
| `hook.injection_mode` | `"flag"` | `"flag"` avisa sobre salida con aspecto de inyección, contenido intacto; `"wrap"` además marca los valores señalados; `"off"` desactiva la comprobación. La configuración de proyecto solo puede endurecerlo |
| `state.retention_days` | `30` | Días de eventos de guardia y logs de bucle por sesión que se conservan; `0` desactiva la poda. Solo tu configuración |
| `allow_paths` | `[]` | Rutas que permites explícitamente (solo tu configuración, nunca la de proyecto) |

La redacción de claves de proveedor (Tier A) no puede desactivarse; una línea de configuración que lo intente es marcada por `doctor` y no tiene efecto. Tu `~/.bloodwall/prices.toml` usa importes en micro-USD enteros por 1M de tokens, con filas `[[price]]` fechadas por `effective_from`; ninguna tabla de precios viene con bloodwall. Una fila malformada avisa con número de línea y se ignora, nunca se pone a cero en silencio.

## Presets de configuración

`bloodwall setup --target opencode --preset 9routerx --model <id>` genera la configuración del agente. Los presets están en pie de igualdad y son opt-in: 9RouterX local (`http://127.0.0.1:20128/v1`), SUPERTOKEN ([supertoken.id](https://supertoken.id)), otro proveedor compatible con OpenAI, o manual. Pasa siempre `--target` (`opencode` o `claude-code`): eso decide la configuración de qué agente se escribe. Los esquemas OpenCode V1/V2 se detectan y se fusionan con copia de seguridad; las claves de API solo se escriben como referencias `{env:...}`. Para Claude Code imprime líneas de entorno para que las ejecutes tú. Ningún endpoint cambia en silencio y no hay descarga de lista de modelos en esta compilación.

Divulgación: mantenido por Muhammad Dian ([@yanstd888](https://github.com/yanstd888)), que también construye 9RouterX y SUPERTOKEN. Esos presets están junto a las demás opciones, en pie de igualdad con el preset de otro proveedor y el manual; bloodwall funciona con cualquier proveedor.

## FAQ

**Comportamiento de red.** No hay código de red en esta compilación con el que llamar a casa, una afirmación más fuerte que un ajuste en el que tengas que confiar. Sin cuenta y sin telemetría.

**Comportamiento ante fallos.** Por defecto el hook falla abierto y el agente funciona con normalidad; una guardia que rompe tu sesión se desinstala, así que está hecha para desaparecer ante un error. Dos excepciones: los payloads de más de 64 MiB se retienen en vez de pasar sin escanear, y `fail_closed = true` hace que los payloads malformados bloqueen.

**Relajar una ruta.** En tu propio `~/.bloodwall/config.toml` (`allow_paths`). Un `.bloodwall.toml` de proyecto solo puede endurecer la política; no puede relajar la denegación de credenciales. La redacción Tier A no puede desactivarse.

**Agentes soportados.** Primero los hooks de Claude Code, donde el contrato está probado en CI (Claude Code 2.1.358 contra un mock local). OpenCode ejecuta el mismo motor mediante el plugin de `adapters/opencode/`, verificado contra OpenCode 1.19.6 con un proveedor mock local. Codex lo ejecuta mediante el adaptador de command-hook de `adapters/codex/`, verificado contra codex-cli 0.164.0-alpha.9 con un proveedor Responses mock local y un servidor MCP local; como Codex no tiene `updatedToolOutput`, la salida redactada llega como feedback de bloqueo. En ambos adaptadores el nivel «preguntar» bloquea en vez de preguntar, y ninguno está aún en CI. Cursor tiene un prototipo en `adapters/cursor/`, probado solo contra un mock de la semántica documentada, todavía no contra una instalación real. Otros agentes aún no están soportados.

## Contribuir

Si te topas con un falso positivo en trabajo real, ese informe importa más que una petición de función: trae un fixture sintético que lo reproduzca, di qué trabajo legítimo interrumpió y nunca pegues una clave real en un issue para demostrar algo sobre redacción. Los informes de seguridad van por el reporte privado de vulnerabilidades de GitHub; ver [SECURITY.md](SECURITY.md). No hay bug bounty.

Proyecto independiente, no afiliado a Anomaly. Licencia MIT.
