#!/usr/bin/env python3
"""Validate a JSON display profile before display bring-up.

Standard library only. A black screen with normal logs is usually a profile
that does not match the physical panel: wrong pins, offset on the wrong axis,
missing invert, RGB/BGR order, or SPI clocked past the datasheet. This checks
the profile as data so the mismatch is caught before flashing.

Example:
    python3 scripts/validate_display_profile.py --input display.json
    python3 scripts/validate_display_profile.py --example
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

EXAMPLE = {
    "panel": "ST7789",
    "width": 240,
    "height": 320,
    "pins": {"sclk": 12, "mosi": 11, "cs": 10, "dc": 9, "rst": 8, "bl": 21},
    "x_offset": 0,
    "y_offset": 0,
    "invert": True,
    "color_order": "RGB",
    "spi_hz": 10000000,
    "touch": {"controller": "FT6336", "i2c_address": "0x38", "sda": 4, "scl": 5},
}

KNOWN_TOUCH = {
    "FT6336": {"0x38"},
    "CST816": {"0x15"},
    "GT911": {"0x5d", "0x14"},
    "FT6206": {"0x38"},
}

REQUIRED_PINS = ("sclk", "mosi", "cs", "dc", "rst", "bl")
DATASHEET_SPI_HZ = 15000000


def validate(profile: dict) -> dict:
    problems: list[str] = []
    warnings: list[str] = []
    for key in ("panel", "width", "height", "pins", "x_offset", "y_offset",
                "invert", "color_order", "spi_hz"):
        if key not in profile:
            problems.append(f"missing profile field: {key}")
    pins = profile.get("pins", {})
    seen: dict = {}
    for name in REQUIRED_PINS:
        if name not in pins:
            problems.append(f"missing pin: {name}")
            continue
        pin = pins[name]
        if pin in seen:
            problems.append(f"pin conflict: {name} and {seen[pin]} both use GPIO {pin}")
        seen[pin] = name
    touch = profile.get("touch") or {}
    for name in ("sda", "scl"):
        if name in touch:
            pin = touch[name]
            if pin in seen:
                problems.append(f"pin conflict: touch {name} and {seen[pin]} both use GPIO {pin}")
            seen[pin] = f"touch {name}"
    if profile.get("color_order") not in ("RGB", "BGR"):
        problems.append("color_order must be RGB or BGR (MADCTL bit); do not guess")
    if not isinstance(profile.get("invert"), bool):
        problems.append("invert must be true or false (IPS panels usually true)")
    spi_hz = profile.get("spi_hz", 0)
    if isinstance(spi_hz, (int, float)) and spi_hz > DATASHEET_SPI_HZ:
        warnings.append(
            f"spi_hz {int(spi_hz)} exceeds ST7789 datasheet write limit "
            f"{DATASHEET_SPI_HZ}; bring up at 10 MHz first"
        )
    width = profile.get("width", 0)
    height = profile.get("height", 0)
    if width and height and width > height and profile.get("x_offset", 0) == 0 \
            and profile.get("y_offset", 0) != 0:
        warnings.append("landscape panel with y_offset only: check offset axis")
    if touch:
        controller = str(touch.get("controller", "")).upper()
        address = str(touch.get("i2c_address", "")).lower()
        if controller in KNOWN_TOUCH and address not in KNOWN_TOUCH[controller]:
            problems.append(
                f"touch {controller} address {address or 'missing'} not in known "
                f"{sorted(KNOWN_TOUCH[controller])}"
            )
        elif controller and controller not in KNOWN_TOUCH:
            warnings.append(f"touch controller {controller} not in known table; verify address")
    return {
        "panel": profile.get("panel", "unknown"),
        "valid": not problems,
        "problems": problems,
        "warnings": warnings,
        "boundary": not_evaluable_boundary(
            "profile check only; it does not prove the panel lights up. "
            "Photo evidence is still required."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", help="display profile JSON file")
    parser.add_argument("--example", action="store_true", help="validate the built-in example")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    if args.example:
        profile = EXAMPLE
    elif args.input:
        profile = json.loads(Path(args.input).read_text(encoding="utf-8"))
    else:
        parser.error("give --input or --example")
    result = validate(profile)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"panel: {result['panel']}  valid: {result['valid']}")
        for item in result["problems"]:
            print(f"problem: {item}")
        for item in result["warnings"]:
            print(f"warning: {item}")
        print(boundary_text(result["boundary"]))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
