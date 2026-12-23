"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from pathlib import Path
import argparse
import os
import re
import sys

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

from .display import display_error

def add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-r", "--registry", type=Path, default=None,
        help="registry root (default: the folder containing manager.py)",
    )
    parser.add_argument(
        "-j", "--jobs", type=int, default=None,
        help="concurrent reads for hashing and linting (default: CPU-based)",
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="suppress reports; warnings still print")
    parser.add_argument("-v", "--verbose", action="store_true", help="show extra detail in reports")
    parser.add_argument("-C", "--no-color", action="store_true", help="plain monochrome ASCII output, disabling Rich and ANSI colors")
    parser.add_argument("-F", "--full", action="store_true", help="disable row limits and middle-truncation on long names and paths")
    parser.add_argument("-n", "--limit", type=int, default=DEFAULT_TABLE_ROW_LIMIT, metavar="N", help=f"max rows shown per table before summarizing; 0 for unlimited (default: {DEFAULT_TABLE_ROW_LIMIT})")

def add_deploy_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-f", "--force", action="store_true", help="replace real paths or modified copies")
    parser.add_argument("-d", "--dry-run", action="store_true", help="show what would happen, change nothing")

def add_mode_flag(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-M", "--mode", choices=["symlink", "copy"], default="symlink",
        help="legacy alias: 'copy' is the same as --copy (default: symlink)",
    )

def add_hidden_alias(parser: argparse.ArgumentParser, *flags: str, dest: str,
                     action: str | None = None, metavar: str | None = None) -> None:
    """Register a deprecated flag that still writes to the canonical dest."""
    kwargs: dict[str, Any] = {"dest": dest, "default": argparse.SUPPRESS,
                              "help": argparse.SUPPRESS}
    if action:
        kwargs["action"] = action
    if metavar:
        kwargs["metavar"] = metavar
    parser.add_argument(*flags, **kwargs)

def _style_argparse_line(line: str, *, in_examples: bool = False) -> Any:
    """Style a single argparse help line for Rich or ANSI output."""
    stripped = line.strip()
    is_header = (
        not line.startswith(" ")
        and stripped.endswith(":")
        and stripped[:-1].replace(" ", "").isalpha()
    )
    if _rich_on():
        if line.startswith("usage:"):
            t = Text()
            t.append("usage:", style=THEME["header"][0])
            t.append(line[6:], style=THEME["subtitle"][0])
            return t
        if is_header:
            return Text(line, style=THEME["header"][0])
        if in_examples and stripped:
            return Text(line, style=THEME["subtitle"][0])
        m = re.match(r"^(\s{2,})(-[^\s,]+(?:,\s*--[^\s]+)?(?:\s+[A-Z0-9_<>\[\]|.]+)?)(.*)$", line)
        if m:
            t = Text()
            t.append(m.group(1))
            t.append(m.group(2), style=THEME["accent"][0])
            t.append(m.group(3))
            return t
        m_cmd = re.match(r"^(\s{4})([a-z][a-z0-9_-]*)(\s{2,}.*)$", line)
        if m_cmd:
            t = Text()
            t.append(m_cmd.group(1))
            t.append(m_cmd.group(2), style=THEME["accent"][0])
            t.append(m_cmd.group(3))
            return t
        return Text(line)

    if line.startswith("usage:"):
        return _ansi("usage:", "header") + _ansi(line[6:], "subtitle")
    if is_header:
        return _ansi(line, "header")
    if in_examples and stripped:
        return _ansi(line, "subtitle")
    m = re.match(r"^(\s{2,})(-[^\s,]+(?:,\s*--[^\s]+)?(?:\s+[A-Z0-9_<>\[\]|.]+)?)(.*)$", line)
    if m:
        return f"{m.group(1)}{_ansi(m.group(2), 'accent')}{m.group(3)}"
    m_cmd = re.match(r"^(\s{4})([a-z][a-z0-9_-]*)(\s{2,}.*)$", line)
    if m_cmd:
        return f"{m_cmd.group(1)}{_ansi(m_cmd.group(2), 'accent')}{m_cmd.group(3)}"
    return line

def _render_argparse_help(help_text: str, *, stderr: bool = False) -> None:
    """Render argparse help or usage text using Rich when available, else ANSI."""
    in_examples = False
    con = _console(stderr=stderr) if _rich_on() else None
    stream = sys.stderr if stderr else sys.stdout
    for line in help_text.splitlines():
        if not line.startswith(" ") and line.strip().lower() == "examples:":
            in_examples = True
        elif not line.startswith(" ") and line.strip().endswith(":"):
            in_examples = False
        styled = _style_argparse_line(line, in_examples=in_examples)
        if con is not None:
            con.print(styled, highlight=False)
        else:
            print(styled, file=stream)

