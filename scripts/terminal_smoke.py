#!/usr/bin/env python3
"""Run safe real-terminal smoke checks for the Blood CLI.

The checks use temporary configuration and a fake OpenVPN executable. They
never open a VPN tunnel or contact a remote host.
"""
from __future__ import annotations

import errno
import fcntl
import os
import pty
import re
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path


ANSI = re.compile(rb"\x1b\[[0-?]*[ -/]*[@-~]")


def output_text(data: bytes) -> str:
    """Keep failure output readable without terminal control sequences."""
    clean = ANSI.sub(b"", data).decode("utf-8", errors="replace")
    return clean[-4000:]


def run_pty(
    argv: list[str],
    env: dict[str, str],
    cwd: Path,
    ready: bytes,
    key: bytes = b"q",
    timeout: float = 25.0,
    ready_file: str | None = None,
) -> tuple[int, bytes, bool]:
    """Run one command on a controlling PTY and send key after ready output.

    When `ready_file` is given, the key is sent only once both the ready
    output has appeared AND the file exists, so a key that would cancel a
    command before its child has started (e.g. the fake OpenVPN writing its
    PID file) is held back deterministically.
    """
    master, slave = pty.openpty()
    # Read termios from the master: on macOS the slave disconnects when the
    # child exits, so tcgetattr(slave) raises ENOTTY after the run. The
    # master keeps the line discipline alive for the whole session.
    initial = termios.tcgetattr(master)
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))

    def child_setup() -> None:
        os.setsid()
        fcntl.ioctl(slave, termios.TIOCSCTTY, 0)

    proc = None
    output = bytearray()
    try:
        proc = subprocess.Popen(
            argv,
            stdin=slave,
            stdout=slave,
            stderr=slave,
            cwd=str(cwd),
            env=env,
            preexec_fn=child_setup,
            close_fds=True,
        )
        os.set_blocking(master, False)
        started = time.monotonic()
        sent = False
        while True:
            now = time.monotonic()
            if now - started > timeout:
                raise RuntimeError(
                    f"PTY command timed out: {' '.join(argv)}\n{output_text(bytes(output))}"
                )
            if not sent and ready in output and (
                ready_file is None or os.path.exists(ready_file)
            ):
                os.write(master, key)
                sent = True
            if proc.poll() is not None:
                break
            readable, _, _ = select.select([master], [], [], 0.05)
            if readable:
                try:
                    chunk = os.read(master, 65536)
                except BlockingIOError:
                    chunk = b""
                except OSError as exc:
                    if exc.errno != errno.EIO:
                        raise
                    chunk = b""
                if chunk:
                    output.extend(chunk)
        # Give the final report and terminal restoration a chance to flush.
        end = time.monotonic() + 0.3
        while time.monotonic() < end:
            readable, _, _ = select.select([master], [], [], 0.02)
            if readable:
                try:
                    chunk = os.read(master, 65536)
                except (BlockingIOError, OSError):
                    chunk = b""
                if chunk:
                    output.extend(chunk)
        code = proc.wait(timeout=2)
        final = termios.tcgetattr(master)
        mask = termios.ICANON | termios.ECHO
        restored = (final[3] & mask) == (initial[3] & mask)
        if not sent:
            raise RuntimeError(
                f"PTY command exited before {ready!r}: {' '.join(argv)}\n"
                f"{output_text(bytes(output))}"
            )
        return code, bytes(output), restored
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait()
        os.close(master)
        os.close(slave)


def write_fake_openvpn(path: Path) -> None:
    path.write_text(
        f"#!{sys.executable}\n"
        "import os, signal, sys, time\n"
        "pid_file = os.environ.get('FAKE_OPENVPN_PID_FILE')\n"
        "if pid_file:\n"
        "    with open(pid_file, 'w') as handle:\n"
        "        handle.write(str(os.getpid()))\n"
        "if os.environ.get('FAKE_OPENVPN_MODE') == 'success':\n"
        "    print('Initialization Sequence Completed', flush=True)\n"
        "    sys.exit(0)\n"
        "def stop(signum, frame):\n"
        "    sys.exit(0)\n"
        "signal.signal(signal.SIGTERM, stop)\n"
        "signal.signal(signal.SIGINT, stop)\n"
        "while True:\n"
        "    time.sleep(1)\n",
        encoding="utf-8",
    )
    path.chmod(0o755)


def base_env(root: Path) -> dict[str, str]:
    home = root / "home"
    config = root / "config"
    home.mkdir(parents=True, exist_ok=True)
    config.mkdir(parents=True, exist_ok=True)
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(config),
        "TMPDIR": str(root),
        "TERM": "xterm-256color",
        "NO_COLOR": "1",
        "LANG": "C.UTF-8",
    }


