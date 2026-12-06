#!/usr/bin/env python3
"""Regression tests for generated firmware style rules."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "runtime-and-control" / "scripts"))

import generate_snippet  # noqa: E402


class GeneratedCodeRulesTests(unittest.TestCase):
    def test_i2c_scanner_loop_uses_millis_not_delay(self) -> None:
        code = generate_snippet.generate_snippet("i2c", "esp32")
        loop = code.split("void loop()", 1)[1]
        self.assertNotIn("delay(", loop)
        self.assertIn("millis()", loop)
        self.assertIn("ARDUINO_ARCH_AVR", code)
        self.assertIn("ARDUINO_ARCH_RENESAS", code)

    def test_i2c_scan_begin_matches_the_architecture_wire_api(self) -> None:
        """Renesas Wire has no pin-argument begin(); generating it broke the R4 build."""
        for board in ("uno", "esp32", "rp2040"):
            with self.subTest(board=board):
                code = generate_snippet.generate_snippet("i2c", board)
                guard = code.split("void setup()", 1)[1].split("scanI2C();", 1)[0]
                if "Wire.begin(" in guard and "Wire.begin()" not in guard:
                    self.assertIn(
                        "ARDUINO_ARCH_RENESAS", guard,
                        f"{board}: two-argument Wire.begin() without the Renesas guard",
                    )

    def test_generated_environmental_pins_do_not_collide(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "env"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "skills" / "build-and-project-workflow" / "scripts" / "scaffold_project.py"),
                    "--type",
                    "environmental",
                    "--board",
                    "uno",
                    "--name",
                    "EnvTest",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            config = (output / "src" / "config.h").read_text(encoding="utf-8")
            self.assertIn("#define BUTTON_PIN 2", config)
            self.assertIn("#define DHT_PIN 4", config)
            platformio = (output / "platformio.ini").read_text(encoding="utf-8")
            self.assertIn("upload_speed = 115200", platformio)

    def test_variant_board_pins_are_not_classic_esp32(self) -> None:
        import re

        def branch(config: str, macro: str) -> str:
            marker = f"#elif defined({macro})"
            start = config.index(marker) + len(marker)
            rest = config[start:]
            ends = [rest.find("#elif"), rest.find("#else"), rest.find("#endif")]
            end = min(pos for pos in ends if pos >= 0)
            return rest[:end]

        with tempfile.TemporaryDirectory() as temp:
            for board, platform_board, macro in (
                ("esp32c6", "esp32-c6-devkitc-1", "ARDUINO_ESP32C6_DEV"),
                ("esp32c3", "esp32-c3-devkitc-02", "ARDUINO_ESP32C3_DEV"),
                ("esp32s3", "esp32-s3-devkitc-1", "ARDUINO_ESP32S3_DEV"),
                ("nano_esp32", "arduino_nano_esp32", "ARDUINO_NANO_ESP32"),
            ):
                output = Path(temp) / board
                subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / "skills" / "build-and-project-workflow" / "scripts" / "scaffold_project.py"),
                        "--type",
                        "iot",
                        "--board",
                        board,
                        "--name",
                        f"{board}Test",
                        "--output",
                        str(output),
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                platformio = (output / "platformio.ini").read_text(encoding="utf-8")
                self.assertIn(f"board = {platform_board}", platformio)
                config = (output / "src" / "config.h").read_text(encoding="utf-8")
                active = branch(config, macro)
                pins = {
                    name: int(re.search(rf"#define {name} (\d+)", active).group(1))
                    for name in ("LED_PIN", "BUTTON_PIN", "I2C_SDA", "I2C_SCL")
                }
                self.assertEqual(len(set(pins.values())), 4, pins)

    def test_robot_scan_is_split_into_timed_states(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "robot"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "skills" / "build-and-project-workflow" / "scripts" / "scaffold_project.py"),
                    "--type",
                    "robot",
                    "--board",
                    "uno",
                    "--name",
                    "RobotTest",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            main = (output / "src" / "main.ino").read_text(encoding="utf-8")
            self.assertIn("SCAN_LEFT", main)
            self.assertIn("SCAN_RIGHT", main)
            self.assertNotIn("delay(200)", main)
            self.assertNotIn("delay(5000)", main)

    def test_iot_template_has_no_blocking_delay(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "iot"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "skills" / "build-and-project-workflow" / "scripts" / "scaffold_project.py"),
                    "--type",
                    "iot",
                    "--board",
                    "esp32",
                    "--name",
                    "IotTest",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            main = (output / "src" / "main.ino").read_text(encoding="utf-8")
            self.assertNotIn("delay(", main)
            self.assertIn("vTaskDelay", main)
            self.assertTrue((output / "src" / "config.example.h").is_file())
            self.assertTrue((output / "src" / "config.h").is_file())
            gitignore = (output / ".gitignore").read_text(encoding="utf-8")
            self.assertIn("config.h", gitignore)
            readme = (output / "README.md").read_text(encoding="utf-8")
            self.assertIn("never commit", readme.lower())
            config = output / "src" / "config.h"
            config.write_text("// local secret\n", encoding="utf-8")
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "skills" / "build-and-project-workflow" / "scripts" / "scaffold_project.py"),
                    "--type",
                    "iot",
                    "--board",
                    "esp32",
                    "--name",
                    "IotTest",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(config.read_text(encoding="utf-8"), "// local secret\n")


if __name__ == "__main__":
    unittest.main()
