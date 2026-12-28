#!/usr/bin/env python3
"""Critical-length, termination, and crosstalk estimates for digital nets.

Standard library only. These are rule-of-thumb design checks built from the
printed formulas; they are not a field solver and not a measurement.

Example:
    python3 scripts/critical_length.py --rise-ns 1.5 --length-mm 120 --er 4.2
    python3 scripts/critical_length.py --interactive-json net.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

C_M_PER_S = 299_792_458.0


def delays(rise_ns: float, er: float, length_mm: float) -> dict:
    velocity = C_M_PER_S / math.sqrt(er)
    tpd_s_per_m = 1.0 / velocity
    rise_length_mm = (rise_ns * 1e-9) * velocity * 1000.0
    critical_mm = rise_length_mm / 6.0
    lumped_limit_mm = rise_length_mm / 2.0
    one_way_ps = length_mm * tpd_s_per_m * 1e12
    return {
        "velocity_m_per_s": round(velocity, 0),
        "delay_ps_per_mm": round(tpd_s_per_m * 1e12 * 1e-3, 2),
        "rise_length_mm": round(rise_length_mm, 1),
        "critical_length_mm": round(critical_mm, 1),
        "lumped_limit_mm": round(lumped_limit_mm, 1),
        "length_mm": length_mm,
        "one_way_delay_ps": round(one_way_ps, 1),
    }


def termination_check(rise_ns: float, er: float, length_mm: float, z0_ohm: float | None, driver_ohm: float | None, multidrop: bool) -> dict:
    geometry = delays(rise_ns, er, length_mm)
    needs = length_mm > geometry["critical_length_mm"]
    result = {
        **geometry,
        "termination_required": needs,
        "style": None,
        "series_ohm": None,
        "parallel_ohm": z0_ohm,
        "reason": "length is below the rule-of-thumb critical length; treat as lumped"
        if not needs
        else "length exceeds the rule-of-thumb critical length",
    }
    if needs:
        if multidrop:
            result["style"] = "parallel (multi-drop bus)"
        else:
            result["style"] = "series back-match at the driver"
            if z0_ohm is not None and driver_ohm is not None:
                result["series_ohm"] = max(0.0, round(z0_ohm - driver_ohm, 1))
        result["reason"] += "; reflections arrive inside the rise time"
    return result


def crosstalk_ratio(spacing_mm: float, height_mm: float) -> dict:
    if height_mm <= 0:
        raise ValueError("trace height must be positive")
    ratio = spacing_mm / height_mm
    coupling = 1.0 / (1.0 + ratio ** 2)
    return {
        "spacing_to_height": round(ratio, 2),
        "first_order_coupling": round(coupling, 3),
        "verdict": "acceptable" if ratio >= 3 else "increase spacing or add a ground guard",
        "rule": "coupling ~ 1 / (1 + (s/h)^2); the 3W rule corresponds to s >= 3h",
    }


def microstrip_z0(width_mm: float, height_mm: float, thickness_mm: float, er: float) -> float:
    if width_mm <= 0 or height_mm <= 0:
        raise ValueError("trace width and dielectric height must be positive")
    return 87.0 / math.sqrt(er + 1.41) * math.log(5.98 * height_mm / (0.8 * width_mm + thickness_mm))


BOUNDARY_VERSION = "1"


def boundary_checks(net: dict, result: dict) -> list[dict]:
    checks: list[dict] = []
    length = result["length_mm"]
    critical = result["critical_length_mm"]
    over = length > critical
    checks.append(
        {
            "id": "termination",
            "value": length,
            "limit": critical,
            "limit_field": "critical_length_mm",
            "status": "fail" if over else "pass",
            "code": None,
            "method": "critical_length_mm = rise_length_mm / 6",
            "range": "mm",
            "sample_point": "length_mm, rise_ns, er",
            "criterion_version": BOUNDARY_VERSION,
            "note": (
                "length exceeds the rule-of-thumb critical length; termination required"
                if over
                else "length is below the critical length; treat as lumped"
            ),
        }
    )
    spacing = net.get("spacing_mm")
    height = net.get("height_mm")
    if spacing is not None and height is not None and float(height) > 0:
        ratio = result["crosstalk"]["spacing_to_height"]
        checks.append(
            {
                "id": "crosstalk_3w",
                "value": ratio,
                "limit": 3.0,
                "limit_field": "3w_rule_s_over_h",
                "status": "pass" if ratio >= 3.0 else "fail",
                "code": None,
                "method": "spacing_to_height = spacing_mm / height_mm",
                "range": "ratio (s/h)",
                "sample_point": "spacing_mm, height_mm",
                "criterion_version": BOUNDARY_VERSION,
                "note": "s/h >= 3 keeps first-order coupling at or below 10 percent",
            }
        )
    else:
        checks.append(
            {
                "id": "crosstalk_3w",
                "value": None,
                "limit": 3.0,
                "limit_field": "3w_rule_s_over_h",
                "status": "not_evaluable",
                "code": None,
                "method": "spacing_to_height = spacing_mm / height_mm",
                "range": "ratio (s/h)",
                "sample_point": "spacing_mm, height_mm",
                "criterion_version": BOUNDARY_VERSION,
                "note": "input needs spacing_mm and height_mm",
            }
        )
    return checks


def evaluate(net: dict) -> dict:
    for key in ("rise_ns", "length_mm"):
        if key not in net:
            raise ValueError(f"missing net field: {key}")
    assumptions: list[str] = []
    if "er" in net:
        er = float(net["er"])
    else:
        er = 4.2
        assumptions.append("er default 4.2 (FR-4)")
    result = termination_check(
        float(net["rise_ns"]),
        er,
        float(net["length_mm"]),
        net.get("z0_ohm"),
        net.get("driver_ohm"),
        bool(net.get("multidrop", False)),
    )
    if "spacing_mm" in net and "height_mm" in net:
        result["crosstalk"] = crosstalk_ratio(float(net["spacing_mm"]), float(net["height_mm"]))
    if all(key in net for key in ("width_mm", "height_mm")):
        if "thickness_mm" in net:
            thickness_mm = float(net["thickness_mm"])
        else:
            thickness_mm = 0.035
            assumptions.append("thickness_mm default 0.035 mm (1 oz copper)")
        result["microstrip_z0_ohm"] = round(
            microstrip_z0(float(net["width_mm"]), float(net["height_mm"]), thickness_mm, er),
            1,
        )
    result["assumptions"] = assumptions
    checks = boundary_checks(net, result)
    statuses = [entry["status"] for entry in checks]
    evaluated = sum(1 for status in statuses if status != "not_evaluable")
    if "fail" in statuses:
        verdict = "fail"
    elif evaluated:
        verdict = "pass"
    else:
        verdict = "not_evaluable"
    result["boundary"] = {
        "verdict": verdict,
        "boundary_version": BOUNDARY_VERSION,
        "evaluated": evaluated,
        "not_evaluable": statuses.count("not_evaluable"),
        "checks": checks,
        "not_modelled": [
            "Rule-of-thumb estimate. Real impedance, crosstalk, and eye behaviour need "
            "the stackup, a field solver, and a measurement on the fabricated board."
        ],
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rise-ns", type=float)
    parser.add_argument("--length-mm", type=float)
    parser.add_argument("--er", type=float, help="substrate relative permittivity (default 4.2, listed in assumptions)")
    parser.add_argument("--z0", type=float, dest="z0_ohm")
    parser.add_argument("--driver-ohm", type=float)
    parser.add_argument("--multidrop", action="store_true")
    parser.add_argument("--spacing-mm", type=float)
    parser.add_argument("--height-mm", type=float)
    parser.add_argument("--width-mm", type=float)
    parser.add_argument("--interactive-json", type=Path, help="JSON net description")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.interactive_json:
        try:
            net = json.loads(args.interactive_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read net: {exc}", file=sys.stderr)
            return 2
    elif args.rise_ns is not None and args.length_mm is not None:
        net = {
            "rise_ns": args.rise_ns,
            "length_mm": args.length_mm,
            "er": args.er,
            "z0_ohm": args.z0_ohm,
            "driver_ohm": args.driver_ohm,
            "multidrop": args.multidrop,
            "spacing_mm": args.spacing_mm,
            "height_mm": args.height_mm,
            "width_mm": args.width_mm,
        }
        net = {key: value for key, value in net.items() if value is not None}
    else:
        parser.print_help()
        return 2
    try:
        result = evaluate(net)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for key, value in result.items():
            if key == "boundary":
                print(f"boundary: verdict={value['verdict']} (version {value['boundary_version']})")
                for entry in value["checks"]:
                    limit = "" if entry["limit"] is None else f" vs {entry['limit']}"
                    print(
                        f"  {entry['id']}: {entry['status']} — value {entry['value']}{limit} "
                        f"({entry['limit_field']}) — {entry['note']}"
                    )
                for item in value["not_modelled"]:
                    print(f"  not modelled: {item}")
            else:
                print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
