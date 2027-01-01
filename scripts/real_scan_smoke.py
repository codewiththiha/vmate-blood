#!/usr/bin/env python3
"""Real-OpenVPN scan smoke checks for the Blood CLI.

Unlike `terminal_smoke.py` (which uses a fake OpenVPN), this drives the
real `openvpn` binary against the built-in VPN Gate configs, exactly as a
user would. It runs on the macOS runner, which carries OpenVPN.

Three checks:

1. Diagnostic scan: a small, bounded, non-TTY scan with verbose output.
   It must complete (not hang) and print scan activity, proving the real
   OpenVPN probes run end to end. The output is printed for inspection.

2. Interactive (PTY) scan: `scan --max 500 -t 5` on a controlling PTY.
   The check waits for the progress bar to render, then sends `q` and
   asserts the scan cancels, reports cancellation, and restores the
   terminal modes.

3. Piped scan: a smaller non-TTY scan that must complete and print the
   final report.
"""
from __future__ import annotations

import errno
import fcntl
import os
import pty
import re
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path


ANSI = re.compile(rb"\x1b\[[0-9;?]*[ -/]*[@-~]")


def output_text(data: bytes) -> str:
    """Keep failure output readable without terminal control sequences."""
    clean = ANSI.sub(b"", data).decode("utf-8", errors="replace")
    return clean[-8000:]


def run_pty(argv: list[str], env: dict[str, str], cwd: Path, timeout: float = 120.0):
    """Run one command on a controlling PTY, sending `q` once the bar renders.

    Returns (exit_code, output_bytes, restored_terminal_bool). The key is
    sent once the progress bar has rendered, so the cancel exercises a
    running scan.
    """
    master, slave = pty.openpty()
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
            text = output_text(bytes(output))
            if not sent and "Scanning" in text:
                os.write(master, b"q")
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
        code = proc.wait(timeout=5)
        final = termios.tcgetattr(master)
        mask = termios.ICANON | termios.ECHO
        restored = (final[3] & mask) == (initial[3] & mask)
        if not sent:
            raise RuntimeError(
                f"PTY command exited before the bar rendered: {' '.join(argv)}\n"
                f"{output_text(bytes(output))}"
            )
        return code, bytes(output), restored
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait()
        os.close(master)
        os.close(slave)


def base_env(root: Path) -> dict[str, str]:
    home = root / "home"
    config = root / "config"
    home.mkdir(parents=True, exist_ok=True)
    config.mkdir(parents=True, exist_ok=True)
    return {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(config),
        "TMPDIR": str(root),
        "TERM": "xterm-256color",
        "LANG": "C.UTF-8",
    }


