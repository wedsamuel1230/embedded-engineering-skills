#!/usr/bin/env python3
"""Behavior tests for the maker planning, wiring, soak, OTA, and claim tools."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "embedded-project-router" / "scripts"))

import maker_tools as mt  # noqa: E402


def project(**overrides):
    data = {
        "project": "desk-node",
        "board": "esp32-devkit",
        "identity": {
            "devkit_revision": "DevKitC V4",
            "wroom_suffix": "WROOM-32E",
            "flash_population": "4MB",
        },
        "supply": {"source": "usb-5v", "voltage": 5.0, "current_limit_ma": 500},
        "peripherals": [
            {
                "name": "BME280",
                "interface": "i2c",
                "voltage": 3.3,
                "current_ma": 0.7,
                "duty_cycle_percent": 10,
                "pins": {"SDA": 21, "SCL": 22},
            }
        ],
        "connectivity": {"wifi": True},
        "firmware": {"toolchain": "Arduino CLI", "framework": "Arduino"},
    }
    data.update(overrides)
    return data


class FeasibilityTests(unittest.TestCase):
    def test_clean_project_is_ready_for_bench(self) -> None:
        report = mt.feasibility(project())
        self.assertEqual(report.verdict, "ready-for-bench")
        self.assertFalse([risk for risk in report.risks if risk.severity == "blocker"])

    def test_5v_sensor_on_3v3_board_is_blocked(self) -> None:
        data = project()
        data["peripherals"][0]["voltage"] = 5.0
        report = mt.feasibility(data)
        self.assertEqual(report.verdict, "blocked")
        self.assertTrue(any("level shifter" in risk.message for risk in report.risks))

    def test_5v_board_driving_3v3_input_is_flagged(self) -> None:
        data = project(board="arduino-uno-r3")
        data["peripherals"][0]["voltage"] = 3.3
        data["peripherals"][0]["signal_direction"] = "input"
        report = mt.feasibility(data)
        self.assertTrue(any("drives 5 V logic" in risk.message or "5 V logic" in risk.message for risk in report.risks))

    def test_c3_strapping_pin_is_flagged(self) -> None:
        data = project(board="esp32-c3-devkitc-02")
        data["peripherals"][0]["pins"] = {"SDA": 8, "SCL": 9}
        report = mt.feasibility(data)
        self.assertTrue(any("strapping" in risk.message for risk in report.risks))

    def test_duplicate_pin_is_blocked(self) -> None:
        data = project()
        data["peripherals"].append(
            {"name": "button", "interface": "gpio", "voltage": 3.3, "current_ma": 0.1, "pins": {"signal": 21}}
        )
        report = mt.feasibility(data)
        self.assertTrue(any("used by both" in risk.message for risk in report.risks))

    def test_adc2_with_wifi_is_blocked(self) -> None:
        data = project()
        data["peripherals"].append(
            {"name": "pot", "interface": "adc", "voltage": 3.3, "current_ma": 0.1, "pins": {"wiper": 25}}
        )
        report = mt.feasibility(data)
        self.assertTrue(any("ADC2" in risk.message for risk in report.risks))

    def test_experiments_are_capped_at_three(self) -> None:
        report = mt.feasibility(project())
        self.assertEqual(len(report.experiments), 3)

    def test_generic_board_name_is_ambiguous(self) -> None:
        data = project(board="esp32")
        report = mt.feasibility(data)
        self.assertEqual(report.verdict, "blocked")
        self.assertTrue(any("ambiguous" in risk.message for risk in report.risks))


class WiringTests(unittest.TestCase):
    def test_mermaid_contains_board_and_peripheral_edges(self) -> None:
        text = mt.mermaid_wiring(project())
        self.assertIn("flowchart LR", text)
        self.assertIn("BME280", text)
        self.assertIn("SDA GPIO21", text)

    def test_duplicate_pins_are_reported(self) -> None:
        data = project()
        data["peripherals"].append(
            {"name": "button", "interface": "gpio", "voltage": 3.3, "pins": {"signal": 21}}
        )
        self.assertEqual(mt.wiring_data(data)["duplicates"], [21])


class SoakTests(unittest.TestCase):
    def test_poweron_reset_is_not_a_reset_event(self) -> None:
        report = mt.soak_report(
            "rst:0x1 (POWERON_RESET)\nboot_id=abc\nfree_heap=70000\n",
            min_heap=60000,
            max_resets=0,
            max_brownouts=0,
            require_boot_id=True,
        )
        self.assertTrue(report["passed"], report)

    def test_clean_log_passes(self) -> None:
        text = "boot_id=abc boot_count=2\nfree_heap=100000\nlevel=INFO event=boot\n"
        result = mt.soak_report(text, min_heap=60000, max_resets=0, max_brownouts=0, require_boot_id=True)
        self.assertTrue(result["passed"], result["failures"])

    def test_brownout_panic_and_heap_floor_fail(self) -> None:
        text = (
            "boot_id=abc boot_count=2\n"
            "free_heap=42000\n"
            "rst:0x1 (POWERON_RESET)\n"
            "Guru Meditation Error\n"
            "brownout detector was triggered\n"
            "Task watchdog got triggered\n"
        )
        result = mt.soak_report(text, min_heap=60000, max_resets=0, max_brownouts=0, require_boot_id=True)
        self.assertFalse(result["passed"])
        self.assertTrue(any("brownout" in item for item in result["failures"]))
        self.assertTrue(any("panic" in item for item in result["failures"]))
        self.assertTrue(any("heap" in item for item in result["failures"]))

    def test_brownout_threshold_is_honored(self) -> None:
        text = "brownout\nbrownout\n"
        self.assertTrue(
            mt.soak_report(text, min_heap=None, max_resets=0, max_brownouts=2, require_boot_id=False)["passed"]
        )

    def test_repeated_same_reason_resets_are_counted_as_events(self) -> None:
        text = "rst:0x3 (RTC_SW_SYS_RESET)\nrst:0x3 (RTC_SW_SYS_RESET)\n"
        result = mt.soak_report(text, min_heap=None, max_resets=1, max_brownouts=0, require_boot_id=False)
        self.assertFalse(result["passed"])
        self.assertTrue(any("reset event" in item for item in result["failures"]))

    def test_missing_heap_when_floor_requested_is_a_failure(self) -> None:
        result = mt.soak_report("boot_id=a\n", min_heap=60000, max_resets=0, max_brownouts=0, require_boot_id=True)
        self.assertFalse(result["passed"])
        self.assertTrue(any("no heap samples" in item for item in result["failures"]))

    def test_non_esp_reset_reason_is_counted(self) -> None:
        result = mt.soak_report(
            "reset_reason=POR\nreset_reason=POR\n",
            min_heap=None,
            max_resets=1,
            max_brownouts=0,
            require_boot_id=False,
        )
        self.assertFalse(result["passed"])
        self.assertTrue(any("reset event" in item for item in result["failures"]))

    def test_brownout_zero_is_not_an_event(self) -> None:
        result = mt.soak_report(
            "brownout=0\nbrownout: none\n",
            min_heap=None,
            max_resets=0,
            max_brownouts=0,
            require_boot_id=False,
        )
        self.assertTrue(result["passed"], result["failures"])

    def test_hardfault_is_a_panic(self) -> None:
        result = mt.soak_report(
            "HardFault at 0x08001234\n",
            min_heap=None,
            max_resets=0,
            max_brownouts=0,
            require_boot_id=False,
        )
        self.assertFalse(result["passed"])
        self.assertTrue(any("panic" in item for item in result["failures"]))


class OtaScaffoldTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def test_scaffold_uses_an_arduino_sketch_folder_and_no_hardcoded_secret(self) -> None:
        output = Path(self.temp.name) / "ota"
        files = mt.make_ota_scaffold(output, "owner", "repo", "1.2.3")
        sketch_dir = output / "ota_github"
        self.assertTrue((sketch_dir / "ota_github.ino").is_file())
        self.assertTrue((sketch_dir / "ota_github.h").is_file())
        self.assertTrue((sketch_dir / "ota_ca.h").is_file())
        self.assertTrue((output / "README.md").is_file())
        header = (sketch_dir / "ota_github.h").read_text(encoding="utf-8")
        self.assertIn('#include "ota_ca.h"', header)
        self.assertIn('#define OTA_VERSION "1.2.3"', header)
        self.assertIn('endsWith(".bin")', header)
        self.assertIn("configTime", header)
        self.assertIn("mbedtls_sha256", header)
        self.assertIn('startsWith("sha256:")', header)
        self.assertNotIn("delay(", header)
        self.assertNotIn("ghp_", header)
        self.assertEqual(len(files), 4)

    def test_scaffold_supports_a_relative_output_path(self) -> None:
        import os

        previous = Path.cwd()
        try:
            os.chdir(self.temp.name)
            files = mt.make_ota_scaffold(Path("build/ota"), "owner", "repo", "1.2.3")
            self.assertTrue((Path("build/ota/ota_github/ota_github.ino")).is_file())
            self.assertTrue((Path("build/ota/README.md")).is_file())
            for path in files:
                self.assertEqual(path.parts[:2], ("build", "ota"))
        finally:
            os.chdir(previous)


class EnclosureTests(unittest.TestCase):
    def test_project_enclosure_writes_wrapper_and_cutout(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            data = project(
                mechanical={
                    "enclosure": True,
                    "connectors": [{"name": "USB-C", "wall": "left", "width_mm": 9, "height_mm": 3}],
                }
            )
            paths = mt.enclosure_from_project(data, Path(temp) / "case")
            wrapper = (Path(temp) / "case" / "enclosure_project.scad").read_text(encoding="utf-8")
            base = (Path(temp) / "case" / "enclosure.scad").read_text(encoding="utf-8")
            self.assertEqual(len(paths), 2)
            self.assertIn("use <enclosure.scad>", wrapper)
            self.assertIn("USB-C", wrapper)
            self.assertIn("connector_cutouts", wrapper)
            self.assertNotIn("\\n", wrapper)
            self.assertIn("module display_cutout()", base)
            self.assertIn("module standoffs()", base)
            self.assertIn("module vent_slots()", base)
            self.assertIn("module cable_hole()", base)


class ClaimAuditTests(unittest.TestCase):
    def test_simulation_claim_needs_a_passed_t3_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "sim.json").write_text(
                json.dumps({"passed": True, "fixtures": [{"simulation_status": "passed"}]}), encoding="utf-8"
            )
            report = mt.claim_audit(
                {
                    "project": "x",
                    "claims": [
                        {
                            "id": "sim",
                            "claim": "button toggles LED",
                            "stage": "simulation",
                            "status": "verified",
                            "evidence": "sim.json",
                        }
                    ],
                },
                base,
            )
            self.assertTrue(report["passed"])

    def test_electrical_claim_with_a_photo_only_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "photo.jpg").write_text("not a real photo", encoding="utf-8")
            report = mt.claim_audit(
                {
                    "project": "x",
                    "claims": [
                        {
                            "id": "rail",
                            "claim": "3V3 rail is stable",
                            "stage": "hardware",
                            "status": "verified",
                            "evidence": "photo.jpg",
                            "evidence_kind": "photo",
                            "electrical": True,
                        }
                    ],
                },
                base,
            )
            self.assertFalse(report["passed"])
            self.assertTrue(any("measurement/scope/meter" in reason for reason in report["claims"][0]["reasons"]))

    def test_blocked_claim_needs_a_reason(self) -> None:
        report = mt.claim_audit(
            {"claims": [{"id": "p", "stage": "hardware", "status": "blocked"}]},
            Path("."),
        )
        self.assertFalse(report["passed"])

    def test_ledger_with_no_verified_claim_is_incomplete(self) -> None:
        report = mt.claim_audit(
            {"claims": [{"id": "p", "stage": "build", "status": "unverified"}]},
            Path("."),
        )
        self.assertFalse(report["passed"])
        self.assertEqual(report["verified_claims"], 0)

    def test_evidence_path_cannot_escape_the_claims_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp) / "claims"
            base.mkdir()
            outside = Path(temp) / "outside.json"
            outside.write_text(json.dumps({"passed": True, "fixtures": [{"simulation_status": "passed"}]}), encoding="utf-8")
            report = mt.claim_audit(
                {
                    "claims": [
                        {
                            "id": "sim",
                            "stage": "simulation",
                            "status": "verified",
                            "evidence": "../outside.json",
                        }
                    ]
                },
                base,
            )
            self.assertFalse(report["passed"])
            self.assertTrue(any("escapes" in reason for reason in report["claims"][0]["reasons"]))

    def test_simulation_claim_can_require_a_named_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "sim.json").write_text(
                json.dumps({"passed": True, "fixtures": [{"id": "other", "simulation_status": "passed"}]}),
                encoding="utf-8",
            )
            report = mt.claim_audit(
                {
                    "claims": [
                        {
                            "id": "sim",
                            "stage": "simulation",
                            "status": "verified",
                            "evidence": "sim.json",
                            "fixture_id": "esp32-blink-button",
                        }
                    ]
                },
                base,
            )
            self.assertFalse(report["passed"])
            self.assertTrue(any("fixture named" in reason for reason in report["claims"][0]["reasons"]))


class BoardSelectionTests(unittest.TestCase):
    def test_wireless_3v3_selection_only_returns_matching_profiles(self) -> None:
        report = mt.select_boards(
            {"logic_level": "3.3 V", "wireless": True, "buses": ["i2c"], "adc": True}
        )
        self.assertTrue(report["passed"])
        for item in report["candidates"]:
            self.assertEqual(mt.parse_voltage(item["logic_level"]), 3.3)
            self.assertTrue({"wifi", "ble", "wifi-variant", "ble-variant"} & set(item["capability_tags"]))

    def test_impossible_requirements_return_empty(self) -> None:
        report = mt.select_boards({"logic_level": "1.2 V", "wireless": True})
        self.assertFalse(report["passed"])
        self.assertEqual(report["candidates"], [])


if __name__ == "__main__":
    unittest.main()


class HardwareSelectionTests(unittest.TestCase):
    def test_sensor_target_returns_i2c_parts(self) -> None:
        report = mt.select_hardware(
            {"target_type": "sensor", "interfaces": ["i2c"], "voltage": "3.3 V"}
        )
        ids = {item["id"] for item in report["candidates"]}
        self.assertTrue({"bme280", "mpu6050", "ads1115"} <= ids, ids)
        self.assertNotIn("l298n", ids)

    def test_sbc_target_returns_pi5_and_uno_q(self) -> None:
        report = mt.select_hardware({"target_type": "sbc"})
        ids = {item["id"] for item in report["candidates"]}
        self.assertIn("raspberry-pi-5", ids)
        self.assertIn("arduino-uno-q", ids)

    def test_missing_target_type_is_explicit(self) -> None:
        report = mt.select_hardware({"logic_level": "3.3 V"})
        self.assertFalse(report["passed"])
        self.assertTrue(report["needs_target_type"])
        self.assertEqual(report["candidates"], [])

    def test_board_target_preserves_board_filter(self) -> None:
        report = mt.select_hardware(
            {"target_type": "board", "logic_level": "3.3 V", "wireless": True, "buses": ["i2c"]}
        )
        self.assertTrue(report["passed"])
        self.assertEqual(report["target_type"], "board")
        for item in report["candidates"]:
            self.assertTrue({"wifi", "ble", "wifi-variant", "ble-variant"} & set(item["capability_tags"]))
