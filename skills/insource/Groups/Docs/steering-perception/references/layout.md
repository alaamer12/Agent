# Layout, Indexes, and Shared Scope (`steering-perception`)

> Defines how `{docs-root}/steering-perception/` is laid out, indexed, and split across areas. See [`index.md`](index.md).

## 1. Directory Tree

```text
<docs-root>/steering-perception/
├── index.md
├── shared/              # Minimal canonical facts needed by every confirmed area
│   ├── index.md
│   ├── product/
│   ├── domain/
│   ├── capabilities/
│   └── policy/
└── <area>/              # Local delta only; links to shared/ without repeating it
    ├── index.md
    ├── product/
    ├── domain/
    ├── capabilities/
    └── policy/
```

For single-surface projects without multiple areas, omit `shared/` vs `<area>/` splitting unless needed later.

---

## 2. `index.md` Convention

Every directory inside `steering-perception/` contains an `index.md` listing its files with a one-line summary per entry.
- Never use `README.md` inside `steering-perception/`.
- Update `index.md` in the same change as adding, moving, or removing any file.

---

## 3. Shared Content and Areas

### Universal Scope Test
Before placing any passage in `shared/`:
1. **Enumerate confirmed areas.** Never invent areas just to populate `shared/`.
2. **Require every area.** Admit a fact only when every confirmed area needs the identical fact without qualification.
3. **Reject subset scope.** If only one or two areas need it, place it in the primary owning area and let others link to it.
4. **Revalidate on change.** Adding or removing an area can invalidate a shared fact; demote or retire it immediately.

### Minimalist Shared & Area Delta Contracts
- Keep `shared/` files free of per-area sections, overrides, or union summaries.
- **Strict one-way direction:** `<area>/` files link to `shared/` files and state only local additions; `shared/` **never** links to `<area>/` files.
- Never shadow or silently override a shared rule in `<area>/`; if an exception contradicts `shared/`, flag the conflict and reopen scope.

---

## 4. Illustrative Sample Layout

```text
docs/steering-perception/
├── index.md
├── shared/
│   ├── index.md
│   ├── product/      index.md  overview.md
│   ├── domain/       index.md  user-tiers.md
│   ├── capabilities/ index.md  periodic-sync.md
│   └── policy/       index.md  non-negative-balance.md
├── web/
│   ├── index.md
│   └── capabilities/ index.md  responsive-experience.md
└── admin/
    ├── index.md
    └── capabilities/ index.md  cms-controls.md
```
