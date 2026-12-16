"""Viber v2 Unified Specialist Lens Spec Grammar validator & cross-lens blast-radius graph."""
from __future__ import annotations

import argparse
from collections import Counter, deque
import json
from pathlib import Path
import re
from typing import Any

SPEC_STATES = ("draft", "verified", "stale", "deprecated")
SPEC_BASES = ("observed", "probed", "stated", "mixed")
SPEC_SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__"}
SPEC_OVERVIEW_NAMES = {
    "index.md",
    "_context.md",
    "_conventions.md",
    "_states.md",
    "_helpers.md",
    "_interactions.md",
}


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == "'" and val[-1] == "'") or (val[0] == '"' and val[-1] == '"')):
        return val[1:-1]
    return val


def _strip_comment(line: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx].rstrip()
    return line.rstrip()


def parse_spec_frontmatter(text: str) -> dict[str, Any] | None:
    """Parse a leading YAML frontmatter block covering scalars, inline lists, and block lists."""
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        return None
    end = normalized.find("\n---\n", 4)
    if end == -1:
        if normalized.endswith("\n---"):
            end = len(normalized) - 4
        else:
            return None
    block = normalized[4:end]
    data: dict[str, Any] = {}
    current_key: str | None = None

    for raw_line in block.split("\n"):
        line = _strip_comment(raw_line)
        if not line.strip():
            continue
        item_match = re.match(r"^\s+-\s+(.*)$", line)
        if item_match and current_key is not None:
            if not isinstance(data.get(current_key), list):
                data[current_key] = []
            val = _strip_quotes(item_match.group(1))
            if val:
                data[current_key].append(val)
            continue

        kv_match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not kv_match:
            continue
        key = kv_match.group(1)
        raw_val = kv_match.group(2).strip()
        current_key = key

        if not raw_val:
            data[key] = []
        elif raw_val.startswith("[") and raw_val.endswith("]"):
            inner = raw_val[1:-1].strip()
            data[key] = [_strip_quotes(x) for x in inner.split(",") if _strip_quotes(x)] if inner else []
        else:
            data[key] = _strip_quotes(raw_val)

    return data


def _is_underscore_primitive(rel_parts: tuple[str, ...]) -> bool:
    """True when a spec sits inside an underscore-prefixed primitive directory (e.g. _algorithms/)."""
    return any(part.startswith("_") for part in rel_parts[:-1])


def _is_doc_overview(rel_parts: tuple[str, ...]) -> bool:
    name = rel_parts[-1]
    return name in SPEC_OVERVIEW_NAMES


def resolve_use_target(docs_root: Path, source_file: Path, raw_target: str) -> Path | None:
    """Resolve a relative or lens-root `uses:` target strictly within docs_root."""
    clean = raw_target.split("#", 1)[0].strip()
    if not clean or clean.startswith(("http://", "https://", "mailto:")):
        return None

    docs_resolved = docs_root.resolve()
    candidates: list[Path] = [(source_file.parent / clean).resolve()]

    cur = source_file.parent.resolve()
    while cur != docs_resolved and cur.is_relative_to(docs_resolved):
        candidates.append((cur / clean).resolve())
        cur = cur.parent
    candidates.append((docs_resolved / clean).resolve())

    for cand in candidates:
        if cand.is_file() and cand.is_relative_to(docs_resolved):
            return cand
    return None


def _walk_spec_markdown(docs_root: Path) -> list[Path]:
    found: list[Path] = []
    for path in sorted(docs_root.rglob("*.md")):
        if any(part in SPEC_SKIP_DIRS or part.startswith(".git") for part in path.relative_to(docs_root).parts):
            continue
        if path.is_file():
            found.append(path)
    return found


