# Security

bloodwall is a security tool, so reports about it are taken
seriously. If you find a way for a secret to reach the model past
the hook, a false-positive class that breaks legitimate work, or
any other vulnerability, please report it privately first via
GitHub's private vulnerability reporting on this repository
(Security tab) instead of a public issue.

There is no bug bounty. Reports are acknowledged and fixed in the
open once a fix exists; credit is given unless you ask otherwise.

## Supported versions

| Version | Supported |
| --- | --- |
| `main` | Yes — fixes land here first |
| v0.3.4 (latest release) | Yes |
| v0.3.3 | Yes — security fixes only |
| v0.3.2 | Yes — security fixes only |
| v0.3.1 | Yes — security fixes only |
| v0.2.0 and earlier | No — upgrade to v0.3.4 or build from main |

v0.3.0 ships the re-audit 1-5 hardening that v0.2.0
predates, so a report against an older binary may already
be fixed; saying which one you tested (`bloodwall version`)
saves a round trip.

Known limits are documented in the README. Two worth naming
here: failed-tool output cannot be rewritten through the hook,
and prompt-injection handling is heuristic flagging by default
with opt-in spotlight wrapping (`injection_mode = "wrap"`), so
bloodwall does not claim to detect or block every injected
instruction in tool output; a missed injection passes unmarked.
Those are design limits, not vulnerabilities, but ways to
narrow them are welcome as issues.
