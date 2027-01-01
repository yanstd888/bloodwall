# Comparison — bloodwall vs four neighbours (2026-12-31)

Dated, source-linked, and deliberately unflattering where the
other tool is stronger. Stars are popularity, not quality;
they are included only to show market shape. Sources are the
projects' own README/docs unless marked otherwise.

| | bloodwall | destructive_command_guard (dcg) | Guardrails AI | caveman | headroom |
|---|---|---|---|---|---|
| Layer | Agent hook (Pre/PostToolUse) | Agent hook (PreToolUse) | Python app framework wrapping LLM calls | Skill + local proxy | Library / proxy / MCP server |
| Main job | Secret redaction, credential guard, destructive ask, MCP/skill scan + hash-pin, loop/budget brake | Block destructive shell/git/filesystem commands | Validate LLM input/output with installable validators; structured generation | Shorter agent replies + trimmed input | Compress tool output/logs/files before the model |
| Secret handling | Redacts tool output before the model reads it; denies credential reads; denies literal-secret embed in writes and egress via network commands; asks on secret in web/MCP args | Not its stated job (command danger, not secret flow) | Detect-secrets/PII validators exist for app text; no agent tool-output redaction | No | No (compression only) |
| Destructive commands | Ask tier: recursive delete, force-push, kubectl delete, terraform destroy, cloud deletes, SQL drops, download-to-shell | **Stronger**: 50+ security packs (DB, k8s, Docker, cloud, Terraform), heredoc/inline-script scanning, explain + test modes, CI scan | No | No | No |
| Agents covered | Claude Code native; OpenCode + Codex adapters runtime-verified; Cursor prototype mock-verified | **Broader**: Claude Code, Codex, Gemini, Copilot, Cursor, Hermes, Grok, others per its README | Any Python app; not an agent hook | 30+ agents per its README | wrap: claude/codex/cursor/aider/opencode and more |
| Token saving | No compression claim. Opt-in reversible dedup of exact-repeat blocks, measured on synthetic corpus, off by default; honest cost report from your dated prices | No | No (reask can cost more) | **Real but smaller than headline**: own eval 3% median vs "answer concisely" control; 65% is output-only vs verbose default | **Real compression**: own benchmarks 60–95% on JSON, ~20% coding-agent claim; median production compression 4.8% in its telemetry write-up |
| Telemetry / network | None: no network code in the build (capability-enforced), no account | Local hook; check its docs for current behaviour | Hosted remote inference discontinued 2026-08-25 per its README; validators are pip packages | Skill sends nothing; CLI sends usage stats by default (opt-out) per its privacy docs | Anonymous beacon **on by default** (opt-out) per its README/docs |
| Inspectability | `explain` (decision + kind + safer alternative), `verify` (built-in guard corpus), benchmark incl. losses, provenance attestation | Explain mode, test mode, rich denial panels | Validator catalogue + on-fail actions (raise/fix/filter/reask) | Honest-numbers page, committed evals | Accuracy/benchmark pages, dashboard |
| Runtime | Single Blood binary, 4 platforms | Single Rust binary, sub-ms claim | Python 3.10+, per-validator packages | Markdown skill + Go/TS toolkit | Python package + proxy |
| Stars (approx, Dec 2026) | new | ~6.5k | ~7.7k | ~128k | ~82k |

Sources: dcg README (github.com/Dicklesworthstone/destructive_command_guard);
Guardrails README (github.com/guardrails-ai/guardrails);
caveman README + docs/HONEST-NUMBERS + release notes
(github.com/JuliusBrussee/caveman); headroom README + proxy docs
(github.com/headroomlabs-ai/headroom). Star counts from
GitHub snapshots cited in BENCHMARK-adjacent research,
2026-12-26..31; they move daily.

## Where bloodwall is actually ahead

- **Secret flow, both directions.** None of the four redacts
  tool output before the model reads it *and* blocks the
  agent writing/sending a literal secret back out. dcg guards
  command danger; Guardrails validates app text; caveman and
  headroom shrink tokens.
- **No-network as a capability fact**, not a setting: the
  binary is built without network capability, so there is no
  beacon to opt out of. caveman CLI and headroom beacon are
  on by default (both documented, both opt-out).
