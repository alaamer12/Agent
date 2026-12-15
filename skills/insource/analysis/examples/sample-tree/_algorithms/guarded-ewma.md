# Algorithm: guarded EWMA surge detector

- **Used by:** risk flow.
- **Input:** daily numeric series, oldest → newest. **Output per day:** baseline, ceiling, z, alert.
- **Origin:** adapted. An exponentially weighted moving average (a standard method) with a custom guard: alert days update the baseline slowly and are capped, so a wave cannot raise its own baseline.

## Procedure (pseudo-code)
```
mean ← first value ; variance ← 4.0
FOR EACH day t with value x:
    spread  ← max(spread_floor, sqrt(variance))
    z       ← (x − mean) / spread
    alert   ← (t ≥ 4) AND (z > z_threshold)
    emit baseline = mean, ceiling = mean + z_threshold × spread, z, alert
    IF alert:
        x_capped ← min(x, mean + 1.5 × spread)       # winsorise
        mean     ← 0.05 × x_capped + 0.95 × mean       # barely moves; variance frozen
    ELSE:
        d        ← x − mean
        mean     ← α × x + (1 − α) × mean
        variance ← (1 − α) × (variance + α × d × d)
```

## Parameters
| name | value | reason | tunable |
|---|---|---|---|
| α | 0.20 | about five days of memory | yes |
| z_threshold | 2.5 | surge ceiling shown to viewers | yes |
| spread_floor | 1.8 | keeps spread from collapsing on flat series | **unit-dependent** (counts ≠ percentage points) |
| initial variance | 4.0 | spread₀ = 2 | no |
| warm-up gate | t ≥ 4 | no alerts on the first points | superseded by a 30-day warm-up (see `risk/flow`) |
| winsor k | 1.5 | a wave pulls the baseline at most a little | yes |
| alert update rate | 0.05 | baseline stays "normal" through a wave | yes |

## Why "guarded"
A plain EWMA absorbs a sustained wave and stops alarming; freezing variance and slowing the mean during
alerts keeps the baseline equal to *normal*.

## Properties on realistic data
- On flat daily counts near 10 the variance decays below floor², so the detector behaves like a fixed ceiling at mean + 2.5 × floor.
- Count data has Poisson noise ≈ √mean ≈ 3.2 > floor 1.8: expect a false alert roughly every 2–3 weeks per channel. A count-mode floor of `max(1.8, √mean)` removes this (open decision O-5).

## Validation

Run on the 14-day series of the `flow` worked example and on synthetic series:
- **Against a plain EWMA** (same parameters, no guard): on the wave example the guarded version flags all three wave days; the plain one flags two and misses the third.
- **Properties:** a constant series never alerts · a single spike alerts exactly once, on the spike · series of one or two points do not fail.
- **Measured weakness:** on stationary count noise with mean 10, it raises a false alert on about **5 % of days**, so the spread floor should not stay at its fixed value (open decision O-5).

**Not yet validated:** false-alert and detection rates on real, labelled data; the guard constants (0.05, 1.5).
**Review:** proposed, awaiting the owner's review of the floor change (O-5).
