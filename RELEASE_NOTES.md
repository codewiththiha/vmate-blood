# vmate-blood 0.1.1

## Scan TUI and hung-probe fix

A focused release on the scanner.

- **Full-screen scan TUI**: the `scan` command now renders a live progress bar
  with tested/ok counts and a `q`-to-cancel prompt that restores the terminal
  on exit, replacing the plain line output.
- **Fixed a scan hang**: an OpenVPN probe to an unreachable UDP remote could
  block indefinitely (a descendant holding the stdout pipe kept the read
  blocked, starving the in-process watchdog). Probes are now wrapped in a hard
  `timeout --signal=KILL` so a hung probe is killed on a real OS timer, the
  monitor drains output non-blockingly, and the scan always advances with a
  responsive `q`.
- **`--connect-timeout`** is passed to probe OpenVPN invocations so the child
  exits on its own when no connection is established.
- **CI**: a real-OpenVPN scan smoke test drives the actual `openvpn` binary
  end to end (diagnostic, interactive PTY, and piped scans) on the macOS
  runner.

## Install

Download the archive for your platform from the Releases page, unzip it, and
run `install.sh`:

```sh
unzip vmate-blood-0.1.1-<target>.zip
cd vmate-blood-0.1.1-<target>
./install.sh          # use sudo if installing to /usr/local/bin
```

OpenVPN remains a separate system dependency. Run `vmate_blood --help` to see
all commands and options.

---

# vmate-blood 0.1.0

## Initial release

The first standalone release of vmate-blood: a command-line OpenVPN config
scanner, tester and connector written in Blood.

- Full CLI with eight subcommands: `scan`, `connect`, `recent`, `all`,
  `export`, `managed`, `doctor` and `completions`.
- Settings resolution with `VMATE_DB`, `VMATE_OPENVPN_BIN` and `IPINFO_TOKEN`
  environment fallbacks.
- Exit-code parity: 0 for success, 1 for command failure, 2 for usage errors.
- Cross-platform builds for Apple Silicon macOS and x86_64 Linux.

## Install

Download the archive for your platform from the Releases page, unzip it, and
run `install.sh`:

```sh
unzip vmate-blood-0.1.0-<target>.zip
cd vmate-blood-0.1.0-<target>
./install.sh          # use sudo if installing to /usr/local/bin
```

OpenVPN remains a separate system dependency. Run `vmate_blood --help` to see
all commands and options.
