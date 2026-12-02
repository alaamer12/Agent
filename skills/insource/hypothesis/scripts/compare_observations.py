#!/usr/bin/env python3
"""Compare deterministic before/after JSON observations using explicit directions."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Could not read JSON from {path}: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def compare(before: dict[str, Any], after: dict[str, Any], observation: str, direction: str) -> dict[str, Any]:
    if observation not in before or observation not in after:
        return {"observation": observation, "direction": direction, "passed": False, "reason": "missing observation"}
    left = before[observation]
    right = after[observation]
    if isinstance(left, bool) or isinstance(right, bool):
        passed = left == right if direction == "same" else False
    elif isinstance(left, (int, float)) and isinstance(right, (int, float)):
        if direction == "lower":
            passed = right <= left
        elif direction == "higher":
            passed = right >= left
        else:
            passed = right == left
    else:
        passed = left == right if direction == "same" else False
    return {
        "observation": observation,
        "direction": direction,
        "before": left,
        "after": right,
        "passed": passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--lower", action="append", default=[], metavar="OBSERVATION")
    parser.add_argument("--higher", action="append", default=[], metavar="OBSERVATION")
    parser.add_argument("--same", action="append", default=[], metavar="OBSERVATION")
    args = parser.parse_args()

    if not (args.lower or args.higher or args.same):
        print(json.dumps({"passed": False, "error": "Declare at least one observation direction."}, indent=2))
        return 2

    try:
        before = load_json(args.before)
        after = load_json(args.after)
    except ValueError as error:
        print(json.dumps({"passed": False, "error": str(error)}, indent=2))
        return 2

    checks = [
        *(compare(before, after, observation, "lower") for observation in args.lower),
        *(compare(before, after, observation, "higher") for observation in args.higher),
        *(compare(before, after, observation, "same") for observation in args.same),
    ]
    result = {"passed": all(check["passed"] for check in checks), "checks": checks}
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
