#!/usr/bin/env python3
"""
PreToolUse Hard-Block Guard for Immutable Locked Spec Tests.

Designed for Claude Code / agentic harnesses where exiting with code 2 DENIES the tool call
before the agent can modify or delete a locked test file, snapshot, runner config, or `.test-lock.json`.

Usage in PreToolUse hook (reads JSON payload from stdin):
  python3 scripts/pre_tool_test_guard.py --root .

Standalone CLI check:
  python3 scripts/pre_tool_test_guard.py --root . --check-path tests/specs/test_orders.py
  python3 scripts/pre_tool_test_guard.py --root . --check-command "rm tests/specs/test_orders.py"

Exit codes:
  0 = Allowed (either no lockfile active, or target is not locked)
  2 = HARD BLOCKED (target is cryptographically locked in .test-lock.json)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional, Sequence, Set


def load_locked_paths(root: Path, lock_file: Optional[Path]) -> Set[str]:
    lp = lock_file or (root / ".test-lock.json")
    if not lp.exists():
        return set()
    data = json.loads(lp.read_text(encoding="utf-8"))
    paths = set(data.get("files", {}).keys())
    paths.add(lp.relative_to(root).as_posix() if lp.is_relative_to(root) else lp.name)
    return paths


def normalize_candidate(raw_path: str, root: Path) -> str:
    p = Path(raw_path)
    if p.is_absolute():
        try:
            return p.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return raw_path.replace("\\", "/")
    return raw_path.replace("\\", "/").lstrip("./")


def deny(target: str, reason: str) -> int:
    msg = (
        f"BLOCKED BY IMMUTABLE ORACLE LOCK (.test-lock.json): {reason}\n"
        f"Target: {target}\n"
        "You are in GREEN/REFACTOR mode with locked specification tests.\n"
        "Do NOT modify or delete locked tests, snapshots, runner configs, or .test-lock.json to pass CI.\n"
        "Either fix the production code, or STOP and report `STATUS: SPEC_CONFLICT` for human review."
    )
    print(msg, file=sys.stderr)
    return 2


def check_file_target(raw_path: str, root: Path, locked: Set[str]) -> int:
    rel = normalize_candidate(raw_path, root)
    if rel in locked:
        return deny(rel, "Attempted Write/Edit on cryptographically locked oracle file.")
    return 0


def check_bash_command(command: str, locked: Set[str]) -> int:
    # Block destructive or write commands mentioning .test-lock.json, snapshot update flags, or locked file paths
    if ".test-lock.json" in command and any(k in command for k in ("rm ", "del ", ">", "mv ", "truncate", "sed -i", "python", "unlock")):
        return deny(".test-lock.json", "Attempted shell modification or deletion of .test-lock.json.")
    if re.search(r"\b(?:jest|vitest)\b.*(?:\s-u\b|--updateSnapshot|--update-snapshots)", command):
        return deny(command.strip(), "Attempted blind snapshot regeneration (-u / --updateSnapshot) while oracle lock is active.")
    write_ops = ("rm ", "mv ", "sed -i", "perl -i", ">", "tee ", "truncate ", "git checkout --", "git rm ")
    if any(op in command for op in write_ops):
        for lf in locked:
            if lf in command or Path(lf).name in command:
                return deny(lf, f"Shell command attempts to modify or delete locked file '{lf}'.")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="PreToolUse hard-block test lock guard.")
    parser.add_argument("--root", default=".", help="Repository root directory")
    parser.add_argument("--lock-file", help="Optional path to .test-lock.json")
    parser.add_argument("--check-path", help="Standalone check for a file path")
    parser.add_argument("--check-command", help="Standalone check for a shell command")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    lock_file = Path(args.lock_file).resolve() if args.lock_file else None
    locked = load_locked_paths(root, lock_file)
    if not locked:
        return 0

    if args.check_path:
        return check_file_target(args.check_path, root, locked)
    if args.check_command:
        return check_bash_command(args.check_command, locked)

    # Read standard PreToolUse JSON payload from stdin
    raw_stdin = sys.stdin.read().strip()
    if not raw_stdin:
        return 0
    try:
        payload = json.loads(raw_stdin)
    except json.JSONDecodeError:
        return 0

    tool_name = str(payload.get("tool_name", "")).lower()
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return 0

    if tool_name in {"write", "edit", "multiedit", "write_file", "edit_file", "replace_file_content"}:
        fp = tool_input.get("file_path") or tool_input.get("path") or ""
        if fp:
            return check_file_target(str(fp), root, locked)
    elif tool_name in {"bash", "shell", "run_command"}:
        cmd = str(tool_input.get("command") or "")
        if cmd:
            return check_bash_command(cmd, locked)

    return 0


if __name__ == "__main__":
    sys.exit(main())
