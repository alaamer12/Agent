# Metric: daily listed volume

Listings first listed on a local calendar day, per channel.

- **Used by:** overview pulse; risk flow (the denominator of "share").
- **Input:** `listing` (`listed_at`, `is_duplicate_of`).
- **Definition:** count listings whose `listed_at`, converted to the selected zone, falls on day D, excluding duplicates.
- **Zone:** the day boundary uses the same zone as the viewer's selection (default Zone A); never a fixed offset.
- **Partial day:** today is provisional ("so far").
- **Deleted later:** still counted (they were listed).
- **Invariant:** any two charts showing this metric for the same channel and day show the same whole number.
