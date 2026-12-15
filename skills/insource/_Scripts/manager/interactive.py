"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from collections import Counter
from pathlib import Path
import argparse
import json
import os
import shutil
import sys

# ---------------------------------------------------------------------------
# interactive checklist picker
# ---------------------------------------------------------------------------

from .copies import CopyRecord

def checklist_step(visible: Sequence[str], selected: set[str], cursor: int,
                   key: str) -> tuple[int, set[str], str]:
    """Pure checklist transitions, shared by the TUI, its tests and prompts.
    Returns (cursor, selected copy, action) with action in move/toggle/all/
    done/quit/none."""
    out = set(selected)
    if key == "up":
        return max(0, cursor - 1), out, "move"
    if key == "down":
        return min(max(0, len(visible) - 1), cursor + 1), out, "move"
    if key == "home":
        return 0, out, "move"
    if key == "end":
        return max(0, len(visible) - 1), out, "move"
    if key == "pgup":
        return max(0, cursor - 10), out, "move"
    if key == "pgdn":
        return min(max(0, len(visible) - 1), cursor + 10), out, "move"
    if key == "space" and visible:
        name = visible[min(cursor, len(visible) - 1)]
        if name in out:
            out.discard(name)
        else:
            out.add(name)
        return cursor, out, "toggle"
    if key == "a" and visible:
        if any(name not in out for name in visible):
            out.update(visible)
        else:
            out.difference_update(visible)
        return cursor, out, "all"
    if key == "enter":
        return cursor, out, "done"
    if key in ("q", "esc", "ctrl-c"):
        return cursor, out, "quit"
    return cursor, out, "none"

def _read_key() -> str:
    """One keypress as a logical name (up/down/space/enter/esc/...); single
    printable characters come back lowercased."""
    if os.name == "nt":
        import msvcrt

        ch = msvcrt.getwch()
        if ch == "\x03":
            return "ctrl-c"
        if ch in ("\x00", "\xe0"):
            extended = msvcrt.getwch()
            return {"H": "up", "P": "down", "K": "left", "M": "right",
                    "G": "home", "O": "end", "I": "pgup", "Q": "pgdn",
                    "S": "delete"}.get(extended, "")
        if ch == "\x1b":
            return "esc"
        if ch in ("\r", "\n"):
            return "enter"
        if ch == "\x08":
            return "backspace"
        if ch == " ":
            return "space"
        return ch.lower()
    import select
    import termios
    import tty

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        ch = sys.stdin.read(1)
        if ch == "\x03":
            return "ctrl-c"
        if ch == "\x1b":
            if not select.select([sys.stdin], [], [], 0)[0]:
                return "esc"
            seq = sys.stdin.read(1)
            if seq == "[":
                code = sys.stdin.read(1)
                return {"A": "up", "B": "down", "C": "right", "D": "left",
                        "H": "home", "F": "end", "5": "pgup", "6": "pgdn"}.get(code, "")
            return "esc"
        if ch in ("\r", "\n"):
            return "enter"
        if ch in ("\x7f", "\x08"):
            return "backspace"
        if ch == " ":
            return "space"
        return ch.lower()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

def _checklist_lines(visible: Sequence[str], selected: set[str], cursor: int,
                     installed: set[str], height: int) -> tuple[list[str], int]:
    """Plain-text checklist window; returns (lines, top index kept on screen)."""
    top = min(max(0, cursor), max(0, len(visible) - 1))
    if cursor >= top + height:
        top = cursor - height + 1
    elif cursor < top:
        top = cursor
    top = max(0, min(top, len(visible) - height))
    lines = []
    for index in range(top, min(top + height, len(visible))):
        name = visible[index]
        box = "x" if name in selected else " "
        mark = ">" if index == cursor else " "
        tag = "installed" if name in installed else "-"
        lines.append(f"{mark} [{box}] {name:<30} {tag}")
    if not lines:
        lines.append("  (no skills match the filter)")
    return lines, top

_QUESTIONARY: Any = None
_QUESTIONARY_TRIED = False

def _questionary() -> Any:
    """Return the questionary module, or None when it is not installed.

    Imported on demand: only the interactive picker needs it, and prompt_toolkit
    is heavy enough to be noticed by --help and --json runs."""
    global _QUESTIONARY, _QUESTIONARY_TRIED
    if not _QUESTIONARY_TRIED:
        _QUESTIONARY_TRIED = True
        try:
            import questionary as module
        except Exception:  # pragma: no cover - exercised only without questionary
            module = None
        _QUESTIONARY = module
    return _QUESTIONARY