- **Install-time trust**: MCP/skill scan with hash-pinning and
  re-approval on change. None of the four pins tool
  descriptions.
- **Honest accounting**: measured tokens by cache class, cost
  only from your dated price table, unmeasured rates labelled
  null. No savings percentage is claimed.

## Where bloodwall is behind (stated, not hidden)

- dcg covers more agents, more destructive packs, and claims
  sub-millisecond latency; bloodwall's 256 KiB PostToolUse
  p50 is ~15 ms (BENCHMARK.md).
- Guardrails has a validator ecosystem and structured-output
  generation bloodwall does not attempt.
- caveman and headroom genuinely compress; bloodwall's dedup
  only helps exact repeats and stays off by default.
- Blood is pre-alpha; Rust/Python ecosystems are mature.

## Why the hook-security market has no winner yet

Evidence-based reading, 2026-12-31:

1. **Vendors absorbed the baseline.** Claude Code ships
   permission rules + hooks + OS sandbox; Codex ships
   sandbox modes + approval policy with network off by
   default (official docs). A third-party hook must beat
   "already installed and free", not a vacuum.
2. **False positives kill guards.** A guard that blocks
   legitimate work gets uninstalled; strictness trades
   directly against task success (HarnessSecurity-Bench
   preprint: network isolation cut attack success 137/240 to
   2/240 and legitimate success 600/660 to 438/660). Every
   entrant is tuned on its own corpus; real-session FP rates
   are mostly unmeasured — including bloodwall's.
3. **Trust paradox.** Installing a security hook means
   running a stranger's binary on every tool call, with
   access to everything the agent touches. Supply-chain
   incidents (tampered extensions, stolen publish tokens in
   2026) raise that bar; provenance/checksums help, few
   projects ship them.
4. **Hook fragmentation.** Each agent has a different hook
   contract (Claude Code updatedToolOutput, Codex block+reason,
   Cursor MCP-only redaction). "Supports 30 agents" usually
   means 30 shallow adapters; deep guarantees are per-agent.
5. **No monetization lane.** Token tools sell visible savings;
   security sells avoided loss, which is invisible when it
   works. Guardrails AI was acquired (Harvey, Sep 2026) and
   its hosted inference shut down — the framework lane
   consolidated into a vendor, not a standalone winner.
6. **Distribution is the moat, not features.** caveman/headroom
   won attention with a number people can repeat. Hook guards
   spread through plugin marketplaces and awesome-lists, where
   discovery is slow and incumbency is weak.

Implication for bloodwall: win on verifiable trust
(no-network capability, provenance, explain/verify, published
losses) and secret-flow completeness, not on pack count or
agent count.

## Direct competitors, same concept, other languages (2027-01-02)

Found after the table above was written; stated plainly
because "only one doing this" would be false.

| | bloodwall (Blood) | ai-hooks (Go) | aiguard (Rust) |
|---|---|---|---|
| Stars, 2027-01-02 | 70 | 1 | 4 |
| Redaction + credential guard | yes | yes, wider cloud commands (kubectl/terraform/gh) | yes, 52 gitleaks patterns |
| MCP pin anti-rug-pull | yes | no | yes, SHA-256 |
| Injection | flag-only, honest | minimal | 80+ rules, blocks |
| Budget/loop, snapshot, trifecta | yes | no | no |
| Install/persistence/stale-write guard | yes | no | no |
| Blood/skill/CI/false-green audit | yes | no | no |
| SARIF, shell-pipe mode | no | yes | no |
| Replay TUI, SQLite audit, 8 agents | no | no | yes |

Sources: koalabs-ai/ai-hooks README via LobeHub listing;
adarshkeshri.in/open-source/aiguard; star counts from
directory snapshots 2026-12-15..2027-01-02, they move.

Reading: redaction and MCP pinning are commodities now.
bloodwall's real differences are the Blood-ecosystem audit,
the published benchmark including losses, and the guard set
nobody else ships (install, persistence, stale-write,
budget/loop, snapshot, trifecta). ai-hooks is more practical
in shell/cloud commands; aiguard is deeper on injection and
audit replay. Adoption so far favours bloodwall, which is a
distribution fact, not a quality proof.
