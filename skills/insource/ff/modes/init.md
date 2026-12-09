# Mode: init — choose the tier and set up the project

**When:** first FF use in a repo (no `docs/feature-flags/ff.config.json`), the user says "set up FF", "we have too many flags", or asks how heavy the process should be.

## Steps

1. **Detect.** `python <skill-dir>/scripts/ff_init.py --detect` → signals (flag keys in code, recent committers, platforms, flag-service SDKs) and a recommended tier.
2. **Decide, proportionally.**
   - Clear recommendation → say it in one line and proceed ("Small project, 4 flags, one team: lite tier, no registry or dossiers unless something is closed by removing code").
   - Borderline, or the user hasn't said → ask **one** question: lite / standard / scale, with the one-line meaning of each (see `references/tiers.md`). The owner of the project decides.
3. **Write it.** `python <skill-dir>/scripts/ff_init.py --tier <t>` → creates `ff.config.json` (and, for standard/scale, the registry `README.md`). Use `--force` to change an existing tier.
4. **Tier-specific setup** (only what the tier calls for):
   - **lite:** nothing else. Tell the user: simple flags need a comment (`owner · type · remove-by`), a safe default and ON/OFF tests.
   - **standard:** offer the PR checklist (`assets/templates/pr-checklist.md`) and a CI line for `ff_check.py`; don't add them unasked if the user wants minimal.
   - **scale:** if the project already has many flags, go to **audit** mode next. Offer the PR template and the CI workflow from `references/governance.md`.
5. **Report** in two or three lines: tier, what was created, what the next step is.

## Don'ts
- Don't install a flag platform, OpenFeature, or any dependency as part of init.
- Don't create dossiers or rows for existing flags during init; that's the audit's job, and only at standard/scale.
