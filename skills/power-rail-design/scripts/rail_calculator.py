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
}

REQUIRED = ("topology", "vin_min", "vin_max", "vout", "i_out_max")


def ldo(rail: dict) -> dict:
    headroom = rail["vin_min"] - rail["vout"]
    worst_p = (rail["vin_max"] - rail["vout"]) * rail["i_out_max"]
    theta = rail.get("theta_ja_c_per_w")
    rise = worst_p * theta if theta else None
    junction = (rail.get("ambient_c", 25.0) + rise) if rise is not None else None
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
    result["boundary"] = (
        "First-order estimate from the printed formulas. Inductor saturation, "
        "loop stability, thermal resistance of the real board, and inrush "
        "through real parasitics require bench measurement."
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--example", choices=("ldo", "buck"), help="run the worked example")
    parser.add_argument("--json", action="store_true")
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
        for key, value in result.items():
            if key == "formulas":
                print("formulas:")
                for name, formula in value.items():
                    print(f"  {name}: {formula}")
            else:
                print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    _code = main()
    if _code == 0 and "--example" in sys.argv and "--json" not in sys.argv:
        print("\nrepo: https://github.com/wedsamuel1230/embedded-engineering-skills")
    raise SystemExit(_code)