def _questionary_style(q: Any) -> Any:
    """One palette shared by the picker and the apply confirmation."""
    return q.Style([
        ("qmark", "fg:ansicyan bold"),
        ("question", "bold"),
        ("pointer", "fg:ansicyan bold"),
        ("highlighted", "fg:ansicyan bold"),
        ("selected", "fg:ansigreen"),
        ("answer", "fg:ansigreen bold"),
        ("instruction", "fg:ansibrightblack"),
        ("text", ""),
    ])

def _pick_checkbox(q: Any, names: Sequence[str], selected: set[str],
                   installed: set[str]) -> set[str] | None:
    """Multi-select through questionary: coloured rows, a real cursor row and
    type-to-filter search. None means the user cancelled."""
    width = min(36, max([len(name) for name in names] + [12]))
    choices = [
        q.Choice(
            title=(f"{name}{' ' * max(2, width - len(name))}installed"
                   if name in installed else name),
            value=name,
            checked=name in selected,
        )
        for name in names
    ]
    try:
        answer = q.checkbox(
            f"skills: {len(set(names) & selected)} of {len(names)} installed"
            " - keep the ones you want",
            choices=choices,
            style=_questionary_style(q),
            use_search_filter=True,
            use_jk_keys=False,
        ).ask(kbi_msg="")
    except (KeyboardInterrupt, EOFError):
        return None
    return None if answer is None else set(answer)

def _pick_tui(names: Sequence[str], selected: set[str], installed: set[str]) -> set[str] | None:
    """Interactive multi-select: questionary when it is installed and colour is
    on, otherwise the built-in key loop. None means the user cancelled."""
    q = _questionary()
    if q is not None and _DISPLAY.color:
        return _pick_checkbox(q, names, selected, installed)
    return _pick_keys(names, selected, installed)

def _pick_keys(names: Sequence[str], selected: set[str], installed: set[str]) -> set[str] | None:
    """Arrow-key multi-select rendered with rich Live (or ANSI redraw). None
    means the user cancelled."""
    state_selected = set(selected)
    cursor = 0
    pending_filter = ""
    committed_filter = ""
    mode = "nav"
    height = max(5, shutil.get_terminal_size((100, 30)).lines - 8)
    sys.stdout.write("\x1b[?25l")

    def visible_now() -> list[str]:
        needle = committed_filter.lower()
        return [n for n in names if not needle or needle in n.lower()]

    def frame() -> str:
        visible = visible_now()
        lines, _top = _checklist_lines(visible, state_selected, cursor, installed, height)
        done = sum(1 for n in visible if n in state_selected)
        header = (f"skills: {len(state_selected & set(names))}/{len(names)} selected"
                  f" ({done}/{len(visible)} shown)"
                  + (f"   filter: {committed_filter}" if committed_filter else ""))
        hint = ("up/down move - space toggle - a all/none - / filter - enter plan - q quit"
                + ("   [typing filter: enter applies, esc cancels]" if mode == "filter" else ""))
        return "\n".join([header, *lines, hint])

    console = _console()
    use_live = console is not None and Live is not None
    if use_live:
        from rich.text import Text

    live: Any = None
    try:
        if use_live:
            live = Live(Text(frame()), console=console, transient=True,
                        refresh_per_second=12)
            live.__enter__()
        else:
            sys.stdout.write("\x1b[2J\x1b[H" + frame() + "\n")
            sys.stdout.flush()
        while True:
            key = _read_key()
            if key == "":
                continue
            redraw = True
            if mode == "filter":
                if key == "enter":
                    committed_filter = pending_filter
                    mode = "nav"
                elif key in ("esc", "ctrl-c"):
                    pending_filter = committed_filter
                    mode = "nav"
                elif key == "backspace":
                    pending_filter = pending_filter[:-1]
                elif len(key) == 1 and key.isprintable():
                    pending_filter += key
                else:
                    redraw = False
            elif key == "/":
                pending_filter = committed_filter
                mode = "filter"
            else:
                visible = visible_now()
                cursor, state_selected, action = checklist_step(visible, state_selected, cursor, key)
                cursor = min(cursor, max(0, len(visible) - 1))
                if action == "done":
                    return state_selected
                if action == "quit":
                    return None
                if action == "none":
                    redraw = False
            if not redraw:
                continue
            if live is not None:
                live.update(Text(frame()))
            else:
                sys.stdout.write("\x1b[2J\x1b[H" + frame() + "\n")
                sys.stdout.flush()
    finally:
        if live is not None:
            live.__exit__(None, None, None)
        sys.stdout.write("\x1b[0m\x1b[?25h")
        sys.stdout.flush()

