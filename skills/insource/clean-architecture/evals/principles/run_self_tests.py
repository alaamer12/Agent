#!/usr/bin/env python3
"""
Exhaustive executable self-test suite for `scripts/principles_harness.py` (V2 - Part 6 of 6):
  1. All 14 deterministic `check` rules across TypeScript & Python
     (10 Uncle Bob Paradigms/Mutability/SOLID rules + 4 Modern Design Law rules: Demeter, Wrong Abstraction Flags, CQS, Parse Don't Validate)
  2. `map` health indicators
  3. Brownfield `--write-baseline` / `--baseline` ratcheting
  4. Zero false positives on a clean Immutable, Type-Driven, Deep-Module, CQS-Pure, CR-Only Event Store repo
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS = SKILL_ROOT / "scripts" / "principles_harness.py"


def run_harness(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HARNESS), *args], capture_output=True, text=True)


def test_all_14_rules_map_and_baseline() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in [
            "src/orders/domain",
            "src/orders/application",
            "src/orders/adapters",
            "src/ledger/event_store",
        ]:
            (troot / d).mkdir(parents=True)

        # TypeScript Core hitting Rules 1, 2, 6, 7, 8, 10, 11, 12, 13, 14!
        (troot / "src/orders/domain/order.ts").write_text(
            "export let mutableCounter = 0;\n"
            "export const activeCache = new Map<string, number>();\n"
            "export function addItem(items: string[], x: string) {\n"
            "  items.push(x);\n"
            "  return items;\n"
            "}\n"
            "export function calculateTotal(\n"
            "  userId: string, orderId: string, email: string, currency: string, region: string,\n"
            "  isVip: boolean, skipTax: boolean\n"
            ") {\n"
            "  this.lastTotal = 99;\n"
            "  const z = order.getCustomer().getAccount().getBilling().getAddress().getZip();\n"
            "  return [userId, orderId, email, currency, region, isVip, skipTax, z];\n"
            "}\n"
            "export interface IStringHelper { trim(s: string): string; }\n"
            "export interface GodOrderRepository {\n"
            "  m1(): void;\n  m2(): void;\n  m3(): void;\n  m4(): void;\n"
            "  m5(): void;\n  m6(): void;\n  m7(): void;\n  m8(): void;\n  m9(): void;\n"
            "}\n"
            "export class RootBase {}\n"
            "export class Level1 extends RootBase {}\n"
            "export class Level2 extends Level1 {}\n"
            "export class Level3 extends Level2 {}\n"
            "export class VipOrder extends PostgresOrderRepo {}\n",
            encoding="utf-8",
        )

        # TypeScript Application hitting Rules 3, 4, 5
        (troot / "src/orders/application/dispatch.ts").write_text(
            "export function run(format: string, uri: string, x: unknown) {\n"
            "  if (uri.includes('acme')) return 'dest';\n"
            "  if (x instanceof SpecialOrder) return 'vip';\n"
            "  switch (format) {\n"
            "    case 'pdf': return 1;\n"
            "    case 'csv': return 2;\n"
            "    case 'html': return 3;\n"
            "    case 'xlsx': return 4;\n"
            "    default: return 0;\n"
            "  }\n"
            "}\n"
            "export class ReadOnlyRepo {\n"
            "  save() { throw new Error('Not implemented'); }\n"
            "}\n",
            encoding="utf-8",
        )

        # Python Core hitting Rules 1, 2, 3, 4, 5, 6, 11, 12, 13, 14!
        (troot / "src/orders/domain/cart.py").write_text(
            "from dataclasses import dataclass\n"
            "from typing import Protocol\n"
            "ACTIVE_CARTS = {}\n"
            "@dataclass\n"
            "class Cart:\n"
            "    total: int\n"
            "def add_discount(items, d):\n"
            "    items.append(d)\n"
            "    return items\n"
            "def get_summary(self, uid: str, oid: str, email: str, cur: str, status: str, is_vip: bool, skip_tax: bool):\n"
            "    self.last_checked = oid\n"
            "    z = order.customer.account.billing.address.zip_code\n"
            "    return uid, email, cur, status, is_vip, skip_tax, z\n"
            "class FatPort(Protocol):\n"
            "    def f1(self): ...\n    def f2(self): ...\n    def f3(self): ...\n    def f4(self): ...\n"
            "    def f5(self): ...\n    def f6(self): ...\n    def f7(self): ...\n    def f8(self): ...\n"
            "class PartialAdapter:\n"
            "    def delete(self):\n"
            "        raise NotImplementedError('read-only')\n"
            "def export_report(format_kind, obj):\n"
            "    if isinstance(obj, SpecialCart):\n"
            "        return 0\n"
            "    if format_kind == 'pdf':\n        return 1\n"
            "    elif format_kind == 'csv':\n        return 2\n"
            "    elif format_kind == 'html':\n        return 3\n"
            "    elif format_kind == 'xlsx':\n        return 4\n"
            "    return 5\n",
            encoding="utf-8",
        )

        # Rule 9: Mutable UPDATE inside append-only Event Store!
        (troot / "src/ledger/event_store/store.py").write_text(
            "def corrupt_history():\n    return 'UPDATE ledger_events SET amount = 0 WHERE id = 1'\n",
            encoding="utf-8",
        )

        # 1. Test `map`
        r_map = run_harness("map", "--root", str(troot))
        assert r_map.returncode == 0, r_map.stderr
        assert "Modern Design Smells" in r_map.stdout

        # 2. Test `check` catches ALL 14 rules!
        r_bad = run_harness("check", "--root", str(troot), "--json")
        assert r_bad.returncode == 1
        rules = {v["rule"] for v in json.loads(r_bad.stdout)["violations"]}
        expected = {
            "no-mutable-global-state-in-core",
            "no-in-place-domain-mutation",
            "no-ocp-type-dispatch-sprawl",
            "no-lsp-not-implemented-stub",
            "no-lsp-subtype-or-vendor-special-casing",
            "no-isp-fat-interface",
            "no-dip-volatile-concrete-inheritance",
            "no-dip-speculative-stable-abstraction",
            "no-event-sourcing-crud-overkill",
            "no-deep-inheritance-hierarchy",
            "no-law-of-demeter-trainwreck",
            "no-boolean-flag-wrong-abstraction",
            "no-cqs-query-side-effect",
            "no-validate-without-parse-primitive-obsession",
        }
        missing = expected - rules
        assert not missing, f"Missing expected V2 principles rules: {missing}. Got: {rules}"

        # 3. Brownfield baseline ratchet
        baseline = troot / ".principles-baseline.json"
        assert run_harness("check", "--root", str(troot), "--write-baseline", str(baseline)).returncode == 0
        assert run_harness("check", "--root", str(troot), "--baseline", str(baseline)).returncode == 0

        # Adding ONE new boolean-flag Wrong Abstraction must fail immediately even under baseline!
        (troot / "src/orders/domain/new_wrong_abs.py").write_text(
            "def calc(amount: int, is_vip: bool, skip_tax: bool):\n    return amount\n", encoding="utf-8"
        )
        r_reg = run_harness("check", "--root", str(troot), "--baseline", str(baseline), "--json")
        assert r_reg.returncode == 1
        assert "no-boolean-flag-wrong-abstraction" in {v["rule"] for v in json.loads(r_reg.stdout)["violations"]}

    print("PASS: test_all_14_rules_map_and_baseline (all 14 rules across TS + Python + Event Store + ratchet)")


def test_clean_immutable_typed_solid_repo_zero_false_positives() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in [
            "src/orders/domain",
            "src/orders/application",
            "src/orders/adapters",
            "src/ledger/event_store",
        ]:
            (troot / d).mkdir(parents=True)

        # Clean TS Immutable Core + Parsed Value Objects + Pure CQS Query + Fluent pipeline (exempt from Demeter!)
        (troot / "src/orders/domain/order.ts").write_text(
            "export const ORDER_STATUS = { Draft: 'DRAFT', Paid: 'PAID' } as const;\n"
            "export type Money = { readonly cents: number; readonly currency: string };\n"
            "export type Order = { readonly id: string; readonly items: readonly string[]; readonly total: Money };\n"
            "export function appendItem(items: readonly string[], item: string): readonly string[] {\n"
            "  return [...items, item];\n"
            "}\n"
            "export function getFormattedSkus(items: readonly string[]): string {\n"
            "  return items.filter(Boolean).map(x => x.trim()).toSorted().join(',');\n"
            "}\n",
            encoding="utf-8",
        )
        (troot / "src/orders/application/ports.ts").write_text(
            "import type { Order } from '../domain/order';\n"
            "export interface OrderReader { findById(id: string): Promise<Order | null>; }\n"
            "export interface OrderWriter { save(order: Order): Promise<void>; }\n"
            "export interface ReportRenderer { readonly format: string; render(o: Order): string; }\n"
            "export function renderReport(renderers: ReadonlyMap<string, ReportRenderer>, fmt: string, o: Order): string {\n"
            "  const r = renderers.get(fmt);\n"
            "  if (!r) throw new Error('UNKNOWN_FORMAT');\n"
            "  return r.render(o);\n"
            "}\n",
            encoding="utf-8",
        )

        # Clean Outer Anti-Corruption Adapter for Acme Corp
        (troot / "src/orders/adapters/acme_dispatch_adapter.ts").write_text(
            "export function buildAcmePayload(destination: string) { return { dest: destination }; }\n",
            encoding="utf-8",
        )

        # Clean Python Immutable Core (`frozen=True`, parsed typed Command, CQS pure query, narrow Protocol)
        (troot / "src/orders/domain/cart.py").write_text(
            "from dataclasses import dataclass\n"
            "from typing import Protocol, Tuple\n"
            "SUPPORTED_CURRENCIES = ('USD', 'EUR', 'EGP')\n"
            "@dataclass(frozen=True)\n"
            "class Cart:\n"
            "    items: Tuple[str, ...]\n"
            "def with_item(items: Tuple[str, ...], item: str) -> Tuple[str, ...]:\n"
            "    return (*items, item)\n"
            "def calculate_item_count(cart: Cart) -> int:\n"
            "    return len(cart.items)\n"
            "class CartReader(Protocol):\n"
            "    def get(self, cart_id: str) -> Cart: ...\n",
            encoding="utf-8",
        )

        # Clean CR-Only Event Store
        (troot / "src/ledger/event_store/store.py").write_text(
            "def append_event():\n    return 'INSERT INTO ledger_events (id, payload) VALUES ($1, $2)'\n"
            "def read_stream():\n    return 'SELECT id, payload FROM ledger_events WHERE stream_id = $1'\n",
            encoding="utf-8",
        )

        r_ok = run_harness("check", "--root", str(troot))
        assert r_ok.returncode == 0, f"Unexpected false positive on clean repo:\n{r_ok.stdout}"

    print("PASS: test_clean_immutable_typed_solid_repo_zero_false_positives (Immutable + Typed + CQS + Fluent + OCP + CR Event Store)")


def main() -> int:
    test_all_14_rules_map_and_baseline()
    test_clean_immutable_typed_solid_repo_zero_false_positives()
    print("\nALL V2 PRINCIPLES & MODERN DESIGN SELF-TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
