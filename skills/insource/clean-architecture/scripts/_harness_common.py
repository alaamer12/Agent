#!/usr/bin/env python3
"""
Shared internals for the Clean Architecture harness suite.

Private module (underscore-prefixed): imported by the six domain harnesses
(arch_*, test_*, structure_*, details_*, boundaries_*, principles_*) so the
polyglot file-walking, comment/string stripping, git-diff, contract-loading,
and cycle-detection machinery lives in exactly one place.

Deploy note: any harness copied into a target repo needs this file next to it
(`scripts/_harness_common.py`); the hook templates in assets/<domain>/hooks/
assume both are present.
"""

from __future__ import annotations

import io
import json
import os
import re
import subprocess
import tokenize
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple


@dataclass(frozen=True)
class ImportRef:
    raw: str
    line: int
    is_relative: bool


@dataclass(frozen=True)
class Violation:
    rule: str
    file: str
    line: int
    target: str
    message: str
    guidance: str

    def fingerprint(self) -> str:
        # Line-insensitive fingerprint so unrelated edits above legacy debt do not break baselines
        return f"{self.rule}|{self.file}|{self.target}"


def normalize_posix(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def line_number_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def strip_c_like_comments(text: str) -> str:
    def repl(match: re.Match) -> str:
        return "".join("\n" if ch == "\n" else " " for ch in match.group(0))
    text = re.sub(r"/\*[\s\S]*?\*/", repl, text)
    text = re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), text)
    return text


def strip_c_like_comments_and_strings(text: str) -> str:
    # Single-pass scanner preserving line numbers while blanking comments and string literals
    out: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            while i < n and text[i] != "\n":
                out.append(" ")
                i += 1
        elif ch == "/" and nxt == "*":
            out.append(" ")
            out.append(" ")
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
            if i < n:
                out.append(" ")
                out.append(" ")
                i += 2
        elif ch in ("'", '"', "`"):
            quote = ch
            out.append(" ")
            i += 1
            while i < n:
                c = text[i]
                if c == "\\" and quote != "`" and i + 1 < n:
                    out.append(" ")
                    out.append("\n" if text[i + 1] == "\n" else " ")
                    i += 2
                    continue
                if c == quote:
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if c == "\n" else " ")
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def strip_python_comments_and_strings(text: str) -> str:
    lines = text.splitlines(keepends=True)
    chars = [list(line) for line in lines]
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type in (tokenize.COMMENT, tokenize.STRING):
                (srow, scol), (erow, ecol) = tok.start, tok.end
                for r in range(srow - 1, erow):
                    if r >= len(chars):
                        break
                    c_start = scol if r == srow - 1 else 0
                    c_end = ecol if r == erow - 1 else len(chars[r])
                    for c in range(c_start, min(c_end, len(chars[r]))):
                        if chars[r][c] not in ("\n", "\r"):
                            chars[r][c] = " "
    except tokenize.TokenError:
        return text
    return "".join("".join(row) for row in chars)


def find_matching_delim(text: str, open_idx: int, open_ch: str, close_ch: str) -> int:
    depth = 0
    n = len(text)
    for i in range(open_idx, n):
        if text[i] == open_ch:
            depth += 1
        elif text[i] == close_ch:
            depth -= 1
            if depth == 0:
                return i
    return n - 1


def find_cycles(graph: Dict[str, Set[str]]) -> List[List[str]]:
    visited: Set[str] = set()
    stack: List[str] = []
    in_stack: Set[str] = set()
    cycles: List[List[str]] = []
    seen_canonical: Set[Tuple[str, ...]] = set()

    def dfs(node: str) -> None:
        visited.add(node)
        stack.append(node)
        in_stack.add(node)
        for nxt in sorted(graph.get(node, ())):
            if nxt not in visited:
                dfs(nxt)
            elif nxt in in_stack:
                idx = stack.index(nxt)
                cyc = stack[idx:]
                min_i = min(range(len(cyc)), key=lambda i: cyc[i])
                canon = tuple(cyc[min_i:] + cyc[:min_i])
                if canon not in seen_canonical:
                    seen_canonical.add(canon)
                    cycles.append(list(canon) + [canon[0]])
        stack.pop()
        in_stack.remove(node)

    for node in sorted(graph.keys()):
        if node not in visited:
            dfs(node)
    return cycles


