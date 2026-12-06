#!/usr/bin/env python3
"""Tests for the 3.0 board profiles: identity, aliases, logic level, resolution."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import resolve_board_profile as resolver  # noqa: E402
import validate_board_references as board_validator  # noqa: E402

INDEX = json.loads((ROOT / "references/boards/index.json").read_text(encoding="utf-8"))
PROFILES = {entry["id"]: entry for entry in INDEX["profiles"]}

NEW_PROFILES = {
    "esp32-c5-devkitc-1": {
        "logic_level": "3.3 V",
        "profile_type": "bounded-variant-family",
        "alias": "ESP32-C5 DevKitC",
        "required": ["devkit_revision", "module_suffix", "flash_population"],
    },
    "esp32-h2-devkitm-1": {
        "logic_level": "3.3 V",
        "profile_type": "bounded-variant-family",
        "alias": "ESP32-H2-DevKitM-1",
        "required": ["module_variant", "flash_population"],
    },
    "esp32-p4x-function-ev-board": {
        "logic_level": "3.3 V",
        "profile_type": "exact-board",
        "alias": "ESP32-P4X-Function-EV-Board",
        "required": ["board_revision", "chip_revision"],
    },
    "raspberry-pi-cm5": {
        "logic_level": "3.3 V",
        "profile_type": "bounded-variant-family",
        "alias": "Compute Module 5",
        "required": ["ram_variant", "storage_variant", "wireless_variant", "carrier_revision"],
    },
}


class BoardProfileTests(unittest.TestCase):
    def test_new_profiles_are_indexed_with_identity_contracts(self) -> None:
        for profile_id, expected in NEW_PROFILES.items():
            with self.subTest(profile_id=profile_id):
                entry = PROFILES[profile_id]
                self.assertEqual(entry["logic_level"], expected["logic_level"])
                contract = entry["identity_contract"]
                self.assertEqual(contract["profile_type"], expected["profile_type"])
                self.assertEqual(
                    contract["required_for_pin_advice"], expected["required"]
                )
                self.assertEqual(
                    contract["required_for_electrical_advice"],
                    entry["identity_contract"]["required_for_electrical_advice"],
                )
                self.assertTrue(entry["evidence"]["physical_status"] == "unverified")
                self.assertTrue(
                    entry["evidence"]["source_confidence"].startswith("primary-source-backed")
                )
                profile = (ROOT / "references/boards" / entry["path"]).read_text(encoding="utf-8")
                for source in entry["sources"]:
                    self.assertIn(source, profile)

    def test_aliases_resolve_to_exactly_one_profile(self) -> None:
        for profile_id, expected in NEW_PROFILES.items():
            with self.subTest(profile_id=profile_id):
                result = resolver.resolve_profile(INDEX, expected["alias"], purpose="lookup")
                self.assertEqual(result["status"], "resolved", result)
                self.assertEqual(
                    [match["id"] for match in result["matches"]], [profile_id]
                )

    def test_variant_query_still_requires_disambiguators(self) -> None:
        result = resolver.resolve_profile(INDEX, "Raspberry Pi CM5", purpose="pin")
        self.assertEqual(result["status"], "needs-disambiguation")
        self.assertEqual(
            result["required_disambiguators"],
            NEW_PROFILES["raspberry-pi-cm5"]["required"],
        )

    def test_board_reference_validator_accepts_the_profile_set(self) -> None:
        errors, count = board_validator.collect_errors(ROOT)
        self.assertEqual(errors, [])
        self.assertEqual(count, len(PROFILES))


if __name__ == "__main__":
    unittest.main()
