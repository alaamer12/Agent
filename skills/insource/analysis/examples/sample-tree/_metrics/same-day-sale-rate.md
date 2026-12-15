# Metric: same-day (24 h) sale rate

Share of listings created on day D that were sold within 24 hours of listing.

- **Used by:** overview pulse.
- **Requires:** channel capability "sale outcomes". Without it the metric is **undefined, never 0**.
- **Definition:** 100 × (listings created on D with `sold_at − listed_at ≤ 24 h`) ÷ (listings created on D).
  "Same-day" is read as *24 hours from listing*, so a 23:30 post can still count (open decision O-2).
- **Maturity:** day D is final when `end_of(D) + 24 h ≤ now`; the latest two points are provisional.
- **Minimum sample:** a day below the `day-denominator` minimum ([`_states.md`](../_states.md)) is `TOO_FEW`; its rate is null.
- **Not the same as** "sales occurring on D" (sales whose `sold_at` falls on D, whatever the listing date).
- **Precision:** computed at full precision; displayed per the `percent` decision in [C-6](../_conventions.md#c-6-number-display-and-time).