def _pick_fallback(names: Sequence[str], selected: set[str], installed: set[str]) -> set[str] | None:
    """Numbered-prompt multi-select for pipes, dumb terminals and --no-tui."""
    shown = set(selected)
    display_info("[interactive] numbered picker (type skill numbers to toggle them)")
    for index, name in enumerate(names, start=1):
        box = "x" if name in shown else " "
        tag = " installed" if name in installed else ""
        print(f"  {index:>3}. [{box}] {name}{tag}")
    while True:
        try:
            raw = input("choose> ").strip().lower()
        except EOFError:
            return None
        if not raw:
            continue
        if raw in ("done", "d"):
            return shown
        if raw == "quit":
            return None
        if raw == "all":
            shown = set(names)
            continue
        if raw == "none":
            shown = set()
            continue
        for token in raw.replace(",", " ").split():
            if not token.isdigit():
                print(f"  ? '{token}' is not a number, 'all', 'none', 'done' or 'quit'")
                continue
            index = int(token)
            if not 1 <= index <= len(names):
                print(f"  ? no skill number {index} (1..{len(names)})")
                continue
            name = names[index - 1]
            if name in shown:
                shown.discard(name)
            else:
                shown.add(name)

def _confirm_apply(use_tui: bool) -> bool:
    """Ask before touching anything; a TUI answer gets a TUI question."""
    q = _questionary() if use_tui and _DISPLAY.color else None
    if q is not None:
        try:
            return bool(q.confirm("Apply changes?", default=False,
                                  style=_questionary_style(q)).ask(kbi_msg=""))
        except (KeyboardInterrupt, EOFError):
            return False
    try:
        answer = input("Apply changes? [y/N] ").strip().lower()
    except EOFError:
        answer = ""
    return answer in ("y", "yes")

def cmd_interactive(args: argparse.Namespace, registry: Path, jobs: int, invoked: set[str]) -> int:
    """Reconcile what stays installed: multi-select the skills to keep, then
    apply installs/uninstalls behind one [y/N] confirmation."""
    into = resolve_into(args.into) if args.into else None
    if into is not None and ({"-T", "--targets", "-A", "--agents"} & invoked):
        raise ManagerError("--into targets one folder; drop --targets")
    skills = registry_skills(registry)
    if not skills:
        raise ManagerError("the registry holds no skills to pick from")
    if into is not None:
        roots: list[tuple[str, Path, str | None]] = [(f"into {into}", into, None)]
    else:
        roots = [(agent, agent_skill_dir(agent), agent) for agent in parse_agents(args.targets)]
    installed: set[str] = set()
    for _label, root, _agent in roots:
        installed.update(item["name"] for item in agent_skill_inventory(root, registry))

    names = sorted(skills, key=str.lower)
    selected = {name for name in names if name in installed}
    tui = not args.no_tui and sys.stdin.isatty() and sys.stdout.isatty()
    if tui:
        chosen = _pick_tui(names, selected, installed)
    else:
        chosen = _pick_fallback(names, selected, installed)
    if chosen is None:
        display_info("[interactive] cancelled; nothing changed")
        return 0

    to_install = sorted(chosen - installed, key=str.lower)
    to_remove = sorted(installed & (set(names) - chosen), key=str.lower)
    foreign = sorted(installed - set(names))
    rows = [[name, "install"] for name in to_install] + [[name, "uninstall"] for name in to_remove]
    title = (f"interactive plan: {len(to_install)} install, {len(to_remove)} uninstall, "
              f"{len(chosen & installed)} keep, {len(names) - len(chosen) - len(to_remove)} absent")
    if rows:
        display_table(["Skill", "Action"], rows, title=title, always=True)
    else:
        display_info(f"{title}; nothing to change")
        return 0
    if foreign:
        display_info(f"left untouched (installed but not registry skills): {', '.join(foreign)}")
    if args.dry_run:
        display_info("[interactive] dry-run: plan shown, nothing applied")
        return 0
    if not _confirm_apply(tui):
        display_info("[interactive] declined; nothing changed")
        return 0

    rc = 0
    if to_install:
        deploy_args = argparse.Namespace(
            skills=to_install, all=False, targets=args.targets, lock=args.lock,
            refresh=False, remove=False, list=False, remote=None, into=args.into,
            hard_copy=args.hard_copy, mode=args.mode, force=args.force,
            dry_run=False)
        rc |= cmd_skill(deploy_args, registry, jobs, set())
    if to_remove:
        remove_args = argparse.Namespace(
            skills=to_remove, all=False, targets=args.targets, dry_run=False,
            force=args.force, no_backup=args.no_backup)
        rc |= cmd_skill_remove(remove_args, registry, into)
    return rc

