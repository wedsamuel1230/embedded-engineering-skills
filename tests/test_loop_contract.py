#!/usr/bin/env python3
"""Tests for the durable loop contract and validator."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_arduino_evals import validate_loop_artifacts  # noqa: E402

FIXTURE = ROOT / "evals" / "fixtures" / "loop-engine"


class LoopContractTests(unittest.TestCase):
    def test_valid_fixture_passes(self) -> None:
        state = json.loads((FIXTURE / "loop-state.json").read_text(encoding="utf-8"))
        ledger = (FIXTURE / "experiment-log.jsonl").read_text(encoding="utf-8")
        self.assertEqual(validate_loop_artifacts(state, ledger, FIXTURE), [])

    def test_keep_with_open_hardware_gate_fails(self) -> None:
        state = json.loads((FIXTURE / "loop-state.json").read_text(encoding="utf-8"))
        ledger = (FIXTURE / "experiment-log.jsonl").read_text(encoding="utf-8").replace(
            '"acceptance_decision":"revert"', '"acceptance_decision":"keep"'
        )
        errors = validate_loop_artifacts(state, ledger, FIXTURE)
        self.assertTrue(any("keeps a candidate with an open gate" in error for error in errors))

    def test_missing_evidence_path_fails(self) -> None:
        state = json.loads((FIXTURE / "loop-state.json").read_text(encoding="utf-8"))
        state["baseline"]["evidence_paths"] = [".arduino/evidence/build/missing.txt"]
        ledger = (FIXTURE / "experiment-log.jsonl").read_text(encoding="utf-8")
        errors = validate_loop_artifacts(state, ledger, FIXTURE)
        self.assertTrue(any("evidence path does not exist" in error for error in errors))

    def test_wrapper_runs_on_fixture(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "skills" / "embedded-project-router" / "scripts" / "validate_loop.py"),
                "--state",
                str(FIXTURE / "loop-state.json"),
                "--ledger",
                str(FIXTURE / "experiment-log.jsonl"),
            ],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("pass", completed.stdout)


if __name__ == "__main__":
    unittest.main()
