#!/usr/bin/env python3
"""Generate an EMC pre-compliance test plan and first-order filter targets.

Standard library only. The output is a test plan and filter starting point, never
a compliance result: only an accredited lab run against the named standard can
produce one.

Example:
    python3 scripts/prescan_plan.py --example
    python3 scripts/prescan_plan.py --input product.json --output plan.md
"""

from __future__ import annotations

import argparse
import json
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

PORT_IMMUNITY = {
    "usb": ("IEC 61000-4-2 contact discharge", "ESD array on D+/D- and VBUS"),
    "rs485": ("IEC 61000-4-2 and IEC 61000-4-4", "TVS plus common-mode choke, isolated transceiver preferred"),
    "can": ("IEC 61000-4-2 and IEC 61000-4-4", "TVS on CANH/CANL, split termination"),
    "ethernet": ("IEC 61000-4-2 and IEC 61000-4-5", "transformer magnetics plus TVS"),
    "power": ("IEC 61000-4-2, -4-4, -4-5", "MOV/TVS, common-mode choke, fused input"),
    "gpio": ("IEC 61000-4-2", "RC plus TVS at the connector, not at the MCU"),
    "adc": ("IEC 61000-4-2 and -4-6", "RC filter plus TVS, keep the analog return separate"),
    "wireless": ("IEC 61000-4-3", "keep the antenna clear of shielded metal, verify desense"),
}

EXAMPLE = {
    "product": "battery-powered RS-485 sensor node",
    "ports": ["power", "rs485", "gpio"],
    "clock_mhz": 16.0,
    "fastest_edge_ns": 2.0,
    "cable_max_m": 30.0,
    "enclosure": "plastic",
    "emissions_standard": "CISPR 32 class B",
    "immunity_standard": "IEC 61000-4-2 level 4",
    "supply_v": 24.0,
}


def filter_target(clock_mhz: float, edge_ns: float) -> dict:
    bandwidth_mhz = 350.0 / edge_ns if edge_ns > 0 else None
    corner_mhz = clock_mhz / 3.0 if clock_mhz > 0 else None
    return {
        "edge_bandwidth_mhz": None if bandwidth_mhz is None else round(bandwidth_mhz, 1),
        "suggested_corner_mhz": None if corner_mhz is None else round(corner_mhz, 2),
        "rule": "keep the filter corner at or below one third of the fastest clock so the fundamental passes and harmonics are attenuated",
        "attenuation_note": "a single-pole RC gives 20 dB/decade; compute the harmonic attenuation at the measured frequency, do not assume it",
    }


def plan(product: dict) -> dict:
    for key in ("product", "ports"):
        if key not in product:
            raise ValueError(f"missing product field: {key}")
    unknown = [port for port in product["ports"] if port not in PORT_IMMUNITY]
    if unknown:
        raise ValueError(f"unsupported port(s): {', '.join(unknown)}; add them to PORT_IMMUNITY")
    ports = [
        {
            "port": port,
            "immunity_tests": PORT_IMMUNITY[port][0],
            "first_line_protection": PORT_IMMUNITY[port][1],
        }
        for port in product["ports"]
    ]
    emissions = {
        "standard": product.get("emissions_standard", "CISPR 32 class B"),
        "radiated": "30 MHz - 1 GHz (extend to 6 GHz when clocks or edges justify it)",
        "conducted": "150 kHz - 30 MHz on the power lead when the product has one",
        "setup_note": "record antenna distance, cable layout, and worst-case operating mode; a different mode is a different result",
    }
    immunity = {
        "standard": product.get("immunity_standard", "IEC 61000-4-2 level 4"),
        "tests": sorted({test for port in ports for test in port["immunity_tests"].split(" and ")}),
        "cable_note": "long cables raise both radiated emissions and conducted immunity risk",
    }
    enclosure = product.get("enclosure", "plastic")
    pre_scan = [
        "Operate the worst-case mode: maximum clock, radio transmitting, all outputs switching.",
        "Measure the emission profile at 1 m with a near-field probe before the lab booking.",
        "Check the highest harmonic of the fastest clock and the switching regulator fundamental.",
        "Verify the return path across every plane split on the affected nets.",
        "Confirm every cable shield and connector shell terminates to chassis, not to signal ground.",
    ]
    if enclosure == "plastic":
        pre_scan.append("Plastic enclosure: no chassis shield, so cable and PCB radiation dominate; plan cable ferrites.")
    result = {
        "product": product["product"],
        "ports": ports,
        "emissions": emissions,
        "immunity": immunity,
        "filter": filter_target(float(product.get("clock_mhz", 0.0)), float(product.get("fastest_edge_ns", 0.0))),
        "pre_scan": pre_scan,
        "boundary": not_evaluable_boundary(
            "Test plan only. Pre-scan measurements and lab reports are the evidence; "
            "this file cannot certify CISPR, IEC, or any national approval."
        ),
    }
    return result


def render(result: dict) -> str:
    lines = [
        f"# EMC pre-compliance plan: {result['product']}",
        "",
        "## Emissions",
        f"- Standard: {result['emissions']['standard']}",
        f"- Radiated: {result['emissions']['radiated']}",
        f"- Conducted: {result['emissions']['conducted']}",
        f"- Setup: {result['emissions']['setup_note']}",
        "",
        "## Immunity",
        f"- Standard: {result['immunity']['standard']}",
        f"- Tests: {', '.join(result['immunity']['tests'])}",
        "",
        "## Port protection",
        "| Port | Immunity tests | First-line protection |",
        "|---|---|---|",
    ]
    for port in result["ports"]:
        lines.append(f"| {port['port']} | {port['immunity_tests']} | {port['first_line_protection']} |")
    filter_info = result["filter"]
    lines += [
        "",
        "## Filter starting point",
        f"- Edge bandwidth: {filter_info['edge_bandwidth_mhz']} MHz",
        f"- Suggested corner: {filter_info['suggested_corner_mhz']} MHz",
        f"- Rule: {filter_info['rule']}",
        f"- Note: {filter_info['attenuation_note']}",
        "",
        "## Pre-scan checklist",
    ]
    lines += [f"{index}. {item}" for index, item in enumerate(result["pre_scan"], start=1)]
    lines += ["", f"Boundary: {boundary_text(result['boundary'])}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.example:
        product = dict(EXAMPLE)
    elif args.input:
        try:
            product = json.loads(args.input.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read product: {exc}", file=sys.stderr)
            return 2
    else:
        parser.print_help()
        return 2
    try:
        result = plan(product)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    text = json.dumps(result, indent=2) if args.json else render(result)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    _code = main()
    if _code == 0 and "--example" in sys.argv and "--json" not in sys.argv:
        print("\nrepo: https://github.com/wedsamuel1230/embedded-engineering-skills")
    raise SystemExit(_code)