class _StyledArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that renders help, usage, and errors via Rich or ANSI."""

    def print_usage(self, file: Any = None) -> None:
        _render_argparse_help(self.format_usage(), stderr=(file is sys.stderr))

    def print_help(self, file: Any = None) -> None:
        _render_argparse_help(self.format_help(), stderr=(file is sys.stderr))

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        display_error(f"{self.prog}: error: {message}")
        self.exit(2)

class _HelpFormatter(argparse.RawDescriptionHelpFormatter, argparse.ArgumentDefaultsHelpFormatter):
    """Raw description/epilog formatting plus '(default: …)' on options.

    Meaningless defaults (False, None, empty string, SUPPRESS) are left out so
    store_true flags don't all shout '(default: False)'.
    """

    def _get_help_string(self, action: argparse.Action) -> str | None:
        if action.help and "(default" in action.help:
            return action.help
        if action.default in (argparse.SUPPRESS, None, False, ""):
            return action.help
        return super()._get_help_string(action)

def _examples(*lines: str) -> str:
    """Build an 'examples:' epilog block for a subcommand."""
    return "examples:\n" + "\n".join(f"  python manager.py {line}" for line in lines)

def build_parser() -> argparse.ArgumentParser:
    parser = _StyledArgumentParser(
        prog="manager.py",
        description="Deploy skills and agent instructions, lint and classify skills, locate installs, and discover crossreferences.",
        formatter_class=_HelpFormatter,
        epilog=(
            "examples:\n"
            "  python manager.py skill avatar\n"
            "  python manager.py avatar mine --targets opencode,gemini\n"
            "  python manager.py skill --all --lock\n"
            "  python manager.py skill avatar --into ./my-project --copy\n"
            "  python manager.py skill --refresh\n"
            "  python manager.py instructions --targets claude,opencode\n"
            "  python manager.py targets --register claude --skills-dir ~/.claude/skills\n"
            "  python manager.py targets --alias agv gemini   # short name usable in --targets/claim\n"
            "  python manager.py lint --strict\n"
            "  python manager.py lint --readme\n"
            "  python manager.py report --sort files --reverse\n"
            "  python manager.py report techstack --json\n"
            "  python manager.py find techstack\n"
            "  python manager.py find pages revoke --quiet\n"
            "  python manager.py crossreference\n"
            "  python manager.py crossreference --json\n"
            "  python manager.py remote --add https://github.com/acme/skills -p skills/\n"
            "  python manager.py skill --remote https://github.com/acme/skills foo bar\n"
            "  python manager.py remote --update\n"
            "  python manager.py upstream --link foo --remote https://github.com/acme/skills\n"
            "  python manager.py upstream --update\n"
            "  python manager.py lint --remote\n"
            "  python manager.py interactive\n"
            "  python manager.py interactive --into ./my-project --copy\n"
            "  python manager.py viber --into ./my-project --copy\n"
            "  python manager.py collection\n"
            "  python manager.py collection create\n"
            "  python manager.py collection install typescript --into ./my-project\n"
            "  python manager.py git --find shard\n"
            "  python manager.py git --restore shard --into ./restored\n"
            "  python manager.py specs ./docs --strict\n"
            "  python manager.py specs ./docs --blast-radius analysis/_algorithms/ewma.md\n"
        ),
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"%(prog)s {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", metavar="{skill,instructions,targets,claim,remote,upstream,interactive,lint,viber,report,find,crossreference,collection,git,specs,projects}")

    skill = subparsers.add_parser(
        "skill",
        help="link, copy, refresh, or remove skills (default command)",
        description="Link or copy named skills into global target folders or a project folder; "
                    "--remove uninstalls them from wherever they are deployed "
                    "(symlinks, junctions, tracked hard copies).",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "skill avatar",
            "avatar mine --targets opencode,gemini    # 'skill' may be omitted (default command)",
            "skill --all --lock",
            "skill avatar --into ./my-project --copy",
            "skill --refresh",
            "skill --remove avatar",
            "skill --remote https://github.com/acme/skills foo bar",
            "skill --list",
        ),
    )
    add_common(skill)
    add_deploy_flags(skill)
    add_mode_flag(skill)
    skill.add_argument("skills", nargs="*", help="skill name(s) or a path to a skill directory")
    skill.add_argument("-a", "--all", action="store_true", help="every skill in the registry")
    skill.add_argument("-T", "--targets", default="all", help="comma-separated targets or 'all'")
    add_hidden_alias(skill, "-A", "--agents", dest="targets")
    skill.add_argument("-l", "--lock", action="store_true", help="record installs in the manager database")
    skill.add_argument("-R", "--refresh", action="store_true", help="repair existing and locked entries")
    skill.add_argument("-U", "--remove", action="store_true",
                       help="uninstall named skills from target folders (or --into): links and "
                            "junctions are removed without touching sources, tracked hard copies "
                            "are removed (backed up first); unmanaged directories need --force; "
                            "registry sources are always protected")
    skill.add_argument("-i", "--into", default=None, help="project folder to install into instead of target folders")
    skill.add_argument("--no-aliasing", action="store_true",
                       help="disable smart project auto-aliasing for this run: --into takes literal paths only")
    skill.add_argument("-c", "--copy", dest="hard_copy", action="store_true",
                       help="copy instead of link and track sync")
    add_hidden_alias(skill, "--hard-copy", dest="hard_copy", action="store_true")
    skill.add_argument("-B", "--no-backup", action="store_true", help="skip the backup before --refresh or --remove of hard copies")
    skill.add_argument("-L", "--list", action="store_true", help="list registry skills and exit")
    skill.add_argument("-x", "--remote", metavar="URL", default=None,
                       help="take the named skills from a remote git repo instead of the "
                            "registry: registers the URL if new, fetches it, deploys from the "
                            "cache (links point into the cache; keep fresh with `remote --update`)")

    viber = subparsers.add_parser(
        "viber",
        help="install every skill the Viber lifecycle uses, in one shot",
        description=(
            "Link or copy the Viber v2 skill suite (pure viber core, split steering backbone, "
            "and specialist lenses) into global target folders or a project folder. Same flags and "
            "behaviour as `skill`; the skill list follows the Viber v2 three-layer stack."
        ),
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "viber",
            "viber --into ./my-project --copy",
            "viber -T claude,gemini",
            "viber --list",
        ),
    )
    add_common(viber)
    add_deploy_flags(viber)
    add_mode_flag(viber)
    viber.add_argument("-T", "--targets", default="all", help="comma-separated targets or 'all'")
    add_hidden_alias(viber, "-A", "--agents", dest="targets")
    viber.add_argument("-l", "--lock", action="store_true", help="record installs in the manager database")
    viber.add_argument("-i", "--into", default=None, help="project folder to install into instead of target folders")
    viber.add_argument("--no-aliasing", action="store_true",
                       help="disable smart project auto-aliasing for this run: --into takes literal paths only")
    viber.add_argument("-c", "--copy", dest="hard_copy", action="store_true",
                       help="copy instead of link and track sync")
    add_hidden_alias(viber, "--hard-copy", dest="hard_copy", action="store_true")
    viber.add_argument("-L", "--list", action="store_true", help="list the viber skills and where they resolve, then exit")
    viber.set_defaults(skills=[], all=False, refresh=False, no_backup=False, remove=False, remote=None)

    instructions = subparsers.add_parser(
        "instructions",
        help="deploy AGENTS.md into target instruction files",
        description=f"Link or copy the registry's {AGENT_SOURCE.as_posix()} into each selected target's global instruction file.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "instructions --targets claude,opencode",
            "instructions --copy",
        ),
    )
    add_common(instructions)
    add_deploy_flags(instructions)
    add_mode_flag(instructions)
    instructions.add_argument("-T", "--targets", default="all", help="comma-separated targets or 'all'")
    add_hidden_alias(instructions, "-A", "--agents", dest="targets")
    instructions.add_argument("-c", "--copy", dest="hard_copy", action="store_true",
                              help="copy instead of link and track sync")
    add_hidden_alias(instructions, "--hard-copy", dest="hard_copy", action="store_true")

    targets = subparsers.add_parser(
        "targets",
        help="manage the targets table: where each code agent's skills and instructions live",
        description="Code-agent locations are read from the targets table, seeded once from the "
                    "built-in defaults (qoder, junie, gemini, opencode, claude). --register adds or "
                    "updates a row; --unregister removes it without touching deployments on disk. "
                    "Every --targets use in skill/viber/instructions reads this table.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "targets",
            "targets --register foo --skills-dir ~/.foo/skills --instructions ~/.foo/AGENTS.md",
            "targets --unregister foo",
            "targets --alias agv gemini",
            "targets --unalias agv",
            "targets --inventory",
            "targets -J",
        ),
    )
    add_common(targets)
    targets.add_argument("-s", "--register", metavar="NAME", default=None,
                         help="register a new target or update this one")
    add_hidden_alias(targets, "--set", dest="register", metavar="NAME")
    targets.add_argument("-d", "--skills-dir", default=None, metavar="PATH",
                         help="skills folder for --register (relative paths resolve against the current folder)")
    add_hidden_alias(targets, "--skill-dir", dest="skills_dir", metavar="PATH")
    targets.add_argument("-m", "--instructions", action="append", default=None, metavar="PATH",
                         help="instruction file for --register, repeatable; omit to keep existing ones on update")
    add_hidden_alias(targets, "--md-path", dest="instructions", action="append", metavar="PATH")
    targets.add_argument("-x", "--unregister", metavar="NAME", default=None,
                         help="unregister this target; a seeded default stays removed (tombstone row)")
    add_hidden_alias(targets, "--remove", dest="unregister", metavar="NAME")
    targets.add_argument("--alias", nargs=2, metavar=("ALIAS", "TARGET"), default=None,
                         help="point ALIAS at an existing target; usable anywhere a target "
                              "name is accepted (--targets, claim). The alias must not "
                              "already be a target name, another alias, a built-in alias "
                              "or a command name")
    targets.add_argument("--unalias", metavar="ALIAS", default=None,
                         help="remove a user-defined alias")
    targets.add_argument("-f", "--force", action="store_true",
                         help="replace differing existing values or share a skills dir despite the conflict")
    add_hidden_alias(targets, "-O", "--override", dest="force", action="store_true")
    targets.add_argument("-L", "--list", action="store_true",
                         help="show the table explicitly (also the default with no action flag)")
    targets.add_argument("-I", "--inventory", action="store_true",
                         help="list the skills installed in each target folder (name, kind, resolved source)")
    targets.add_argument("-J", "--json", action="store_true", help="print the table as JSON")

    claim = subparsers.add_parser(
        "claim",
        help="claim one target's skill set into another: claim X into Y",
        description="Make Y end with X's skill set. Default mode is OVERRIDE: shared "
                    "names are replaced (unmanaged folders replaced are backed up first), "
                    "missing are added, and Y's extras are removed when manager-owned "
                    "(unmanaged extras are protected unless --force). --append adds only "
                    "what Y lacks, deduped by name, and never touches existing entries. "
                    "X and Y are target names from the targets table or direct folder paths. "
                    "Deployment kind follows the source entry: links link, copies copy.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "claim claude ./skills-backup",
            "claim claude ./skills-backup --append",
            "claim claude ./skills-backup -d",
        ),
    )
    add_common(claim)
    claim.add_argument("from_agent", metavar="FROM", help="source target name or skills folder")
    claim.add_argument("into_agent", metavar="TO", help="destination target name or skills folder")
    claim.add_argument("-a", "--append", action="store_true",
                       help="only add what the destination lacks; existing entries are kept untouched")
    claim.add_argument("-f", "--force", action="store_true",
                       help="override mode also removes UNMANAGED extra folders (backed up first)")
    claim.add_argument("-d", "--dry-run", action="store_true",
                       help="show what would happen, change nothing")
    claim.add_argument("-B", "--no-backup", action="store_true",
                       help="skip the automatic backup zips before replacing/removing real folders")

    remote = subparsers.add_parser(
        "remote",
        help="register and refresh git-backed remote skill sources",
        description="Remotes are git repositories outside this registry whose skills you can "
                    "install with `skill --remote URL`. Manager clones them shallow into its "
                    "cache (next to the database) and owns those copies entirely: a refresh "
                    "re-fetches and hard-resets; --remove deletes the cache with it. --add "
                    "registers + fetches once; --update refreshes one, several or all; with no "
                    "action flag this lists the remotes table and fetched skill counts.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "remote",
            "remote --add https://github.com/acme/skills -p skills/ -N acme -b main",
            "remote --update",
            "remote --update acme",
            "remote --remove acme",
            "remote -J",
        ),
    )
    add_common(remote)
    remote.add_argument("-L", "--list", action="store_true",
                        help="show the remotes table explicitly (default with no action flag)")
    remote.add_argument("-a", "--add", metavar="URL", default=None,
                        help="register a remote git URL (https://, ssh://, git@host:path or a "
                             "local repo path for tests) and fetch it once")
    remote.add_argument("-N", "--name", default=None,
                        help="name for --add (default: derived from the URL/repo or --path slug)")
    remote.add_argument("-p", "--path", default="", metavar="SUBPATH",
                        help="path inside the repo holding the skill(s), e.g. skills/")
    remote.add_argument("-b", "--ref", default="",
                        help="branch or tag to track instead of the repo's default")
    remote.add_argument("-f", "--force", action="store_true",
                        help="--add: re-point an existing name at a different URL")
    remote.add_argument("-u", "--update", action="store_true",
                        help="re-fetch; named remotes follow, all remotes without")
    remote.add_argument("-x", "--remove", metavar="NAME", default=None,
                        help="unregister a remote and delete its manager-owned cache; target "
                             "links left pointing into it are reported, not silently removed")
    remote.add_argument("names", nargs="*", help="remote name(s) for --update")
    remote.add_argument("-J", "--json", action="store_true", help="list mode: JSON instead of a table")

    upstream = subparsers.add_parser(
        "upstream",
        help="record which git repo a local skill came from, then check or pull its updates",
        description="Attach provenance to a skill that is already on disk: `--link NAME "
                    "--remote URL` records the repo (and the skill folder inside it) and stores "
                    "content fingerprints, so later `--status` can say whether the creator "
                    "changed it and `--update` can pull those changes into the local copy. "
                    "Repos are cloned by the same cache as `remote`; URLs accept https://, "
                    "ssh://, git@host:path or a local repo path. With no action flag, prints "
                    "the link table (same as --status).",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "upstream",
            "upstream --link avatar --remote https://github.com/acme/skills --path skills",
            "upstream --link avatar --remote https://github.com/acme/skills "
            "--into ~/.claude/skills/avatar",
            "upstream --status",
            "upstream --status avatar --offline",
            "upstream --update avatar",
            "upstream --update --all",
            "upstream --unlink avatar",
        ),
    )
    add_common(upstream)
    upstream.add_argument("skills", nargs="*", help="skill name(s) for --status/--update")
    upstream.add_argument("-l", "--link", metavar="NAME", default=None,
                          help="attach upstream provenance to this local skill")
    upstream.add_argument("-x", "--remote", metavar="URL", default=None,
                          help="git repo URL the linked skill came from (https://, ssh://, "
                               "git@host:path or a local repo path)")
    upstream.add_argument("-p", "--path", default="", metavar="SUBPATH",
                          help="--link: folder inside the repo holding the skill(s), e.g. skills/")
    upstream.add_argument("-b", "--ref", default="",
                          help="--link: branch or tag to track instead of the default")
    upstream.add_argument("-N", "--name", default=None,
                          help="--link: remote cache name (default: derived from the URL/--path)")
    upstream.add_argument("-i", "--into", default=None, metavar="PATH",
                          help="--link: the skill folder or its parent, when discovery would "
                               "pick a different copy")
    upstream.add_argument("-s", "--status", action="store_true",
                          help="check linked skills against their repos and local copies "
                               "(the default action)")
    upstream.add_argument("-o", "--offline", action="store_true",
                          help="--status: use the recorded state without fetching the remotes")
    upstream.add_argument("-u", "--update", action="store_true",
                          help="pull upstream changes into the recorded local copies; named "
                               "skills follow, every linked skill without")
    upstream.add_argument("-a", "--all", action="store_true",
                          help="--update every linked skill")
    upstream.add_argument("-U", "--unlink", metavar="NAME", default=None,
                          help="forget a skill's provenance (files on disk are not touched)")
    upstream.add_argument("-f", "--force", action="store_true",
                          help="overwrite a locally modified copy, update a registry source, "
                               "or re-point a conflicting remote")
    upstream.add_argument("-B", "--no-backup", action="store_true",
                          help="skip the automatic backup zip before overwriting a copy")
    upstream.add_argument("-d", "--dry-run", action="store_true",
                          help="--update: show what would change without writing")
    upstream.add_argument("-J", "--json", action="store_true", help="emit JSON instead of a table")

    interactive = subparsers.add_parser(
        "interactive",
        help="arrow-key checklist: pick which skills stay installed, confirm with [y/N]",
        description="Multi-select over every registry skill, pre-checked from what the target "
                    "folders currently hold. Space toggles, typing filters the list, ctrl-a "
                    "selects everything, ctrl-i inverts, enter plans: newly checked get "
                    "installed, unchecked-but-installed get uninstalled, everything else is "
                    "left alone. A plan table follows and NOTHING changes until you confirm "
                    "'Apply changes?'. --no-tui (or a piped terminal) falls back to a numbered "
                    "prompt. Uses questionary when it is installed for the coloured picker. "
                    "Skills installed that are not in the registry (hand-made, remote-only) "
                    "are never touched.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "interactive",
            "interactive --into ./my-project --copy",
            "interactive --no-tui",
        ),
    )
    add_common(interactive)
    add_deploy_flags(interactive)
    add_mode_flag(interactive)
    interactive.add_argument("-T", "--targets", default="all", help="comma-separated targets or 'all'")
    add_hidden_alias(interactive, "-A", "--agents", dest="targets")
    interactive.add_argument("-i", "--into", default=None,
                             help="project folder to reconcile instead of target folders")
    interactive.add_argument("--no-aliasing", action="store_true",
                             help="disable smart project auto-aliasing for this run: --into takes literal paths only")
    interactive.add_argument("-c", "--copy", dest="hard_copy", action="store_true",
                             help="installs copy instead of linking")
    add_hidden_alias(interactive, "--hard-copy", dest="hard_copy", action="store_true")
    interactive.add_argument("-l", "--lock", action="store_true",
                             help="record installs in the manager database")
    interactive.add_argument("-B", "--no-backup", action="store_true",
                             help="skip the backup zips before uninstalling hard copies")
    interactive.add_argument("-N", "--no-tui", action="store_true",
                             help="numbered prompt instead of the arrow-key checklist")

    lint = subparsers.add_parser(
        "lint",
        help="validate skill metadata, state/derived, orphan files, absolute paths, and installation synchronization",
        description="Check all independent SKILL.md metadata, classify Skill / Meta-Skill / "
                    "Battery-Skill, flag mixed independent/internal composition, flag battery "
                    "modules missing method.md or root routing, validate lifecycle `state` and "
                    "derived-skill provenance, flag files no document in their "
                    "skill references (owned by their direct module or child skill), flag "
                    "machine-specific absolute paths in skill documents, and audit installs. "
                    "Support folders and internal modules are not independently linted skills.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "lint",
            "lint --strict --readme",
            "lint --remote",
            "lint -i ./my-project",
            "lint -N",
        ),
    )
    add_common(lint)
    lint.add_argument(
        "-i", "--into", action="append", default=None, metavar="PATH",
        help="extra project folder to scan (repeatable)",
    )
    lint.add_argument("--no-aliasing", action="store_true",
                      help="disable smart project auto-aliasing for this run: -i takes literal paths only")
    lint.add_argument(
        "-m", "--max-description", type=int, default=DEFAULT_DESCRIPTION_LIMIT,
        help=f"description character limit (default: {DEFAULT_DESCRIPTION_LIMIT})",
    )
    lint.add_argument(
        "-S", "--strict", action="store_true",
        help="exit 1 on metadata, composition, state/derived, orphan-file, absolute-path, version, sync or README findings",
    )
    lint.add_argument(
        "-R", "--readme", action="store_true",
        help="also check README.md against the registry: counts, entries, categories, "
             "descriptions, usage, nesting, archive list and links",
    )
    lint.add_argument(
        "-N", "--no-version", action="store_true",
        help="skip skill version tracking (missing-version and unbumped-change warnings)",
    )
    lint.add_argument(
        "-x", "--remote", action="store_true",
        help="also lint the skills inside every fetched remote checkout",
    )

    report = subparsers.add_parser(
        "report",
        help="report skill types, parents, file counts, description lengths, versions and git state",
        description="Report every independent skill, including meta children. Meta-Skill has "
                    "nested SKILL.md entrypoints; Battery-Skill has Markdown-backed internal "
                    "module folders without their own SKILL.md; Skill has neither. Standard "
                    "support folders (references, assets, scripts, etc.) do not make a battery. "
                    "Mixed composition is flagged. Per-row file counts include descendants; "
                    "the summary counts unique files. Sortable; optional JSON output.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "report",
            "report --sort files --reverse",
            "report techstack -J",
            "report --remote",
        ),
    )
    add_common(report)
    report.add_argument("skills", nargs="*", help="optional skill names to filter the report")
    report.add_argument(
        "-s", "--sort", choices=["name", "type", "files", "desc", "version"], default="name",
        help="sort column (default: name)",
    )
    report.add_argument("-R", "--reverse", action="store_true", help="sort descending")
    report.add_argument("-J", "--json", action="store_true", help="emit JSON instead of a table")
    report.add_argument("-x", "--remote", action="store_true",
                        help="also report skills from every fetched remote checkout "
                             "(paths prefixed remote:<name>/)")

    find = subparsers.add_parser(
        "find",
        help="locate a skill in the registry, target folders, or recorded --into installs",
        description="Find skills, groups, internal modules and archived skills in this "
                    "registry, global target folders and recorded --into installs, with "
                    "structural skill types. Names ignore case and separator style and "
                    "accept a registry path tail; a miss prints the closest names. Lock "
                    "records are shown separately, not as live skills. Exit 0 when any "
                    "name or path resolves, 1 when none does. No skill files are changed; "
                    "stale --into records are pruned from the database.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "find techstack",
            "find pages revoke --quiet",
            "find typo --remote",
        ),
    )
    add_common(find)
    find.add_argument(
        "skills", nargs="+",
        help="skill/module/group name(s), or directory path(s) to classify",
    )
    find.add_argument("-x", "--remote", action="store_true",
                      help="also search fetched remote checkouts")

    git = subparsers.add_parser(
        "git",
        help="search git history for skills and restore deleted ones",
        description="Walk commits from --from (default HEAD) towards --until and find "
                    "directories matching a pathspec pattern — the way to locate a skill "
                    "that was moved or deleted. --find lists the newest commits where a "
                    "match still exists (default: stop at the first hit); --restore "
                    "extracts the newest match's directory into --into. A bare name like "
                    "'shard' matches as a substring at any depth; paths and *, ? globs "
                    "work like git pathspecs. History only — the working tree is never "
                    "touched except by an explicit --restore.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "git --find shard",
            "git --find shard --max-count 10",
            "git --find prototype --in Groups/Design --until v1.0",
            "git --restore shard --into ./restored",
            "git --restore shard --commit 52e628d --into Groups/Old --name shard-v1",
            "git --find shard -J",
        ),
    )
    add_common(git)
    add_deploy_flags(git)
    git.add_argument(
        "pattern", nargs="?", default=None,
        help="directory name, path fragment or git pathspec glob to search for",
    )
    git.add_argument("--find", action="store_true",
                     help="list commits where the pattern exists (the default report)")
    git.add_argument("--restore", action="store_true",
                     help="extract the newest matching directory into --into")
    git.add_argument("--from", dest="from_ref", default="HEAD", metavar="REF",
                     help="start commit or ref (default: HEAD)")
    git.add_argument("--all", action="store_true",
                     help="search every ref instead of only --from's history")
    git.add_argument("--until", dest="until_ref", default=None, metavar="REF",
                     help="stop bound: only commits reachable from --from but not --until")
    git.add_argument("--in", dest="inside", default="", metavar="PATH",
                     help="restrict the search to this registry subdirectory")
    git.add_argument("--max-count", type=int, default=1, metavar="N",
                     help="--find: stop after N matching commits; 0 reports all "
                          "(default: 1 = first hit)")
    git.add_argument("--commit", default=None, metavar="REV",
                     help="--restore: use this commit instead of the newest match")
    git.add_argument("--into", default=".", metavar="DIR",
                     help="--restore: parent directory for the restored folder (default: .)")
    git.add_argument("--no-aliasing", action="store_true",
                     help="disable smart project auto-aliasing for this run: --into takes literal paths only")
    git.add_argument("--name", default=None, metavar="NAME",
                     help="--restore: folder/file name override (default: matched name)")
    git.add_argument("--unpack", action="store_true",
                     help="--restore: extract a matched .zip skill pack instead of "
                          "writing the archive file")
    git.add_argument("--ignore-case", action="store_true",
                     help="match paths case-insensitively")
    git.add_argument("-J", "--json", action="store_true",
                     help="--find: emit JSON instead of a table")

    crossreference = subparsers.add_parser(
        "crossreference",
        help="discover directed mentions among all registry skills with file/line evidence",
        description="Compare every active registry skill; takes no skill names. Scan "
                    ".md/.mdx/.txt/.rst documents once using a skill-name hash index. "
                    "Matches whole name tokens, case-insensitively, including slash commands "
                    "and Markdown links. Shows mentions, not proven dependencies. Meta "
                    "children own their files; battery modules belong to their parent. "
                    "Archives, resources outside skills, hidden files and links are skipped. "
                    "No database writes. Exit 1 on ambiguous targets or unreadable content; "
                    "otherwise 0, including an empty graph.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "crossreference",
            "crossreference -J",
        ),
    )
    add_common(crossreference)
    crossreference.add_argument("-J", "--json", action="store_true", help="emit all evidence and scan statistics as JSON")

    specs = subparsers.add_parser(
        "specs",
        help="validate Viber v2 Specialist Lens Spec Grammar and query cross-lens blast radius",
        description="Inspect a project docs root for Viber v2 Spec Grammar frontmatter (`state`, `basis`, "
                    "`uses`), compute direct and transitive cross-lens blast radius, and filter specs by "
                    "`state` or `lens`. Works across both `project-driven` and `feature-driven` (`_shared/`) layouts.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "specs ./docs --strict",
            "specs ./docs --stale",
            "specs ./docs --blast-radius analysis/_algorithms/guarded-ewma.md",
            "specs ./docs --strict --json",
        ),
    )
    add_common(specs)
    specs.add_argument("docs_root", nargs="?", default="docs", help="path to project docs root (default: docs)")
    specs.add_argument("-S", "--strict", action="store_true", help="require YAML frontmatter and valid `state` on specs/primitives")
    specs.add_argument("--state", default=None, help="filter specs by state (draft | verified | stale | deprecated)")
    specs.add_argument("--stale", action="store_true", help="list only specs marked state: stale")
    specs.add_argument("--lens", default=None, help="filter specs by lens name")
    specs.add_argument("-b", "--blast-radius", default=None, metavar="REL_PATH",
                       help="list direct and transitive downstream specs referencing REL_PATH")
    specs.add_argument("-J", "--json", action="store_true", help="emit JSON output")

    collection = subparsers.add_parser(
        "collection",
        help="manage named skill bundles and install them into a project folder",
        description="Collections are user-defined bundles of registry skills, stored as "
                    "_Resources/collections/<name>.jsonc (JSON with comments; plain .json "
                    "works too, see _template.jsonc for the schema). `create` builds one "
                    "three ways: bare for the step-by-step picker, --from FILE to import "
                    "JSON/JSONC, or name + skill names as arguments. `install NAME --into "
                    "PATH` deploys every member into a local project folder (links by "
                    "default, --copy for tracked hard copies); global agent targets are "
                    "never implied.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "collection",
            "collection list --json",
            "collection create",
            "collection create typescript-pack --description \"TS ecosystem\" skill-a skill-b",
            "collection create --from bundle.json",
            "collection install typescript --into ./my-project",
            "collection install typescript --into ./my-project --copy",
            "collection show typescript",
            "collection remove typescript",
        ),
    )
    add_common(collection)
    collection.add_argument(
        "action", nargs="?", default="list",
        choices=["create", "install", "list", "show", "remove"],
        help="what to do (default: list)",
    )
    collection.add_argument(
        "name", nargs="?", default=None,
        help="collection name (install/show/remove; for 'create' it is the new name "
             "unless --from is used)",
    )
    collection.add_argument(
        "skills", nargs="*",
        help="skill names for 'create' in arguments mode",
    )
    collection.add_argument(
        "--from", dest="from_file", metavar="FILE", default=None,
        help="create: import collection(s) from a JSON/JSONC file (object, "
             "{collections: [...]} or {name: skills} mapping; comments allowed)",
    )
    collection.add_argument(
        "--description", default="",
        help="create: one-line description stored with the collection",
    )
    collection.add_argument(
        "-i", "--into", default=None, metavar="PATH",
        help="install: project folder to deploy into (required; collections target "
             "local projects, not global agent targets)",
    )
    collection.add_argument("--no-aliasing", action="store_true",
                            help="disable smart project auto-aliasing for this run: --into takes literal paths only")
    collection.add_argument(
        "-c", "--copy", dest="hard_copy", action="store_true",
        help="install: copy instead of link and track sync",
    )
    add_hidden_alias(collection, "--hard-copy", dest="hard_copy", action="store_true")
    add_mode_flag(collection)
    add_deploy_flags(collection)
    collection.add_argument(
        "-J", "--json", action="store_true",
        help="list/show: emit JSON instead of tables",
    )

    projects = subparsers.add_parser(
        "projects",
        help="list or forget smart-aliased local projects",
        description="Show the projects registered by smart auto-aliasing "
                    "(--into fingerprints), or forget one by alias.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "projects",
            "projects forget MostaqlK",
        ),
    )
    add_common(projects)
    projects.add_argument(
        "action", nargs="?", default="list", choices=["list", "forget"],
        help="what to do (default: list)",
    )
    projects.add_argument(
        "alias", nargs="?", default=None,
        help="forget: alias of the project to remove",
    )

    return parser

VALUE_FLAGS = {
    "-r", "--registry", "-j", "--jobs", "-T", "--targets", "-A", "--agents",
    "-i", "--into", "-m", "--max-description", "--limit", "-n", "-s", "-b",
}

def split_command(argv: Sequence[str]) -> tuple[str, list[str], bool]:
    """Return (command, remaining argv, implicit_default)."""
    index = 0
    while index < len(argv):
        token = argv[index]
        if token in COMMANDS:
            return token, list(argv[:index]) + list(argv[index + 1:]), False
        if token in VALUE_FLAGS:
            index += 2
            continue
        if token.startswith("-"):
            index += 1
            continue
        break
    return "skill", list(argv), True

def invoked_flags(argv: Sequence[str]) -> set[str]:
    return {token.split("=", 1)[0] for token in argv if token.startswith("-")}

def skill_flag_labels(args: argparse.Namespace) -> list[str]:
    labels: list[str] = []
    if args.all:
        labels.append("-a/--all")
    if args.targets != "all":
        labels.append("-T/--targets")
    if args.lock:
        labels.append("-l/--lock")
    if args.refresh:
        labels.append("-R/--refresh")
    if args.into:
        labels.append("-i/--into")
    if args.hard_copy:
        labels.append("-c/--copy")
    if args.mode != "symlink":
        labels.append("-M/--mode")
    if args.no_backup:
        labels.append("-B/--no-backup")
    if args.list:
        labels.append("-L/--list")
    if args.remote:
        labels.append("-x/--remote")
    if args.force:
        labels.append("-f/--force")
    if args.dry_run:
        labels.append("-d/--dry-run")
    if args.quiet:
        labels.append("-q/--quiet")
    if args.verbose:
        labels.append("-v/--verbose")
    if args.no_color:
        labels.append("-C/--no-color")
    return labels

def skill_settings(args: argparse.Namespace, registry: Path) -> list[tuple[str, str]]:
    if args.refresh:
        action = "refresh"
    elif args.list:
        action = "list"
    elif args.all:
        action = "all registry skills"
    else:
        action = format_list_compact(args.skills) if args.skills else "none"
    destination = f"into {args.into}" if args.into else f"global targets ({args.targets})"
    mode = "copy" if (args.hard_copy or args.mode == "copy") else "symlink"
    rows = [
        ("Registry", str(registry)),
        ("Destination", destination),
        ("Mode", mode),
        ("Skills", action),
    ]
    if getattr(args, "remote", None):
        rows.insert(1, ("Remote", args.remote))
    return rows

def lint_flag_labels(args: argparse.Namespace) -> list[str]:
    labels: list[str] = []
    if args.into:
        labels.append("-i/--into")
    if args.max_description != DEFAULT_DESCRIPTION_LIMIT:
        labels.append("-m/--max-description")
    if args.strict:
        labels.append("-S/--strict")
    if args.readme:
        labels.append("--readme")
    if args.no_version:
        labels.append("--no-version")
    if args.remote:
        labels.append("-x/--remote")
    if args.quiet:
        labels.append("-q/--quiet")
    if args.verbose:
        labels.append("-v/--verbose")
    if args.no_color:
        labels.append("-C/--no-color")
    return labels

def report_flag_labels(args: argparse.Namespace) -> list[str]:
    labels: list[str] = []
    if args.skills:
        labels.append("skills filter")
    if args.sort != "name":
        labels.append("--sort")
    if args.reverse:
        labels.append("--reverse")
    if args.json:
        labels.append("--json")
    if args.remote:
        labels.append("-x/--remote")
    if args.quiet:
        labels.append("-q/--quiet")
    if args.verbose:
        labels.append("-v/--verbose")
    if args.no_color:
        labels.append("-C/--no-color")
    return labels

def parse_cli_args(parser: argparse.ArgumentParser, argv: list[str]) -> argparse.Namespace:
    """Parse CLI arguments with helpful diagnostic hints for common shell mistakes."""
    try:
        return parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code != 0:
            try:
                parsed, unknown = parser.parse_known_args(argv)
                hints: list[str] = []
                # Check for unquoted paths with spaces (e.g. --into or -i)
                into_val = getattr(parsed, "into", None)
                if into_val and isinstance(into_val, str) and unknown:
                    candidate = into_val
                    for tok in unknown:
                        candidate += " " + tok
                        if Path(candidate).expanduser().exists():
                            hints.append(
                                f"path argument '{into_val}' contains unquoted spaces and was split by your shell.\n"
                                f"  Wrap the target path in quotes: --into \"{candidate}\""
                            )
                            break
                if any(tok == "manager.py" or tok.endswith("manager.py") for tok in unknown):
                    hints.append("manager.py appeared inside the arguments, likely due to a duplicate pasted command.")
                if hints:
                    sys.stderr.write("\n[hint] " + "\n[hint] ".join(hints) + "\n\n")
            except Exception:
                pass
        raise

def main(argv: Sequence[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    raw = list(sys.argv[1:] if argv is None else argv)
    configure_display(quiet=False, color="--no-color" not in raw, verbose=False)
    parser = build_parser()
    if not raw or raw[0] in {"-h", "--help"}:
        parser.print_help()
        return 0
    if raw[0] in {"-V", "--version"}:
        ver = f"manager.py {__version__}"
        if _rich_on():
            _console().print(_rich_text(ver, "accent"))
        else:
            print(_ansi(ver, "accent"))
        return 0

    command, rest, implicit = split_command(raw)
    command = COMMAND_ALIASES.get(command, command)
    try:
        args = parse_cli_args(parser, [command] + rest)
    except SystemExit as exc:
        return int(exc.code or 0)

    is_json = bool(getattr(args, "json", False))
    configure_display(
        quiet=args.quiet or is_json,
        color=not args.no_color and not os.environ.get("NO_COLOR") and not is_json,
        verbose=args.verbose,
        full=args.full,
        max_rows=args.limit,
    )
    registry = (args.registry or REGISTRY).expanduser().resolve()
    jobs = args.jobs if args.jobs is not None else min(32, (os.cpu_count() or 4) * 4)

    try:
        if not registry.is_dir():
            raise ManagerError(f"registry not found: {registry}")
        if jobs < 1:
            raise ManagerError("--jobs must be 1 or greater")

        invoked = invoked_flags(rest)

        # --list is a fast registry read; do not run the sync audit first.
        if command == "targets":
            return cmd_targets(args)
        if command == "claim":
            return cmd_claim(args, registry)
        if command == "remote":
            return cmd_remote(args)
        if command == "upstream":
            return cmd_upstream(args, registry)
        if command == "collection":
            return cmd_collection(args, registry, invoked)
        if command == "projects":
            return cmd_projects(args)
        if command == "git":
            display_command_report(
                "git",
                settings=[
                    ("Registry", str(registry)),
                    ("Pattern", args.pattern or "-"),
                    ("Action", "--find" if args.find else "--restore"),
                ],
                flags=[
                    label for label, active in [
                        ("--from", args.from_ref != "HEAD"),
                        ("--all", getattr(args, "all", False)),
                        ("--until", bool(args.until_ref)),
                        ("--in", bool(args.inside)),
                        ("--max-count", args.max_count != 1),
                        ("--commit", bool(args.commit)),
                        ("--into", args.into != "."),
                        ("--name", bool(args.name)),
                        ("--ignore-case", args.ignore_case),
                        ("-J/--json", args.json),
                        ("-f/--force", args.force),
                        ("-d/--dry-run", args.dry_run),
                        ("-q/--quiet", args.quiet),
                        ("-v/--verbose", args.verbose),
                        ("-C/--no-color", args.no_color),
                    ] if active
                ],
                implicit=implicit,
            )
            return cmd_git(args, registry)
        if command == "interactive":
            return cmd_interactive(args, registry, jobs, invoked)
        if command == "skill" and args.list:
            return cmd_skill(args, registry, jobs, invoked)
        if command == "viber" and args.list:
            return cmd_viber(args, registry, jobs, invoked)

        if command in {"skill", "viber"}:
            settings = skill_settings(args, registry)
            if command == "viber":
                settings[-1] = ("Skills", "Viber v2 set (viber + split steering + specialist lenses)")
            display_command_report(
                command,
                settings=settings,
                flags=skill_flag_labels(args),
                implicit=implicit,
            )
        elif command == "instructions":
            display_command_report(
                "instructions",
                settings=[
                    ("Registry", str(registry)),
                    ("Targets", args.targets),
                    ("Source", str(registry / AGENT_SOURCE)),
                    ("Mode", "copy" if (args.hard_copy or args.mode == "copy") else "symlink"),
                ],
                flags=[
                    label for label, active in [
                        ("-T/--targets", args.targets != "all"),
                        ("-c/--copy", args.hard_copy),
                        ("-M/--mode", args.mode != "symlink"),
                        ("-f/--force", args.force),
                        ("-d/--dry-run", args.dry_run),
                        ("-q/--quiet", args.quiet),
                        ("-v/--verbose", args.verbose),
                        ("-C/--no-color", args.no_color),
                    ] if active
                ],
                implicit=implicit,
            )
        elif command == "report":
            display_command_report(
                "report",
                settings=[
                    ("Registry", str(registry)),
                    ("Skills", ", ".join(args.skills) if args.skills else "all registry skills"),
                    ("Sort", f"{args.sort}{' (desc)' if args.reverse else ' (asc)'}"),
                ],
                flags=report_flag_labels(args),
                implicit=implicit,
            )
            return cmd_report(args, registry, jobs)
        elif command == "find":
            display_command_report(
                "find",
                settings=[
                    ("Registry", str(registry)),
                    ("Skills", ", ".join(args.skills)),
                ],
                flags=[
                    label for label, active in [
                        ("-x/--remote", args.remote),
                        ("-q/--quiet", args.quiet),
                        ("-v/--verbose", args.verbose),
                        ("-C/--no-color", args.no_color),
                    ] if active
                ],
                implicit=implicit,
            )
            return cmd_find(args, registry, jobs)
        elif command == "crossreference":
            return cmd_crossreference(args, registry)
        elif command == "specs":
            return cmd_specs(args, registry)
        else:
            display_command_report(
                "lint",
                settings=[
                    ("Registry", str(registry)),
                    ("Extra roots", ", ".join(args.into) if args.into else "none"),
                    ("Description limit", f"{args.max_description} characters"),
                ],
                flags=lint_flag_labels(args),
                implicit=implicit,
            )

        issues = audit_all(registry, agent_names(), jobs)
        display_sync_banner(issues)

        if command == "skill":
            return cmd_skill(args, registry, jobs, invoked)
        if command == "viber":
            return cmd_viber(args, registry, jobs, invoked)
        if command == "instructions":
            return cmd_instructions(args, registry)
        return cmd_lint(args, registry, jobs, issues)
    except ManagerError as exc:
        display_error(str(exc))
        return 1
    except KeyboardInterrupt:
        display_error("interrupted")
        return 130

if __name__ == "__main__":
    raise SystemExit(main())

from .audit import audit_all, display_sync_banner
from .collections import cmd_collection
from .projects import cmd_projects
from .compat import Text
from .constants import (
    AGENT_SOURCE,
    COMMANDS,
    COMMAND_ALIASES,
    DEFAULT_DESCRIPTION_LIMIT,
    DEFAULT_TABLE_ROW_LIMIT,
    ManagerError,
    REGISTRY,
    __version__,
)
from .display import (
    THEME,
    _ansi,
    _console,
    _rich_on,
    _rich_text,
    configure_display,
    display_command_report,
    format_list_compact,
)
from .git_history import cmd_git
from .instructions import cmd_instructions
from .interactive import cmd_interactive, cmd_viber
from .lint import cmd_lint
from .remotes import cmd_remote
from .skill_command import cmd_skill
from .specs import cmd_specs
from .targets import agent_names, cmd_claim, cmd_targets
from .upstream import cmd_upstream
from .versions import cmd_crossreference, cmd_find, cmd_report

