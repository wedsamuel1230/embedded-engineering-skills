#!/usr/bin/env python3
"""Input-referred error budget for a sensor front end.

Standard library only. The output is a design estimate: every term is either
taken from a datasheet or supplied by the user, and the total is the root-sum-
square of the independent terms. It is not a measurement.

Example:
    python3 scripts/error_budget.py --input chain.json
    python3 scripts/error_budget.py --example
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


BOUNDARY_VERSION = "1"


def not_evaluable_boundary(*not_modelled: str) -> dict:
    """Procedural boundary: no threshold can be evaluated from the input."""
    return {
        "verdict": "not_evaluable",
        "boundary_version": BOUNDARY_VERSION,
        "evaluated": 0,
        "not_evaluable": 0,
        "checks": [],
        "not_modelled": list(not_modelled),
    }


def boundary_text(boundary: dict) -> str:
    return "; ".join(boundary["not_modelled"])

REQUIRED = (
    "excitation_v",
    "sensitivity_mv_per_v",
    "gain",
    "adc_vref",
    "adc_bits",
    "offset_uv",
    "gain_error_pct",
    "cmrr_db",
    "common_mode_v",
    "noise_rms_uv",
    "drift_ppm_per_c",
    "temp_delta_c",
)

EXAMPLE = {
    "excitation_v": 2.5,
    "sensitivity_mv_per_v": 2.0,
    "gain": 128.0,
    "adc_vref": 2.5,
    "adc_bits": 24,
    "offset_uv": 20.0,
    "gain_error_pct": 0.1,
    "cmrr_db": 100.0,
    "common_mode_v": 1.0,
    "noise_rms_uv": 1.0,
    "drift_ppm_per_c": 10.0,
    "temp_delta_c": 20.0,
}


def span_uv(chain: dict) -> float:
    """Bridge output span at the amplifier input, in microvolts."""
    return chain["excitation_v"] * chain["sensitivity_mv_per_v"] * 1000.0


def terms(chain: dict) -> list[tuple[str, float, str]]:
    span = span_uv(chain)
    common_mode_uv = chain["common_mode_v"] * 1e6
    cmrr_rejection = 10 ** (chain["cmrr_db"] / 20.0)
    adc_lsb_uv = (chain["adc_vref"] / (2 ** chain["adc_bits"])) * 1e6
    adc_rti_uv = adc_lsb_uv / chain["gain"]
    return [
        ("offset", chain["offset_uv"], "datasheet input offset, RTI"),
        ("gain error", span * chain["gain_error_pct"] / 100.0, "full-scale gain error, RTI"),
        ("CMRR leakage", common_mode_uv / cmrr_rejection, "common-mode voltage divided by CMRR, RTI"),
        ("drift", span * chain["drift_ppm_per_c"] * 1e-6 * chain["temp_delta_c"], "span drift over the stated temperature delta"),
        ("noise", chain["noise_rms_uv"], "input-referred RMS noise"),
        ("ADC quantization", adc_rti_uv, "one LSB referred to the input"),
    ]


def budget(chain: dict) -> dict:
    missing = [key for key in REQUIRED if key not in chain]
    if missing:
        raise ValueError(f"missing chain fields: {', '.join(missing)}")
    rows = terms(chain)
    total = math.sqrt(sum(value * value for _, value, _ in rows))
    span = span_uv(chain)
    worst = max(rows, key=lambda row: abs(row[1]))
    return {
        "span_uv": round(span, 3),
        "terms": [
            {"name": name, "uv_rti": round(value, 3), "share": round((value / total) * 100.0, 1) if total else 0.0, "source": source}
            for name, value, source in rows
        ],
        "total_rss_uv": round(total, 3),
        "total_pct_of_span": round(total / span * 100.0, 4) if span else None,
        "dominant_term": worst[0],
        "effective_bits": round(math.log2(span / total), 2) if total else None,
        "boundary": not_evaluable_boundary(
            "Design estimate from datasheet or user-supplied terms; verify with a reference measurement before claiming accuracy."
        ),
    }


def render(result: dict) -> str:
    lines = [
        f"Span (RTI): {result['span_uv']} uV",
        "",
        "| Term | uV RTI | Share % | Source |",
        "|---|---|---|---|",
    ]
    for row in result["terms"]:
        lines.append(f"| {row['name']} | {row['uv_rti']} | {row['share']} | {row['source']} |")
    lines += [
        "",
        f"RSS total: {result['total_rss_uv']} uV ({result['total_pct_of_span']} % of span)",
        f"Dominant term: {result['dominant_term']}",
        f"Effective bits over span: {result['effective_bits']}",
        "",
        boundary_text(result["boundary"]),
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="JSON chain description")
    parser.add_argument("--example", action="store_true", help="print the worked example")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    args = parser.parse_args(argv)
    if args.example:
        chain = dict(EXAMPLE)
    elif args.input:
        try:
            chain = json.loads(args.input.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read chain: {exc}", file=sys.stderr)
            return 2
    else:
        parser.print_help()
        return 2
    try:
        result = budget(chain)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json else render(result))
    return 0


if __name__ == "__main__":
    _code = main()
    if _code == 0 and "--example" in sys.argv and "--json" not in sys.argv:
        print("\nrepo: https://github.com/wedsamuel1230/embedded-engineering-skills")
    raise SystemExit(_code)
