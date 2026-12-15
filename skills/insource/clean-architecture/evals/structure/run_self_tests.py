#!/usr/bin/env python3
"""
Exhaustive executable self-test suite for `scripts/structure_harness.py` (V2):
  1. All 12 deterministic `check` rules (Ch. 13 CRP, Ch. 14 ADP/SDP/SAP, Ch. 17 Plugin, Ch. 21 Screaming, Ch. 34 Encapsulation/Peripherique)
  2. Exact Robert C. Martin Part IV `metrics` math (Ca, Ce, I, Na/Nc, A, D, Zones, Non-Volatile Leaf exemption, SDP Edge Audit)
  3. `map` Screaming Score, Dowalil Visibility, Component Graph & Single-Consumer Shared warning
  4. Brownfield `--write-baseline` / `--baseline` ratcheting
  5. Zero false positives on a clean Screaming Package-by-Component + Plugin repo (with healthy Main Sequence D & non-volatile shared/kernel)
  6. Python AST check (wildcard import, deep import, leaky api.py, Zone of Uselessness Protocol orphan)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS = SKILL_ROOT / "scripts" / "structure_harness.py"


def run_harness(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HARNESS), *args], capture_output=True, text=True)


def test_all_12_rules_metrics_map_and_baseline() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in [
            "src/controllers",
            "src/utils",
            "src/shared/kernel",
            "src/orders/domain",
            "src/orders/application",
            "src/orders/adapters/db",
            "src/billing/application",
            "src/inventory/domain",
            "src/inventory/application",
            "src/inventory/adapters/db",
            "src/delivery/http",
            "src/plugins/slack",
            "src/dead_contracts",
            "src/rigid_hub",
            "src/consumer_a",
            "src/consumer_b",
            "src/stable_core",
            "src/volatile_promo",
            "src/helper_x",
            "src/helper_y",
        ]:
            (troot / d).mkdir(parents=True)

        # Rule 1: Tech bucket (`src/controllers`)
        (troot / "src/controllers/legacy.ts").write_text("export const x = 1;\n", encoding="utf-8")

        # Rule 2: Dumping ground (`src/utils`)
        (troot / "src/utils/helpers.ts").write_text("export const h = () => 1;\n", encoding="utf-8")

        # Single-consumer shared file (`map` warning)
        (troot / "src/shared/kernel/only_one.ts").write_text("export type Lonely = string;\n", encoding="utf-8")

        # Plugin target
        (troot / "src/plugins/slack/notifier.ts").write_text("export const sendSlack = () => {};\n", encoding="utf-8")

        # Orders: Rule 4 (`export *`), Rule 5 (self-facade import), Rule 7 (plugin leak), Rule 8a (leaky facade), Rule 9 (cycle with billing)
        (troot / "src/orders/adapters/db/postgres-order-repo.ts").write_text("export class PostgresOrderRepo {}\n", encoding="utf-8")
        (troot / "src/orders/public.ts").write_text(
            "export * from './domain/order';\n"
            "export { PostgresOrderRepo } from './adapters/db/postgres-order-repo';\n",
            encoding="utf-8",
        )
        (troot / "src/orders/domain/order.ts").write_text(
            "import type { Lonely } from '../../shared/kernel/only_one';\n"
            "export type Order = { id: Lonely };\n",
            encoding="utf-8",
        )
        (troot / "src/orders/application/place-order.ts").write_text(
            "import { Order } from '../public';\n"
            "import { sendSlack } from '../../plugins/slack/notifier';\n"
            "import { charge } from '../../billing/public';\n"
            "export const place = (o: Order) => { sendSlack(); return charge(o); };\n",
            encoding="utf-8",
        )

        # Billing: Rule 3 (deep cross-component import) + Rule 9 (cycle with orders)
        (troot / "src/billing/public.ts").write_text("export { charge } from './application/charge';\n", encoding="utf-8")
        (troot / "src/billing/application/charge.ts").write_text(
            "import { PostgresOrderRepo } from '../../orders/adapters/db/postgres-order-repo';\n"
            "export const charge = (_o: unknown) => new PostgresOrderRepo();\n",
            encoding="utf-8",
        )

        # Rule 6: Peripherique Anti-Pattern (delivery/http -> orders/adapters/db)
        (troot / "src/delivery/http/orders-route.ts").write_text(
            "import { PostgresOrderRepo } from '../../orders/adapters/db/postgres-order-repo';\n"
            "export const GET = () => new PostgresOrderRepo();\n",
            encoding="utf-8",
        )

        # Rule 8b: Unencapsulated component `inventory` (>=4 files, NO facade, 100% exported)
        (troot / "src/inventory/domain/sku.ts").write_text("export type Sku = string;\n", encoding="utf-8")
        (troot / "src/inventory/domain/stock.ts").write_text("export class Stock {}\n", encoding="utf-8")
        (troot / "src/inventory/application/reserve.ts").write_text("export function reserve() {}\n", encoding="utf-8")
        (troot / "src/inventory/adapters/db/stock-repo.ts").write_text("export class StockRepo {}\n", encoding="utf-8")

        # Rule 11 (SAP Zone of Uselessness): `dead_contracts` has 3 unused interfaces, 0 external dependents (A=1.0, I=1.0, D=1.0!)
        (troot / "src/dead_contracts/public.ts").write_text(
            "export interface IUnusedStrategyA { run(): void; }\n"
            "export interface IUnusedStrategyB { run(): void; }\n"
            "export abstract class AbstractNothing { abstract go(): void; }\n",
            encoding="utf-8",
        )

        # Rule 12 (SAP Volatile Zone of Pain): `rigid_hub` has 2 concrete classes, 0 interfaces, Ca=3, Ce=0 -> I=0.0, A=0.0, D=1.0!
        (troot / "src/rigid_hub/public.ts").write_text(
            "export class ConcreteHubA { run() { return 1; } }\n"
            "export class ConcreteHubB { run() { return 2; } }\n",
            encoding="utf-8",
        )
        (troot / "src/consumer_a/public.ts").write_text(
            "import { ConcreteHubA } from '../rigid_hub/public';\n"
            "import { stableFn } from '../stable_core/public';\n"
            "export const a = () => [new ConcreteHubA(), stableFn()];\n",
            encoding="utf-8",
        )
        (troot / "src/consumer_b/public.ts").write_text(
            "import { ConcreteHubB } from '../rigid_hub/public';\n"
            "import { stableFn } from '../stable_core/public';\n"
            "export const b = () => [new ConcreteHubB(), stableFn()];\n",
            encoding="utf-8",
        )

        # Rule 10 (SDP Instability Inversion):
        # `stable_core` has Ca=3 (consumer_a, consumer_b, delivery/http/orders-route? let's add a 3rd caller or use consumer_a+consumer_b+helper_x)
        # Wait: let's make `stable_core` have Ca=2, Ce=1 -> I = 1/3 = 0.333
        # And `volatile_promo` have Ca=1 (stable_core), Ce=2 (helper_x, helper_y -> 2 files inside volatile_promo) -> I = 2/3 = 0.667
        # So I(volatile_promo) - I(stable_core) = 0.334 > 0.15 -> SDP VIOLATION!
        (troot / "src/helper_x/public.ts").write_text("export interface HX { id: string; }\n", encoding="utf-8")
        (troot / "src/helper_y/public.ts").write_text("export interface HY { id: string; }\n", encoding="utf-8")
        (troot / "src/volatile_promo/a.ts").write_text(
            "import type { HX } from '../helper_x/public';\nexport const pA = (x: HX) => x;\n", encoding="utf-8"
        )
        (troot / "src/volatile_promo/b.ts").write_text(
            "import type { HY } from '../helper_y/public';\nexport const pB = (y: HY) => y;\n", encoding="utf-8"
        )
        (troot / "src/volatile_promo/public.ts").write_text(
            "export { pA } from './a';\nexport { pB } from './b';\n", encoding="utf-8"
        )
        (troot / "src/stable_core/public.ts").write_text(
            "import { pA } from '../volatile_promo/public';\n"
            "export interface CorePort { ok(): boolean; }\n"
            "export const stableFn = () => pA({ id: '1' });\n",
            encoding="utf-8",
        )

        # 1. Test `map`
        r_map = run_harness("map", "--root", str(troot))
        assert r_map.returncode == 0, r_map.stderr
        assert "Screaming Score:" in r_map.stdout
        assert "Single-Consumer Shared" in r_map.stdout

        # 2. Test `metrics` math explicitly
        r_met = run_harness("metrics", "--root", str(troot), "--json")
        assert r_met.returncode == 0, r_met.stderr
        m_rep = json.loads(r_met.stdout)
        by_name = {c["name"]: c for c in m_rep["components"]}
        assert by_name["dead_contracts"]["zone"] == "Zone of Uselessness"
        assert by_name["dead_contracts"]["abstractness"] == 1.0
        assert by_name["dead_contracts"]["instability"] == 1.0
        assert by_name["rigid_hub"]["zone"] == "Zone of Pain"
        assert by_name["rigid_hub"]["instability"] == 0.0
        assert by_name["rigid_hub"]["abstractness"] == 0.0
        assert any(e["from"] == "stable_core" and e["to"] == "volatile_promo" for e in m_rep["sdp_inversions"])

        # 3. Test `check` catches ALL 12 rules!
        r_bad = run_harness("check", "--root", str(troot), "--json")
        assert r_bad.returncode == 1
        rules = {v["rule"] for v in json.loads(r_bad.stdout)["violations"]}
        expected = {
            "no-tech-bucket-screaming-violation",
            "no-rogue-dumping-ground",
            "no-deep-cross-component-import",
            "no-wildcard-barrel-reexport",
            "no-intra-component-barrel-import",
            "no-peripherique-bypass",
            "no-plugin-inversion-leak",
            "no-over-exported-component-surface",
            "no-cross-component-cycles",
            "no-sdp-instability-inversion",
            "no-zone-of-uselessness",
            "no-volatile-zone-of-pain",
        }
        missing = expected - rules
        assert not missing, f"Missing expected V2 structure rules: {missing}. Got: {rules}"

        # 4. Brownfield baseline ratcheting
        baseline = troot / ".structure-baseline.json"
        assert run_harness("check", "--root", str(troot), "--write-baseline", str(baseline)).returncode == 0
        assert run_harness("check", "--root", str(troot), "--baseline", str(baseline)).returncode == 0

        (troot / "src/inventory/new_barrel.ts").write_text("export * from './domain/sku';\n", encoding="utf-8")
        r_reg = run_harness("check", "--root", str(troot), "--baseline", str(baseline), "--json")
        assert r_reg.returncode == 1
        assert json.loads(r_reg.stdout)["violation_count"] == 1

    print("PASS: test_all_12_rules_metrics_map_and_baseline (all 12 rules + Part IV I/A/D math + SDP + ratchet)")


def test_clean_repo_healthy_main_sequence_zero_false_positives() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in [
            "src/shared/kernel",
            "src/orders/domain",
            "src/orders/application",
            "src/orders/adapters/db",
            "src/billing/domain",
            "src/billing/application",
            "src/plugins/slack",
            "src/delivery/http",
            "src/main",
        ]:
            (troot / d).mkdir(parents=True)

        # Non-volatile leaf kernel (concrete value helper + Money type, used by 2+ components -> safe at (0,0)!)
        (troot / "src/shared/kernel/money.ts").write_text(
            "export class Money { constructor(readonly cents: number) {} }\n"
            "export function addMoney(a: Money, b: Money) { return new Money(a.cents + b.cents); }\n",
            encoding="utf-8",
        )

        # Clean orders component: stable (depended on by billing, delivery, slack, main) AND abstract (exports interfaces & types -> Main Sequence!)
        (troot / "src/orders/domain/order.ts").write_text(
            "import { Money } from '../../shared/kernel/money';\n"
            "export type Order = { readonly id: string; readonly total: Money };\n",
            encoding="utf-8",
        )
        (troot / "src/orders/application/place-order.ts").write_text(
            "import type { Order } from '../domain/order';\n"
            "export interface NotificationPlugin { send(msg: string): void; }\n"
            "export interface OrderRepository { save(o: Order): Promise<void>; }\n"
            "export const placeOrder = (o: Order) => o;\n",
            encoding="utf-8",
        )
        (troot / "src/orders/adapters/db/order-repo.ts").write_text(
            "import type { Order } from '../../domain/order';\n"
            "import type { OrderRepository } from '../../application/place-order';\n"
            "export class PostgresOrderRepo implements OrderRepository { async save(_o: Order) {} }\n",
            encoding="utf-8",
        )
        (troot / "src/orders/public.ts").write_text(
            "export { placeOrder } from './application/place-order';\n"
            "export type { NotificationPlugin } from './application/place-order';\n"
            "export type { Order } from './domain/order';\n",
            encoding="utf-8",
        )

        # Clean billing component: unstable (I=1.0, concrete use case -> near (1,0) on Main Sequence!)
        (troot / "src/billing/domain/invoice.ts").write_text(
            "import { Money } from '../../shared/kernel/money';\n"
            "export class Invoice { constructor(readonly amount: Money) {} }\n",
            encoding="utf-8",
        )
        (troot / "src/billing/application/bill-order.ts").write_text(
            "import type { Order } from '../../orders/public';\n"
            "import { Invoice } from '../domain/invoice';\n"
            "export const billOrder = (o: Order): Invoice => new Invoice(o.total);\n",
            encoding="utf-8",
        )
        (troot / "src/billing/public.ts").write_text(
            "export { billOrder } from './application/bill-order';\n", encoding="utf-8"
        )

        # Clean plugin: depends strictly inward on orders/public
        (troot / "src/plugins/slack/slack-plugin.ts").write_text(
            "import type { NotificationPlugin } from '../../orders/public';\n"
            "export class SlackPlugin implements NotificationPlugin { send(_m: string) {} }\n",
            encoding="utf-8",
        )

        # Clean delivery shell: depends ONLY on orders/public
        (troot / "src/delivery/http/orders-route.ts").write_text(
            "import { placeOrder } from '../../orders/public';\n"
            "export const POST = placeOrder;\n",
            encoding="utf-8",
        )

        # Main Composition Root
        (troot / "src/main/app.ts").write_text(
            "import { PostgresOrderRepo } from '../orders/adapters/db/order-repo';\n"
            "import { SlackPlugin } from '../plugins/slack/slack-plugin';\n"
            "export const boot = () => ({ repo: new PostgresOrderRepo(), slack: new SlackPlugin() });\n",
            encoding="utf-8",
        )

        r_ok = run_harness("check", "--root", str(troot))
        assert r_ok.returncode == 0, f"Unexpected false positive on clean repo:\n{r_ok.stdout}"

        r_map = run_harness("map", "--root", str(troot))
        assert r_map.returncode == 0
        assert "Screaming Score: 100%" in r_map.stdout
        assert "Single-Consumer Shared" not in r_map.stdout

        r_met = run_harness("metrics", "--root", str(troot), "--json")
        m_rep = json.loads(r_met.stdout)
        by_name = {c["name"]: c for c in m_rep["components"]}
        assert by_name["shared"]["zone"] == "Non-Volatile Leaf (safe)"
        assert len(m_rep["sdp_inversions"]) == 0

    print("PASS: test_clean_repo_healthy_main_sequence_zero_false_positives (100% Screaming + Non-Volatile Leaf safe + 0 SDP inversions)")


def test_python_part_iv_and_encapsulation() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        (troot / "src/orders/adapters/db").mkdir(parents=True)
        (troot / "src/billing/application").mkdir(parents=True)
        (troot / "src/orphan_protocols").mkdir(parents=True)

        (troot / "src/orders/api.py").write_text("from .adapters.db.repo import *\n", encoding="utf-8")
        (troot / "src/orders/adapters/db/repo.py").write_text("class OrderRepo: pass\n", encoding="utf-8")
        (troot / "src/billing/application/service.py").write_text(
            "from src.orders.adapters.db.repo import OrderRepo\n", encoding="utf-8"
        )
        # Python Zone of Uselessness: 2 Protocol classes with 0 external dependents!
        (troot / "src/orphan_protocols/api.py").write_text(
            "from typing import Protocol\n"
            "class UnusedPortA(Protocol):\n"
            "    def run(self) -> None: ...\n"
            "class UnusedPortB(Protocol):\n"
            "    def stop(self) -> None: ...\n",
            encoding="utf-8",
        )

        r_bad = run_harness("check", "--root", str(troot), "--json")
        assert r_bad.returncode == 1
        rules = {v["rule"] for v in json.loads(r_bad.stdout)["violations"]}
        assert "no-wildcard-barrel-reexport" in rules
        assert "no-deep-cross-component-import" in rules
        assert "no-over-exported-component-surface" in rules
        assert "no-zone-of-uselessness" in rules

    print("PASS: test_python_part_iv_and_encapsulation (Python Protocol Zone of Uselessness + wildcard + deep import)")


def main() -> int:
    test_all_12_rules_metrics_map_and_baseline()
    test_clean_repo_healthy_main_sequence_zero_false_positives()
    test_python_part_iv_and_encapsulation()
    print("\nALL V2 STRUCTURE & COMPONENT METRICS SELF-TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
