from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import manager


class ViberV2ManagerTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = tempfile.TemporaryDirectory(prefix="manager-viber-v2-")
        self.addCleanup(self.sandbox.cleanup)
        self.root = Path(self.sandbox.name)
        self.env = {
            **os.environ,
            "MANAGER_DB": str(self.root / "state.db"),
            "MANAGER_HOME": str(self.root / "home"),
            "NO_COLOR": "1",
            "COLUMNS": "200",
        }

    def cli(self, *args: str, registry: Path | None = None) -> subprocess.CompletedProcess:
        cmd = [sys.executable, str(Path(manager.__file__).resolve()), *args]
        if registry is not None:
            cmd.extend(["--registry", str(registry)])
        cmd.append("--no-color")
        return subprocess.run(
            cmd, env=self.env, cwd=self.root, capture_output=True, text=True,
            encoding="utf-8", timeout=45,
        )

    def write(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_viber_list_resolves_v2_layers(self):
        real_registry = Path(manager.__file__).resolve().parent
        result = self.cli("viber", "--list", registry=real_registry)
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in (
            "viber",
            "steering-perception",
            "steering-tech",
            "steering-topology",
            "pages",
            "analysis",
        ):
            self.assertIn(name, result.stdout)
        self.assertNotIn("not in registry", result.stdout)

    def test_audit_recognizes_external_viber_core_symlink(self):
        real_registry = Path(manager.__file__).resolve().parent
        core = manager.viber_core_skill(real_registry)
        self.assertIsNotNone(core)
        home_skills = Path(self.env["MANAGER_HOME"]) / ".qoder" / "skills"
        home_skills.mkdir(parents=True, exist_ok=True)
        link = home_skills / "viber"
        manager.make_link(core, link)
        self.addCleanup(lambda: manager.remove_entry(link) if manager.is_link_like(link) else None)
        with patch.object(manager, "agent_names", return_value=["qoder"]):
            issues = manager.audit_all(real_registry, ["qoder"], jobs=1)
        viber_issues = [i for i in issues if i.skill == "viber"]
        self.assertEqual(viber_issues, [])


class SpecsCommandTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = tempfile.TemporaryDirectory(prefix="manager-specs-")
        self.addCleanup(self.sandbox.cleanup)
        self.root = Path(self.sandbox.name)
        self.registry = self.root / "registry"
        self.registry.mkdir()
        self.docs = self.root / "docs"
        self.docs.mkdir()
        self.env = {
            **os.environ,
            "MANAGER_DB": str(self.root / "state.db"),
            "MANAGER_HOME": str(self.root / "home"),
            "NO_COLOR": "1",
            "COLUMNS": "200",
        }

    def write(self, rel: str, text: str) -> Path:
        path = self.docs / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_specs(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(Path(manager.__file__).resolve()),
                "specs",
                str(self.docs),
                "--registry",
                str(self.registry),
                "--no-color",
                *args,
            ],
            env=self.env,
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=45,
        )

    def test_project_and_feature_driven_clean_and_blast_radius(self):
        self.write(
            "analysis/_algorithms/ewma.md",
            "---\nname: EWMA\nlens: analysis\nstate: verified\nbasis: observed\nscope: project\n---\n",
        )
        self.write(
            "analysis/risk/chart.md",
            "---\nname: Risk Chart\nlens: analysis\nstate: verified\nbasis: observed\nscope: project\nuses:\n  - ../_algorithms/ewma.md\n---\n",
        )
        self.write(
            "testing/risk/chart-tests.md",
            "---\nname: Risk Tests\nlens: testing\nstate: stale\nbasis: probed\nscope: project\nlayers: [unit, integration]\nuses:\n  - ../../analysis/_algorithms/ewma.md\n---\n",
        )
        self.write(
            "pages/dashboard.md",
            "---\nname: Dashboard\nlens: pages\nstate: draft\nbasis: stated\nscope: project\nuses: [../analysis/risk/chart.md]\n---\n",
        )
        self.write(
            "_shared/analysis/_inputs/price.md",
            "---\nname: Price Input\nlens: analysis\nstate: verified\nbasis: observed\nscope: shared\n---\n",
        )
        self.write(
            "features/trading/analysis/pnl.md",
            "---\nname: PnL\nlens: analysis\nstate: verified\nbasis: observed\nscope: feature:trading\nuses:\n  - ../../../_shared/analysis/_inputs/price.md\n---\n",
        )

        res = self.run_specs("--strict", "--json")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertEqual(payload["errors"], [])
        self.assertEqual(payload["warnings"], [])
        self.assertEqual(payload["state_counts"], {"draft": 1, "verified": 4, "stale": 1})

        blast = self.run_specs("--blast-radius", "analysis/_algorithms/ewma.md", "--json")
        self.assertEqual(blast.returncode, 0, blast.stderr)
        bdata = json.loads(blast.stdout)
        self.assertEqual(bdata["direct"], ["analysis/risk/chart.md", "testing/risk/chart-tests.md"])
        self.assertEqual(bdata["transitive"], ["pages/dashboard.md"])
        self.assertEqual(bdata["total"], 3)

        stale = self.run_specs("--stale", "--json")
        self.assertEqual(stale.returncode, 0, stale.stderr)
        sdata = json.loads(stale.stdout)
        self.assertEqual([s["path"] for s in sdata["specs"]], ["testing/risk/chart-tests.md"])

    def test_catches_invalid_state_broken_uses_and_unused_primitive(self):
        self.write(
            "analysis/_algorithms/unused.md",
            "---\nname: Unused\nlens: analysis\nstate: verified\nbasis: observed\n---\n",
        )
        self.write(
            "analysis/risk/bad.md",
            "---\nname: Bad\nlens: analysis\nstate: broken-state\nbasis: guessed\nuses:\n  - ../_algorithms/missing.md\n---\n",
        )

        res = self.run_specs("--strict", "--json")
        self.assertEqual(res.returncode, 1)
        payload = json.loads(res.stdout)
        issues = [e["issue"] for e in payload["errors"]]
        self.assertTrue(any("invalid state" in i for i in issues))
        self.assertTrue(any("invalid basis" in i for i in issues))
        self.assertTrue(any("broken `uses:`" in i for i in issues))
        self.assertEqual(len(payload["warnings"]), 1)
        self.assertEqual(payload["warnings"][0]["file"], "analysis/_algorithms/unused.md")