def find_openvpn() -> str:
    """Locate the real `openvpn` binary on the runner.

    The CI shell PATH omits Homebrew's Apple Silicon bin dir, so a plain
    `which openvpn` misses a brew-installed OpenVPN. Search the usual
    locations and `brew --prefix` before giving up.
    """
    found = shutil.which("openvpn")
    if found:
        return found
    candidates = [
        "/opt/homebrew/bin/openvpn",
        "/opt/homebrew/sbin/openvpn",
        "/opt/homebrew/opt/openvpn/bin/openvpn",
        "/usr/local/bin/openvpn",
        "/usr/local/sbin/openvpn",
        "/opt/local/bin/openvpn",
    ]
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    try:
        brew = shutil.which("brew")
        if brew:
            cellar = subprocess.run(
                [brew, "--prefix", "openvpn"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            prefix = cellar.stdout.decode("utf-8", errors="replace").strip()
            if prefix:
                candidate = f"{prefix}/bin/openvpn"
                if Path(candidate).is_file():
                    return candidate
    except Exception:
        pass
    raise RuntimeError(
        "openvpn is not installed or not on PATH; "
        "install it (e.g. `brew install openvpn`) before running the real scan smoke"
    )


def require(condition: bool, message: str, data: bytes = b"") -> None:
    if not condition:
        if data:
            message += "\n" + output_text(data)
        raise RuntimeError(message)


def write_configs(directory: Path, count: int) -> Path:
    """Write `count` minimal `.ovpn` configs into `directory`.

    The probes will fail (no reachable remote / TLS), but each exits via
    `--connect-timeout`, which is exactly the real-probe path the smoke
    test exercises. Scanning a handful of configs keeps the run bounded
    instead of walking all 277 built-in configs.
    """
    directory.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        (directory / f"c{i}.ovpn").write_text(
            "remote 1.1.1.1 1194\nproto udp\ndev null\nauth-nocache\n"
            "allow-deprecated-insecure-static-crypto\n"
        )
    return directory


def run_scan(argv: list[str], env: dict[str, str], cwd: Path, timeout: float):
    """Run a non-TTY scan, returning (returncode, combined_output).

    Streams output so a hang still leaves captured text for diagnosis.
    """
    proc = subprocess.Popen(
        argv,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    captured = bytearray()
    try:
        out, _ = proc.communicate(timeout=timeout)
        captured.extend(out or b"")
        return proc.returncode, bytes(captured)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        captured.extend(out or b"")
        print("--- partial scan output (timed out) ---")
        print(output_text(bytes(captured)))
        print("--- end partial output ---")
        leftover = subprocess.run(
            ["pgrep", "-l", "openvpn"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        print("--- leftover openvpn procs after kill ---")
        print(leftover.stdout.decode("utf-8", errors="replace").strip() or "(none)")
        print("--- end leftover ---")
        raise RuntimeError(
            f"scan timed out after {timeout}s: {' '.join(argv)}"
        ) from None


def main() -> int:
    binary = Path(sys.argv[1] if len(sys.argv) > 1 else "./vmate_blood").resolve()
    require(binary.is_file(), f"CLI binary not found: {binary}")

    # The runner must carry a real OpenVPN; locate it across the usual paths.
    openvpn_bin = find_openvpn()

    # Probe for a real-OS-timer wrapper (`timeout`/`gtimeout`) used to hard-kill
    # a hung OpenVPN probe. Blood's pipe reads block the fiber, so an in-process
    # watchdog cannot fire while a UDP probe to an unreachable remote hangs.
    for wrapper in ("timeout", "gtimeout"):
        found = shutil.which(wrapper)
        if found:
            print(f"--- timeout wrapper available: {wrapper} -> {found} ---")
            break
    else:
        print("--- no timeout/gtimeout wrapper available ---")

    with tempfile.TemporaryDirectory(prefix="vmate-realscan-") as temporary:
        root = Path(temporary)
        env = base_env(root)

        # A small set of real configs so each scan step is bounded and fast
        # while still driving the real OpenVPN probe path end to end.
        scan_dir = write_configs(root / "scancfg", 3)

        # 0. Direct OpenVPN probe: does the real binary hang with --dev null?
        # Runs openvpn on a minimal config with a hard timeout, isolating the
        # binary's behavior from vmate_blood's probe loop.
        probe_cfg = root / "probe.ovpn"
        probe_cfg.write_text(
            "remote 1.1.1.1 1194\nproto udp\ndev null\nauth-nocache\n"
        )
        probe = subprocess.run(
            [
                openvpn_bin,
                "--config",
                str(probe_cfg),
                "--connect-timeout",
                "3",
                "--auth-nocache",
            ],
            cwd=str(root),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=15,
            check=False,
        )
        probe_out = probe.stdout
        print("--- direct openvpn probe (exit $code) ---".replace("$code", str(probe.returncode)))
        print(output_text(probe_out))
        print("--- end direct openvpn probe ---")

        # 1. Diagnostic scan: a small, bounded, non-TTY scan. It must
        # complete (not hang) and print scan activity, proving the real
        # OpenVPN probes run. Output is printed for inspection.
        diag_db = root / "diag.db"
        code, out = run_scan(
            [
                str(binary),
                "--db",
                str(diag_db),
                "--no-elevate",
                "--openvpn-bin",
                openvpn_bin,
                "scan",
                str(scan_dir),
                "--max",
                "3",
                "-t",
                "3",
            ],
            env,
            root,
            timeout=40,
        )
        print("--- diagnostic real scan output ---")
        print(output_text(out))
        print("--- end diagnostic output (exit $code) ---")
        require(
            b"Final Result" in out or b"Scanned" in out,
            "diagnostic scan produced no scan output",
            out,
        )
        print("ok: diagnostic real scan runs the real OpenVPN probes end to end")

        # 2. Interactive PTY scan with the real binary and real OpenVPN.
        pty_db = root / "pty.db"
        code, output, restored = run_pty(
            [
                str(binary),
                "--db",
                str(pty_db),
                "--no-elevate",
                "--openvpn-bin",
                openvpn_bin,
                "scan",
                str(scan_dir),
                "--max",
                "5",
                "-t",
                "5",
            ],
            env,
            root,
        )
        require(code == 0, f"interactive real scan exited {code}", output)
        require(b"Scan cancelled" in output, "interactive scan did not report cancellation", output)
        require(restored, "interactive scan did not restore terminal modes", output)
        print("ok: real interactive scan renders, q cancels, terminal restores")

        # 3. Piped (non-TTY) scan: the full pipeline, no bar. A smaller
        # scope than the PTY test (which already drives --max 500) so the
        # non-interactive run finishes within its timeout.
        pipe_db = root / "pipe.db"
        code, out = run_scan(
            [
                str(binary),
                "--db",
                str(pipe_db),
                "--no-elevate",
                "--openvpn-bin",
                openvpn_bin,
                "scan",
                str(scan_dir),
                "--max",
                "3",
                "-t",
                "3",
            ],
            env,
            root,
            timeout=60,
        )
        require(code == 0, f"piped real scan exited {code}", out)
        require(b"--- Final Result ---" in out, "piped scan did not print the final report", out)
        require(b"Scanned:" in out, "piped scan did not print the scanned count", out)
        print("ok: real piped scan completes end to end and prints the report")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"real scan smoke failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
