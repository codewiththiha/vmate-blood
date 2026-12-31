# Changelog

## [Unreleased]

### Added

- Complete Blood port of the vmate-cli 1.2.4 command line: entry point and
  dispatch in `src/main.blood`, all eight subcommands (`scan`, `connect`,
  `recent`, `all`, `export`, `managed`, `doctor`, `completions`), settings
  resolution with `VMATE_DB` / `VMATE_OPENVPN_BIN` / `IPINFO_TOKEN`
  environment fallbacks, and exit-code parity (0 ok, 1 command failure,
  2 usage).
- 207-test suite covering the CLI surface, the connect/scan services, the
  SQLite repository, settings persistence and path resolution; green under
  `blood check` + `blood test` + the comment style gate on the macOS runner.

### Deferred

- The Rust `ui/*` terminal UI (interactive connect/recent screens, scan
  progress bar) is not ported yet; console output is used throughout. The
  sudo re-exec path is inert while `std.os` reports no TTY.
