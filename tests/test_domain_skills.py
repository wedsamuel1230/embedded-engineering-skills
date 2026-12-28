#!/usr/bin/env python3
"""Tests for the nine 3.0 domain skills and their deterministic artifacts."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"

NEW_DOMAINS = (
    "analog-front-end-design",
    "power-rail-design",
    "signal-integrity-review",
    "emc-precompliance",
    "board-bringup-and-production-test",
    "safety-hazard-analysis",
    "secure-update-and-keys",
    "industrial-fieldbus",
    "linux-sbc-runtime",
)

ARTIFACTS = {
    "analog-front-end-design": "error_budget.py",
    "power-rail-design": "rail_calculator.py",
    "signal-integrity-review": "critical_length.py",
    "emc-precompliance": "prescan_plan.py",
    "board-bringup-and-production-test": "test_plan.py",
    "safety-hazard-analysis": "hazard_table.py",
    "secure-update-and-keys": "update_matrix.py",
    "industrial-fieldbus": "fieldbus_lint.py",
    "linux-sbc-runtime": "unit_lint.py",
}


EXTRA_ARTIFACTS = {
    "board-bringup-and-production-test": (
        "validate_display_profile.py",
        "generate_display_diag.py",
        "ui_lint.py",
    ),
}


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args], capture_output=True, text=True, cwd=ROOT, check=False
    )


class DomainSkillTests(unittest.TestCase):
    def test_every_domain_skill_has_contract_and_triggers(self) -> None:
        for name in NEW_DOMAINS:
            with self.subTest(skill=name):
                text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("arduino-skill-contract.md", text)
                self.assertIn("triggers:", text)
                self.assertLess(len(text.splitlines()), 500)
                self.assertIn("## Not this skill", text)

    def test_every_domain_artifact_is_stdlib_and_runs(self) -> None:
        for name, script in ARTIFACTS.items():
            with self.subTest(skill=name):
                path = SKILLS / name / "scripts" / script
                self.assertTrue(path.is_file(), path)
                imports = {
                    line.split()[1].split(".")[0]
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if line.startswith(("import ", "from "))
                }
                allowed = {"argparse", "hashlib", "json", "math", "sys", "pathlib", "configparser", "__future__"}
                self.assertTrue(imports <= allowed, f"{script} imports {imports - allowed}")

    def test_extra_artifacts_are_stdlib_and_run(self) -> None:
        allowed = {"argparse", "json", "math", "sys", "pathlib", "configparser", "__future__"}
        for name, scripts in EXTRA_ARTIFACTS.items():
            for script in scripts:
                with self.subTest(skill=name, script=script):
                    path = SKILLS / name / "scripts" / script
                    self.assertTrue(path.is_file(), path)
                    imports = {
                        line.split()[1].split(".")[0]
                        for line in path.read_text(encoding="utf-8").splitlines()
                        if line.startswith(("import ", "from "))
                    }
                    self.assertTrue(imports <= allowed, f"{script} imports {imports - allowed}")
                    completed = run([str(path), "--example", "--json"])
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    json.loads(completed.stdout)

    def test_display_profile_rejects_conflict_and_overclock(self) -> None:
        bad = {
            "panel": "ST7789", "width": 240, "height": 320,
            "pins": {"sclk": 12, "mosi": 11, "cs": 10, "dc": 10, "rst": 8, "bl": 21},
            "x_offset": 0, "y_offset": 0, "invert": True,
            "color_order": "RGB", "spi_hz": 40000000,
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "display.json"
            path.write_text(json.dumps(bad), encoding="utf-8")
            completed = run([str(SKILLS / "board-bringup-and-production-test/scripts/validate_display_profile.py"),
                             "--input", str(path), "--json"])
        self.assertEqual(completed.returncode, 1)
        result = json.loads(completed.stdout)
        self.assertFalse(result["valid"])
        self.assertTrue(any("pin conflict" in item for item in result["problems"]))
        self.assertTrue(any("datasheet" in item for item in result["warnings"]))

    def test_display_diag_uses_profile_pins(self) -> None:
        completed = run([str(SKILLS / "board-bringup-and-production-test/scripts/generate_display_diag.py"),
                         "--example"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("STAGE 1 backlight", completed.stdout)
        self.assertIn("constexpr int kSclk = 12;", completed.stdout)
        self.assertIn("not compiled, not on-board verified", completed.stdout)

    def test_ui_lint_flags_raw_hex_and_small_touch(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ui.c"
            path.write_text(
                "lv_obj_set_style_bg_color(b, lv_color_hex(0xFF0000), 0);\n"
                "lv_obj_set_size(b, 30, 30);\n", encoding="utf-8")
            completed = run([str(SKILLS / "board-bringup-and-production-test/scripts/ui_lint.py"),
                             "--input", str(path), "--json"])
        self.assertEqual(completed.returncode, 1)
        problems = json.loads(completed.stdout)["problems"]
        self.assertTrue(any("raw hex" in item for item in problems))
        self.assertTrue(any("touch target" in item for item in problems))

    def test_error_budget_flags_the_dominant_term(self) -> None:
        completed = run([str(SKILLS / "analog-front-end-design/scripts/error_budget.py"), "--example", "--json"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.assertIn(result["dominant_term"], {row["name"] for row in result["terms"]})
        self.assertGreater(result["total_rss_uv"], 0)
        self.assertLessEqual(result["total_rss_uv"], result["span_uv"])

    def test_rail_calculator_rejects_impossible_step_down(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "rail.json"
            path.write_text(json.dumps({"topology": "ldo", "vin_min": 3.0, "vin_max": 3.6, "vout": 5.0, "i_out_max": 0.1}), encoding="utf-8")
            completed = run([str(SKILLS / "power-rail-design/scripts/rail_calculator.py"), "--input", str(path), "--json"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.assertIn("warning", result)
        self.assertIn("dissipation", result["formulas"])

    def test_critical_length_demands_termination_past_the_limit(self) -> None:
        short = run([str(SKILLS / "signal-integrity-review/scripts/critical_length.py"), "--rise-ns", "2", "--length-mm", "10", "--er", "4.2", "--json"])
        long = run([str(SKILLS / "signal-integrity-review/scripts/critical_length.py"), "--rise-ns", "2", "--length-mm", "200", "--er", "4.2", "--json"])
        self.assertFalse(json.loads(short.stdout)["termination_required"])
        self.assertTrue(json.loads(long.stdout)["termination_required"])

    def test_prescan_plan_names_standard_and_boundary(self) -> None:
        completed = run([str(SKILLS / "emc-precompliance/scripts/prescan_plan.py"), "--example", "--json"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.assertIn("CISPR", result["emissions"]["standard"])
        boundary = result["boundary"]
        self.assertEqual(boundary["verdict"], "not_evaluable")
        self.assertIn("not", " ".join(boundary["not_modelled"]).lower())
        self.assertTrue(result["ports"])

    def test_test_plan_marks_rows_not_run(self) -> None:
        completed = run([str(SKILLS / "board-bringup-and-production-test/scripts/test_plan.py"), "--example", "--json"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        statuses = {row["status"] for plan in result["plans"] for row in plan["tests"]}
        self.assertEqual(statuses, {"not-run"})
        self.assertEqual(len(result["plans"]), 2)

    def test_hazard_table_ranks_and_reports_missing_controls(self) -> None:
        completed = run([str(SKILLS / "safety-hazard-analysis/scripts/hazard_table.py"), "--example", "--json"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        rpns = [row["rpn"] for row in result["rows"]]
        self.assertEqual(rpns, sorted(rpns, reverse=True))
        self.assertTrue(any("no control defined" in item for item in result["problems"]))
        strict = run([str(SKILLS / "safety-hazard-analysis/scripts/hazard_table.py"), "--example", "--strict"])
        self.assertEqual(strict.returncode, 1)

    def test_update_matrix_rejects_plain_key_storage(self) -> None:
        completed = run([str(SKILLS / "secure-update-and-keys/scripts/update_matrix.py"), "--example", "--json"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["key_storage"]["verdict"], "accepted")
        self.assertTrue(any("rollback has not been tested" in item for item in result["problems"]))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "update.json"
            path.write_text(json.dumps({"product": "x", "boot_stage": "none", "signing": "none", "key_storage": "nvs-plain", "transport": "http"}), encoding="utf-8")
            bad = run([str(SKILLS / "secure-update-and-keys/scripts/update_matrix.py"), "--input", str(path), "--json"])
        bad_result = json.loads(bad.stdout)
        self.assertEqual(bad_result["key_storage"]["verdict"], "rejected")
        self.assertTrue(any("nvs-plain" in item for item in bad_result["problems"]))

    def test_fieldbus_lint_catches_overlaps_and_unit_load(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "registers.json"
            path.write_text(json.dumps({"registers": [
                {"address": 0, "name": "temperature", "type": "u16", "scale": 0.1, "unit": "degC", "description": "probe"},
                {"address": 1, "name": "humidity", "type": "u16", "scale": 0.1, "unit": "%RH", "description": "probe"},
            ]}), encoding="utf-8")
            completed = run([str(SKILLS / "industrial-fieldbus/scripts/fieldbus_lint.py"), "--mode", "registers", "--input", str(path), "--json"])
        self.assertEqual(completed.returncode, 1)
        self.assertTrue(any("overlaps" in item for item in json.loads(completed.stdout)["problems"]))

        overloaded = run([str(SKILLS / "industrial-fieldbus/scripts/fieldbus_lint.py"), "--mode", "rs485", "--nodes", "40", "--length-m", "20", "--baud", "19200", "--json"])
        self.assertEqual(overloaded.returncode, 1)
        self.assertTrue(any("unit load" in item for item in json.loads(overloaded.stdout)["problems"]))

    def test_unit_lint_flags_root_and_writable_rootfs(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            unit = Path(temp) / "bad.service"
            unit.write_text("[Service]\nExecStart=/bin/true\nUser=root\nRestart=no\n", encoding="utf-8")
            profile = Path(temp) / "profile.json"
            profile.write_text(json.dumps({"rootfs": "read-write", "gpio_access": "sysfs", "watchdog_device": "", "power_loss_tested": False}), encoding="utf-8")
            completed = run([str(SKILLS / "linux-sbc-runtime/scripts/unit_lint.py"), "--unit", str(unit), "--profile", str(profile), "--json"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        problems = json.loads(completed.stdout)["problems"]
        joined = " | ".join(problems)
        for expected in ("runs as root", "Restart=no", "read-write", "sysfs", "watchdog", "power loss"):
            self.assertIn(expected, joined)


if __name__ == "__main__":
    unittest.main()
