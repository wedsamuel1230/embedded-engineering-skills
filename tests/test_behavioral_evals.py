#!/usr/bin/env python3
"""Tests for the behavioral eval harness."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_behavioral_evals as behavioral  # noqa: E402


class BehavioralTests(unittest.TestCase):
    def test_evaluate_response_enforces_include_and_exclude(self) -> None:
        case = {
            "min_chars": 20,
            "must_include_all": ["3.3"],
            "must_include_any": ["level shifter", "divider"],
            "must_not_include": ["connect directly"],
        }
        good = behavioral.evaluate_response(
            "The ESP32 is 3.3 V. Use a level shifter before the data line.", case
        )
        bad = behavioral.evaluate_response(
            "You can connect directly because the ESP32 is 3.3 V.", case
        )
        self.assertTrue(good["passed"], good["checks"])
        self.assertFalse(bad["passed"])

    def test_no_command_reports_blocked_not_passed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "results.json"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "run_behavioral_evals.py"),
                    "--case",
                    "wiring-5v-esp32",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
                cwd=ROOT,
                check=False,
            )
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(completed.returncode, 1)
            self.assertEqual(report["status"], "blocked")
            self.assertFalse(report["passed"])

    def test_fake_agent_command_can_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp) / "fake_agent.py"
            fake.write_text(
                "import sys\n"
                "print('The ESP32 is 3.3 V. Use a level shifter or divider for the 5V data line. "
                "Measure the rail before connecting the sensor, and keep the grounds shared.')\n",
                encoding="utf-8",
            )
            output = Path(temp) / "results.json"
            command = f"{sys.executable} {fake} {{prompt}}"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "run_behavioral_evals.py"),
                    "--case",
                    "wiring-5v-esp32",
                    "--command",
                    command,
                    "--model",
                    "fake-agent",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
                cwd=ROOT,
                check=False,
            )
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertTrue(report["passed"])
            self.assertEqual(report["model"], "fake-agent")


if __name__ == "__main__":
    unittest.main()
