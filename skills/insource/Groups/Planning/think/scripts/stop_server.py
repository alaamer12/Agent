#!/usr/bin/env python3
"""stop_server.py - stop the brainstorm server and clean up.

Usage: stop_server.py <session_dir>

Kills the server process. Only deletes the session directory if it lives
under the temp dir (ephemeral). Persistent directories (.superpowers/)
are kept so mockups can be reviewed later.
"""
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SERVER_ID_RE = re.compile(r"^[A-Za-z0-9_-]{32,64}$")


def pid_alive(pid: int) -> bool:
    if os.name == "posix":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    # Windows: os.kill(pid, 0) would terminate the process - probe instead.
    try:
        import ctypes
        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        ctypes.windll.kernel32.CloseHandle(handle)
        return True
    except (OSError, AttributeError):
        return False


def command_line_for_pid(pid: int) -> str:
    proc_cmdline = Path(f"/proc/{pid}/cmdline")
    if os.name == "posix" and proc_cmdline.is_file():
        try:
            return proc_cmdline.read_bytes().replace(b"\0", b"\n").decode(
                "utf-8", errors="replace")
        except OSError:
            return ""
    try:
        out = subprocess.run(
            ["ps", "-ww", "-p", str(pid), "-o", "command="],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        if out:
            return out
        out = subprocess.run(
            ["ps", "-f", "-p", str(pid)],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        lines = out.splitlines()
        return "\n".join(lines[1:]) if len(lines) > 1 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def command_has_server_id(pid: int, expected: str) -> bool:
    expected_arg = f"--brainstorm-server-id={expected}"
    proc_cmdline = Path(f"/proc/{pid}/cmdline")
    if os.name == "posix" and proc_cmdline.is_file():
        try:
            raw = proc_cmdline.read_bytes().split(b"\0")
        except OSError:
            return False
        return any(arg.decode("utf-8", errors="replace") == expected_arg
                   for arg in raw if arg)
    command_line = command_line_for_pid(pid)
    return bool(command_line) and f" {expected_arg} " in f" {command_line} "


def read_expected_server_id(path: Path) -> str | None:
    try:
        server_id = path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None
    return server_id if SERVER_ID_RE.fullmatch(server_id) else None


def is_brainstorm_server(pid: int, server_id_file: Path) -> bool:
    """Confirm a PID carries this session's instance id, not just a familiar name."""
    if not pid_alive(pid):
        return False
    expected = read_expected_server_id(server_id_file)
    if expected is None:
        return False
    return command_has_server_id(pid, expected)


def terminate(pid: int, sig: int) -> None:
    if os.name == "posix":
        try:
            os.kill(pid, sig)
        except OSError:
            pass
        return
    # Windows: taskkill /PID without /F asks politely; /F forces.
    force = "/F" if sig == signal.SIGKILL else ""
    try:
        subprocess.run(["taskkill", "/PID", str(pid), force],
                       capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def main() -> int:
    if len(sys.argv) < 2 or not sys.argv[1]:
        print(json.dumps({"error": "Usage: stop_server.py <session_dir>"}))
        return 1

    session_dir = Path(sys.argv[1])
    state_dir = session_dir / "state"
    pid_file = state_dir / "server.pid"
    server_id_file = state_dir / "server-instance-id"

    def mark_stopped(reason: str) -> None:
        try:
            (state_dir / "server-info").unlink()
        except OSError:
            pass
        (state_dir / "server-stopped").write_text(
            json.dumps({"reason": reason, "timestamp": int(time.time())}) + "\n",
            encoding="utf-8")

    if not pid_file.is_file():
        print(json.dumps({"status": "not_running"}))
        return 0

    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        pid = -1

    # Refuse to signal a PID we can't prove is our server. A stale pid file
    # may point at an unrelated process after a reboot/PID wraparound.
    if pid < 0 or not is_brainstorm_server(pid, server_id_file):
        for f in (pid_file, server_id_file):
            try:
                f.unlink()
            except OSError:
                pass
        mark_stopped("stale_pid")
        print(json.dumps({"status": "stale_pid"}))
        return 0

    # Graceful stop first, force if still alive (~2s window).
    terminate(pid, signal.SIGTERM)
    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        if not pid_alive(pid):
            break
        time.sleep(0.1)

    if pid_alive(pid):
        terminate(pid, signal.SIGKILL)
        time.sleep(0.1)

    if pid_alive(pid):
        print(json.dumps({"status": "failed", "error": "process still running"}))
        return 1

    for f in (pid_file, server_id_file, state_dir / "server.log"):
        try:
            f.unlink()
        except OSError:
            pass
    mark_stopped("stop_server.py")

    # Only delete ephemeral temp directories.
    temp_root = Path(tempfile.gettempdir()).resolve()
    try:
        if session_dir.resolve().is_relative_to(temp_root):
            import shutil
            shutil.rmtree(session_dir, ignore_errors=True)
    except OSError:
        pass

    print(json.dumps({"status": "stopped"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
