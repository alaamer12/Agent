#!/usr/bin/env python3
"""One-time migration: add the lifecycle ``state`` key to every SKILL.md.

- Active skills (anything not under an ``Archive``/``_Archive`` folder) get
  ``state: stable`` when they have no state yet.
- Skills inside an Archive folder get ``state: archive``; a different value is
  repaired, because the folder is the authoritative archive signal.
- Existing states on active skills are preserved, so the script is idempotent:
  a second run changes nothing.

This is a one-off metadata initializer, not a lifecycle command. Day-to-day
state changes are manual frontmatter edits; ``manager.py lint`` enforces them.
SemVer is unrelated to state: version tracks content change, state tracks
whether the skill should be used at all.

Usage:
    python _Scripts/update_skill_states.py [--root PATH] [--dry-run]
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ARCHIVE_DIR_NAMES = {"archive", "_archive"}
SKIP_DIRS = {"_Docs", "_Test", "_Resources", "__pycache__", ".git", ".venv",
             "venv", "node_modules"}
FRONTMATTER_RE = re.compile(r"^\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.S)
STATE_RE = re.compile(r"(?m)^state[ \t]*:(.*)$")


def is_archived(path: Path, root: Path) -> bool:
    return any(part.casefold() in ARCHIVE_DIR_NAMES
               for part in path.relative_to(root).parts[:-1])


def insert_state(raw: str, desired: str) -> str:
    lines = raw.splitlines(keepends=True)
    index = None
    for key in ("version", "name"):
        for position, line in enumerate(lines):
            if re.match(rf"^{key}[ \t]*:", line):
                index = position
                break
        if index is not None:
            break
    if index is None:
        index = -1
    eol = "\n"
    if 0 <= index < len(lines):
        line = lines[index]
        eol = "\r\n" if line.endswith("\r\n") else "\n"
        if not line.endswith(("\n", "\r")):
            # The frontmatter group excludes the newline before the closing ---.
            lines[index] = line + eol
    lines.insert(index + 1, f"state: {desired}{eol}")
    return "".join(lines)


def set_state(text: str, desired: str, *, force: bool) -> tuple[str, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return text, "skipped: no frontmatter"
    raw = match.group(1)
    found = STATE_RE.search(raw)
    if found:
        current = found.group(1).strip().strip("'\"")
        if current == desired:
            return text, f"unchanged ({desired})"
        if not force:
            return text, f"kept ({current or 'empty'})"
        raw = raw[:found.start(1)] + f" {desired}" + raw[found.end(1):]
        action = f"updated ({current or 'empty'} -> {desired})"
    else:
        raw = insert_state(raw, desired)
        action = f"added {desired}"
    start, end = match.span(1)
    return text[:start] + raw + text[end:], action


def skill_files(root: Path):
    for path in root.rglob("SKILL.md"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            continue
        yield path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parents[1],
                        help="registry root (default: the repository containing _Scripts/)")
    parser.add_argument("--dry-run", action="store_true",
                        help="report changes without writing any file")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error(f"root is not a directory: {root}")

    counts: dict[str, int] = {}
    changed = 0
    for path in sorted(skill_files(root)):
        archived = is_archived(path, root)
        desired = "archive" if archived else "stable"
        with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
            text = handle.read()
        updated, action = set_state(text, desired, force=archived)
        if updated != text:
            changed += 1
            if args.dry_run:
                print(f"[dry-run] {path.relative_to(root)}: {action}")
            else:
                with path.open("w", encoding="utf-8", newline="") as handle:
                    handle.write(updated)
                print(f"{path.relative_to(root)}: {action}")
        key = action.split(" (", 1)[0]
        counts[key] = counts.get(key, 0) + 1

    mode = "dry run, nothing written" if args.dry_run else f"{changed} file(s) updated"
    print(f"\n{len(list(skill_files(root)))} SKILL.md files scanned; {mode}")
    for key in sorted(counts):
        print(f"  {key}: {counts[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
