#!/usr/bin/env python3
"""fetch_repo.py — clone or verify a GitHub repository for /mine.

Two modes:
  Verify only  (--verify): confirm a repo exists and is reachable,
                            without cloning it. Used while building the
                            source plan (Phase 1), so a candidate can be
                            marked verified/not-found in the plan table
                            before the user approves it and before any
                            real clone cost is paid.
  Clone        (default):  actually clone the repo to a destination
                            directory. Used during mining (Phase 2), once
                            a candidate is on the approved plan.

Output is a single line of JSON on stdout in all cases, so the calling
agent can parse the result programmatically instead of screen-scraping
git's own text output. Human-readable progress/errors go to stderr.

Usage:
  fetch_repo.py --verify <repo-url>
  fetch_repo.py --dest <path> [--depth N] [--branch NAME] <repo-url>

Flags:
  --verify         Only check the repo exists/is reachable. No clone.
  --dest PATH      Destination directory to clone into. Required unless
                   --verify is passed. Created if it doesn't exist. If it
                   already exists and is non-empty, fails rather than
                   overwriting — pass a fresh path or remove it first.
  --depth N        Shallow-clone depth (default: 1 — this skill mines
                   structure and history-as-evidence via targeted
                   lookups, not a full clone; use a larger depth or omit
                   --depth entirely, which does a full clone, only when
                   full commit history is specifically needed).
  --branch NAME    Clone a specific branch instead of the repo's default.
  -h, --help       Show usage and exit.

Examples:
  python fetch_repo.py --verify https://github.com/zed-industries/zed
  python fetch_repo.py --dest "$HOME/mine-work/zed" https://github.com/zed-industries/zed

Exit codes:
  0  success (repo verified reachable, or clone succeeded)
  1  repo not reachable / doesn't exist (404, DNS failure, etc.)
  2  usage error (bad flags, missing required argument)
  3  destination conflict (--dest path exists and is non-empty)
  4  clone command failed for a reason other than repo-not-found
     (network failure, auth wall on a private repo, disk full, etc.)
"""
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

NOT_FOUND_RE = re.compile(
    r"not found|does not exist|repository not found|"
    r"could not read username|could not read password|terminal prompts disabled",
    re.IGNORECASE,
)


def emit(status: str, repo_url: str, dest: str, message: str) -> None:
    print(json.dumps({
        "status": status,
        "repo_url": repo_url,
        "dest": dest or None,
        "message": message,
    }, separators=(",", ":")))


def fail(code: int, status: str, message: str, repo_url: str, dest: str) -> NoReturn:
    emit(status, repo_url, dest, message)
    sys.exit(code)


def main() -> int:
    verify_only = False
    dest = ""
    depth = ""
    branch = ""
    repo_url = ""

    args = sys.argv[1:]
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--verify":
            verify_only = True
            i += 1
        elif arg in ("--dest", "--depth", "--branch"):
            if i + 1 >= len(args):
                fail(2, "usage_error", f"{arg} requires an argument", repo_url, dest)
            value = args[i + 1]
            if arg == "--dest":
                dest = value
            elif arg == "--depth":
                depth = value
            else:
                branch = value
            i += 2
        elif arg in ("-h", "--help"):
            print(__doc__)
            return 0
        elif arg.startswith("-"):
            fail(2, "usage_error", f"Unknown flag: {arg}", repo_url, dest)
        else:
            if repo_url:
                fail(2, "usage_error",
                     f"Unexpected extra argument: {arg} (repo URL already given as {repo_url})",
                     repo_url, dest)
            repo_url = arg
            i += 1

    if not repo_url:
        fail(2, "usage_error", "Missing required repo URL argument", repo_url, dest)
    if not verify_only and not dest:
        fail(2, "usage_error", "--dest is required unless --verify is passed", repo_url, dest)

    if verify_only:
        # git ls-remote hits the remote without cloning anything locally —
        # the correct way to answer "does this repo exist and is it
        # reachable" for the plan-building phase.
        result = subprocess.run(
            ["git", "ls-remote", "--exit-code", repo_url],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if result.returncode == 0:
            emit("verified", repo_url, "", "Repository exists and is reachable.")
            return 0
        fail(1, "not_found",
             "Repository is not reachable — it may not exist, may be private, or the URL may be wrong. "
             "Try fetching the URL directly to distinguish a 404 from a network issue before "
             "excluding this candidate.", repo_url, dest)

    dest_path = Path(dest)
    if dest_path.exists():
        if dest_path.is_dir() and not any(dest_path.iterdir()):
            pass  # empty existing directory is fine, clone will use it
        else:
            fail(3, "dest_conflict",
                 f"Destination '{dest}' already exists and is not empty. Choose a fresh path or "
                 "remove it first — this script never overwrites an existing non-empty destination.",
                 repo_url, dest)

    dest_path.parent.mkdir(parents=True, exist_ok=True)

    clone_args = ["git", "clone"]
    if depth:
        clone_args += ["--depth", depth]
    if branch:
        clone_args += ["--branch", branch, "--single-branch"]
    clone_args += [repo_url, dest]

    print(f"Cloning {repo_url} -> {dest} ...", file=sys.stderr)

    result = subprocess.run(clone_args, capture_output=True, text=True)
    if result.returncode == 0:
        emit("cloned", repo_url, dest, "Repository cloned successfully.")
        return 0

    clone_stderr = result.stderr or ""
    # Distinguish "repo doesn't exist" from other failures: in some
    # sandboxed environments git has no credential helper, so a genuinely
    # nonexistent repo can surface as a credential prompt failure rather
    # than a clean 404 — treat that pattern as not-found too.
    if NOT_FOUND_RE.search(clone_stderr):
        fail(1, "not_found",
             f"Repository does not exist or is not accessible without credentials this script "
             f"doesn't supply: {clone_stderr.strip()}", repo_url, dest)
    fail(4, "clone_failed",
         f"Clone failed for a reason other than repo-not-found: {clone_stderr.strip()}",
         repo_url, dest)
    return 4  # unreachable; keeps type checkers happy


if __name__ == "__main__":
    sys.exit(main())
