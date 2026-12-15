#!/usr/bin/env python3
"""
Exhaustive executable self-test suite for `scripts/details_harness.py` (V2 - Part 4 of 6):
  1. All 16 deterministic `check` rules across TypeScript, Python, and C/C++ (10 Detail-Isolation + 6 NASA Power of 10 / TigerStyle / Spike Hygiene)
  2. `map` (vendor blast radius, Tier-B C/C++ detection, lingering `spikes/` warning, Main roots, env/#ifdef count)
  3. `marriage-audit` (`ACCIDENTAL_MARRIAGE` vs. `DATED_CLEAN` vs. `DELIBERATE_MARRIAGE_ADR`)
  4. Brownfield `--write-baseline` / `--baseline` ratcheting
  5. Zero false positives on a cleanly sealed, bounded repo (bounded loops, bounded recursion guard, Pure DI, HAL/PAL, PocketBase in 1 adapter, Deliberate Marriage ADR)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS = SKILL_ROOT / "scripts" / "details_harness.py"


def run_harness(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HARNESS), *args], capture_output=True, text=True)


def test_all_16_rules_marriage_audit_map_and_baseline() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in [
            "src/orders/domain",
            "src/orders/application",
            "src/orders/adapters/db",
            "src/software",
            "src/main",
            "spikes/pb-experiment",
        ]:
            (troot / d).mkdir(parents=True)

        # Lingering throwaway spike (triggers `map` warning; importing it from prod triggers Rule 16!)
        (troot / "spikes/pb-experiment/try_pb.ts").write_text(
            "import PocketBase from 'pocketbase';\nexport const tryIt = () => new PocketBase('http://127.0.0.1:8090');\n",
            encoding="utf-8",
        )

        # Main file (imported illegally from Core -> Rule 10)
        (troot / "src/main/app.ts").write_text("export const dbPool = {};\n", encoding="utf-8")

        # TypeScript Core hitting Rules 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16!
        big_body = "\n".join(f"  const v{i} = {i};" for i in range(75))
        (troot / "src/orders/domain/order.ts").write_text(
            "import { PrismaClient } from '@prisma/client';\n"
            "import { cookies } from 'next/headers';\n"
            "import { Container } from 'inversify';\n"
            "import OpenAI from 'openai';\n"
            "import { dbPool } from '../../main/app';\n"
            "import { tryIt } from '../../../spikes/pb-experiment/try_pb';\n"
            "// @ts-ignore\n"
            "@Entity()\n"
            "export class Order {\n"
            "  run() {\n"
            "    const q = 'SELECT id FROM orders';\n"
            "    cookies();\n"
            "    const svc = container.resolve('x');\n"
            "    const s = new Stripe(process.env.STRIPE_KEY!);\n"
            "    try { eval('1+1'); } catch (e) {}\n"
            "    while (true) { break; }\n"
            "    return [q, svc, s, dbPool, PrismaClient, Container, OpenAI, tryIt];\n"
            "  }\n"
            "}\n"
            "export function walkTree(n: number): number {\n"
            "  if (n <= 0) return 0;\n"
            "  return walkTree(n - 1);\n"
            "}\n"
            "export function giantPolicy() {\n"
            + big_body + "\n"
            "  return v0;\n"
            "}\n",
            encoding="utf-8",
        )

        # Python Core hitting unbounded recursion, while True, eval, except:pass, bare # type: ignore, ORM base, Depends, os.environ, create_engine
        (troot / "src/orders/application/billing.py").write_text(
            "import os\n"
            "from sqlalchemy import create_engine\n"
            "from fastapi import Depends\n"
            "class BadModel(DeclarativeBase):\n"
            "    pass\n"
            "def bad_recurse(x):\n"
            "    return bad_recurse(x - 1)\n"
            "def run(dep=Depends(lambda: 1)):\n"
            "    x = 1  # type: ignore\n"
            "    try:\n"
            "        eval('1+1')\n"
            "    except Exception:\n"
            "        pass\n"
            "    while True:\n"
            "        break\n"
            "    eng = create_engine(os.environ['DB_URL'])\n"
            "    return dep, eng, x\n",
            encoding="utf-8",
        )

        # C Embedded (Tier B): hardware/OS leaks + #ifdef + recursive C function + malloc inside loop!
        (troot / "src/software/rpm_monitor.c").write_text(
            "#include <avr/io.h>\n"
            "#include <FreeRTOS.h>\n"
            "#include <stdlib.h>\n"
            "#ifdef BOARD_V2\n"
            "ISR(TIMER1_vect) { GPIO_SET_PIN(5); xTaskCreate(0); }\n"
            "#endif\n"
            "int filter_recursive(int n) {\n"
            "    if (n <= 0) return 0;\n"
            "    return filter_recursive(n - 1);\n"
            "}\n"
            "void leak_in_loop(int count) {\n"
            "    for (int i = 0; i < count; i++) {\n"
            "        void *p = malloc(64);\n"
            "        (void)p;\n"
            "    }\n"
            "}\n",
            encoding="utf-8",
        )

        # 1. Test `map`
        r_map = run_harness("map", "--root", str(troot))
        assert r_map.returncode == 0, r_map.stderr
        assert "LEAKED INTO CORE!" in r_map.stdout
        assert "Lingering Spikes" in r_map.stdout
        assert "Tier B (Strict Systems" in r_map.stdout

        # 2. Test `marriage-audit`
        r_ma = run_harness("marriage-audit", "--root", str(troot), "--json")
        assert r_ma.returncode == 1
        assert json.loads(r_ma.stdout)["accidental_marriages"] >= 4

        # 3. Test `check` catches ALL 16 rules!
        r_bad = run_harness("check", "--root", str(troot), "--json")
        assert r_bad.returncode == 1
        rules = {v["rule"] for v in json.loads(r_bad.stdout)["violations"]}
        expected = {
            "no-database-or-orm-in-core",
            "no-web-or-ui-delivery-in-core",
            "no-framework-inheritance-or-decorators-in-core",
            "no-accidental-framework-marriage",
            "no-service-locator-or-di-container-in-core",
            "no-scattered-composition-outside-main",
            "no-scattered-env-or-platform-conditionals",
            "no-embedded-hardware-or-os-leak-in-software",
            "no-raw-llm-or-vendor-sdk-sprawl",
            "no-main-imported-by-app",
            "no-unbounded-recursion",
            "no-unbounded-loops",
            "no-unbounded-dynamic-alloc-or-eval",
            "no-unchecked-errors-or-warning-suppressions",
            "no-oversized-unverifiable-function",
            "no-spike-code-imported-by-production",
        }
        missing = expected - rules
        assert not missing, f"Missing expected V2 details rules: {missing}. Got: {rules}"

        # 4. Brownfield baseline ratchet
        baseline = troot / ".details-baseline.json"
        assert run_harness("check", "--root", str(troot), "--write-baseline", str(baseline)).returncode == 0
        assert run_harness("check", "--root", str(troot), "--baseline", str(baseline)).returncode == 0

        # Adding ONE new unbounded loop in a new file must fail even under baseline!
        (troot / "src/orders/domain/new_poller.py").write_text("def poll():\n    while True:\n        pass\n", encoding="utf-8")
        r_reg = run_harness("check", "--root", str(troot), "--baseline", str(baseline), "--json")
        assert r_reg.returncode == 1
        assert "no-unbounded-loops" in {v["rule"] for v in json.loads(r_reg.stdout)["violations"]}

    print("PASS: test_all_16_rules_marriage_audit_map_and_baseline (all 16 rules across TS + Python + C/C++ + Spikes + ratchet)")


def test_clean_bounded_repo_zero_false_positives() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in [
            "src/orders/domain",
            "src/orders/application",
            "src/orders/adapters/db",
            "src/orders/adapters/llm",
            "src/delivery/ui",
            "src/software",
            "src/pal",
            "src/config",
            "src/main",
        ]:
            (troot / d).mkdir(parents=True)

        contract = {
            "deliberate_marriages": [
                {"vendor": "react", "adr": "docs/adr/0001-react.md", "allowed_paths": ["src/delivery/ui/"]}
            ]
        }
        (troot / "details-contract.json").write_text(json.dumps(contract, indent=2), encoding="utf-8")

        # Clean TS Core: bounded recursion with explicit maxDepth ceiling, bounded loop with MAX_ITERATIONS, explicit error handling
        (troot / "src/orders/domain/order.ts").write_text(
            "export type Order = { readonly id: string; readonly totalCents: number };\n"
            "export function walkBounded(depth: number, maxDepth: number): number {\n"
            "  if (depth >= maxDepth) return depth;\n"
            "  return walkBounded(depth + 1, maxDepth);\n"
            "}\n"
            "export function retryPoll(): number {\n"
            "  const MAX_ITERATIONS = 10;\n"
            "  let i = 0;\n"
            "  while (true) {\n"
            "    i += 1;\n"
            "    if (i >= MAX_ITERATIONS) break;\n"
            "  }\n"
            "  return i;\n"
            "}\n",
            encoding="utf-8",
        )

        # Clean Python Core: bounded recursion + bounded loop + explicit error handling
        (troot / "src/orders/domain/tree.py").write_text(
            "def traverse(depth: int, max_depth: int = 32) -> int:\n"
            "    if depth >= max_depth:\n"
            "        return depth\n"
            "    return traverse(depth + 1, max_depth)\n"
            "def poll_bounded() -> int:\n"
            "    max_iterations = 10\n"
            "    count = 0\n"
            "    while True:\n"
            "        count += 1\n"
            "        if count >= max_iterations:\n"
            "            break\n"
            "    return count\n",
            encoding="utf-8",
        )

        # Clean PocketBase DB adapter (quarantined in 1 adapter file, client injected via Pure DI!)
        (troot / "src/orders/adapters/db/pocketbase-order-repo.ts").write_text(
            "import type PocketBase from 'pocketbase';\n"
            "import type { Order } from '../../domain/order';\n"
            "export class PocketBaseOrderRepo {\n"
            "  constructor(private readonly pb: PocketBase) {}\n"
            "  async save(o: Order) { return [this.pb, o]; }\n"
            "}\n",
            encoding="utf-8",
        )

        # Clean LLM adapter (quarantined in adapters/llm/)
        (troot / "src/orders/adapters/llm/openai-completer.ts").write_text(
            "import type OpenAI from 'openai';\n"
            "export class OpenAiCompleter {\n"
            "  constructor(private readonly client: OpenAI) {}\n"
            "  summarize(s: string) { return `${s}:${Boolean(this.client)}`; }\n"
            "}\n",
            encoding="utf-8",
        )

        # Approved Deliberate Marriage: React inside src/delivery/ui/
        (troot / "src/delivery/ui/OrderCard.tsx").write_text(
            "import React from 'react';\nexport const OrderCard = () => React.createElement('div');\n",
            encoding="utf-8",
        )

        # Clean Tier-B C Software: iterative bounded loop, pre-allocated static buffer, software-vocabulary HAL!
        (troot / "src/software/battery_policy.c").write_text(
            '#include <stdint.h>\n'
            '#include "battery_indicator_hal.h"\n'
            "static int32_t g_samples[16];\n"
            "int32_t avg_samples(uint32_t count) {\n"
            "    if (count == 0 || count > 16) return 0;\n"
            "    int32_t sum = 0;\n"
            "    for (uint32_t i = 0; i < count; i++) { sum += g_samples[i]; }\n"
            "    if (sum / (int32_t)count < 3200) Indicator_ShowLowBattery();\n"
            "    return sum / (int32_t)count;\n"
            "}\n",
            encoding="utf-8",
        )

        # Clean PAL (permitted to hold #ifdef and hardware headers)
        (troot / "src/pal/board_pal.c").write_text(
            "#include <avr/io.h>\n"
            "#ifdef BOARD_V2\n"
            "void pal_led_on(void) { PORTB = 1; }\n"
            "#endif\n",
            encoding="utf-8",
        )

        # Clean Config + Main (Pure DI)
        (troot / "src/config/env.ts").write_text(
            "export const loadConfig = () => ({ pbUrl: process.env.PB_URL ?? '', aiKey: process.env.OPENAI_API_KEY ?? '' });\n",
            encoding="utf-8",
        )
        (troot / "src/main/prod.ts").write_text(
            "import PocketBase from 'pocketbase';\n"
            "import OpenAI from 'openai';\n"
            "import { loadConfig } from '../config/env';\n"
            "import { PocketBaseOrderRepo } from '../orders/adapters/db/pocketbase-order-repo';\n"
            "import { OpenAiCompleter } from '../orders/adapters/llm/openai-completer';\n"
            "export function boot() {\n"
            "  const c = loadConfig();\n"
            "  return { repo: new PocketBaseOrderRepo(new PocketBase(c.pbUrl)), llm: new OpenAiCompleter(new OpenAI({ apiKey: c.aiKey })) };\n"
            "}\n",
            encoding="utf-8",
        )

        r_ok = run_harness("check", "--root", str(troot))
        assert r_ok.returncode == 0, f"Unexpected false positive on clean bounded repo:\n{r_ok.stdout}"

        r_ma = run_harness("marriage-audit", "--root", str(troot), "--json")
        assert r_ma.returncode == 0, f"Marriage audit failed on clean repo:\n{r_ma.stdout}"
        by_v = {v["vendor"]: v["verdict"] for v in json.loads(r_ma.stdout)["vendors"]}
        assert by_v["react"] == "DELIBERATE_MARRIAGE_ADR"
        assert by_v["pocketbase"] == "DATED_CLEAN"
        assert by_v["openai"] == "DATED_CLEAN"

    print("PASS: test_clean_bounded_repo_zero_false_positives (bounded recursion/loops + PocketBase seam + Tier-B C + Pure DI + ADR)")


def main() -> int:
    test_all_16_rules_marriage_audit_map_and_baseline()
    test_clean_bounded_repo_zero_false_positives()
    print("\nALL V2 DETAILS & BOUNDED-SAFETY SELF-TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
