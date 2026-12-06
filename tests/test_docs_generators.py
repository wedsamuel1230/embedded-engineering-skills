#!/usr/bin/env python3
"""Tests for README and Mermaid generators."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "documentation-and-diagrams" / "scripts"))

import generate_diagram  # noqa: E402


class MermaidTests(unittest.TestCase):
    def test_switch_correlates_source_state(self) -> None:
        code = """
        switch (currentState) {
          case A:
            if (x) { currentState = B; }
            break;
          case B:
            currentState = C;
            break;
        }
        """
        states = ["A", "B", "C"]
        transitions = generate_diagram.extract_transitions(code, states)
        self.assertIn(("A", "B"), transitions)
        self.assertIn(("B", "C"), transitions)
        self.assertNotIn(("A", "C"), transitions)


class ReadmeTests(unittest.TestCase):
    def test_scanned_config_pin_appears_and_no_unconditional_vin(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            project.mkdir()
            (project / "config.h").write_text("#define LED_PIN 7\n", encoding="utf-8")
            output = Path(temp) / "README.md"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "skills" / "documentation-and-diagrams" / "scripts" / "generate_readme.py"),
                    "--scan",
                    str(project),
                    "--output",
                    str(output),
                    "--board",
                    "Arduino Uno",
                ],
                capture_output=True,
                text=True,
                cwd=ROOT,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            text = output.read_text(encoding="utf-8")
            self.assertIn("led_pin", text)
            self.assertIn("| 7 |", text)
            self.assertNotIn("VIN  5V", text)


if __name__ == "__main__":
    unittest.main()
