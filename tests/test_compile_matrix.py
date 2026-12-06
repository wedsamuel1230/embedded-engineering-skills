#!/usr/bin/env python3
"""Tests for compile-matrix target discovery and command construction."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_compile_matrix as matrix  # noqa: E402


class CompileMatrixTests(unittest.TestCase):
    def test_expected_targets_exist(self) -> None:
        self.assertIn("snippet-i2c-uno", matrix.TARGETS)
        self.assertIn("snippet-i2c-esp32", matrix.TARGETS)
        self.assertIn("project-robot-uno", matrix.TARGETS)
        self.assertIn("project-iot-esp32", matrix.TARGETS)
        self.assertIn("ota-esp32", matrix.TARGETS)
        self.assertIn("snippet-i2c-unor4", matrix.TARGETS)
        self.assertIn("project-robot-rp2040", matrix.TARGETS)
        self.assertIn("project-iot-esp32c3", matrix.TARGETS)

    def test_arduino_target_command_uses_fqbn_and_output_dir(self) -> None:
        target = matrix.TARGETS["snippet-i2c-uno"]
        command = matrix.compile_command("snippet-i2c-uno", target, Path("/tmp/sketch"), Path("/tmp/build"))
        self.assertEqual(command[0], "arduino-cli")
        self.assertIn("arduino:avr:uno", command)
        self.assertIn(str(Path("/tmp/build")), command)

    def test_project_target_command_uses_pio(self) -> None:
        target = matrix.TARGETS["project-robot-uno"]
        command = matrix.compile_command("project-robot-uno", target, Path("/tmp/project"), Path("/tmp/build"))
        self.assertEqual(command[:3], ["pio", "run", "-d"])

    def test_new_arduino_target_uses_the_renesas_fqbn(self) -> None:
        target = matrix.TARGETS["snippet-i2c-unor4"]
        command = matrix.compile_command("snippet-i2c-unor4", target, Path("/tmp/sketch"), Path("/tmp/build"))
        self.assertEqual(command[0], "arduino-cli")
        self.assertIn("arduino:renesas_uno:minima", command)

    def test_new_pio_targets_use_their_own_board_flags(self) -> None:
        for name, board in (("project-robot-rp2040", "rp2040"), ("project-iot-esp32c3", "esp32c3")):
            with self.subTest(target=name):
                target = matrix.TARGETS[name]
                self.assertEqual(target["board"], board)
                command = matrix.compile_command(name, target, Path("/tmp/project"), Path("/tmp/build"))
                self.assertEqual(command[:3], ["pio", "run", "-d"])

    def test_every_target_script_asset_exists(self) -> None:
        for attribute in ("SNIPPET", "SCAFFOLD", "OTA"):
            with self.subTest(asset=attribute):
                path = getattr(matrix, attribute)
                self.assertTrue(path.is_file(), path)

    def test_list_cli(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "run_compile_matrix.py"), "--list"],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertIn("ota-esp32", completed.stdout)
        self.assertIn("snippet-i2c-esp32", completed.stdout)


if __name__ == "__main__":
    unittest.main()
