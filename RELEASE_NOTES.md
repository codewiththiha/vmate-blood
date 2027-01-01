# vmate-blood 0.1.3

## Scan flags, cancel, and save fixes

A focused release on scanner concurrency, cancellation and data preservation.

- **Honor `--max` up to Blood's cap**: `for_n_bounded` now handles the
  worker pool internally, so an explicit `--max` is applied as-is up to
  Blood's `PAR_MAX_RUNS` limit (64). Configs beyond that limit are still
  processed in sequential waves rather than dropped.
- **Instant cancel**: the non-TUI and verbose scan paths fork the scan into
  a task and poll shutdown signals on the main fiber. `q` and Ctrl-C cancel
  immediately instead of the default SIGINT handler killing the process first.
  Prepared scan state is transferred via a channel into the fork, and the
  GeoLocator is created inside each fork since it is a linear value.
- **Save on cancel**: configs and matches found before a cancel are recorded
  and listed in the report. The non-TUI signal loop ensures the report is
  collected after cancellation, so nothing found is dropped.
- **Probe read loop**: `read_lines_nb` now uses a bounded `read_stdout_within`
  with a short slice instead of a blocking read, so the monitor loop
  re-checks the deadline and cancel token each slice without starving the
  watchdog fiber.
- **Tests**: new coverage for `--max` concurrency (70 configs, 64 max
  concurrency), cancel-stops-scan promptness, save-before-cancel, and CLI
  `--max`/`-t` parsing.

## Install

Download the archive for your platform from the Releases page, unzip it, and
run `install.sh`:

```sh
unzip vmate-blood-0.1.3-<target>.zip
cd vmate-blood-0.1.3-<target>
./install.sh          # use sudo if installing to /usr/local/bin
```

OpenVPN remains a separate system dependency. Run `vmate_blood --help` to see
all commands and options.

---

# vmate-blood 0.1.2

## Scan concurrency, cancellation and save fixes

A focused release on the scanner's concurrency and interrupt behavior.

- **Honor `--max`**: an explicit `--max` is no longer throttled by the process
  file-descriptor budget, so `scan --max 500 -t 5` runs every config at once
  and the per-test timeout bounds the whole run.
- **Instant cancel**: `q` and Ctrl+C halt the scan at once. Cancellation is
  polled on the main fiber, unblocked from the scan, and in-flight probes stop
  immediately instead of being recorded as failures.
- **Save on cancel**: configs found before a cancel are still saved and listed
  in the report; a cancel no longer forces the match count to zero.

## Install

Download the archive for your platform from the Releases page, unzip it, and
run `install.sh`:

```sh
unzip vmate-blood-0.1.2-<target>.zip
cd vmate-blood-0.1.2-<target>
./install.sh          # use sudo if installing to /usr/local/bin
```

OpenVPN remains a separate system dependency. Run `vmate_blood --help` to see
all commands and options.

---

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
