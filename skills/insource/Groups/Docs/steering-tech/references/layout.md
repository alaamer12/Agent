# Layout, Indexes, and Graduation Pointers (`steering-tech`)

> Defines the thin 4-folder layout for `{docs-root}/steering-tech/`. Repository layout and tier topology live in `steering-topology`, never here. See [`index.md`](index.md).

## 1. Directory Tree (4 Folders Only)

```text
<docs-root>/steering-tech/
├── index.md             # Master map (plus steering function folder reminder when function/ exists)
├── shared/              # Minimal canonical facts needed by every confirmed area
│   ├── index.md
│   ├── stack/
│   ├── function/        # steering function folder
│   ├── doctrine/        # concise rules only; graduated lens domains = 1-line pointer
│   └── playbook/
└── <area>/              # Local delta only; links to shared/ without repeating it
    ├── index.md
    ├── stack/
    ├── function/        # steering function folder
    ├── doctrine/
    └── playbook/
```

*(Optionally versioned as `v1/`, `v2/` during major architectural migrations. Never add `structure/` here.)*

---

## 2. Mandatory 4-Directory Interview Matrix

Create one Decision Ledger row per existing or planned folder among `stack/`, steering function folder (`function/`), `doctrine/`, and `playbook/`. Do not create empty folders speculatively; mark unused folders **Not applicable** after user confirmation.

---

## 3. `index.md` & Graduation Pointer Convention

- Every directory inside `steering-tech/` contains an `index.md` (never `README.md`), kept current in the same change.
- Every `index.md` covering `function/` includes the **steering function folder** terminology reminder.
- When a domain graduates to a Specialist Lens (`pages/`, `analysis/`, `testing/`, etc.), replace its detailed files with a single pointer line in `steering-tech/index.md` or `doctrine/index.md`:
  `{Domain} specifications → [{lens}/index.md](../{lens}/index.md)`

---

## 4. Universal Scope Test & Shared/Area Contracts

1. **Require every confirmed area:** Only admit a fact into `shared/` if every confirmed area needs the identical fact without qualification. Subset reuse stays in its primary owning area and other areas link to it.
2. **Minimalist shared:** Zero per-area sections or overrides inside `shared/`.
3. **One-way links:** `<area>/` links to `shared/`; `shared/` never links to `<area>/`. Also: `steering-tech/` links *up* to `steering-perception/`, never vice versa.
