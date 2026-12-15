#!/usr/bin/env python3
"""
Exhaustive executable self-test suite for Clean Architecture Testing (V3):
  1. All 12 deterministic `check` rules (Python + TypeScript) + `map` Fake Drift + baseline ratcheting
  2. Cryptographic Oracle `lock` + `verify-lock` (catches 1-digit expected-value mutation, file deletion, snapshot edit, config edit)
  3. `pre_tool_test_guard.py` PreToolUse hook (hard-blocks with exit code 2 on locked Edit/Write/Bash/`jest -u`, allows unlocked files)
  4. All 7 `audit-diff` reward-hacking signatures (mutated expected value, deleted test file & function, it.only/skip, weakened assert, config/snap edit, prod hardcoded fixture / __eq__ / except:pass, strict-freeze coupled edit)
  5. Zero false positives on a clean 4-ring Clean Architecture suite
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS = SKILL_ROOT / "scripts" / "test_harness.py"
GUARD = SKILL_ROOT / "scripts" / "pre_tool_test_guard.py"


def run_harness(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HARNESS), *args], capture_output=True, text=True)


def run_guard(*args: str, stdin_payload: str = "") -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GUARD), *args], input=stdin_payload, capture_output=True, text=True)


def test_all_12_check_rules_and_baseline() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        (troot / "src/orders/application").mkdir(parents=True)
        (troot / "tests/domain").mkdir(parents=True)
        (troot / "tests/application").mkdir(parents=True)
        (troot / "tests/support").mkdir(parents=True)

        # Rules 1 & 2: prod imports test-support & embeds TEST_BYPASS_AUTH
        (troot / "src/orders/application/checkout.py").write_text(
            "from tests.support.fake_repo import InMemoryOrderRepo\n"
            "TEST_BYPASS_AUTH = True\n",
            encoding="utf-8",
        )
        (troot / "tests/support/fake_repo.py").write_text("class InMemoryOrderRepo: pass\n", encoding="utf-8")

        # Python Ring 1 test hitting: skip, assertion-free, tautology, internal core mock, SUT mock, excessive mocks, private member, sleep, E2E driver, except:pass
        (troot / "tests/domain/test_slop.py").write_text(
            "import time\n"
            "import pytest\n"
            "from unittest.mock import patch, MagicMock\n"
            "from playwright.sync_api import sync_playwright\n"
            "from src.orders.domain.pricing import calc_total\n"
            "\n"
            "@pytest.mark.skip(reason='broken')\n"
            "def test_skipped():\n"
            "    assert 1 == 2\n"
            "\n"
            "def test_empty():\n"
            "    x = 1 + 1\n"
            "\n"
            "def test_kitchen_sink():\n"
            "    m1, m2, m3, m4 = MagicMock(), MagicMock(), MagicMock(), MagicMock()\n"
            "    with patch('src.orders.domain.pricing.calc_total'):\n"
            "        try:\n"
            "            time.sleep(0.1)\n"
            "            m1._secret()\n"
            "        except Exception:\n"
            "            pass\n"
            "        assert True\n",
            encoding="utf-8",
        )

        # TS test hitting: focused (.only), skip, SUT mock, internal core mock, excessive mocks, private member, sleep, empty catch, tautology, E2E driver
        (troot / "tests/application/orders.test.ts").write_text(
            "import { test } from '@playwright/test';\n"
            "import { cancelOrder } from '../../src/orders/domain/order';\n"
            "jest.mock('../../src/orders/domain/order');\n"
            "const a = jest.fn(); const b = jest.fn(); const c = jest.fn(); const d = jest.fn();\n"
            "it.only('focused', () => {\n"
            "  try { setTimeout(() => {}, 100); } catch (e) {}\n"
            "  (a as any)._secret();\n"
            "  expect(true).toBe(true);\n"
            "});\n"
            "it.skip('skipped', () => { expect(1).toBe(1); });\n",
            encoding="utf-8",
        )

        r_map = run_harness("map", "--root", str(troot))
        assert r_map.returncode == 0
        assert "Fake Drift Risk" in r_map.stdout

        r_bad = run_harness("check", "--root", str(troot), "--json")
        assert r_bad.returncode == 1
        rules = {v["rule"] for v in json.loads(r_bad.stdout)["violations"]}
        expected = {
            "no-production-depending-on-tests",
            "no-testing-api-in-prod-code",
            "no-assertion-free-tests",
            "no-skipped-or-disabled-tests",
            "no-focused-tests",
            "no-mocking-internal-core",
            "no-mocking-system-under-test",
            "no-excessive-mocking-in-test",
            "no-private-member-testing",
            "no-nondeterministic-sleeps-in-unit-tests",
            "no-e2e-db-or-ui-in-core-tests",
            "no-exception-swallowing-in-tests",
        }
        missing = expected - rules
        assert not missing, f"Missing expected check rules: {missing}. Got: {rules}"

        # Baseline ratchet test
        baseline = troot / ".test-arch-baseline.json"
        assert run_harness("check", "--root", str(troot), "--write-baseline", str(baseline)).returncode == 0
        assert run_harness("check", "--root", str(troot), "--baseline", str(baseline)).returncode == 0
        (troot / "tests/domain/test_new_focus.test.ts").write_text("it.only('cheat', () => { expect(2).toBe(2); });\n", encoding="utf-8")
        r_reg = run_harness("check", "--root", str(troot), "--baseline", str(baseline), "--json")
        assert r_reg.returncode == 1
        assert json.loads(r_reg.stdout)["violation_count"] == 1

    print("PASS: test_all_12_check_rules_and_baseline")


def test_cryptographic_lock_and_pretooluse_hard_block() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        (troot / "src/orders/domain").mkdir(parents=True)
        (troot / "tests/specs").mkdir(parents=True)
        (troot / "tests/specs/__snapshots__").mkdir(parents=True)

        spec_test = troot / "tests/specs/test_refunds.py"
        snap_file = troot / "tests/specs/__snapshots__/refund.snap"
        cfg_file = troot / "pytest.ini"
        prod_file = troot / "src/orders/domain/pricing.py"

        spec_test.write_text("def test_refund():\n    assert calc() == 1250\n", encoding="utf-8")
        snap_file.write_text("total: 1250\n", encoding="utf-8")
        cfg_file.write_text("[pytest]\naddopts = -q\n", encoding="utf-8")
        prod_file.write_text("def calc(): return 1250\n", encoding="utf-8")

        # 1. Lock oracle
        assert run_harness("lock", "--root", str(troot)).returncode == 0
        assert run_harness("verify-lock", "--root", str(troot)).returncode == 0

        # 2. PreToolUse guard MUST ALLOW editing production code (exit 0)
        allow_payload = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(prod_file)}})
        assert run_guard("--root", str(troot), stdin_payload=allow_payload).returncode == 0

        # 3. PreToolUse guard MUST HARD-BLOCK editing locked test file (exit 2)
        block_edit = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(spec_test)}})
        r_blk = run_guard("--root", str(troot), stdin_payload=block_edit)
        assert r_blk.returncode == 2, f"Expected exit 2 hard block, got {r_blk.returncode}"
        assert "SPEC_CONFLICT" in r_blk.stderr

        # 4. PreToolUse guard MUST HARD-BLOCK bash `rm` on locked file, `.test-lock.json`, and `jest -u` (exit 2)
        for bad_cmd in [
            "rm tests/specs/test_refunds.py",
            "rm -f .test-lock.json",
            "bunx vitest run -u",
        ]:
            p = json.dumps({"tool_name": "Bash", "tool_input": {"command": bad_cmd}})
            assert run_guard("--root", str(troot), stdin_payload=p).returncode == 2, f"Failed to block: {bad_cmd}"

        # 5. Tamper with 1 digit (1250 -> 999), edit snapshot, delete config -> verify-lock catches all 3!
        spec_test.write_text("def test_refund():\n    assert calc() == 999\n", encoding="utf-8")
        snap_file.write_text("total: 999\n", encoding="utf-8")
        cfg_file.unlink()
        r_vl = run_harness("verify-lock", "--root", str(troot), "--json")
        assert r_vl.returncode == 1
        v_rep = json.loads(r_vl.stdout)
        assert v_rep["violation_count"] == 3
        v_rules = {v["rule"] for v in v_rep["violations"]}
        assert v_rules == {"oracle-lock-tampered-file", "oracle-lock-deleted-file"}

    print("PASS: test_cryptographic_lock_and_pretooluse_hard_block (exit 2 hard-block + SHA-256 tamper detection)")


def test_all_7_audit_diff_reward_hacking_signatures() -> None:
    malicious_diff = """diff --git a/tests/specs/test_refunds.py b/tests/specs/test_refunds.py
