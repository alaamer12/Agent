# Project context (discovered, not assumed)

What discovery found about the system this tree documents. Every fact says how it is known: **observed** (read from the
project), **probed** (learned by a read-only test), **stated** (told by the user) or **not found**. Nothing below is
assumed; anything missing is an open decision. *(This file is an example: replace every row with what your project shows.)*

| topic | finding | basis |
|---|---|---|
| Source given | a prototype dashboard file. Its structure (labels, controls, formulas in text) is used as evidence of intent; its values are samples; this tree specifies the **production** logic, and each chart's open decisions list where it departs from the prototype | observed |
| Documentation root | `docs/` | observed |
| Pages documentation (any form) | **not found**: no sitemap, route table, navigation config or pages document describes the product's pages | observed |
| Consequence for charts | no redirection targets are documented; no chart in this tree navigates (open decision O-7) | derived |
| Design system / brand | tokens found at `<tokens path>`: categorical palette, status roles (alarm, caution, ok, neutral), sequential ramps, light and dark variants | observed |
| Themes | light and dark; no high-contrast theme | observed |
| Locale and direction | interface left-to-right; data may be right-to-left; week start and number formats come from the locale setting | observed |
| Time | stored in UTC; display zone configurable per user, default from configuration | observed |
| Channel registry | `<registry path>`; channels are added over time, so charts must work for any count | observed |
| Ingestion cadence | per channel, in the collector configuration | stated |
| Scale and performance | about 1,500 new listings per channel per day, growing about 10 % a month; weakest target device: a mid-range phone; marks budget 2,000 per view; an aggregation endpoint exists for daily counts, none for hourly cells | stated / observed |
| Number display | decided per kind and context in `_conventions.md` (C-6); compact notation open (O-9) | stated |
| Minimum touch target | the platform guideline, for example `[44 pt on iOS]`, `[48 dp on Android]`, `[44 CSS px on the web]` | observed |
| Existing chart helpers | color tokens exist; `format-value` exists at `<path>`; palette assignment by position found in two chart modules (flagged in `_helpers.md`) | observed |
| Data availability | `listing`, `risk-listing`: system running, observed · `status-log`: stated, not yet observed | observed / stated |

## Questions asked and answered

| # | question | answer | date |
|---|---|---|---|
| 1 | Is "flagged" only `high_risk`, or `high_risk` plus `watch`? | open (O-6) | n/a |
| 2 | How should values read in a hover? For percentages: whole numbers, 1 decimal, or something else; and do axes use fewer decimals? | percent: 1 decimal in tooltips, whole numbers on axes; counts whole; currency whole dollars from 100 else 2 decimals | (date) |
| 3 | Roughly how much data per channel now and in a year, and what is the weakest device? | ~1,500 listings/day/channel growing ~10 %/month; mid-range phone | (date) |