VIBER_MANIFEST = Path("../../projects/viber/viber.json")

def viber_plan(registry: Path) -> list[dict[str, Any]]:
    """Resolve the viber census into rows: phase, name, status, entry label, path (None = not in registry)."""
    manifest_file = registry / VIBER_MANIFEST
    if not manifest_file.is_file():
        raise ManagerError(f"viber manifest not found: {manifest_file}")
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManagerError(f"cannot read {manifest_file}: {exc}") from exc
    known = registry_skills(registry)
    manifest_dir = manifest_file.resolve().parent
    step_info: dict[str, dict[str, str]] = {}
    for step in manifest.get("lifecycle", []):
        for name in step.get("commands", []):
            step_info[name] = {"phase": step.get("step", "-"), "status": "command"}
    for name, entry in manifest.get("skills", {}).items():
        serves = entry.get("fit", {}).get("serves", [])
        if serves and name not in step_info:
            step_info[name] = {"phase": ", ".join(serves), "status": "mandatory"}
    rows: list[dict[str, Any]] = []
    for name, entry in manifest.get("skills", {}).items():
        info = step_info.get(name, {"phase": "-", "status": "-"})
        base = {"phase": info["phase"], "status": info["status"], "entry": name}
        path_str = entry.get("path")
        if path_str:
            base_dir = manifest_dir if entry.get("owned") else registry
            resolved = (base_dir / path_str).resolve()
            if has_skill(resolved):
                rows.append({**base, "name": name, "path": resolved})
            elif resolved.is_dir():
                for member in sorted(walk_skills(resolved), key=lambda p: p.name):
                    rows.append({**base, "name": member.name, "path": member})
            else:
                rows.append({**base, "name": name, "path": None})
        else:
            rows.append({**base, "name": name, "path": known.get(name)})
    return rows

def cmd_viber(args: argparse.Namespace, registry: Path, jobs: int, invoked: set[str]) -> int:
    rows = viber_plan(registry)
    if args.list:
        display_table(
            ["Phase", "Entry", "Skill", "Status", "Path"],
            [[row["phase"], row["entry"], row["name"], row["status"],
              str(row["path"].relative_to(registry)) if row["path"] and row["path"].is_relative_to(registry)
              else str(row["path"]) if row["path"] else "not in registry"] for row in rows],
            title=f"viber skills ({len({row['path'] for row in rows if row['path']})} installable)",
            always=True,
        )
        return 0
    missing = sorted({row["entry"] for row in rows if row["path"] is None})
    if missing:
        display_warn(f"viber names skills that are not in the registry yet, skipped: {', '.join(missing)}")
    sources: list[Path] = []
    for row in rows:
        if row["path"] is not None and row["path"] not in sources:
            sources.append(row["path"])
    if not sources:
        raise ManagerError("no viber skill resolves to the registry")
    args.skills = [str(path) for path in sources]
    return cmd_skill(args, registry, jobs, invoked)

def sync_copy(record: CopyRecord, registry: Path, *, force: bool, dry_run: bool) -> tuple[str, str]:
    source = Path(record.source)
    target = Path(record.target)
    if not source.exists():
        return "failed", "source no longer exists"
    source_print = fingerprint_path(source)
    if source_print is None:
        return "failed", "source unreadable"

    if is_link_like(target) or not target.exists():
        if not dry_run:
            if target.exists() or is_link_like(target):
                remove_entry(target)
            install_copy(source, target)
            remember_copy(registry, record.skill, source, target)
        return ("would restore" if dry_run else "restored"), f"-> {target}"

    target_print = fingerprint_path(target)
    if target_print is None:
        return "failed", "copy unreadable"
    source_changed = source_print[0] != record.fingerprint
    target_changed = target_print[0] != record.target_fingerprint
    if not source_changed and not target_changed:
        return "unchanged", "in sync"
    if target_changed and not force:
        return "skipped", "copy was modified (use --force to overwrite)"
    if dry_run:
        return "would update", "source changed"
    install_copy(source, target)
    remember_copy(registry, record.skill, source, target)
    return "updated", "source -> copy"

