#!/usr/bin/env python3
"""Tests for regulator-aware battery runtime."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "power-and-battery-systems" / "scripts"))

from calculate_power import ComponentEntry, PowerBudget  # noqa: E402


class PowerBudgetTests(unittest.TestCase):
    def test_boost_conversion_reduces_runtime(self) -> None:
        budget = PowerBudget(system_voltage=5.0, converter_efficiency=0.85)
        budget.components.append(ComponentEntry("load", "active", 100.0, 5.0))
        result = budget.calculate_battery_life("LiPo_1000")
        naive_hours = 1000 / budget.total_current_with_margin_ma
        self.assertLess(result["runtime_hours"], naive_hours)
        self.assertGreater(result["battery_current_ma"], budget.total_current_with_margin_ma)

    def test_regulator_quiescent_current_is_added(self) -> None:
        base = PowerBudget(system_voltage=3.3, converter_efficiency=0.85)
        base.components.append(ComponentEntry("load", "sleep", 1.0, 3.3))
        with_iq = PowerBudget(system_voltage=3.3, converter_efficiency=0.85, regulator_quiescent_ma=5.0)
        with_iq.components.append(ComponentEntry("load", "sleep", 1.0, 3.3))
        self.assertLess(
            with_iq.calculate_battery_life("LiPo_1000")["runtime_hours"],
            base.calculate_battery_life("LiPo_1000")["runtime_hours"],
        )

    def test_cr2032_rejects_esp32_peak_current(self) -> None:
        budget = PowerBudget(system_voltage=3.3, converter_type="ldo", converter_dropout_v=0.1)
        budget.components.append(ComponentEntry("esp32", "active_wifi_tx", 260.0, 3.3, duty_cycle_percent=10))
        result = budget.calculate_battery_life("CR2032")
        self.assertFalse(result["suitable"])
        self.assertTrue(any("pack limit" in failure for failure in result["failures"]))

    def test_ldo_dropout_is_rejected(self) -> None:
        budget = PowerBudget(system_voltage=3.3, converter_type="ldo", converter_dropout_v=0.5)
        budget.components.append(ComponentEntry("load", "active", 10.0, 3.3))
        result = budget.calculate_battery_life("LiPo_1000")
        self.assertFalse(result["suitable"])
        self.assertTrue(any("dropout" in failure for failure in result["failures"]))

    def test_boost_allows_lower_battery_voltage(self) -> None:
        budget = PowerBudget(system_voltage=5.0, converter_type="boost")
        budget.components.append(ComponentEntry("load", "active", 10.0, 5.0))
        result = budget.calculate_battery_life("LiPo_1000")
        self.assertTrue(result["suitable"], result["failures"])

    def test_recommendations_exclude_unsuitable_packs(self) -> None:
        budget = PowerBudget(system_voltage=3.3, converter_type="ldo", converter_dropout_v=0.1)
        budget.components.append(ComponentEntry("esp32", "active_wifi_tx", 260.0, 3.3, duty_cycle_percent=10))
        names = [item["battery"] for item in budget.recommend_batteries(min_hours=1)]
        self.assertNotIn("CR2032", names)

    def test_efficiency_is_clamped(self) -> None:
        budget = PowerBudget(system_voltage=3.3, converter_efficiency=0)
        budget.components.append(ComponentEntry("load", "active", 10.0, 3.3))
        result = budget.calculate_battery_life("LiPo_1000")
        self.assertGreater(result["converter_efficiency"], 0)
        self.assertGreater(result["runtime_hours"], 0)


if __name__ == "__main__":
    unittest.main()
