# Input: `risk-listing` (clean entity derived from `listing`)

The unit the risk model scores.

**Basis:** observed — fields read from the risk model's output table and its configuration; thresholds on `verdict` from the model configuration.

| field | note |
|---|---|
| `listing_id`, `channel` | link to `listing` |
| `price_usd`, `quantity` | from `listing`; the unit price is undefined when `quantity` is null |
| `is_recurring` | subscription-style listing |
| `age_hours` | `scored_at − listed_at` |
| `seller_age_days`, `seller_sale_rate` | seller facts; null = unverified |
| `messages`, `offers` | null on channels that cannot supply them |
| `description_specificity` | 0..1: how concrete the description is (named specifics versus generic wording) |
| `score`, `verdict`, `confidence` | model output; `verdict` is `high_risk` (≥ 65), `watch` (≥ 45), `stale`, `clean` |
| `scored_at` | the moment the score describes |

Rules: A1 scores move with listing age (inactivity risk grows), so a listing counts as scored **at 48 h of age** (≈ 86 % of the inactivity effect), or at its latest score if younger; a day whose listings are mostly younger than 48 h is `PROVISIONAL` (the maturity condition used by every chart that counts flagged listings per day) ·
A2 missing signals are scored with re-normalized weights and `confidence` = sum of the weights available ·
A3 `stale` is never counted as flagged.
