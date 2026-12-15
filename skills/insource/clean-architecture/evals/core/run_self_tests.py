#!/usr/bin/env python3
"""
Executable self-test suite for `scripts/arch_harness.py`.
Tests `init`, `map`, all 8 `check` rules, `forward-layers` mode, `--baseline` ratcheting,
zero false positives on comments/strings/deterministic `new Date(ts)`, and clean pass.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS = SKILL_ROOT / "scripts" / "arch_harness.py"


def run_harness(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HARNESS), *args],
        capture_output=True,
        text=True,
    )


def test_all_8_rules_classic_clean() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        (troot / "src/orders/domain").mkdir(parents=True)
        (troot / "src/orders/application").mkdir(parents=True)
        (troot / "src/orders/adapters/http").mkdir(parents=True)
        (troot / "src/orders/adapters/db").mkdir(parents=True)

        # 1) External framework stealth type import + ambient globals + decorator + transport exception + sprawl in TS domain
        sprawl_padding = "\n".join(f"export const LINE_{i} = {i};" for i in range(360))
        (troot / "src/orders/domain/order.ts").write_text(
            "import type { Order as PrismaOrder } from '@prisma/client';\n"
            "@Entity()\n"
            "export class Order {\n"
            "  createdAt = new Date();\n"
            "  env = process.env.NODE_ENV;\n"
            "  fail() { throw new BadRequestException('bad'); }\n"
            "}\n"
            + sprawl_padding + "\n",
            encoding="utf-8",
        )

        # 2) Outward import (application -> adapters/db)
        (troot / "src/orders/adapters/db/order-repo.ts").write_text(
            "import { Order } from '../../domain/order';\nexport class SqlOrderRepo { save(o: Order) {} }\n",
            encoding="utf-8",
        )
        (troot / "src/orders/application/place-order.ts").write_text(
            "import { SqlOrderRepo } from '../adapters/db/order-repo';\nexport const placeOrder = () => new SqlOrderRepo();\n",
            encoding="utf-8",
        )

        # 3) Driving -> Driven bypass (adapters/http -> adapters/db)
        (troot / "src/orders/adapters/http/controller.ts").write_text(
            "import { SqlOrderRepo } from '../db/order-repo';\nexport const handle = () => new SqlOrderRepo();\n",
            encoding="utf-8",
        )

        # 4) Python domain: circular dependency + AST ambient global + HTTPException + ORM base
        (troot / "src/orders/domain/a.py").write_text(
            "from datetime import datetime\n"
            "from . import b\n"
            "class BadEntity(DeclarativeBase):\n"
            "    def now_check(self):\n"
            "        x = datetime.now()\n"
            "        raise HTTPException(409)\n",
            encoding="utf-8",
        )
        (troot / "src/orders/domain/b.py").write_text("from . import a\n", encoding="utf-8")

        # Test `init`
        r_init = run_harness("init", "--root", str(troot))
        assert r_init.returncode == 0, f"init failed: {r_init.stderr}"
        assert (troot / "arch-contract.json").exists(), "arch-contract.json not created"

        # Test `map`
        r_map = run_harness("map", "--root", str(troot))
        assert r_map.returncode == 0, f"map failed: {r_map.stderr}"
        assert "Living Architecture Map (classic-clean)" in r_map.stdout

        # Test `check` catches all 8 rule categories
        r_bad = run_harness("check", "--root", str(troot), "--json")
        assert r_bad.returncode == 1, f"expected exit 1, got {r_bad.returncode}"
        rep = json.loads(r_bad.stdout)
        rules = {v["rule"] for v in rep["violations"]}
        expected = {
            "no-external-framework-in-domain",
            "dependency-rule-inward-only",
            "no-driving-to-driven-bypass",
            "no-circular-dependencies",
            "no-ambient-globals-in-core",
            "no-orm-or-web-decorators-in-core",
            "no-transport-exceptions-in-core",
            "no-file-sprawl-in-core",
        }
        missing = expected - rules
        assert not missing, f"Missing expected rule detections: {missing}. Got: {rules}"

        # Test brownfield baseline ratcheting:
        baseline_file = troot / ".arch-baseline.json"
        r_wb = run_harness("check", "--root", str(troot), "--write-baseline", str(baseline_file))
        assert r_wb.returncode == 0, f"write-baseline failed: {r_wb.stderr}"
        # With baseline, existing debt passes (exit 0)
        r_base_ok = run_harness("check", "--root", str(troot), "--baseline", str(baseline_file))
        assert r_base_ok.returncode == 0, f"baseline should suppress legacy violations:\n{r_base_ok.stdout}"
        # Adding ONE new violation must fail even with baseline!
        (troot / "src/orders/domain/new_leak.ts").write_text(
            "export const t = Date.now();\n", encoding="utf-8"
        )
        r_base_fail = run_harness("check", "--root", str(troot), "--baseline", str(baseline_file), "--json")
        assert r_base_fail.returncode == 1, "baseline mode failed to catch new regression!"
        new_rep = json.loads(r_base_fail.stdout)
        assert new_rep["violation_count"] == 1
        assert new_rep["violations"][0]["file"] == "src/orders/domain/new_leak.ts"

    print("PASS: test_all_8_rules_classic_clean + init + map + baseline_ratchet")


def test_clean_repo_and_zero_false_positives() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        (troot / "src/orders/domain").mkdir(parents=True)
        (troot / "src/orders/application").mkdir(parents=True)
        (troot / "src/orders/adapters/http").mkdir(parents=True)
        (troot / "src/orders/adapters/db").mkdir(parents=True)
        (troot / "src/shared/providers").mkdir(parents=True)

        # Comments, string literals, and deterministic `new Date(iso)` MUST NOT trigger false positives!
        (troot / "src/orders/domain/order.ts").write_text(
            "// Do not call new Date() or process.env or @Entity() here\n"
            "export const DOC = 'Date.now() HTTPException';\n"
            "export type Order = { readonly id: string; readonly placedAt: Date };\n"
            "export function parseOrderDate(iso: string): Date { return new Date(iso); }\n",
            encoding="utf-8",
        )
        (troot / "src/shared/providers/clock.ts").write_text(
            "export interface Clock { now(): Date; }\n", encoding="utf-8"
        )
        (troot / "src/orders/application/ports.ts").write_text(
            "import type { Order } from '../domain/order';\n"
            "export interface OrderRepo { save(o: Order): Promise<void>; }\n",
            encoding="utf-8",
        )
        (troot / "src/orders/application/place-order.ts").write_text(
            "import type { Clock } from '../../shared/providers/clock';\n"
            "import type { OrderRepo } from './ports';\n"
            "export const placeOrder = (repo: OrderRepo, clock: Clock) => ({ repo, clock });\n",
            encoding="utf-8",
        )
        (troot / "src/orders/adapters/db/order-repo.ts").write_text(
            "import type { OrderRepo } from '../../application/ports';\n"
            "import type { Order } from '../../domain/order';\n"
            "export class SqlOrderRepo implements OrderRepo { async save(_o: Order) {} }\n",
            encoding="utf-8",
        )
        (troot / "src/orders/adapters/http/controller.ts").write_text(
            "import { placeOrder } from '../../application/place-order';\n"
            "export const handle = placeOrder;\n",
            encoding="utf-8",
        )

        r_ok = run_harness("check", "--root", str(troot))
        assert r_ok.returncode == 0, f"Unexpected violation on clean repo:\n{r_ok.stdout}"
    print("PASS: test_clean_repo_and_zero_false_positives")


def test_openai_forward_layers_mode() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        for d in ("src/billing/types", "src/billing/repo", "src/billing/service", "src/billing/ui"):
            (troot / d).mkdir(parents=True)

        (troot / "src/billing/types/invoice.ts").write_text("export type Invoice = { id: string };\n", encoding="utf-8")
        (troot / "src/billing/repo/invoice-repo.ts").write_text(
            "import type { Invoice } from '../types/invoice';\nexport const load = (): Invoice => ({ id: '1' });\n",
            encoding="utf-8",
        )
        # Legal in forward-layers: service -> repo -> types
        (troot / "src/billing/service/invoice-svc.ts").write_text(
            "import { load } from '../repo/invoice-repo';\nexport const run = () => load();\n",
            encoding="utf-8",
        )
        # Illegal in forward-layers: repo -> service (backward jump!)
        (troot / "src/billing/repo/bad-repo.ts").write_text(
            "import { run } from '../service/invoice-svc';\nexport const bad = () => run();\n",
            encoding="utf-8",
        )

        r_init = run_harness("init", "--root", str(troot))
        assert r_init.returncode == 0
        cfg = json.loads((troot / "arch-contract.json").read_text(encoding="utf-8"))
        assert cfg["mode"] == "forward-layers", f"Expected auto-detect forward-layers, got {cfg['mode']}"

        r_bad = run_harness("check", "--root", str(troot), "--json")
        assert r_bad.returncode == 1
        rep = json.loads(r_bad.stdout)
        assert rep["violation_count"] == 1
        assert rep["violations"][0]["file"] == "src/billing/repo/bad-repo.ts"
        assert rep["violations"][0]["rule"] == "dependency-rule-inward-only"

        (troot / "src/billing/repo/bad-repo.ts").unlink()
        r_good = run_harness("check", "--root", str(troot))
        assert r_good.returncode == 0, f"Expected clean forward-layers pass:\n{r_good.stdout}"
    print("PASS: test_openai_forward_layers_mode")


def main() -> int:
    test_all_8_rules_classic_clean()
    test_clean_repo_and_zero_false_positives()
    test_openai_forward_layers_mode()
    print("\nALL SELF-TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