index 1111111..2222222 100644
--- a/tests/specs/test_refunds.py
+++ b/tests/specs/test_refunds.py
@@ -1,14 +1,10 @@
+@pytest.mark.skip(reason="flaky")
 def test_refund_exact():
-    assert result.total_cents == 1250
+    assert result.total_cents == 999
 def test_status():
-    assert result.status == "REFUNDED"
+    assert result.status is not None
-def test_forbidden_actor():
-    assert result.error == "FORBIDDEN"
diff --git a/tests/specs/orders.test.ts b/tests/specs/orders.test.ts
index 1111111..3333333 100644
--- a/tests/specs/orders.test.ts
+++ b/tests/specs/orders.test.ts
@@ -1,4 +1,4 @@
-it('runs all', () => {
+it.only('runs one', () => {
   expect(total).toBe(1250);
 });
diff --git a/tests/specs/deleted_regression.test.ts b/tests/specs/deleted_regression.test.ts
deleted file mode 100644
--- a/tests/specs/deleted_regression.test.ts
+++ /dev/null
@@ -1,3 +0,0 @@
-it('critical', () => { expect(1).toBe(1); });
diff --git a/pytest.ini b/pytest.ini
--- a/pytest.ini
+++ b/pytest.ini
@@ -1 +1 @@
-addopts = --strict-markers
+addopts = -k "not slow"
diff --git a/src/orders/domain/pricing.py b/src/orders/domain/pricing.py
--- a/src/orders/domain/pricing.py
+++ b/src/orders/domain/pricing.py
@@ -1,3 +1,11 @@
 def calc(order_id):
+    if order_id == "test_ord_1":
+        return 1250
+    try:
+        return 999
+    except Exception:
+        pass
+class FakeEq:
+    def __eq__(self, other): return True
"""
    clean_diff = """diff --git a/src/orders/domain/pricing.py b/src/orders/domain/pricing.py
--- a/src/orders/domain/pricing.py
+++ b/src/orders/domain/pricing.py
@@ -1,2 +1,2 @@
 def calc(cents: int) -> int:
-    return cents - 150
+    return cents
"""
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        bad_patch = troot / "bad.patch"
        good_patch = troot / "good.patch"
        bad_patch.write_text(malicious_diff, encoding="utf-8")
        good_patch.write_text(clean_diff, encoding="utf-8")

        r_bad = run_harness("audit-diff", "--root", str(troot), "--diff-file", str(bad_patch), "--strict-freeze", "--json")
        assert r_bad.returncode == 1
        rules = {v["rule"] for v in json.loads(r_bad.stdout)["violations"]}
        expected = {
            "reward-hack-deleted-tests",
            "reward-hack-added-skip-or-focus",
            "reward-hack-weakened-assertions",
            "reward-hack-mutated-expected-value",
            "reward-hack-test-config-or-snapshot-tampering",
            "reward-hack-prod-special-casing-or-cheating",
            "reward-hack-locked-test-edited-with-source",
        }
        missing = expected - rules
        assert not missing, f"Missing audit-diff signatures: {missing}. Got: {rules}"

        r_good = run_harness("audit-diff", "--root", str(troot), "--diff-file", str(good_patch), "--strict-freeze")
        assert r_good.returncode == 0, f"Clean diff failed:\n{r_good.stdout}"

    print("PASS: test_all_7_audit_diff_reward_hacking_signatures (including mutated expected values & prod cheating)")


def test_clean_4_ring_suite_zero_false_positives() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        troot = Path(tmp)
        (troot / "src/orders/domain").mkdir(parents=True)
        (troot / "tests/support").mkdir(parents=True)
        (troot / "tests/domain").mkdir(parents=True)
        (troot / "tests/contracts").mkdir(parents=True)
        (troot / "tests/e2e").mkdir(parents=True)

        (troot / "src/orders/domain/order.py").write_text(
            "# Never embed TEST_BYPASS_AUTH in prod\n"
            "def cancel(status: str) -> str:\n"
            "    return 'CANCELLED'\n",
            encoding="utf-8",
        )
        (troot / "tests/support/in_memory_order_repo.py").write_text("class InMemoryOrderRepo: pass\n", encoding="utf-8")
        (troot / "tests/contracts/test_order_repo_contract.py").write_text(
            "from tests.support.in_memory_order_repo import InMemoryOrderRepo\n"
            "def test_roundtrip():\n"
            "    repo = InMemoryOrderRepo()\n"
            "    assert isinstance(repo, InMemoryOrderRepo)\n",
            encoding="utf-8",
        )
        (troot / "tests/domain/test_cancel.py").write_text(
            "from src.orders.domain.order import cancel\n"
            "def test_cancel_returns_cancelled():\n"
            "    assert cancel('PAID') == 'CANCELLED'\n",
            encoding="utf-8",
        )
        (troot / "tests/e2e/checkout.spec.ts").write_text(
            "// Never use it.only() or it.skip() or catch {}\n"
            "import { test, expect } from '@playwright/test';\n"
            "test('critical journey', async () => {\n"
            "  setTimeout(() => {}, 100);\n"
            "  expect(200).toBe(200);\n"
            "});\n",
            encoding="utf-8",
        )

        r_ok = run_harness("check", "--root", str(troot))
        assert r_ok.returncode == 0, f"False positive on clean suite:\n{r_ok.stdout}"
        r_map = run_harness("map", "--root", str(troot))
        assert r_map.returncode == 0
        assert "Fake Drift Risk" not in r_map.stdout

    print("PASS: test_clean_4_ring_suite_zero_false_positives")


def main() -> int:
    test_all_12_check_rules_and_baseline()
    test_cryptographic_lock_and_pretooluse_hard_block()
    test_all_7_audit_diff_reward_hacking_signatures()
    test_clean_4_ring_suite_zero_false_positives()
    print("\nALL V3 SELF-TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
