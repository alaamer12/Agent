# Metric: unit price (USD per unit)

What the seller asks per unit of quantity.

- **Used by:** risk model (price shock), price curve, economics (pending).
- **Definition:** `price_point_usd ÷ quantity`, with both floored at 1.
- **Precondition:** `quantity` null → metric undefined and the row is skipped for baselines. (Flooring an *unknown* quantity to 1 would invent absurd unit prices.)
- **Subscription-style listings:** quantity = billing periods covered; never annualised.
- **Unit:** USD per unit.
