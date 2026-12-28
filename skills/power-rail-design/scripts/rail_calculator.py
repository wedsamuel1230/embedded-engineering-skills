#!/usr/bin/env python3
"""Regulator topology, headroom, ripple, and dissipation estimates.

Standard library only. Every output is a first-order design estimate from the
formulas printed with it; it is not a measurement and not a thermal simulation.

Example:
    python3 scripts/rail_calculator.py --example
    python3 scripts/rail_calculator.py --input rail.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

EXAMPLE = {
    "topology": "ldo",
    "vin_min": 5.0,
    "vin_max": 5.5,
    "vout": 3.3,
    "i_out_max": 0.25,
    "dropout_v": 0.35,
    "theta_ja_c_per_w": 60.0,
    "ambient_c": 40.0,
    "load_cap_uf": 10.0,
    "esr_ohm": 1.0,
    "max_junction_c": 85.0,
}

BUCK_EXAMPLE = {
    "topology": "buck",
    "vin_min": 12.0,
    "vin_max": 24.0,
    "vout": 5.0,
    "i_out_max": 2.0,
    "efficiency": 0.88,
    "fsw_hz": 500000.0,
    "inductor_uh": 10.0,
    "load_cap_uf": 47.0,
    "inductor_isat_a": 3.0,
    "vout_ripple_budget_v": 0.05,
}

REQUIRED = ("topology", "vin_min", "vin_max", "vout", "i_out_max")


def ldo(rail: dict) -> dict:
    headroom = rail["vin_min"] - rail["vout"]
    worst_p = (rail["vin_max"] - rail["vout"]) * rail["i_out_max"]
    theta = rail.get("theta_ja_c_per_w")
    rise = worst_p * theta if theta else None
    ambient = rail.get("ambient_c")
    junction = (ambient + rise) if rise is not None and ambient is not None else None
    inrush_i = rail["vin_max"] / rail["esr_ohm"] if rail.get("esr_ohm") else None
    inrush_j = 0.5 * (rail.get("load_cap_uf", 0.0) * 1e-6) * rail["vin_max"] ** 2
    return {
        "topology": "ldo",
        "headroom_v": round(headroom, 3),
        "dropout_v": rail.get("dropout_v"),
        "headroom_ok": None if rail.get("dropout_v") is None else headroom > rail["dropout_v"],
        "worst_case_dissipation_w": round(worst_p, 3),
        "junction_rise_c": None if rise is None else round(rise, 1),
        "junction_estimate_c": None if junction is None else round(junction, 1),
        "charge_inrush_j": round(inrush_j, 4),
        "inrush_peak_a_esr_only": None if inrush_i is None else round(inrush_i, 2),
        "formulas": {
            "dissipation": "P = (Vin_max - Vout) * Iout",
            "junction": "Tj = Tamb + P * theta_ja",
            "inrush": "E = 0.5 * C * Vin^2",
        },
    }


def buck(rail: dict) -> dict:
    duty_max = rail["vout"] / rail["vin_min"]
    duty_min = rail["vout"] / rail["vin_max"]
    fsw = rail["fsw_hz"]
    inductance = rail["inductor_uh"] * 1e-6
    ripple_a = (rail["vout"] * (1 - duty_min)) / (fsw * inductance)
    cout = rail.get("load_cap_uf", 0.0) * 1e-6
    ripple_v = ripple_a / (8 * fsw * cout) if cout else None
    p_out = rail["vout"] * rail["i_out_max"]
    efficiency = rail.get("efficiency", 0.85)
    p_in = p_out / efficiency
    return {
        "topology": "buck",
        "duty_at_vin_min": round(duty_max, 4),
        "duty_at_vin_max": round(duty_min, 4),
        "inductor_ripple_a": round(ripple_a, 3),
        "output_ripple_v": None if ripple_v is None else round(ripple_v, 5),
        "output_power_w": round(p_out, 3),
        "input_power_w": round(p_in, 3),
        "dissipation_w": round(p_in - p_out, 3),
        "input_current_a": round(p_in / rail["vin_min"], 3),
        "formulas": {
            "duty": "D = Vout / Vin",
            "ripple_current": "dIL = Vout * (1 - D) / (fsw * L)",
            "ripple_voltage": "dV = dIL / (8 * fsw * Cout)",
        },
    }


NOT_MODELLED = (
    "loop stability (needs a bench loop measurement)",
    "thermal resistance of the real board",
    "inrush through real parasitics",
)

BOUNDARY_VERSION = "1"
CANONICALIZATION = "json.dumps(sort_keys=True,separators=(',',':'),ensure_ascii=True)/utf-8"


def input_sha256(rail: dict) -> str:
    canonical = json.dumps(rail, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def boundary_checks(rail: dict, result: dict) -> list[dict]:
    checks: list[dict] = []

    def add(check_id: str, value, limit_field: str, fail_if, note: str) -> None:
        limit = rail.get(limit_field)
        if value is None or limit is None:
            checks.append(
                {
                    "id": check_id,
                    "value": value,
                    "limit": limit,
                    "limit_field": limit_field,
                    "status": "not_evaluable",
                    "note": f"input has no {limit_field}" if limit is None else "no computed value",
                }
            )
            return
        checks.append(
            {
                "id": check_id,
                "value": value,
                "limit": limit,
                "limit_field": limit_field,
                "status": "fail" if fail_if(value, limit) else "pass",
                "note": note,
            }
        )

    if result["topology"] == "buck":
        peak = round(rail["i_out_max"] + result["inductor_ripple_a"] / 2, 3)
        add(
            "inductor_saturation",
            peak,
            "inductor_isat_a",
            lambda value, limit: value >= limit,
            "peak = Iout_max + dIL/2; must stay below the saturation rating",
        )
        add(
            "output_ripple",
            result["output_ripple_v"],
            "vout_ripple_budget_v",
            lambda value, limit: value >= limit,
            "dV must stay below the load ripple budget",
        )
    else:
        add(
            "headroom",
            result["headroom_v"],
            "dropout_v",
            lambda value, limit: value <= limit,
            "Vin_min - Vout must exceed dropout at peak load",
        )
        add(
            "junction",
            result["junction_estimate_c"],
            "max_junction_c",
            lambda value, limit: value >= limit,
            "Tj = Tamb + P * theta_ja must stay below the junction limit",
        )
    return checks


def evaluate(rail: dict) -> dict:
    missing = [key for key in REQUIRED if key not in rail]
    if missing:
        raise ValueError(f"missing rail fields: {', '.join(missing)}")
    topology = rail["topology"]
    if topology == "ldo":
        result = ldo(rail)
    elif topology == "buck":
        if "fsw_hz" not in rail or "inductor_uh" not in rail:
            raise ValueError("buck needs fsw_hz and inductor_uh")
        result = buck(rail)
    else:
        raise ValueError(f"unsupported topology {topology!r}; use ldo or buck")
    if rail["vout"] >= rail["vin_min"]:
        result["warning"] = "Vout >= Vin_min: a step-down regulator cannot regulate here"
    checks = boundary_checks(rail, result)
    statuses = [entry["status"] for entry in checks]
    evaluated = sum(1 for status in statuses if status != "not_evaluable")
    if "fail" in statuses:
        verdict = "fail"
    elif evaluated:
        verdict = "pass"
    else:
        verdict = "not_evaluable"
    result["input_sha256"] = input_sha256(rail)
    result["canonicalization"] = CANONICALIZATION
    result["boundary"] = {
        "verdict": verdict,
        "boundary_version": BOUNDARY_VERSION,
        "evaluated": evaluated,
        "not_evaluable": statuses.count("not_evaluable"),
        "checks": checks,
        "not_modelled": list(NOT_MODELLED),
    }
    return result


def render(result: dict) -> str:
    lines: list[str] = []
    for key, value in result.items():
        if key == "formulas":
            lines.append("formulas:")
            for name, formula in value.items():
                lines.append(f"  {name}: {formula}")
        elif key == "boundary":
            lines.append(f"boundary: verdict={value['verdict']}")
            for entry in value["checks"]:
                limit = "" if entry["limit"] is None else f" vs {entry['limit']}"
                lines.append(
                    f"  {entry['id']}: {entry['status']} — value {entry['value']}{limit} "
                    f"({entry['limit_field']}) — {entry['note']}"
                )
            for item in value["not_modelled"]:
                lines.append(f"  not modelled: {item}")
        else:
            lines.append(f"{key}: {value}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--example", choices=("ldo", "buck"), help="run the worked example")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--strict", action="store_true", help="exit 1 when the boundary verdict is fail"
    )
    args = parser.parse_args(argv)
    if args.example == "ldo":
        rail = dict(EXAMPLE)
    elif args.example == "buck":
        rail = dict(BUCK_EXAMPLE)
    elif args.input:
        try:
            rail = json.loads(args.input.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read rail: {exc}", file=sys.stderr)
            return 2
    else:
        parser.print_help()
        return 2
    try:
        result = evaluate(rail)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(render(result))
    if args.strict and result["boundary"]["verdict"] == "fail":
        return 1
    return 0


if __name__ == "__main__":
    _code = main()
    if _code == 0 and "--example" in sys.argv and "--json" not in sys.argv:
        print("\nrepo: https://github.com/wedsamuel1230/embedded-engineering-skills")
    raise SystemExit(_code)
