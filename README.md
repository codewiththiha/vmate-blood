# vmate-blood

The vmate project, written in [Blood](https://blood-lang.org) — a store-backed, ownership-first systems language (pre-alpha v0.0.28).

This repository is the Blood port of **vmate-cli 1.2.4** (`b3673df`): an OpenVPN config scanner, tester and connector. The full CLI is implemented — `scan`, `connect`, `recent`, `all`, `export`, `managed`, `doctor` and `completions` — with behaviour, messages, exit codes and on-disk formats (SQLite schema, settings file, generated configs) matching the Rust original. The Rust `ui/*` terminal UI is deferred to the later GUI phase; the console fallbacks are in place.

## Build and run

```sh
blood build     # produces ./vmate_blood
./vmate_blood --help
./vmate_blood doctor
./vmate_blood scan /path/to/configs
./vmate_blood recent
```

Global options (before the subcommand): `-v/--verbose`, `-f/--filter JP,KR`, `--db`, `--openvpn-bin`, `--killall`, `--no-elevate`, `--ipinfo-token`, `--save-defaults`. `--version` prints `1.2.4`.

Environment variables (flags win over env):

| Variable | Meaning |
| --- | --- |
| `VMATE_DB` | SQLite database path (default: `~/.config/vmate-cli/vmate.db`) |
| `VMATE_OPENVPN_BIN` | OpenVPN binary to run (default: `openvpn`) |
| `IPINFO_TOKEN` | ipinfo.io API token (default: the built-in free key) |

## Layout

```
package.blood        Blood package manifest (name: vmate_blood, entry: vmate_blood.main)
package.lock         Pinned dependency graph (regenerate with `blood pkg update`)
src/main.blood       Entry point: parse, env-aware settings resolution, dispatch
src/cli/             Argument definitions, settings resolution, printing, DB glue
src/cli/commands/    One module per subcommand (doctor, completions, export,
                     recent, scan, connect, all, managed), each with tests
src/core/            Domain core mirroring vmate-core: builtin providers, connect
                     loop, SQLite repo, export, geo lookup, OpenVPN parsing and
                     process handling, scan service, system helpers
AGENTS.md            Notes for coding agents working in this repo
CHANGELOG.md         Change history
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
python3 scripts/check_style.py comments   # comment style gate (also in CI)
```

## CI

CI is remote-only and lives on the `gitlab-ci` branch (`.gitlab-ci.yml@codewiththiha/vmate-blood:gitlab-ci`).
Jobs target the assigned `macos` runner only (thiha-2.local, darwin/arm64); the project `ci_config_path` reads the config from the `gitlab-ci` branch, so feature branches carry no `.gitlab-ci.yml` stub.
There is no visual/screenshot job while the CLI port is in progress; headless UI screenshots are a later GUI-phase concern.

## Local development rules

- Never commit secrets; CI credentials live in the runner environment only.
- `blood pkg search` / `blood map --sig` before writing helpers — see `AGENTS.md`.
- This is a pre-alpha language: no back-compat guarantees; pin the toolchain with `toolchain: "0.0.28"` if needed.
