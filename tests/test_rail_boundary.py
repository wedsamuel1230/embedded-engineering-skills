#!/usr/bin/env python3
"""The power-rail boundary is derived from the inputs, not a fixed sentence.

Positive, negative and not-evaluable cases: a limit that is not supplied must
never read as a pass, and an input that violates a supplied limit must turn the
verdict to fail (and exit 1 under --strict).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "power-rail-design" / "scripts" / "rail_calculator.py"

BUCK = {
    "topology": "buck",
    "vin_min": 12.0,
    "vin_max": 24.0,
    "vout": 5.0,
    "i_out_max": 2.0,
    "efficiency": 0.88,
    "fsw_hz": 500000.0,
    "inductor_uh": 10.0,
    "load_cap_uf": 47.0,
    "units": {
        "vin_min": "V", "vin_max": "V", "vout": "V", "i_out_max": "A",
        "fsw_hz": "Hz", "inductor_uh": "uH", "load_cap_uf": "uF",
        "inductor_isat_a": "A", "vout_ripple_budget_v": "V",
    },
}


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )


def run_rail(rail: dict, *extra: str) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "rail.json"
        path.write_text(json.dumps(rail), encoding="utf-8")
        completed = run("--input", str(path), "--json", *extra)
    return completed.returncode, json.loads(completed.stdout)


def canonical_sha256(rail: dict) -> str:
    text = json.dumps(rail, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class RailBoundaryTests(unittest.TestCase):
    def test_buck_example_passes_with_both_limits(self) -> None:
        completed = run("--example", "buck", "--json")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        boundary = json.loads(completed.stdout)["boundary"]
        self.assertEqual(boundary["verdict"], "pass")
        self.assertEqual(boundary["evaluated"], 2)
        self.assertEqual(boundary["not_evaluable"], 0)
        statuses = {entry["id"]: entry["status"] for entry in boundary["checks"]}
        self.assertEqual(statuses, {"inductor_saturation": "pass", "output_ripple": "pass"})

    def test_saturation_failure_turns_verdict_and_strict_exit_red(self) -> None:
        rail = dict(BUCK, inductor_isat_a=2.0)
        code, result = run_rail(rail, "--strict")
        self.assertEqual(code, 1)
        boundary = result["boundary"]
        self.assertEqual(boundary["verdict"], "fail")
        checks = {entry["id"]: entry for entry in boundary["checks"]}
        self.assertEqual(checks["inductor_saturation"]["status"], "fail")
        self.assertGreaterEqual(
            checks["inductor_saturation"]["value"], checks["inductor_saturation"]["limit"]
        )
        # The limit that was not supplied stays unevaluated, never a pass.
        self.assertEqual(checks["output_ripple"]["status"], "not_evaluable")
        self.assertEqual(boundary["not_evaluable"], 1)

    def test_ldo_headroom_at_or_below_dropout_fails(self) -> None:
        rail = {
            "topology": "ldo",
            "vin_min": 3.3,
            "vin_max": 3.6,
            "vout": 3.3,
            "i_out_max": 0.25,
            "dropout_v": 0.35,
            "units": {"vin_min": "V", "vin_max": "V", "vout": "V", "i_out_max": "A", "dropout_v": "V"},
        }
        code, result = run_rail(rail, "--strict")
        self.assertEqual(code, 1)
        checks = {entry["id"]: entry for entry in result["boundary"]["checks"]}
        self.assertEqual(checks["headroom"]["status"], "fail")

    def test_no_limits_is_not_evaluable_not_pass(self) -> None:
        code, result = run_rail(dict(BUCK), "--strict")
        self.assertEqual(code, 0)
        boundary = result["boundary"]
        self.assertEqual(boundary["verdict"], "not_evaluable")
        self.assertEqual(boundary["evaluated"], 0)
        self.assertEqual(boundary["not_evaluable"], 2)
        for entry in boundary["checks"]:
            self.assertEqual(entry["status"], "not_evaluable")
            self.assertIsNone(entry["limit"])

    def test_example_limit_metadata_survives_into_checks(self) -> None:
        completed = run("--example", "buck", "--json")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        checks = {entry["id"]: entry for entry in json.loads(completed.stdout)["boundary"]["checks"]}
        self.assertNotEqual(checks["inductor_saturation"]["as_of"], "UNKNOWN")
        self.assertNotEqual(checks["inductor_saturation"]["fetched_at"], "UNKNOWN")

    def test_input_sha256_is_canonical_and_sensitive(self) -> None:
        reordered = {key: BUCK[key] for key in reversed(list(BUCK))}
        _, unordered_result = run_rail(BUCK)
        _, ordered_result = run_rail(reordered)
        self.assertEqual(unordered_result["input_sha256"], canonical_sha256(BUCK))
        self.assertEqual(ordered_result["input_sha256"], unordered_result["input_sha256"])
        _, bumped = run_rail(dict(BUCK, i_out_max=2.1))
        self.assertNotEqual(bumped["input_sha256"], unordered_result["input_sha256"])

    def test_receipt_names_its_criterion_version_and_canonicalization(self) -> None:
        _, result = run_rail(BUCK)
        self.assertEqual(result["boundary"]["boundary_version"], "2")
        self.assertIn("sort_keys", result["canonicalization"])
        check = result["boundary"]["checks"][0]
        for key in ("method", "range", "sample_point", "criterion_version", "as_of", "fetched_at"):
            self.assertIn(key, check)
        self.assertEqual(check["as_of"], "UNKNOWN")
        self.assertEqual(check["fetched_at"], "UNKNOWN")

    def test_missing_ambient_does_not_invent_a_junction_check(self) -> None:
        rail = {
            "topology": "ldo",
            "vin_min": 5.0,
            "vin_max": 5.5,
            "vout": 3.3,
            "i_out_max": 0.25,
            "dropout_v": 0.35,
            "theta_ja_c_per_w": 60.0,
            "max_junction_c": 85.0,
            "units": {
                "vin_min": "V", "vin_max": "V", "vout": "V", "i_out_max": "A",
                "dropout_v": "V", "theta_ja_c_per_w": "°C/W", "ambient_c": "°C",
                "max_junction_c": "°C",
            },
        }
        _, result = run_rail(rail)
        checks = {entry["id"]: entry for entry in result["boundary"]["checks"]}
        self.assertEqual(checks["junction"]["status"], "not_evaluable")
        self.assertIsNone(result["junction_estimate_c"])

    def test_missing_units_is_not_evaluable_with_unit_unknown(self) -> None:
        rail = {k: v for k, v in BUCK.items() if k != "units"}
        rail["inductor_isat_a"] = 3.0
        _, result = run_rail(rail)
        checks = {entry["id"]: entry for entry in result["boundary"]["checks"]}
        self.assertEqual(checks["inductor_saturation"]["status"], "not_evaluable")
        self.assertEqual(checks["inductor_saturation"]["code"], "UNIT_UNKNOWN")
        self.assertEqual(result["boundary"]["verdict"], "not_evaluable")

    def test_mismatched_unit_fails_with_unit_mismatch(self) -> None:
        rail = dict(BUCK, inductor_isat_a=3.0, vout_ripple_budget_v=0.05)
        rail["units"] = dict(BUCK["units"], i_out_max="mA")
        _, result = run_rail(rail)
        boundary = result["boundary"]
        self.assertEqual(boundary["verdict"], "fail")
        checks = {entry["id"]: entry for entry in boundary["checks"]}
        self.assertEqual(checks["inductor_saturation"]["status"], "fail")
        self.assertEqual(checks["inductor_saturation"]["code"], "UNIT_MISMATCH")

    def test_unmodelled_claims_stay_explicit(self) -> None:
        completed = run("--example", "ldo", "--json")
        boundary = json.loads(completed.stdout)["boundary"]
        joined = " ".join(boundary["not_modelled"]).lower()
        for needle in ("loop stability", "thermal", "inrush"):
            self.assertIn(needle, joined)


if __name__ == "__main__":
    unittest.main()