def get_git_changed_files(root: Path) -> Optional[Set[str]]:
    try:
        r1 = subprocess.run(
            ["git", "diff", "--name-only", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        r2 = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        if r1.returncode != 0:
            return None
        changed = {line.strip().replace("\\", "/") for line in (r1.stdout + "\n" + r2.stdout).splitlines() if line.strip()}
        return changed
    except OSError:
        return None


def scan_repo_files(
    root: Path,
    ignore_dirs: Set[str],
    supported_exts: Set[str],
    extra_include: Optional[Callable[[str], bool]] = None,
) -> Dict[str, Path]:
    all_files: Dict[str, Path] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs]
        for fname in filenames:
            p = Path(dirpath) / fname
            rel = normalize_posix(p, root)
            if p.suffix.lower() in supported_exts or (extra_include is not None and extra_include(rel)):
                all_files[rel] = p
    return all_files


def build_py_module_index(all_files: Dict[str, Path], strip_prefixes: Sequence[str] = ("src.",)) -> Dict[str, str]:
    idx: Dict[str, str] = {}
    for rel, p in all_files.items():
        if p.suffix.lower() == ".py":
            mod = rel[:-3].replace("/", ".")
            if mod.endswith(".__init__"):
                mod = mod[: -len(".__init__")]
            idx[mod] = rel
            for prefix in strip_prefixes:
                if mod.startswith(prefix):
                    idx[mod[len(prefix):]] = rel
    return idx


def build_rs_module_index(all_files: Dict[str, Path]) -> Dict[str, str]:
    """Map Rust module paths ('/'-separated, crate-relative) to repo-relative .rs files.

    Handles `src/` and `crates/<name>/src/` layouts; `foo/mod.rs`, `foo/lib.rs`,
    and `foo/main.rs` also answer for their parent module / crate root.
    """
    idx: Dict[str, str] = {}
    for rel, p in all_files.items():
        if p.suffix.lower() != ".rs":
            continue
        noext = rel[:-3]
        parts = noext.split("/")
        q = list(parts)
        if q and q[0] == "src":
            q = q[1:]
        elif len(q) >= 3 and q[0] == "crates" and q[2] == "src":
            q = q[3:]
        for cand in {"/".join(q), noext}:
            if not cand:
                continue
            idx.setdefault(cand, rel)
            tail = cand.rsplit("/", 1)[-1]
            if tail in ("mod", "lib", "main"):
                parent = cand.rsplit("/", 1)[0] if "/" in cand else ""
                idx.setdefault(parent, rel)
    return idx


_RS_INDEX_CACHE: Dict[int, Tuple[Dict[str, Path], Dict[str, str]]] = {}


def _rs_index_for(all_files: Dict[str, Path]) -> Dict[str, str]:
    key = id(all_files)
    cached = _RS_INDEX_CACHE.get(key)
    if cached is not None and cached[0] is all_files:
        return cached[1]
    idx = build_rs_module_index(all_files)
    _RS_INDEX_CACHE.clear()
    _RS_INDEX_CACHE[key] = (all_files, idx)
    return idx


def resolve_rust_target(
    src_path: Path,
    imp: ImportRef,
    root: Path,
    all_files: Dict[str, Path],
) -> Optional[str]:
    """Resolve a Rust `use` import (`crate::`, `self::`, `super::`) to a repo file.

    Extraction stores paths with `::` already replaced by `/`; the final segment
    is typically the imported item, so prefixes are probed longest-first.
    """
    raw = imp.raw
    if imp.is_relative:
        parts = raw.split("/")
        base = src_path.parent
        i = 0
        while i < len(parts) and parts[i] in ("super", "self"):
            if parts[i] == "super":
                base = base.parent
            i += 1
        mod_parts = [p for p in parts[i:] if p]
        for k in range(len(mod_parts), 0, -1):
            cand = base.joinpath(*mod_parts[:k])
            for probe in (cand.with_suffix(".rs"), cand / "mod.rs"):
                try:
                    rel = normalize_posix(probe.resolve(), root)
                except ValueError:
                    continue
                if rel in all_files:
                    return rel
        return None
    if raw.startswith("crate/") or raw == "crate":
        mod = raw[len("crate/"):]
        idx = _rs_index_for(all_files)
        parts = [p for p in mod.split("/") if p]
        for k in range(len(parts), -1, -1):
            key = "/".join(parts[:k])
            if key in idx:
                return idx[key]
        return None
    return None


def load_domain_config(
    root: Path,
    config_path: Optional[Path],
    default_cfg: Dict,
    contract_names: Sequence[str],
    section_key: str,
    merge_keys: Sequence[str],
) -> Dict:
    """Shared skeleton for the per-domain `*-contract.json` loaders.

    Each harness keeps a thin `load_config` wrapper passing its own defaults,
    contract file names, section key, and mergeable top-level keys.
    """
    cfg = json.loads(json.dumps(default_cfg))
    candidates = [config_path] if config_path else [root / name for name in contract_names]
    for cand in candidates:
        if cand and cand.exists():
            data = json.loads(cand.read_text(encoding="utf-8"))
            if section_key in data and isinstance(data[section_key], dict):
                data = data[section_key]
            for k in merge_keys:
                if k in data:
                    cfg[k] = data[k]
            if "checks" in data and isinstance(data["checks"], dict):
                for ck, cv in data["checks"].items():
                    if ck in cfg["checks"]:
                        cfg["checks"][ck] = cv
            break
    return cfg
