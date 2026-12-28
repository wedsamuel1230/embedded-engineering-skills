#!/usr/bin/env python3
"""Lint small-screen UI source and design tokens with mechanical rules.

Standard library only, string scanning only (no regex). Rules from WCAG and
platform HIG, tightened for 240x320 TFT: no raw hex colours in component
code, font size at least 14, touch target at least 44, at most 3 primary
colours in tokens, contrast pairs at least 4.5:1.

Example:
    python3 scripts/ui_lint.py --input ui.c --tokens tokens.json
    python3 scripts/ui_lint.py --example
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

EXAMPLE_SOURCE = """
lv_obj_set_style_bg_color(btn, UI_COLOR_PRIMARY, 0);
lv_obj_set_style_text_font(label, &lv_font_montserrat_14, 0);
lv_obj_set_size(btn, 120, 48);
"""

EXAMPLE_TOKENS = {
    "colors": {"primary": "#1E88E5", "surface": "#101418", "text": "#FFFFFF"},
    "contrast_pairs": [["text", "surface"]],
}

HEX_DIGITS = set("0123456789abcdefABCDEF")


def find_raw_hex(source: str) -> list[str]:
    hits = []
    for token in source.replace("(", " ").replace(")", " ").replace(",", " ").split():
        text = token.strip(";{}[]")
        if text.startswith("0x") and len(text) == 8 and all(c in HEX_DIGITS for c in text[2:]):
            hits.append(text)
        elif text.startswith("#") and len(text) == 7 and all(c in HEX_DIGITS for c in text[1:]):
            hits.append(text)
    return hits


def find_font_sizes(source: str) -> list[int]:
    sizes = []
    marker = "montserrat_"
    start = 0
    while True:
        index = source.find(marker, start)
        if index < 0:
            return sizes
        digits = ""
        for char in source[index + len(marker):]:
            if char.isdigit():
                digits += char
            else:
                break
        if digits:
            sizes.append(int(digits))
        start = index + len(marker)


def find_touch_sizes(source: str) -> list[tuple[int, int]]:
    sizes = []
    marker = "lv_obj_set_size"
    start = 0
    while True:
        index = source.find(marker, start)
        if index < 0:
            return sizes
        segment = source[index:index + 80]
        numbers = []
        current = ""
        for char in segment:
            if char.isdigit():
                current += char
            elif current:
                numbers.append(int(current))
                current = ""
        if current:
            numbers.append(int(current))
        if len(numbers) >= 2:
            sizes.append((numbers[-2], numbers[-1]))
        start = index + len(marker)


def luminance(hex_color: str) -> float:
    text = hex_color.lstrip("#")
    channels = [int(text[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(foreground: str, background: str) -> float:
    high, low = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def lint(source: str, tokens: dict) -> dict:
    problems: list[str] = []
    for hit in find_raw_hex(source):
        problems.append(f"raw hex colour {hit} in component code; use a design token")
    for size in find_font_sizes(source):
        if size < 14:
            problems.append(f"font size {size} below 14 minimum for small TFT")
    for width, height in find_touch_sizes(source):
        if min(width, height) < 44:
            problems.append(f"touch target {width}x{height} below 44px minimum")
    colors = tokens.get("colors", {})
    if len(colors) > 3:
        problems.append(f"{len(colors)} token colours; at most 3 primary colours")
    ratios = {}
    for pair in tokens.get("contrast_pairs", []):
        if len(pair) == 2 and pair[0] in colors and pair[1] in colors:
            ratio = contrast(colors[pair[0]], colors[pair[1]])
            ratios[f"{pair[0]} on {pair[1]}"] = round(ratio, 2)
            if ratio < 4.5:
                problems.append(
                    f"contrast {pair[0]} on {pair[1]} is {ratio:.2f}:1, below WCAG AA 4.5:1"
                )
    return {
        "valid": not problems,
        "problems": problems,
        "contrast_ratios": ratios,
        "boundary": not_evaluable_boundary(
            "mechanical lint only; screenshot review still required"
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", help="UI source file (C or XML)")
    parser.add_argument("--tokens", help="design tokens JSON file")
    parser.add_argument("--example", action="store_true", help="lint the built-in example")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    if args.example:
        source, tokens = EXAMPLE_SOURCE, EXAMPLE_TOKENS
    elif args.input:
        source = Path(args.input).read_text(encoding="utf-8")
        tokens = json.loads(Path(args.tokens).read_text(encoding="utf-8")) if args.tokens else {}
    else:
        parser.error("give --input or --example")
    result = lint(source, tokens)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"valid: {result['valid']}")
        for item in result["problems"]:
            print(f"problem: {item}")
        for name, ratio in result["contrast_ratios"].items():
            print(f"contrast {name}: {ratio}:1")
        print(boundary_text(result["boundary"]))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
