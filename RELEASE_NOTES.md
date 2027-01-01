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
