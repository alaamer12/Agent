# Algorithm: robust log-space economic shock

First component of the risk score; also drawn on its own by the price-curve chart.

- **Input:** unit price `r` and a per-channel baseline.
- **Origin:** custom. A standard robust estimator (median and MAD in log space) mapped through a logistic curve; the steepness and midpoint are this project's own choices.

## Baseline (learned, rolling 30 days)
```
prices ← unit price of every listing of the channel in the last 30 days,
         skipping listings with undefined rate and listings already labelled high_risk
L       ← natural log of each rate
centre  ← median(L)
mad     ← median(| L − centre |)
spread  ← 1.4826 × mad            # makes MAD comparable to a standard deviation
```

## Shock
```
z ← (ln r − centre) / spread
S ← 1 / (1 + exp(−k × (z − z0)))          # 0..1, shown as %
```

## Parameters
| name | value | reason |
|---|---|---|
| k | 1.5 | steepness: 10% → 90% over about 2.9 z-units |
| z0 | 1.8 | midpoint: S = 50% at about 5.7 × the channel median |
| dispersion (log MAD) | 0.65 | channel-wide default until learned; learned per channel when n ≥ N_min |
| minimum pool | unit sample minimum `baseline-pool` ([`_states.md`](../_states.md)) | below it the series is `ESTIMATED` and the default dispersion is used |

## Properties
- Each +1 spread ≈ × 2.6 in dollars (spread 0.964 with MAD 0.65).
- S = 90% needs z ≈ 3.27 → about 23 × the median.
- Account-age, recurring and price branches of the risk score raise S regardless of rate; they are not part of this curve.

## Validation

- **Worked examples** (computed): 97 %, 9 % and 9 % for the three listings in the `price-curve` chart.
- **Properties:** strictly increasing in the unit price · always between 0 % and 100 % · exactly 50 % at about 5.7 × the channel median.

**Not yet validated:** the steepness `k` and midpoint `z0` against labelled risky and clean listings; the per-channel dispersion once it is learned instead of the default.
**Review:** proposed, awaiting the user's review. These two parameters are the part most likely to need calibration.
