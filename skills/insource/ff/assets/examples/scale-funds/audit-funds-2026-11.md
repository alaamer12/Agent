# Flag audit — Funds module pilot (decisions)

Input: `ff_audit.py` report for domain `funds` (10 flags) + rollout state confirmed in the flag service by the owners.

| Legacy flag | Confirmed state | Decision | Result |
|---|---|---|---|
| `enable_funds` | on, master switch for the page | **Keep & rename** | `ops.funds.module.enabled` (master kill switch) |
| `funds_v2` | 100% on for 8 months | **Delete now** | Winning branch kept, flag and old branch removed |
| `disable_withdraw` | kill switch (inverted name) | **Keep & rename** | `ops.funds.withdrawals.enabled`, child of the master. **Inverts meaning:** do it in two changes (add the new positive flag and read it, then remove the old) so flag-service targeting and cached clients never see a flipped value |
| `funds_new_table` | 100% on | **Delete now** | Old table component and flag removed |
| `funds_vip_export` | really an enterprise-tier entitlement | **Migrate** | Moved to billing entitlement `bulk_export`; flag deleted once the check reads billing (registry row kept until then) |
| `funds_instant_pay` | active rollout | **Keep & rename** | `rel.funds.withdrawals.instant_transfer`, expires 2026-12-30, ticket PAY-412 |
| `funds_fix_bug_402` | temporary hotfix from last year | **Delete now** | Fix made permanent |
| `funds_dark_chart` | A/B test ended, winner chosen | **Delete now** | Winner kept |
| `funds_csv_v2` | active rollout | **Keep & rename** | `rel.funds.reports.export_csv_v2`, ticket PAY-430 |
| `funds_hide_banner` | one-off marketing toggle, campaign over | **Delete now** | Banner code removed |

Outcome: 10 → 4 live flags (+1 permission migrating). Every survivor has a type, owner, parent, review date and (release flags) a cleanup ticket. Each deletion was its own change with tests.

Pilot review: the inverted-name rename needed the two-step approach; added to the checklist for the remaining domains.
