# Input: `listing` (clean entity)

One row per marketplace listing per channel.

**Basis:** observed — field forms taken from the channel pages and a handful of collected sample payloads per channel; the coverage figure from a one-day probe. (In your project: say whether the data is observed in a running system, learned by a probe, or stated by the user.)

**Volume:** about 1,500 new rows per channel per day now, growing about 10 % a month *(stated; the bound that matters for the charts is in `_context.md`)*.

## Raw (forms each source delivers)

| concept | Channel A | Channel B | Channel C |
|---|---|---|---|
| listed time | relative text (`18m ago`); absolute on detail page | same | relative text on the feed |
| price | range text (`$500–1000`), in the channel's own currency | range text | `$2,500 Fixed`, hourly, or ranges |
| offers | integer (`4 offers`) | integer | **range text** (`5 to 10`) or hidden |
| sale / close | status + sale timestamp | status + sale timestamp | **not exposed** |
| quantity | detail page | detail page | not always present |
| seller facts | sale rate, completed count | sale rate, verified flag | lifetime spend, payment verified |
| language | the channel's own (may be right-to-left) | same | same |

Raw column names belong to the collector owner; this file fixes only the forms the clean layer must absorb.
~8% of Channel B listings arrive without enrichment (coverage 92%).

## Clean (canonical row)

| field | type | null when |
|---|---|---|
| `listing_id` | text, channel-prefixed, stable | never |
| `channel` | registry id | never |
| `listed_at` | UTC timestamp | never (row dropped) |
| `listed_at_precision` | minute · hour · day | never |
| `first_seen_at`, `last_seen_at` | UTC timestamp | never |
| `price_min_usd`, `price_max_usd` | decimal | unparseable |
| `price_point_usd` | geometric mean of min and max | price null |
| `price_is_fixed` | yes/no | never |
| `quantity` | whole number | not stated |
| `offers_count` | whole number | hidden / range-only |
| `offers_lo`, `offers_hi` | whole number | exact count known |
| `status` | open · sold · closed · completed · auto_closed · unknown | never |
| `sold_at` | UTC timestamp | not sold, or channel cannot supply |
| `seller_account_age_days` | whole number | not shown |
| `is_duplicate_of` | listing id | not a duplicate |

## Cleaning rules

| # | rule | surfaced as |
|---|---|---|
| C1 | `listed_at` = fetch time minus the parsed relative time (never "now" at read time); prefer the detail page's absolute time; relative text in days gives `precision = day` | share of rows by precision |
| C2 | store UTC only | n/a |
| C3 | normalize price text: strip thousands separators, unify dashes, convert non-ASCII digits; `Fixed` → min = max | unparseable-price count |
| C4 | convert to USD at the rate of the listing date; keep rate and date | rows without a rate → excluded, counted |
| C5 | Channel C offer ranges keep `lo/hi`; `offers_count` stays null; never midpoint silently | capability note |
| C6 | `quantity` ≤ 0 → null (never 1) | bad-quantity count |
| C7 | price ≤ 0 or > 1,000,000 USD → excluded from statistics, kept in lists | price-outlier count |
| C8 | same title + same seller within 10 minutes → duplicate; earliest wins | duplicates removed |
| C9 | missing enrichment → enriched fields null, never 0 | share enriched |
