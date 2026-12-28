#!/usr/bin/env python3
"""Structured boundaries for the scripts that have no numeric threshold.

Procedural boundaries must read as not_evaluable (not as a string disclaimer),
and every evaluable script must have pass / fail / not_evaluable cases.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"

PROCEDURAL = (
    "analog-front-end-design/scripts/error_budget.py",
    "board-bringup-and-production-test/scripts/test_plan.py",
    "board-bringup-and-production-test/scripts/validate_display_profile.py",
    "board-bringup-and-production-test/scripts/generate_display_diag.py",
    "board-bringup-and-production-test/scripts/ui_lint.py",
    "linux-sbc-runtime/scripts/unit_lint.py",
    "safety-hazard-analysis/scripts/hazard_table.py",
    "emc-precompliance/scripts/prescan_plan.py",
    "secure-update-and-keys/scripts/update_matrix.py",
)

SCHEMA_KEYS = {"verdict", "boundary_version", "evaluated", "not_evaluable", "checks", "not_modelled"}


def run(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SKILLS / script), *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )


def payload(completed: subprocess.CompletedProcess[str]) -> dict:
    assert completed.returncode in (0, 1), completed.stderr
    return json.loads(completed.stdout)


class ProceduralBoundaryTests(unittest.TestCase):
    def test_procedural_boundaries_read_not_evaluable(self) -> None:
        for script in PROCEDURAL:
            with self.subTest(script=script):
                result = payload(run(script, "--example", "--json"))
                boundary = result["boundary"]
                self.assertTrue(SCHEMA_KEYS <= set(boundary), boundary.keys())
                self.assertEqual(boundary["verdict"], "not_evaluable")
                self.assertEqual(boundary["checks"], [])
                self.assertEqual(boundary["evaluated"], 0)
                self.assertTrue(boundary["not_modelled"])
                for item in boundary["not_modelled"]:
                    self.assertIsInstance(item, str)


class SchemaTests(unittest.TestCase):
    def assert_boundary(self, boundary: dict) -> None:
        self.assertTrue(SCHEMA_KEYS <= set(boundary), boundary.keys())
        if boundary["verdict"] == "pass":
            self.assertGreaterEqual(boundary["evaluated"], 1)
            self.assertNotIn("fail", [entry["status"] for entry in boundary["checks"]])
        for check in boundary["checks"]:
            for key in ("id", "value", "limit", "limit_field", "status", "note", "method", "range", "sample_point", "criterion_version"):
                self.assertIn(key, check, f"{check.get('id')} missing {key}")

    def test_structured_boundaries_share_one_schema(self) -> None:
        cases = [
            run("signal-integrity-review/scripts/critical_length.py", "--rise-ns", "2", "--length-mm", "10", "--er", "4.2", "--json"),
            run("industrial-fieldbus/scripts/fieldbus_lint.py", "--mode", "rs485", "--nodes", "2", "--length-m", "1", "--baud", "9600", "--json"),
        ]
        for completed in cases:
            self.assert_boundary(payload(completed)["boundary"])


class CriticalLengthBoundaryTests(unittest.TestCase):
    def test_short_trace_passes_termination_check_and_needs_crosstalk_inputs(self) -> None:
        result = payload(run("signal-integrity-review/scripts/critical_length.py",
                             "--rise-ns", "2", "--length-mm", "10", "--er", "4.2", "--json"))
        boundary = result["boundary"]
        self.assertEqual(boundary["verdict"], "pass")
        checks = {entry["id"]: entry for entry in boundary["checks"]}
        self.assertEqual(checks["termination"]["status"], "pass")
        self.assertEqual(checks["crosstalk_3w"]["status"], "not_evaluable")

    def test_long_trace_fails_termination_check(self) -> None:
        result = payload(run("signal-integrity-review/scripts/critical_length.py",
                             "--rise-ns", "2", "--length-mm", "200", "--er", "4.2", "--json"))
        boundary = result["boundary"]
        self.assertEqual(boundary["verdict"], "fail")
        checks = {entry["id"]: entry for entry in boundary["checks"]}
        self.assertEqual(checks["termination"]["status"], "fail")

    def test_crosstalk_spacing_fails_and_wide_spacing_passes(self) -> None:
        tight = payload(run("signal-integrity-review/scripts/critical_length.py",
                            "--rise-ns", "2", "--length-mm", "10", "--er", "4.2",
                            "--spacing-mm", "0.1", "--height-mm", "0.2", "--json"))
        checks = {entry["id"]: entry for entry in tight["boundary"]["checks"]}
        self.assertEqual(checks["crosstalk_3w"]["status"], "fail")
        self.assertEqual(tight["boundary"]["verdict"], "fail")

        wide = payload(run("signal-integrity-review/scripts/critical_length.py",
                           "--rise-ns", "2", "--length-mm", "10", "--er", "4.2",
                           "--spacing-mm", "0.8", "--height-mm", "0.2", "--json"))
        checks = {entry["id"]: entry for entry in wide["boundary"]["checks"]}
        self.assertEqual(checks["crosstalk_3w"]["status"], "pass")
        self.assertEqual(wide["boundary"]["verdict"], "pass")
        self.assertEqual(wide["boundary"]["evaluated"], 2)


    def test_defaults_used_are_printed(self) -> None:
        result = payload(run("signal-integrity-review/scripts/critical_length.py",
                             "--rise-ns", "2", "--length-mm", "10", "--json"))
        self.assertIn("er default 4.2 (FR-4)", result["assumptions"])
        explicit = payload(run("signal-integrity-review/scripts/critical_length.py",
                               "--rise-ns", "2", "--length-mm", "10", "--er", "4.2", "--json"))
        self.assertEqual(explicit["assumptions"], [])


class FieldbusBoundaryTests(unittest.TestCase):
    def test_rs485_overload_fails_unit_load(self) -> None:
        result = payload(run("industrial-fieldbus/scripts/fieldbus_lint.py",
                             "--mode", "rs485", "--nodes", "40", "--length-m", "20",
                             "--baud", "19200", "--json"))
        checks = {entry["id"]: entry for entry in result["boundary"]["checks"]}
        self.assertEqual(checks["unit_load"]["status"], "fail")
        self.assertEqual(result["boundary"]["verdict"], "fail")

    def test_rs485_clean_bus_passes_all_checks(self) -> None:
        result = payload(run("industrial-fieldbus/scripts/fieldbus_lint.py",
                             "--mode", "rs485", "--nodes", "2", "--length-m", "1",
                             "--baud", "9600", "--json"))
        boundary = result["boundary"]
        self.assertEqual(boundary["verdict"], "pass")
        self.assertEqual(boundary["evaluated"], 4)
        self.assertEqual(boundary["not_evaluable"], 0)
        self.assertEqual(result["unit_load_per_node"], 1.0)
        for check in boundary["checks"]:
            self.assertIn("method", check)
            self.assertIn("criterion_version", check)

    def test_register_map_is_not_evaluable_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "regs.json"
            path.write_text(json.dumps({"registers": [
                {"address": 0, "name": "STATUS", "type": "u16", "scale": 1, "unit": "bitfield", "description": "status"}
            ]}), encoding="utf-8")
            result = payload(run("industrial-fieldbus/scripts/fieldbus_lint.py",
                                 "--mode", "registers", "--input", str(path), "--json"))
        self.assertEqual(result["boundary"]["verdict"], "not_evaluable")


if __name__ == "__main__":
    unittest.main()
