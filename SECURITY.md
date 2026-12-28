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
| `main` (unreleased, reports `0.2.0+main`) | Yes — fixes land here first |
| v0.2.0 (latest release) | Yes |
| v0.1.0 and earlier | No — upgrade to v0.2.0 or build from main |

Re-audit 1-5 hardening is unreleased on main, so a report
against the v0.2.0 binary may already be fixed there; saying
which one you tested (`bloodwall version`) saves a round
trip.

Known limits are documented in the README. Two worth naming
here: failed-tool output cannot be rewritten through the hook,
and prompt-injection quarantine is not built yet, so bloodwall
does not claim to detect or block injected instructions in tool
output. Those are design limits, not vulnerabilities, but ways
to narrow them are welcome as issues.
