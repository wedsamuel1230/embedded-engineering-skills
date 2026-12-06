#!/usr/bin/env python3
"""Validate the curated parts catalog."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "references" / "parts" / "index.json"
REQUIRED = (
    "id",
    "name",
    "category",
    "subtype",
    "recommendation",
    "lifecycle",
    "voltage",
    "current",
    "interface",
    "package",
    "notes",
    "sources",
    "to_verify",
)
CATEGORIES = {"sensor", "power", "interface", "motor", "wireless-module", "sbc", "dev-board", "part"}
RECOMMENDATIONS = {"recommended", "caution", "legacy"}


def validate_parts(path: Path = DEFAULT) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read catalog: {exc}"]
    if not isinstance(data, dict):
        return ["catalog is not an object"]
    if not isinstance(data.get("checked"), str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data["checked"]):
        errors.append("checked must be YYYY-MM-DD")
    parts = data.get("parts")
    if not isinstance(parts, list):
        return ["parts must be a list"]
    seen: set[str] = set()
    for index, part in enumerate(parts):
        label = f"part {index}"
        if not isinstance(part, dict):
            errors.append(f"{label} is not an object")
            continue
        for key in REQUIRED:
            if key not in part or part[key] in ("", [], None):
                errors.append(f"{label} missing {key}")
        part_id = str(part.get("id", ""))
        if part_id:
            if part_id in seen:
                errors.append(f"duplicate part id: {part_id}")
            seen.add(part_id)
        if part.get("category") not in CATEGORIES:
            errors.append(f"{label} has unknown category: {part.get('category')}")
        if part.get("recommendation") not in RECOMMENDATIONS:
            errors.append(f"{label} has unknown recommendation: {part.get('recommendation')}")
        sources = part.get("sources")
        if not isinstance(sources, list) or len(sources) < 2:
            errors.append(f"{label} needs at least two sources")
        else:
            for source in sources:
                if not isinstance(source, str) or not source.startswith("https://"):
                    errors.append(f"{label} source must be https: {source!r}")
        interfaces = part.get("interface")
        if not isinstance(interfaces, list) or not interfaces:
            errors.append(f"{label} interface must be a non-empty list")
        verify = part.get("to_verify")
        if not isinstance(verify, list) or not verify:
            errors.append(f"{label} needs at least one to_verify item")
        if part.get("recommendation") == "recommended":
            if not part.get("lifecycle") or not part.get("package"):
                errors.append(f"{label} recommended part needs lifecycle and package")
    if len(parts) < 16:
        errors.append(f"catalog has {len(parts)} parts; expected at least 16")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=DEFAULT)
    args = parser.parse_args()
    errors = validate_parts(args.path)
    if errors:
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"parts catalog: pass ({args.path})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
