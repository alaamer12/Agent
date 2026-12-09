# Feature flags — Funds module (scale tier example)

Result of the Funds pilot (see `audit-funds-2026-11.md`): 10 legacy flags became 4 live, documented flags plus 1 permission awaiting migration and 1 experiment.

<!-- ff-registry:start -->
| Key | Title | Type | Mode | Status | Parent | Platforms | Owner | Review by | Cleanup ticket | Dossier |
|---|---|---|---|---|---|---|---|---|---|---|
| exp.funds.deposit.cta_variant | Deposit CTA experiment | experiment | soft-gate | rolling-out | ops.funds.module.enabled | all | growth | 2026-12-20 | GROW-77 | — |
| ops.funds.module.enabled | Funds master kill switch | ops | soft-gate | on | — | all | core-platform | 2027-06-01 | — | — |
| ops.funds.withdrawals.enabled | Withdrawals kill switch | ops | soft-gate | on | ops.funds.module.enabled | all | payments | 2027-06-01 | — | — |
| perm.funds.reports.bulk_export | Bulk export entitlement (migrating to billing) | permission | soft-gate | on | ops.funds.module.enabled | all | billing | 2027-03-01 | — | — |
| rel.funds.reports.export_csv_v2 | CSV export engine v2 | release | soft-gate | rolling-out | ops.funds.module.enabled | all | payments | 2027-01-15 | PAY-430 | — |
| rel.funds.withdrawals.instant_transfer | Instant bank transfer | release | soft-gate | rolling-out | ops.funds.withdrawals.enabled | all | payments | 2026-12-30 | PAY-412 | — |
<!-- ff-registry:end -->
