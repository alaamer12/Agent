# Example 5: Adding a second consumer (here, a mobile app) to an existing web app

> One scenario among many (a second service or a batch job follows the same steps). Names and layout are examples.

## Situation

The web app (TypeScript) has a "Funds" feature with search, NAV display, a queue badge, and "last updated" labels. The team is building an iOS/Android client (React Native for logic sharing, plus a Swift widget).

## Step 1: Inventory the web feature's micro-decisions

```bash
# run the guard procedure (references/guard-script-spec.md) over apps/web/src/features/funds, owner: ui/present
```

Typical output: text normalization (2 variants), number parse/format (3 variants), plural (inline), age labels (3 thresholds), `Date.now()` x6, missing glyph (`"-"`, `"—"`, `"N/A"`).

## Step 2: Fix the web side first (shared package)

Do **not** copy these into the mobile app. Create/extend the shared package so both apps import it:

```
packages/domain/src/
  conventions/presence.ts, placeholder.ts
  primitives/number.ts, numberFormat.ts, text.ts, instant.ts
  shorthands/numberLabels.ts, textMatch.ts, dedupKey.ts
  business/funds/nav.ts, presentation/ageLabel.ts      # one directory per layer; no file mixes layers
```

Mobile imports `@acme/domain` and `@acme/present`. Parity is by construction.

## Step 3: What about the Swift widget?

Different language, so no import. Use **contract + golden vectors**:

1. Contract entries in `CONTRACTS.md` for `normalizeText`, `formatNAV`, `plural`, `formatAge`.
2. `fixtures/golden-vectors.json` with rows for each, including Arabic text, `NaN`, `-0`, clock skew, Friday/Saturday/Monday for `navState`.
3. A 30-line XCTest runner loads the same JSON and asserts each row. The TS side already has `golden.test.ts`.

Any contract change edits the JSON; CI on **both** platforms fails until both match.

## Step 4: Wire-level conventions

Decide omitted/`null`/`""` once (see `examples/03-json-presence-patch.md`). Check how Swift `Codable` handles missing keys vs `null`: this is the most common web/mobile mismatch.

## Step 5: Compare on fixed data

Render the same fixture JSON (20 funds incl. missing, stale, zero, huge, Arabic names) on web and mobile; diff the produced strings. Record intentional differences in the registry.

## Pitfalls seen in practice

- "Just this once" reimplementation in the app because the package import was inconvenient. This is where drift is born.
- `Intl` behavior differing between JS engines (older Hermes/JSC builds); vectors catch it.
- "Today" computed from the device timezone on mobile and the server timezone on web.
- Mobile keyboards inserting trailing spaces and different Unicode forms (NFC vs NFD for accented text), so normalization matters more on mobile.
