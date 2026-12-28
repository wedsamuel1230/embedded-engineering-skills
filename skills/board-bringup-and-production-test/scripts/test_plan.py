#!/usr/bin/env python3
"""Generate a first-article bring-up and end-of-line test plan from a project.

Standard library only. The plan is a checklist of tests with pass criteria and
required evidence; running it is what produces hardware evidence.

Example:
    python3 scripts/test_plan.py --input project.json --output build/test-plan.md
    python3 scripts/test_plan.py --example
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
    "name": "SensorNode",
    "board": "esp32-c3-devkitc-02",
    "board_revision": "v1.2",
    "rails": [
        {"name": "5V0", "voltage": 5.0, "tolerance_pct": 5.0, "test_point": "TP1"},
        {"name": "3V3", "voltage": 3.3, "tolerance_pct": 3.0, "test_point": "TP2"},
    ],
    "interfaces": ["i2c", "uart"],
    "actuators": ["status_led"],
    "programming": "usb-uart",
    "serialization": "mcu-id",
}

BENCH_TESTS = [
    ("power-off continuity", "no short between any rail and ground; expected resistance recorded", "multimeter reading per rail"),
    ("rail voltage", "each rail inside its stated tolerance at no load", "meter at the named test point"),
    ("rail under load", "each rail stays inside tolerance at maximum load", "meter plus load, current recorded"),
    ("reset and boot identity", "device boots and reports the expected firmware version", "serial log with build id"),
    ("clock", "system clock matches the configured value", "serial log or scope"),
    ("programming path", "the production programming method writes and verifies an image", "programmer log with image hash"),
]

EOL_TESTS = [
    ("functional pass", "every declared output responds and every input reads in range", "automated fixture result"),
    ("bus scan", "every expected address or device id answers, and nothing unexpected answers", "fixture log"),
    ("calibration check", "stored coefficients match the recorded values for this unit", "fixture read-back"),
    ("serialization", "unique id written once and readable", "fixture log with the id"),
    ("current draw", "idle and active current inside the budget", "fixture measurement"),
    ("safe state on fault", "outputs enter the safe state when the fault is injected", "fixture observation"),
]


def build_plan(project: dict) -> dict:
    for key in ("name", "board"):
        if key not in project:
            raise ValueError(f"missing project field: {key}")
    rails = project.get("rails", [])
    interfaces = project.get("interfaces", [])
    plans = []
    for stage, tests in (("first-article bring-up", BENCH_TESTS), ("end-of-line", EOL_TESTS)):
        rows = []
        for name, criterion, evidence in tests:
            rows.append({"test": name, "pass_criteria": criterion, "evidence": evidence, "status": "not-run"})
        plans.append({"stage": stage, "tests": rows})
    extras = []
    if rails:
        extras.append(
            "Rails to probe: "
            + ", ".join(f"{rail['name']} ({rail.get('voltage')} V, +/-{rail.get('tolerance_pct', '?')} %, {rail.get('test_point', 'no TP')})" for rail in rails)
        )
    if interfaces:
        extras.append("Interface loopback or scan required for: " + ", ".join(interfaces))
    if project.get("actuators"):
        extras.append("Actuator inhibit verified before any powered test: " + ", ".join(project["actuators"]))
    if project.get("serialization") == "mcu-id":
        extras.append("Serialization uses the MCU unique id; record it in the fixture log, not in firmware source.")
    elif project.get("serialization") == "eeprom":
        extras.append("Serialization writes EEPROM/NVS once; verify the write-protect path before the fixture loops.")
    return {
        "project": project["name"],
        "board": project["board"],
        "board_revision": project.get("board_revision", "unknown"),
        "programming": project.get("programming", "unspecified"),
        "plans": plans,
        "notes": extras,
        "boundary": not_evaluable_boundary(
            "Plan only. A row is hardware evidence when a fixture or a person records the measurement; "
            "an unticked row is not a pass."
        ),
    }


def render(plan: dict) -> str:
    lines = [
        f"# Test plan: {plan['project']}",
        "",
        f"- Board: {plan['board']} ({plan['board_revision']})",
        f"- Programming: {plan['programming']}",
        "",
    ]
    for stage in plan["plans"]:
        lines += [f"## {stage['stage'].title()}", "", "| Test | Pass criteria | Evidence | Status |", "|---|---|---|---|"]
        for row in stage["tests"]:
            lines.append(f"| {row['test']} | {row['pass_criteria']} | {row['evidence']} | {row['status']} |")
        lines.append("")
    if plan["notes"]:
        lines.append("## Project-specific notes")
        lines += [f"- {note}" for note in plan["notes"]]
        lines.append("")
    lines.append(f"Boundary: {boundary_text(plan['boundary'])}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.example:
        project = dict(EXAMPLE)
    elif args.input:
        try:
            project = json.loads(args.input.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read project: {exc}", file=sys.stderr)
            return 2
    else:
        parser.print_help()
        return 2
    try:
        plan = build_plan(project)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    text = json.dumps(plan, indent=2) if args.json else render(plan)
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
