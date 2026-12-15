#!/usr/bin/env python3
"""
Exhaustive executable self-test suite for `scripts/boundaries_harness.py` (V2 - Part 5 of 6):
  1. All 14 deterministic `check` rules across TypeScript, Python & Go
     (10 Boundary/Anti-Distributed-Monolith rules + 4 Balanced-Coupling/Anti-Toxic-Decoupling rules)
  2. `map`, `coupling-audit` (Static + Hidden Dynamic Coupling) & `inflection-audit`
  3. Brownfield `--write-baseline` / `--baseline` ratcheting
  4. Zero false positives on BOTH a clean Modular Monolith AND a clean Monorepo Multi-Service repo
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS = SKILL_ROOT / "scripts" / "boundaries_harness.py"


def run_harness(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HARNESS), *args], capture_output=True, text=True)


def test_all_14_rules_coupling_audit_inflection_and_baseline() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in [
            "services/orders/domain",
            "services/orders/db",
            "services/orders/http",
            "services/billing/src",
            "services/prefs",
            "packages/shared-models",
            "src/pricing",
            "src/checkout",
            "src/notifications",
        ]:
            (troot / d).mkdir(parents=True)

        # Shared mutable models library (Rule 4)
        (troot / "packages/shared-models/order.ts").write_text("export class OrderEntity {}\n", encoding="utf-8")

        # Partial Boundary Backchannels (Rule 2a & 2b) + Shallow Pass-Through Boundary (Rule 14)
        (troot / "src/pricing/PricingFacade.ts").write_text("export const price = () => 10;\n", encoding="utf-8")
        (troot / "src/pricing/internal_tax.ts").write_text("export const calcTax = () => 2;\n", encoding="utf-8")
        (troot / "src/pricing/ShallowTaxBoundary.ts").write_text(
            "import { calcTax } from './internal_tax';\nexport const runTax = () => calcTax();\n",
            encoding="utf-8",
        )
        (troot / "src/checkout/CheckoutClient.ts").write_text(
            "import { calcTax } from '../pricing/internal_tax';\n"
            "export const run = (eventBus: any) => {\n"
            "  eventBus.emit('ORDER_PAID_EVENT', { amount: calcTax() });\n"
            "  return 'CUSTOM_STATUS_READY';\n"
            "};\n",
            encoding="utf-8",
        )
        (troot / "src/pricing/PromoStrategyImpl.ts").write_text(
            "import { run } from '../checkout/CheckoutClient';\nexport const apply = (b: any) => run(b);\n",
            encoding="utf-8",
        )

        # Decoupling Theater (Rule 11) + Event Pinball Chaining (Rule 12) + Hidden Connascence of Meaning (Rule 13)
        (troot / "src/notifications/listener.ts").write_text(
            "export function wire(eventBus: any) {\n"
            "  const st = 'CUSTOM_STATUS_READY';\n"
            "  eventBus.on('ORDER_PAID_EVENT', (ev: any) => {\n"
            "    eventBus.emit('SEND_RECEIPT_EMAIL', { ev, st });\n"
            "  });\n"
            "}\n",
            encoding="utf-8",
        )

        # Service 1: `orders` (Rules 1, 3b, 4a, 5, 6, 7, 8)
        (troot / "services/orders/domain/order.ts").write_text(
            "export function processOrder() {\n  const w = new Worker('./bg.js');\n  return w;\n}\n",
            encoding="utf-8",
        )
        (troot / "services/orders/db/schema.ts").write_text("export const Q = 'SELECT id FROM orders_tbl';\n", encoding="utf-8")
        (troot / "services/orders/http/client.ts").write_text(
            "import { OrderEntity } from '../../../packages/shared-models/order';\n"
            "export async function syncBilling(ids: string[]) {\n"
            "  for (const id of ids) {\n"
            "    await fetch('http://billing-service:8080/charge/' + id);\n"
            "  }\n"
            "  return OrderEntity;\n"
            "}\n",
            encoding="utf-8",
        )

        # Service 2: `billing` (Rules 1, 3a, 3b, 4b, 5, 6, 7, 9 Kitty Problem)
        (troot / "services/billing/src/main_handler.ts").write_text(
            "import { Q } from '../../orders/db/schema';\n"
            "import { processOrder } from '../../orders/domain/order';\n"
            "export const Q2 = 'UPDATE orders_tbl SET paid = 1';\n"
            "export const h = () => [Q, processOrder];\n",
            encoding="utf-8",
        )
        (troot / "services/billing/src/poller.py").write_text(
            "import requests\n"
            "def sync_orders(ids):\n"
            "    for oid in ids:\n"
            "        requests.post('http://orders-service:8080/ack/' + oid)\n",
            encoding="utf-8",
        )
        (troot / "services/billing/src/helper1.ts").write_text("export const a = 1;\n", encoding="utf-8")
        (troot / "services/billing/src/helper2.ts").write_text("export const b = 2;\n", encoding="utf-8")
        (troot / "services/billing/src/helper3.ts").write_text("export const c = 3;\n", encoding="utf-8")

        # Service 3: `prefs` (1-file nano-service -> Rule 10)
        (troot / "services/prefs/handler.ts").write_text("export const getTheme = () => 'dark';\n", encoding="utf-8")

        # 1. Test `map`
        r_map = run_harness("map", "--root", str(troot))
        assert r_map.returncode == 0, r_map.stderr
        assert "HIGH (" in r_map.stdout
        assert "ORDER_PAID_EVENT" in r_map.stdout

        # 2. Test `coupling-audit`
        r_ca = run_harness("coupling-audit", "--root", str(troot), "--json")
        assert r_ca.returncode == 0, r_ca.stderr
        ca_kinds = {f["kind"] for f in json.loads(r_ca.stdout)["findings"]}
        assert "DYNAMIC_IDENTITY (Shared DB Table)" in ca_kinds
        assert "DYNAMIC_MEANING_AND_EXECUTION (Untyped Bus/Mediator)" in ca_kinds
        assert "HIDDEN_MEANING (Magic String Across Units)" in ca_kinds

        # 3. Test `inflection-audit`
        r_inf = run_harness("inflection-audit", "--root", str(troot), "--json")
        assert r_inf.returncode == 0
        verdicts = {r["subject"]: r["verdict"] for r in json.loads(r_inf.stdout)["recommendations"]}
        assert verdicts["prefs"] == "SLIDE_DOWN_MERGE_TO_MONOLITH"
        assert verdicts["orders"] == "DISTRIBUTED_MONOLITH_DECOUPLE_OR_MERGE"

        # 4. Test `check` catches ALL 14 rules!
        r_bad = run_harness("check", "--root", str(troot), "--json")
        assert r_bad.returncode == 1
        rules = {v["rule"] for v in json.loads(r_bad.stdout)["violations"]}
        expected = {
            "no-hardcoded-service-uri",
            "no-partial-boundary-backchannel",
            "no-shared-database-across-services",
            "no-shared-domain-model-across-services",
            "no-chatty-network-call-in-loop",
            "no-unbounded-sync-service-call",
            "no-sync-service-cycle",
            "no-threads-as-architectural-boundary",
            "no-service-without-internal-clean-boundaries",
            "no-premature-nano-service-sprawl",
            "no-decoupling-theater-untyped-bus",
            "no-event-chaining-pinball",
            "no-hidden-connascence-of-meaning",
            "no-over-indirection-shallow-boundary",
        }
        missing = expected - rules
        assert not missing, f"Missing expected V2 boundary rules: {missing}. Got: {rules}"

        # 5. Brownfield baseline ratchet
        baseline = troot / ".boundaries-baseline.json"
        assert run_harness("check", "--root", str(troot), "--write-baseline", str(baseline)).returncode == 0
        assert run_harness("check", "--root", str(troot), "--baseline", str(baseline)).returncode == 0

        # Adding ONE new unbounded Go http.Get call must fail immediately even under baseline!
        (troot / "src/checkout/new_client.go").write_text(
            'package checkout\nimport "net/http"\nfunc call(u string) { http.Get(u) }\n',
            encoding="utf-8",
        )
        r_reg = run_harness("check", "--root", str(troot), "--baseline", str(baseline), "--json")
        assert r_reg.returncode == 1
        assert "no-unbounded-sync-service-call" in {v["rule"] for v in json.loads(r_reg.stdout)["violations"]}

    print("PASS: test_all_14_rules_coupling_audit_inflection_and_baseline (TS + Python + Go + Connascence + ratchet)")


def test_clean_monolith_and_clean_monorepo_services_zero_false_positives() -> None:
    # A) Clean Modular Monolith with intentional high-cohesion direct typed calls (NO event-bus theater!)
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in ["src/pricing", "src/checkout/domain", "src/shared/enums", "src/main"]:
            (troot / d).mkdir(parents=True)

        (troot / "src/shared/enums/status_enum.ts").write_text(
            "export const OrderStatus = { Paid: 'ORDER_PAID' } as const;\n", encoding="utf-8"
        )
        (troot / "src/pricing/PricingFacade.ts").write_text(
            "import { calcTax } from './internal_tax';\n"
            "export function computeTotal(cents: number): number {\n"
            "  if (cents < 0) throw new Error('negative');\n"
            "  return cents + calcTax(cents);\n"
            "}\n",
            encoding="utf-8",
        )
        (troot / "src/pricing/internal_tax.ts").write_text("export const calcTax = (n: number) => Math.round(n * 0.1);\n", encoding="utf-8")
        (troot / "src/checkout/domain/checkout.ts").write_text(
            "import { computeTotal } from '../../pricing/PricingFacade';\n"
            "import { OrderStatus } from '../../shared/enums/status_enum';\n"
            "export const finish = (n: number) => ({ total: computeTotal(n), status: OrderStatus.Paid });\n",
            encoding="utf-8",
        )
        r_ok = run_harness("check", "--root", str(troot))
        assert r_ok.returncode == 0, f"False positive on clean monolith:\n{r_ok.stdout}"
        r_ca = run_harness("coupling-audit", "--root", str(troot), "--json")
        assert json.loads(r_ca.stdout)["finding_count"] == 0
        r_inf = run_harness("inflection-audit", "--root", str(troot), "--json")
        assert json.loads(r_inf.stdout)["recommendations"][0]["verdict"] == "STAY_MODULAR_MONOLITH"

    # B) Clean Monorepo Multi-Service repo (private DBs, internal Clean layers, injected URLs, batched HTTP with timeout)
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in [
            "services/orders/domain",
            "services/orders/application",
            "services/orders/adapters/db",
            "services/orders/adapters/http",
            "services/orders/config",
            "services/transcoder/domain",
            "services/transcoder/application",
            "services/transcoder/adapters/db",
            "services/transcoder/adapters/http",
            "services/transcoder/main",
        ]:
            (troot / d).mkdir(parents=True)

        (troot / "services/orders/domain/order.ts").write_text("export type Order = { id: string };\n", encoding="utf-8")
        (troot / "services/orders/application/submit.ts").write_text("export const submit = () => true;\n", encoding="utf-8")
        (troot / "services/orders/adapters/db/repo.ts").write_text("export const Q = 'SELECT id FROM orders_table';\n", encoding="utf-8")
        (troot / "services/orders/config/env.ts").write_text("export const TRANSCODER_URL = 'http://transcoder-svc:8080';\n", encoding="utf-8")
        (troot / "services/orders/adapters/http/transcoder_client.ts").write_text(
            "export async function submitBatch(baseUrl: string, ids: string[]) {\n"
            "  return fetch(`${baseUrl}/jobs/batch`, { method: 'POST', body: JSON.stringify(ids), signal: AbortSignal.timeout(5000) });\n"
            "}\n",
            encoding="utf-8",
        )

        (troot / "services/transcoder/domain/job.py").write_text("class TranscodeJob: pass\n", encoding="utf-8")
        (troot / "services/transcoder/application/run.py").write_text("def run_job(): return True\n", encoding="utf-8")
        (troot / "services/transcoder/adapters/db/repo.py").write_text("Q = 'SELECT id FROM transcode_jobs'\n", encoding="utf-8")
        (troot / "services/transcoder/adapters/http/webhook.py").write_text(
            "import requests\ndef notify(url: str):\n    return requests.post(url, json={'ok': True}, timeout=5.0)\n",
            encoding="utf-8",
        )
        (troot / "services/transcoder/main/app.py").write_text("BASE = 'http://localhost:8090'\n", encoding="utf-8")

        r_ok2 = run_harness("check", "--root", str(troot))
        assert r_ok2.returncode == 0, f"False positive on clean multi-service repo:\n{r_ok2.stdout}"
        r_inf2 = run_harness("inflection-audit", "--root", str(troot), "--json")
        verdicts = {r["subject"]: r["verdict"] for r in json.loads(r_inf2.stdout)["recommendations"]}
        assert verdicts["orders"] == "HEALTHY_BOUNDED_SERVICE"
        assert verdicts["transcoder"] == "HEALTHY_BOUNDED_SERVICE"

    print("PASS: test_clean_monolith_and_clean_monorepo_services_zero_false_positives")


def main() -> int:
    test_all_14_rules_coupling_audit_inflection_and_baseline()
    test_clean_monolith_and_clean_monorepo_services_zero_false_positives()
    print("\nALL V2 BOUNDARIES & BALANCED-COUPLING SELF-TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
