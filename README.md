# vmate-blood

A command-line tool for scanning, testing and connecting OpenVPN configs.

## Install

Requires [Blood](https://blood-lang.org). Install it with:

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
```

Then build the project:

```sh
blood build
```

The binary lands at `./vmate_blood`.

## Usage

```sh
./vmate_blood --help
./vmate_blood doctor
./vmate_blood scan /path/to/configs
./vmate_blood recent
./vmate_blood connect
./vmate_blood all
./vmate_blood export
./vmate_blood managed
./vmate_blood completions
```

Global options go before the subcommand:

| Option | Meaning |
| --- | --- |
| `-v` / `--verbose` | Verbose output |
| `-f` / `--filter JP,KR` | Filter by country codes |
| `--db` | Override the database path |
| `--openvpn-bin` | OpenVPN binary to run |
| `--killall` | Kill all running sessions |
| `--no-elevate` | Skip privilege elevation |
| `--ipinfo-token` | ipinfo.io API token |
| `--save-defaults` | Persist flags as defaults |

Environment variables work too — flags always win over env:

| Variable | Meaning |
| --- | --- |
| `VMATE_DB` | SQLite database path (default: `~/.config/vmate-blood/vmate.db`) |
| `VMATE_OPENVPN_BIN` | OpenVPN binary to run (default: `openvpn`) |
| `IPINFO_TOKEN` | ipinfo.io API token (default: the built-in free key) |

## Commands

```sh
blood check       # type and ownership check
blood test        # run tests
blood lint        # style and lint checks
blood build       # build the binary
blood run         # run the entry point
python3 scripts/check_style.py comments   # comment style gate
```

## Layout

```
package.blood        Blood package manifest
package.lock         Pinned dependency graph (regenerate with `blood pkg update`)
src/main.blood       Entry point: argument parsing, settings, dispatch
src/cli/             Argument definitions, settings, printing, DB glue
src/cli/commands/    One module per subcommand, each with tests
src/core/            Domain logic: providers, connect loop, SQLite repo,
                     export, geo lookup, OpenVPN parsing, scan service, system helpers
scripts/             Style gate and terminal smoke tests
AGENTS.md            Notes for coding agents
CHANGELOG.md         Change history
```

## Developing

Run `blood check` and `blood test` after every change. Both auto-sync to disk.

Before writing a helper, check what already exists:

```sh
blood pkg search <keyword>
blood map --sig 'std.*<keyword>*'
blood guide          # syntax and language laws
blood guide std      # typed stdlib signatures
```

Never commit secrets. CI credentials live in the runner environment only.

`package.lock` is generated. After editing dependencies, run `blood pkg update`
on the Mac runner and commit the result — hand-edited entries fail with a
generic pins/caps rejection.

See `AGENTS.md` for ownership rules, naming conventions and service-wiring
notes.
