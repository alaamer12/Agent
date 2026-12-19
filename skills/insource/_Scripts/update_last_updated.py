#!/usr/bin/env python3
"""One-time migration: add the ``last_updated_at`` key to every SKILL.md.

Every skill in the registry declares the day its content was last touched as
``last_updated_at: YYYY/MM/DD`` in the frontmatter, next to ``state`` and
``version``. ``manager.py lint`` enforces the key and the format.

- Skills without the key get ``last_updated_at: <date>`` (today by default,
  or ``--date YYYY/MM/DD``).
- Skills that already declare the key keep their value; ``--force`` rewrites
  it to the chosen date.
- The script is idempotent: a second run changes nothing.

This is a one-off metadata initializer, not a lifecycle command. Day-to-day
date bumps are manual frontmatter edits; ``manager.py lint`` enforces them.
The key is version-neutral: changing it never counts as a content edit for
SemVer tracking (see _Docs/last-updated.md).

Usage:
    python _Scripts/update_last_updated.py [--root PATH] [--date YYYY/MM/DD]
                                           [--force] [--dry-run]
"""
from __future__ import annotations

import argparse
import re
from datetime import date, datetime
from pathlib import Path

SKIP_DIRS = {"_Docs", "_Test", "_Resources", "__pycache__", ".git", ".venv",
             "venv", "node_modules"}
FRONTMATTER_RE = re.compile(r"^\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.S)
UPDATED_RE = re.compile(r"(?m)^last_updated_at[ \t]*:(.*)$")
DATE_RE = re.compile(r"^\d{4}/\d{2}/\d{2}$")


def insert_updated(raw: str, value: str) -> str:
    lines = raw.splitlines(keepends=True)
    index = None
    for key in ("state", "version", "name"):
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
    lines.insert(index + 1, f"last_updated_at: {value}{eol}")
    return "".join(lines)


def set_updated(text: str, value: str, *, force: bool) -> tuple[str, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return text, "skipped: no frontmatter"
    raw = match.group(1)
    found = UPDATED_RE.search(raw)
    if found:
        current = found.group(1).strip().strip("'\"")
        if current == value:
            return text, f"unchanged ({value})"
        if not force:
            return text, f"kept ({current or 'empty'})"
        raw = raw[:found.start(1)] + f" {value}" + raw[found.end(1):]
        action = f"updated ({current or 'empty'} -> {value})"
    else:
        raw = insert_updated(raw, value)
        action = f"added {value}"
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
    parser.add_argument("--date", default=date.today().isoformat().replace("-", "/"),
                        metavar="YYYY/MM/DD",
                        help="value to write (default: today)")
    parser.add_argument("--force", action="store_true",
                        help="rewrite existing last_updated_at values")
    parser.add_argument("--dry-run", action="store_true",
                        help="report changes without writing any file")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error(f"root is not a directory: {root}")
    if not DATE_RE.fullmatch(args.date):
        parser.error(f"--date must be YYYY/MM/DD, got {args.date!r}")
    try:
        datetime.strptime(args.date, "%Y/%m/%d")
    except ValueError:
        parser.error(f"--date is not a real calendar day: {args.date!r}")

    counts: dict[str, int] = {}
    changed = 0
    for path in sorted(skill_files(root)):
        with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
            text = handle.read()
        updated, action = set_updated(text, args.date, force=args.force)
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
