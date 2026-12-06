#!/usr/bin/env python3
"""Contract tests for the tiered simulation evidence runner."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_simulation_evals as sim  # noqa: E402


class SimulationFixtureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = ROOT / "sim" / "esp32-blink"
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

    def copy_fixture(self) -> Path:
        target = Path(self.temp_dir.name) / "fixture"
        shutil.copytree(self.fixture, target, ignore=shutil.ignore_patterns("build"))
        return target

    def test_repository_fixture_satisfies_the_static_contract(self) -> None:
        self.assertEqual(sim.validate_fixture(self.fixture), [])

    def test_unknown_connection_part_is_rejected(self) -> None:
        fixture = self.copy_fixture()
        diagram_path = fixture / "diagram.json"
        diagram = json.loads(diagram_path.read_text(encoding="utf-8"))
        diagram["connections"].append(["ghost:D1", "$serialMonitor:TX", "", []])
        diagram_path.write_text(json.dumps(diagram), encoding="utf-8")

        errors = sim.validate_fixture(fixture)

        self.assertTrue(any("unknown part: ghost" in error for error in errors), errors)

    def test_absolute_firmware_path_is_rejected(self) -> None:
        fixture = self.copy_fixture()
        toml_path = fixture / "wokwi.toml"
        text = toml_path.read_text(encoding="utf-8").replace(
            "build/esp32_blink.ino.bin", "/tmp/esp32_blink.ino.bin"
        )
        toml_path.write_text(text, encoding="utf-8")

        errors = sim.validate_fixture(fixture)

        self.assertTrue(any("relative POSIX path" in error for error in errors), errors)

    def test_scenario_must_reference_a_real_part(self) -> None:
        fixture = self.copy_fixture()
        scenario_path = fixture / "button.test.yaml"
        text = scenario_path.read_text(encoding="utf-8").replace("part-id: btn1", "part-id: ghost")
        scenario_path.write_text(text, encoding="utf-8")

        errors = sim.validate_fixture(fixture)

        self.assertTrue(any("scenario references unknown part: ghost" in error for error in errors), errors)

    def test_status_aggregation_keeps_the_weakest_result(self) -> None:
        self.assertEqual(sim.worst(["passed", "skipped"]), "skipped")
        self.assertEqual(sim.worst(["passed", "blocked", "failed"]), "failed")
        self.assertEqual(sim.worst([]), "passed")

    def test_check_cli_writes_traceable_metadata(self) -> None:
        output = Path(self.temp_dir.name) / "results.json"
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "run_simulation_evals.py"),
                "--check",
                "--output",
                str(output),
            ],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertTrue(report["passed"])
        self.assertIn("generated_at", report)
        self.assertIn("commit", report["git"])
        self.assertIn("python", report)
        self.assertIn("arduino_cli", report["tools"])
        fixture = report["fixtures"][0]
        self.assertEqual(fixture["simulation_status"], "skipped")
        self.assertEqual(fixture["checks"][0]["status"], "passed")
        self.assertTrue(fixture["manifest_sha256"])

    def test_blocked_compile_is_not_a_top_level_pass(self) -> None:
        output = Path(self.temp_dir.name) / "results.json"
        empty_path = Path(self.temp_dir.name) / "empty-bin"
        empty_path.mkdir()
        environment = dict(os.environ)
        environment["PATH"] = str(empty_path)
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "run_simulation_evals.py"),
                "--compile",
                "--output",
                str(output),
            ],
            capture_output=True,
            text=True,
            cwd=ROOT,
            env=environment,
            check=False,
        )

        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(completed.returncode, 1)
        self.assertFalse(report["passed"])
        self.assertEqual(report["fixtures"][0]["checks"][1]["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