def cmd_refresh(args: argparse.Namespace, registry: Path, jobs: int, into: Path | None) -> int:
    known = registry_skills(registry)
    if not known:
        raise ManagerError(f"no skills found in registry {registry}")
    # Children installed as their own junction resolve through the nested
    # index, so a skill tree moved inside the registry is still repairable.
    repairable = {**nested_skill_index(registry), **known}

    if into is not None:
        roots: list[tuple[str, Path, str | None]] = [(f"into {into}", into, None)]
    else:
        roots = [(agent, agent_skill_dir(agent), agent) for agent in parse_agents(args.targets)]

    if not args.no_backup and not args.dry_run:
        existing = [root for _, root, _ in roots if root.exists()]
        archive = backup_dirs(existing)
        if archive:
            display_info(f"backup: {archive}")

    records = load_records(registry)
    locked = load_lockfile(registry).get("locked", {})
    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    failures = 0

    for label, root, agent in roots:
        if agent is not None:
            expected = registry / AGENT_SOURCE
            for md_target in agent_md_targets(agent):
                if not is_link_like(md_target):
                    continue
                if md_target.exists() and same_path(md_target, expected):
                    continue
                if not expected.is_file():
                    rows.append([label, "AGENTS.md", "failed", f"source missing: {expected}"])
                    counts["failed"] += 1
                    failures += 1
                    continue
                if not args.dry_run:
                    try:
                        remove_entry(md_target)
                        make_link(expected, md_target)
                    except OSError as exc:
                        rows.append([label, str(md_target), "failed", str(exc)])
                        counts["failed"] += 1
                        failures += 1
                        continue
                rows.append([label, "AGENTS.md", "would relink" if args.dry_run else "relinked",
                             f"{md_target} -> {expected}"])
                counts["would relink" if args.dry_run else "relinked"] += 1
        if not root.exists():
            rows.append([label, "-", "skipped", "skills folder is missing"])
            counts["skipped"] += 1
            continue

        for record in records.values():
            if record.kind == "dir" and is_under(Path(record.target), root):
                status, detail = sync_copy(
                    record, registry, force=args.force, dry_run=args.dry_run
                )
                rows.append([label, record.skill, status, detail])
                counts[status] += 1
                if status == "failed":
                    failures += 1

        if agent is not None:
            for name, per_agent in locked.items():
                if agent not in per_agent or name not in known:
                    continue
                direct = root / name
                if direct.exists() or is_link_like(direct) or _key(direct) in records:
                    continue
                if not args.dry_run:
                    try:
                        make_link(known[name], direct)
                    except OSError as exc:
                        rows.append([label, name, "failed", str(exc)])
                        counts["failed"] += 1
                        failures += 1
                        continue
                rows.append([label, name, "would restore" if args.dry_run else "restored",
                             f"locked -> {known[name]}"])
                counts["restored"] += 1

        for name, places in scan_existing(root, set(repairable)).items():
            direct = root / name
            if _key(direct) in records:
                continue
            source = repairable[name]
            if is_link_like(direct):
                if same_path(direct, source) and direct.exists():
                    rows.append([label, name, "unchanged", f"-> {source}"])
                    counts["unchanged"] += 1
                    continue
                if not args.dry_run:
                    clear_entries(places)
                    clear_entries([direct])
                    make_link(source, direct)
                rows.append([label, name, "would relink" if args.dry_run else "relinked", f"-> {source}"])
                counts["relinked"] += 1
                continue
            if direct.is_dir():
                if agent in MIGRATION_AGENTS or args.force:
                    if not args.dry_run:
                        clear_entries(places)
                        clear_entries([direct])
                        make_link(source, direct)
                    rows.append([label, name, "would replace" if args.dry_run else "replaced",
                                 f"real directory -> {source}"])
                    counts["replaced"] += 1
                else:
                    rows.append([label, name, "skipped", "real directory (use --force)"])
                    counts["skipped"] += 1
                continue
            if not args.dry_run:
                clear_entries(places)
                clear_entries([direct])
                make_link(source, direct)
            rows.append([label, name, "would relink" if args.dry_run else "relinked", f"-> {source}"])
            counts["relinked"] += 1

    display_table(["Target", "Skill", "Status", "Detail"], rows, title="refresh")
    display_counts(counts)
    return 1 if failures else 0

from .audit import fingerprint_path
from .compat import Live, Text
from .constants import AGENT_SOURCE, MIGRATION_AGENTS, ManagerError
from .copies import _key, is_under, load_records
from .deploy import install_copy, remember_copy
from .display import (
    _DISPLAY,
    _console,
    display_counts,
    display_info,
    display_table,
    display_warn,
)
from .lockfile import backup_dirs, load_lockfile
from .skill_command import cmd_skill, cmd_skill_remove, resolve_into, scan_existing
from .skills import nested_skill_index, parse_agents, registry_skills, walk_skills
from .targets import agent_md_targets, agent_skill_dir, agent_skill_inventory
from .upstream import (
    clear_entries,
    has_skill,
    is_link_like,
    make_link,
    remove_entry,
    same_path,
)