def make_config(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    config = directory / "jp_one.ovpn"
    config.write_text("client\ndev tun\nremote vpn.example.com 1194\n", encoding="utf-8")
    return config


def scan_argv(binary: Path, db: Path, fake: Path, configs: Path) -> list[str]:
    return [
        str(binary),
        "--db",
        str(db),
        "--openvpn-bin",
        str(fake),
        "--no-elevate",
        "scan",
        str(configs),
        "--timeout",
        "30",
        "--max",
        "1",
    ]


def require(condition: bool, message: str, data: bytes = b"") -> None:
    if not condition:
        if data:
            message += "\n" + output_text(data)
        raise RuntimeError(message)


def main() -> int:
    binary = Path(sys.argv[1] if len(sys.argv) > 1 else "./vmate_blood").resolve()
    require(binary.is_file(), f"CLI binary not found: {binary}")
    with tempfile.TemporaryDirectory(prefix="vmate-terminal-") as temporary:
        root = Path(temporary)
        fake = root / "fake-openvpn"
        write_fake_openvpn(fake)
        env = base_env(root)

        # A sleeping fake probe keeps the interactive scan alive until q arrives.
        scan_configs = root / "scan-configs"
        make_config(scan_configs)
        scan_db = root / "scan.db"
        scan_pid = root / "scan.pid"
        scan_env = dict(env, FAKE_OPENVPN_MODE="sleep", FAKE_OPENVPN_PID_FILE=str(scan_pid))
        code, output, restored = run_pty(
            scan_argv(binary, scan_db, fake, scan_configs), scan_env, root, b"Scanning",
            ready_file=str(scan_pid),
        )
        require(code == 0, f"interactive scan exited {code}", output)
        require(b"Scan cancelled" in output, "interactive scan did not report cancellation", output)
        require(restored, "interactive scan did not restore terminal modes", output)
        require(scan_pid.exists(), "interactive scan did not use the configured fake OpenVPN", output)
        print("ok: interactive scan progress, q cancellation, and terminal restore")

        # Seed a successful JP config through the ordinary non-PTY scan path.
        seed_configs = root / "seed-configs"
        make_config(seed_configs)
        seed_db = root / "seed.db"
        seed_pid = root / "seed.pid"
        seed_env = dict(env, FAKE_OPENVPN_MODE="success", FAKE_OPENVPN_PID_FILE=str(seed_pid))
        seeded = subprocess.run(
            scan_argv(binary, seed_db, fake, seed_configs),
            cwd=str(root),
            env=seed_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            check=False,
        )
        seed_output = seeded.stdout + seeded.stderr
        require(seeded.returncode == 0, f"seed scan exited {seeded.returncode}", seed_output)
        require(b"Found matched: 1" in seed_output, "seed scan did not store a match", seed_output)
        require(seed_pid.exists(), "seed scan did not use the configured fake OpenVPN", seed_output)

        recent_env = dict(env)
        code, output, restored = run_pty(
            [str(binary), "--db", str(seed_db), "recent"], recent_env, root, b"Recent Configs"
        )
        require(code == 0, f"recent TUI exited {code}", output)
        require(restored, "recent TUI did not restore terminal modes", output)
        print("ok: recent TUI rendering and q quit")

        # The seeded row is a valid connect candidate; q must stop the fake probe.
        connect_pid = root / "connect.pid"
        connect_env = dict(
            env, FAKE_OPENVPN_MODE="sleep", FAKE_OPENVPN_PID_FILE=str(connect_pid)
        )
        code, output, restored = run_pty(
            [
                str(binary),
                "--db",
                str(seed_db),
                "--openvpn-bin",
                str(fake),
                "--no-elevate",
                "connect",
                "--connect-timeout",
                "30",
            ],
            connect_env,
            root,
            b"Connecting",
            ready_file=str(connect_pid),
        )
        require(code == 0, f"connect TUI exited {code}", output)
        require(restored, "connect TUI did not restore terminal modes", output)
        require(connect_pid.exists(), "connect TUI did not use the configured fake OpenVPN", output)
        print("ok: connect TUI rendering, q cancellation, and terminal restore")

        # `all` runs the whole flow on one PTY: scan, store, then connect
        # over the fresh matches. The fake OpenVPN succeeds, so the scan
        # matches and the connect phase reaches its connected state; q
        # quits the connect screen.
        all_configs = root / "all-configs"
        make_config(all_configs)
        all_db = root / "all.db"
        all_pid = root / "all.pid"
        all_env = dict(
            env, FAKE_OPENVPN_MODE="success", FAKE_OPENVPN_PID_FILE=str(all_pid)
        )
        code, output, restored = run_pty(
            [
                str(binary),
                "--db",
                str(all_db),
                "--openvpn-bin",
                str(fake),
                "--no-elevate",
                "all",
                str(all_configs),
                "--timeout",
                "30",
                "--max",
                "1",
                "--connect-timeout",
                "30",
            ],
            all_env,
            root,
            b"Connected",
            ready_file=str(all_pid),
        )
        require(code == 0, f"all command exited {code}", output)
        require(b"Connected" in output, "all command did not reach the connected state", output)
        require(restored, "all command did not restore terminal modes", output)
        require(all_pid.exists(), "all command did not use the configured fake OpenVPN", output)
        print("ok: all command scan, store, connect flow and q quit")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"terminal smoke failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
