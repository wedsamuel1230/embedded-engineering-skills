#!/usr/bin/env python3
"""Tests for the curated parts catalog."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_parts import validate_parts  # noqa: E402

CATALOG = ROOT / "references" / "parts" / "index.json"
REQUIRED_IDS = {
    "bme280",
    "mpu6050",
    "ads1115",
    "ds18b20",
    "ams1117-3.3",
    "tps63020",
    "tp4056",
    "txs0108e",
    "pca9306",
    "drv8833",
    "l298n",
    "esp32-c6-wroom-1",
    "nrf52840",
    "raspberry-pi-5",
    "arduino-uno-q",
    "ina228",
    "max17048",
    "ch224k",
    "dw01a-fs8205a",
    "ao3400a",
    "usblc6-2sc6",
    "sn65hvd230",
    "max485",
    "sht45",
    "icm-42688-p",
}


class PartsCatalogTests(unittest.TestCase):
    def test_catalog_is_valid_and_covers_requested_parts(self) -> None:
        self.assertEqual(validate_parts(CATALOG), [])
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        ids = {part["id"] for part in data["parts"]}
        self.assertTrue(REQUIRED_IDS <= ids, REQUIRED_IDS - ids)

    def test_recommended_part_needs_lifecycle_and_package(self) -> None:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        data["parts"][0]["package"] = ""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "parts.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            errors = validate_parts(path)
        self.assertTrue(any("recommended part needs lifecycle and package" in error for error in errors), errors)

    def test_third_party_only_sources_are_rejected(self) -> None:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        target = next(part for part in data["parts"] if part["id"] == "ina228")
        target["sources"] = [
            "https://example.com/blog-post",
            "https://example.org/review",
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "parts.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            errors = validate_parts(path)
        self.assertTrue(
            any("manufacturer or official semiconductor host" in error for error in errors), errors
        )

    def test_part_number_must_appear_in_a_source_or_name(self) -> None:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        target = next(part for part in data["parts"] if part["id"] == "ina228")
        target["name"] = "Texas Instruments current monitor"
        target["sources"] = [
            "https://www.ti.com/product/ina226",
            "https://www.ti.com/lit/ds/symlink/ina226.pdf",
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "parts.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            errors = validate_parts(path)
        self.assertTrue(
            any("part number does not appear" in error for error in errors), errors
        )

    def test_duplicate_id_is_rejected(self) -> None:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        data["parts"].append(dict(data["parts"][0]))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "parts.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            errors = validate_parts(path)
        self.assertTrue(any("duplicate part id" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