def scan_specs(docs_root: Path, *, strict: bool = False) -> dict[str, Any]:
    """Scan a project docs root for Viber v2 Spec Grammar compliance and cross-lens dependencies."""
    docs_resolved = docs_root.resolve()
    if not docs_resolved.is_dir():
        raise ManagerError(f"docs directory not found: {docs_root}")

    files = _walk_spec_markdown(docs_resolved)
    specs: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    consumers: dict[str, set[str]] = {}
    state_counts: Counter[str] = Counter()
    primitives: list[str] = []

    for path in files:
        rel_path = path.relative_to(docs_resolved)
        rel = rel_path.as_posix()
        rel_parts = rel_path.parts
        is_overview = _is_doc_overview(rel_parts)
        is_prim = _is_underscore_primitive(rel_parts)
        if is_prim:
            primitives.append(rel)

        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append({"file": rel, "issue": f"unreadable spec: {exc}"})
            continue

        fm = parse_spec_frontmatter(text)
        if fm is None:
            if strict and not is_overview:
                errors.append({"file": rel, "issue": "missing YAML frontmatter"})
            continue

        raw_state = fm.get("state")
        state = raw_state if isinstance(raw_state, str) and raw_state else None
        if state is None:
            state_counts["unspecified"] += 1
            if strict and not is_overview:
                errors.append({"file": rel, "issue": "missing required frontmatter `state`"})
        elif state not in SPEC_STATES:
            errors.append({"file": rel, "issue": f"invalid state '{state}' (expected: {', '.join(SPEC_STATES)})"})
        else:
            state_counts[state] += 1

        raw_basis = fm.get("basis")
        basis = raw_basis if isinstance(raw_basis, str) and raw_basis else None
        if basis is not None and basis not in SPEC_BASES:
            errors.append({"file": rel, "issue": f"invalid basis '{basis}' (expected: {', '.join(SPEC_BASES)})"})

        raw_uses = fm.get("uses", [])
        if isinstance(raw_uses, str):
            uses_list = [raw_uses] if raw_uses else []
        elif isinstance(raw_uses, list):
            uses_list = [str(u) for u in raw_uses if str(u).strip()]
        else:
            uses_list = []

        resolved_uses: list[str] = []
        for target_str in uses_list:
            resolved = resolve_use_target(docs_resolved, path, target_str)
            if resolved is None:
                errors.append({"file": rel, "issue": f"broken `uses:` link -> {target_str}"})
            else:
                target_rel = resolved.relative_to(docs_resolved).as_posix()
                resolved_uses.append(target_rel)
                consumers.setdefault(target_rel, set()).add(rel)

        specs.append({
            "path": rel,
            "name": fm.get("name") if isinstance(fm.get("name"), str) else "",
            "lens": fm.get("lens") if isinstance(fm.get("lens"), str) else "",
            "state": state or "unspecified",
            "basis": basis or "",
            "scope": fm.get("scope") if isinstance(fm.get("scope"), str) else "",
            "layers": fm.get("layers") if isinstance(fm.get("layers"), list) else [],
            "uses": resolved_uses,
            "is_primitive": is_prim,
        })

    for prim in primitives:
        if not consumers.get(prim):
            warnings.append({"file": prim, "issue": "unused underscore primitive (0 incoming `uses:` references)"})

    return {
        "docs_root": str(docs_resolved),
        "files_scanned": len(files),
        "specs": specs,
        "state_counts": {k: state_counts[k] for k in (*SPEC_STATES, "unspecified") if state_counts.get(k, 0)},
        "errors": errors,
        "warnings": warnings,
        "consumers": {k: sorted(v) for k, v in sorted(consumers.items())},
    }


def compute_blast_radius(result: dict[str, Any], target_rel: str) -> dict[str, Any]:
    """Compute direct and transitive downstream consumers for a relative spec path."""
    norm_target = target_rel.replace("\\", "/").lstrip("./")
    consumers: dict[str, list[str]] = result.get("consumers", {})
    direct = list(consumers.get(norm_target, []))
    visited = {norm_target, *direct}
    queue: deque[str] = deque(direct)
    transitive: list[str] = []

    while queue:
        cur = queue.popleft()
        for nxt in consumers.get(cur, []):
            if nxt not in visited:
                visited.add(nxt)
                transitive.append(nxt)
                queue.append(nxt)

    return {
        "target": norm_target,
        "direct": direct,
        "transitive": sorted(transitive),
        "total": len(direct) + len(transitive),
    }


def cmd_specs(args: argparse.Namespace, registry: Path) -> int:
    """Validate Specialist Lens frontmatter, filter by state/lens, or query cross-lens blast radius."""
    docs_root = Path(args.docs_root)
    result = scan_specs(docs_root, strict=args.strict)

    if args.blast_radius:
        blast = compute_blast_radius(result, args.blast_radius)
        if args.json:
            print(json.dumps({"docs_root": result["docs_root"], **blast}, indent=2))
            return 0
        display_info(f"Blast radius for {blast['target']}")
        rows = [[p, "direct"] for p in blast["direct"]] + [[p, "transitive"] for p in blast["transitive"]]
        if rows:
            display_table(["Affected Spec", "Impact"], rows, title=f"impact ({blast['total']} affected)", always=True)
        else:
            display_ok(f"no downstream specs declare `uses:` on {blast['target']}")
        return 0

    target_state = "stale" if args.stale else args.state
    if target_state and target_state not in SPEC_STATES:
        raise ManagerError(f"invalid --state '{target_state}' (expected: {', '.join(SPEC_STATES)})")

    if target_state or args.lens:
        filtered = [
            s for s in result["specs"]
            if (not target_state or s["state"] == target_state)
            and (not args.lens or s["lens"] == args.lens)
        ]
        if args.json:
            print(json.dumps({"docs_root": result["docs_root"], "specs": filtered, "count": len(filtered)}, indent=2))
            return 0
        rows = [[s["path"], s["lens"] or "-", s["state"], s["basis"] or "-", str(len(s["uses"]))] for s in filtered]
        if rows:
            display_table(["Spec", "Lens", "State", "Basis", "Uses"], rows, title=f"matching specs ({len(rows)})", always=True)
        else:
            display_ok("no matching specs found")
        return 0

    if args.json:
        print(json.dumps(result, indent=2))
        return 1 if result["errors"] else 0

    counts = result["state_counts"]
    summary = ", ".join(f"{k}={counts.get(k, 0)}" for k in (*SPEC_STATES, "unspecified") if counts.get(k, 0))
    display_info(f"{len(result['specs'])} specs with frontmatter ({summary or 'none'}) across {result['files_scanned']} markdown files")

    if result["errors"]:
        display_table(
            ["File", "Error"],
            [[e["file"], e["issue"]] for e in result["errors"]],
            title=f"spec errors ({len(result['errors'])})",
            always=True,
        )
    if result["warnings"]:
        display_table(
            ["File", "Warning"],
            [[w["file"], w["issue"]] for w in result["warnings"]],
            title=f"spec warnings ({len(result['warnings'])})",
            always=True,
        )
    if not result["errors"] and not result["warnings"]:
        display_ok("specs clean: 0 errors, 0 warnings")
    return 1 if result["errors"] else 0


from .constants import ManagerError
from .display import display_info, display_ok, display_table
