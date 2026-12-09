// src/flags/funds.flags.ts — typed registry for the Funds domain (scale tier).
// The registry table in README.md mirrors this metadata; ff_check.py reads the table.
export const FUNDS_FLAGS = {
  moduleEnabled: {
    key: "ops.funds.module.enabled", type: "ops", owner: "core-platform", safeDefault: true,
    description: "Master kill switch for the whole Funds page; shows a maintenance screen when off.",
  },
  withdrawalsEnabled: {
    key: "ops.funds.withdrawals.enabled", type: "ops", parent: "ops.funds.module.enabled",
    owner: "payments", safeDefault: true,
    description: "Disables withdrawals while balances and deposits stay available.",
  },
  instantTransfer: {
    key: "rel.funds.withdrawals.instant_transfer", type: "release", parent: "ops.funds.withdrawals.enabled",
    owner: "payments", safeDefault: false, expiresAt: "2026-12-30", cleanupTicket: "PAY-412",
    description: "Gradual rollout of the instant bank-transfer provider.",
  },
  csvExportV2: {
    key: "rel.funds.reports.export_csv_v2", type: "release", parent: "ops.funds.module.enabled",
    owner: "payments", safeDefault: false, expiresAt: "2027-01-15", cleanupTicket: "PAY-430",
    description: "Updated CSV export engine.",
  },
} as const;

// Single evaluation helper: a child is effective only if every ancestor is on.
export function isEnabled(def: { key: string; parent?: string; safeDefault: boolean }, ctx: FlagContext): boolean {
  if (def.parent && !isEnabled(byKey(def.parent), ctx)) return false;
  return provider.getBool(def.key, def.safeDefault, ctx);
}

// Domain facade: UI code reads capabilities, never flag names or the hierarchy.
export function useFundsFeatures(ctx: FlagContext) {
  return {
    canViewPage: isEnabled(FUNDS_FLAGS.moduleEnabled, ctx),
    canWithdraw: isEnabled(FUNDS_FLAGS.withdrawalsEnabled, ctx),
    useInstantTransfer: isEnabled(FUNDS_FLAGS.instantTransfer, ctx),
    useCsvExportV2: isEnabled(FUNDS_FLAGS.csvExportV2, ctx),
  };
}
