# Design spec template

Use this shape for the Phase 7 deliverable. Keep sections that apply, delete those that do not, and keep the
whole thing as short as the stakes allow. It should read as a trail the user can audit, not a manual.

```markdown
# [Mechanism name]: design

## 1. Requirements and constraints
- Purpose and success metric:
- Workload (rates, lifetimes, burst factor) - each tagged given / assumed / unknown:
- Hard limits and soft targets:
- Invariants (must never happen):

## 2. Hypotheses and what the tests said
| # | Hypothesis | Prediction | Test | Result |
|---|---|---|---|---|
| H1 | ... | ... | ... | held / broke / inconclusive (computed or derived) |

## 3. Candidates considered
| Candidate | Core idea | Verdict | Why |
|---|---|---|---|

## 4. Chosen design
For each mechanism: what it does, **which failure it removes**, what it guarantees, what it costs.

1. Mechanism A - removes [failure]; guarantees [bound]; costs [trade-off]
2. Mechanism B - ...

Parameters and where each value comes from (derived / assumed / safety margin):
| Parameter | Value | Derivation |
|---|---|---|

## 5. Verified behaviour of the combined design
| Scenario | Load / metric | Budget | Margin |
|---|---|---|---|
| Realistic steady state | | | |
| Worst case (no early exits) | | | |
| Sustained peak | | | |
| Long horizon | | | |
| Outage and recovery | | | |

## 6. Guarantees and non-guarantees
- Guaranteed: ...
- Not guaranteed: ... (state the condition under which it no longer holds)

## 7. Telemetry and tripwires
Signals that show an assumption has failed, with the threshold that should alert a human:
| Signal | Normal | Alert when | Implies |
|---|---|---|---|

## 8. Open assumptions and next checks
- Assumption, why it matters, cheapest way to confirm it with real data.

## 9. Operating notes
- Parameters adjustable without a deploy:
- How to disable a mechanism safely:
```

## Notes on filling it in

- **Every mechanism names the failure it removes.** If you cannot name one, remove the mechanism.
- **Telemetry is part of the design.** The assumptions most likely to be wrong in section 8 should each
  have a signal in section 7, so the system tells you when reality disagrees with the model.
- **Implementation is separate.** The spec stays language-neutral. If the user wants code, write it afterward
  in their stack, using pseudocode in the spec only where it removes ambiguity.
