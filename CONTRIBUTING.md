# Contributing to bloodwall

Thanks for looking. Small pull requests review fastest. A failing test that shows the bug is worth more than a long explanation.

## Toolchain

bloodwall is written in Blood, and CI and releases currently use **Blood 0.0.30**, so use that version when you reproduce a problem or prepare a change because other Blood versions may behave differently while the language is still moving quickly. You also need a C toolchain that Blood can use on your platform; on Linux, CI installs Clang and LLD.

## Before you open a pull request

Run the same basic checks as CI:

```sh
blood test
blood check
blood lint
BLOOD_CPU=generic blood build -o bloodwall
```

`blood lint` must print `ok: 0 lint findings`: CI fails on any advice or warning finding, even though `blood lint` itself exits 0 when only advice remains.

`BLOOD_CPU=generic` matters because it matches the CPU floor used for release binaries instead of quietly tuning the build for the machine in front of you. If your change affects hook behaviour, policy decisions, redaction, scanning, reporting, or setup, add a regression test for the exact case you fixed; a test that failed before the patch and passes after it is the clearest proof we can ask for.

## Test fixtures and secrets

Never put a real credential in a test, issue, commit, or pull request, including your own keys, even revoked ones. Synthetic secrets in tests must be assembled at runtime with the existing `fx()` helper, so do not paste a complete key-shaped literal into the source tree. GitHub secret scanning cannot tell a fixture from a leak, and neither can a reader skimming the diff.

Split it. Join it in the test. The same rule applies to webhook URLs and other credential-shaped strings: if a fixture needs the full shape to exercise a rule, build that shape at runtime.

## Repository layout

The shipping code lives in `src/`, benchmarks live in `benchmark/`, and the public site lives in `docs/`. `proto/` is an archive of the original gate-0 prototype, so leave it alone; it is kept as evidence of the first proof, not as a second implementation to maintain.

## Pull requests

Keep each pull request to one problem, and say what broke, how you reproduced it, and which test now covers it. If behaviour changes on purpose, name the old behaviour and the new one plainly. Docs-only fixes are welcome too.

For benchmark or performance claims, include the command, platform, Blood version, and whether the number came from one run or several, because one noisy run is still useful as long as it is labelled that way.
