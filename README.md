# vmate-blood

The vmate project, written in [Blood](https://blood-lang.org) — a store-backed, ownership-first systems language (pre-alpha v0.0.28).

## Layout

```
package.blood   Blood package manifest (name: vmate_blood, entry: vmate_blood.main)
main.blood      Entry point + inline tests
AGENTS.md       Notes for coding agents working in this repo
```

## Toolchain

- **Blood** v0.0.28: `curl -fsSL https://blood-lang.org/install.sh | sh` → `~/.blood/bin/blood`
- **Blood Browser** 0.1.14 (headless browser for UI screenshots, GUI phase only — not used by the current CLI port/CI): `curl -fsSL https://raw.githubusercontent.com/context-dot-dev/blood-browser/main/install.sh | sh -s install` → `~/.local/bin/blood-browser`

## Commands

```sh
blood check       # type + ownership check
blood test        # run tests
blood lint        # style/lint checks
blood build       # build binary
blood run         # run entry
```

## CI

CI is remote-only and lives on the `gitlab-ci` branch (`.gitlab-ci.yml@codewiththiha/vmate-blood:gitlab-ci`).
Jobs target the assigned `macos` runner only (thiha-2.local, darwin/arm64); the project `ci_config_path` reads the config from the `gitlab-ci` branch, so feature branches carry no `.gitlab-ci.yml` stub.
There is no visual/screenshot job while the CLI port is in progress; headless UI screenshots are a later GUI-phase concern.

## Local development rules

- Never commit secrets; CI credentials live in the runner environment only.
- `blood pkg search` / `blood map --sig` before writing helpers — see `AGENTS.md`.
- This is a pre-alpha language: no back-compat guarantees; pin the toolchain with `toolchain: "0.0.28"` if needed.
