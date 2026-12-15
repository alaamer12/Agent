"""Regenerate _Docs catalog files (quick-index.md, skill-details.md, archive.md)
and README header counts from the skills on disk. One-shot maintenance script.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _Scripts.manager.lint import expected_catalog, read_frontmatter, STANDALONE_CATEGORY
from _Scripts.manager.skills import walk_skills

REGISTRY = Path(__file__).resolve().parent.parent
DOCS = REGISTRY / "_Docs"
SUMMARY_LIMIT = 160


def squash(value) -> str:
    return " ".join(str(value).split()) if isinstance(value, str) else ""


def summary_of(description: str) -> str:
    d = squash(description)
    if not d:
        return ""
    if len(d) <= SUMMARY_LIMIT:
        return d
    cut = d.rfind(" ", 0, SUMMARY_LIMIT)
    if cut <= 0:
        cut = SUMMARY_LIMIT
    return d[:cut].rstrip() + "…"


def link_target(rel: str) -> str:
    return f"../{rel}"


def category_order(categories):
    return sorted(c for c in categories if c != STANDALONE_CATEGORY) + (
        [STANDALONE_CATEGORY] if STANDALONE_CATEGORY in categories else []
    )


def main() -> None:
    catalog = expected_catalog(REGISTRY)
    infos = list(catalog.values())

    # ---- quick-index.md -------------------------------------------------
    by_cat: dict[str, list] = {}
    for info in infos:
        if info["parent"] is not None:
            continue
        by_cat.setdefault(info["category"], []).append(info)
    for group in by_cat.values():
        group.sort(key=lambda i: i["name"].casefold())

    lines = ["## Quick Index", ""]
    first_cat = True
    for cat in category_order(by_cat):
        if not first_cat:
            lines.append("")
        first_cat = False
        lines.append(f"### {cat}")
        lines.append("")
        for info in by_cat[cat]:
            rel = next(r for r, i in catalog.items() if i is info)
            entry = f"- [{info['name']}]({link_target(rel)})"
            s = summary_of(info["description"])
            if s:
                entry += f" — {s}"
            lines.append(entry)
    (DOCS / "quick-index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ---- skill-details.md -----------------------------------------------
    det_by_cat: dict[str, list] = {}
    for info in infos:
        det_by_cat.setdefault(info["category"], []).append(info)
    for group in det_by_cat.values():
        group.sort(key=lambda i: i["name"].casefold())

    lines = ["## Skill Details", ""]
    first_cat = True
    for cat in category_order(det_by_cat):
        if not first_cat:
            lines.append("")
        first_cat = False
        lines.append(f"### {cat}")
        lines.append("")
        for info in det_by_cat[cat]:
            rel = next(r for r, i in catalog.items() if i is info)
            lines.append(f"#### `{info['name']}`")
            lines.append("")
            lines.append(f"- **Path:** [`{rel}`]({link_target(rel)})")
            if info["parent_name"]:
                lines.append(f"- **Parent:** `{info['parent_name']}`")
            desc = squash(info["description"])
            lines.append(f"- **Description:** {desc}".rstrip())
            if info["use_case"]:
                lines.append(f"- **Use-case:** {squash(info['use_case'])}")
            if info["hint"]:
                lines.append(f"- **Usage:** `/{info['name']} {squash(info['hint'])}`")
            if info["children"]:
                lines.append("- **Sub-skills:** " + ", ".join(f"`{c}`" for c in info["children"]))
            lines.append("")
            lines.append("---")
            lines.append("")
    (DOCS / "skill-details.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    # ---- archive.md -----------------------------------------------------
    archive_root = REGISTRY / "_Archive"
    archived = sorted(
        (p / "SKILL.md").relative_to(REGISTRY).as_posix()
        for p in walk_skills(archive_root, prune=False)
    )
    lines = [
        "## Archive",
        "",
        "Skills under `_Archive/` are kept for reference and are not linked or synced by `manager.py`. Every archived `SKILL.md` declares `state: archive`, and `manager.py lint` checks that even though it skips the rest of archived metadata ([skill-state.md](skill-state.md)).",
        "",
    ]
    for rel in archived:
        data, _ = read_frontmatter(REGISTRY / rel)
        data = data or {}
        name = data.get("name") if isinstance(data.get("name"), str) else Path(rel).parent.name
        s = summary_of(data.get("description"))
        entry = f"- [{name}]({link_target(rel)})"
        if s:
            entry += f" — {s}"
        lines.append(entry)
    (DOCS / "archive.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ---- README.md header counts ----------------------------------------
    standalone = sum(1 for i in infos if i["category"] == STANDALONE_CATEGORY)
    groups = len({i["category"] for i in infos} - {STANDALONE_CATEGORY})
    readme = REGISTRY / "README.md"
    text = readme.read_text(encoding="utf-8")
    import re
    new = (
        f"Total active skills: **{len(infos)}** — {standalone} standalone at the repository root "
        f"and the rest organized under {groups} topic groups. {len(archived)} archived skills are "
        "catalogued in [`_Docs/archive.md`](_Docs/archive.md)."
    )
    text, n = re.subn(
        r"Total active skills: \*\*\d+\*\* — \d+ standalone at the repository root and the rest organized under \d+ topic groups\. \d+ archived skills are catalogued in \[`_Docs/archive\.md`\]\(_Docs/archive\.md\)\.",
        new, text, count=1,
    )
    if n == 0:
        print("README count sentence not found — update manually")
    else:
        readme.write_text(text, encoding="utf-8")
    print(f"catalog={len(infos)} standalone={standalone} groups={groups} archived={len(archived)}")


if __name__ == "__main__":
    main()
