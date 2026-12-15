#!/usr/bin/env python3
"""start_server.py - start the brainstorm server and output connection info.

Usage: start_server.py [--project-dir <path>] [--host <bind-host>]
       [--url-host <display-host>] [--foreground] [--background]

Starts server on a random high port, outputs JSON with URL.
Each session gets its own directory to avoid conflicts.

Options:
  --project-dir <path>          Store session files under
                                <path>/.superpowers/brainstorm/ instead of the
                                temp dir. Files persist after server stops.
  --host <bind-host>            Host/interface to bind (default: 127.0.0.1).
                                Use 0.0.0.0 in remote/containerized environments.
  --url-host <host>             Hostname shown in returned URL JSON.
  --idle-timeout-minutes <n>    Shut down after n minutes idle (default 240 = 4h).
  --open                        Auto-open the browser on the first screen (use
                                only after the user approves the visual companion).
  --foreground                  Run server in the current terminal (no
                                backgrounding).
  --background                  Force background mode (overrides auto-foreground).
"""
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def is_windows_like() -> bool:
    return os.name == "nt" or bool(os.environ.get("MSYSTEM"))


def owner_pid() -> str:
    """PID of the harness that spawned this script (grandparent).

    Mirrors the shell version: $PPID is the ephemeral shell the harness
    spawned to run us; the harness itself is that shell's parent. On
    Windows-like environments Node cannot see POSIX PIDs, so the watchdog
    is disabled by clearing it.
    """
    if is_windows_like():
        return ""
    parent = os.getppid()
    try:
        out = subprocess.run(
            ["ps", "-o", "ppid=", "-p", str(parent)],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        out = ""
    grandparent = out.splitlines()[0].strip() if out else ""
    if not grandparent or grandparent == "1":
        grandparent = str(parent)
    return grandparent


def main() -> int:
    project_dir = ""
    foreground = False
    force_background = False
    bind_host = "127.0.0.1"
    url_host = ""
    idle_timeout_minutes = ""

    args = sys.argv[1:]
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("--project-dir", "--host", "--url-host", "--idle-timeout-minutes"):
            if i + 1 >= len(args):
                print(json.dumps({"error": f"{arg} requires a value"}))
                return 1
            value = args[i + 1]
            if arg == "--project-dir":
                project_dir = value
            elif arg == "--host":
                bind_host = value
            elif arg == "--url-host":
                url_host = value
            else:
                idle_timeout_minutes = value
            i += 2
        elif arg == "--open":
            os.environ["BRAINSTORM_OPEN"] = "1"
            i += 1
        elif arg in ("--foreground", "--no-daemon"):
            foreground = True
            i += 1
        elif arg in ("--background", "--daemon"):
            force_background = True
            i += 1
        else:
            print(json.dumps({"error": f"Unknown argument: {arg}"}))
            return 1

    if not url_host:
        url_host = "localhost" if bind_host in ("127.0.0.1", "localhost") else bind_host

    if idle_timeout_minutes:
        if not idle_timeout_minutes.isdigit() or int(idle_timeout_minutes) < 1:
            print(json.dumps({"error": "--idle-timeout-minutes must be a positive integer"}))
            return 1
        os.environ["BRAINSTORM_IDLE_TIMEOUT_MS"] = str(int(idle_timeout_minutes) * 60 * 1000)

    # Some environments reap detached/background processes. Auto-foreground.
    if os.environ.get("CODEX_CI") and not foreground and not force_background:
        foreground = True
    # Windows/Git-Bash-style environments reap background processes too.
    if not foreground and not force_background and is_windows_like():
        foreground = True

    # Session files embed the session key - keep everything owner-only.
    if os.name == "posix":
        os.umask(0o077)

    session_id = f"{os.getpid()}-{int(time.time())}"
    if project_dir:
        session_dir = Path(project_dir) / ".superpowers" / "brainstorm" / session_id
        # Persist the bound port and key per project so a restart reuses them
        # and an already-open browser tab reconnects with a valid cookie.
        os.environ["BRAINSTORM_PORT_FILE"] = str(
            Path(project_dir) / ".superpowers" / "brainstorm" / ".last-port")
        os.environ["BRAINSTORM_TOKEN_FILE"] = str(
            Path(project_dir) / ".superpowers" / "brainstorm" / ".last-token")
    else:
        session_dir = Path(tempfile.gettempdir()) / f"brainstorm-{session_id}"

    state_dir = session_dir / "state"
    pid_file = state_dir / "server.pid"
    log_file = state_dir / "server.log"
    server_id_file = state_dir / "server-instance-id"

    (session_dir / "content").mkdir(parents=True, exist_ok=True)
    state_dir.mkdir(parents=True, exist_ok=True)

    server_id = secrets.token_hex(24)  # 48 hex chars, matches the id contract
    server_id_file.write_text(server_id + "\n", encoding="utf-8")
    try:
        os.chmod(server_id_file, 0o600)
    except OSError:
        pass

    # Kill any existing server recorded for this session slot.
    if pid_file.is_file():
        try:
            old_pid = int(pid_file.read_text(encoding="utf-8").strip())
            os.kill(old_pid, 15)
        except (OSError, ValueError):
            pass
        try:
            pid_file.unlink()
        except OSError:
            pass

    env = dict(os.environ)
    env.update({
        "BRAINSTORM_DIR": str(session_dir),
        "BRAINSTORM_HOST": bind_host,
        "BRAINSTORM_URL_HOST": url_host,
        "BRAINSTORM_OWNER_PID": owner_pid(),
    })
    node_args = ["node", "server.cjs", f"--brainstorm-server-id={server_id}"]

    if foreground:
        proc = subprocess.Popen(node_args, env=env, cwd=SCRIPT_DIR)
        pid_file.write_text(str(proc.pid), encoding="utf-8")
        return proc.wait()

    log_handle = open(log_file, "w", encoding="utf-8")
    popen_kwargs = {}
    if os.name == "posix":
        popen_kwargs["start_new_session"] = True  # detach like nohup+disown
    proc = subprocess.Popen(
        node_args, env=env, cwd=SCRIPT_DIR,
        stdout=log_handle, stderr=subprocess.STDOUT,
        **popen_kwargs,
    )
    log_handle.close()
    pid_file.write_text(str(proc.pid), encoding="utf-8")

    # Wait for the server-started message (check log file).
    deadline = time.monotonic() + 5.0
    started_line = None
    while time.monotonic() < deadline:
        try:
            for line in log_file.read_text(encoding="utf-8", errors="replace").splitlines():
                if "server-started" in line:
                    started_line = line
                    break
        except OSError:
            pass
        if started_line is not None:
            break
        if proc.poll() is not None:
            break
        time.sleep(0.1)

    if started_line is None:
        if proc.poll() is not None:
            print(json.dumps({"error": "Server process exited during startup; see server.log"}))
        else:
            print(json.dumps({"error": "Server failed to start within 5 seconds"}))
        return 1

    # Verify the server is still alive after a short window (catches reapers).
    alive_deadline = time.monotonic() + 2.0
    while time.monotonic() < alive_deadline:
        if proc.poll() is not None:
            retry = (f"{SCRIPT_DIR / 'start_server.py'}"
                     + (f" --project-dir {project_dir}" if project_dir else "")
                     + f" --host {bind_host} --url-host {url_host} --foreground")
            print(json.dumps({"error": f"Server started but was killed. Retry in a persistent terminal with: {retry}"}))
            return 1
        time.sleep(0.1)

    print(started_line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
