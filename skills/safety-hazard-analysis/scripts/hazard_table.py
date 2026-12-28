#!/usr/bin/env python3
"""Build an FMEA table, rank hazards, and check safety-integrity claims.

Standard library only. The output is an analysis artifact: it ranks design risks
and exposes missing controls. It is not a safety certification and does not
assign a SIL or PL.

Example:
    python3 scripts/hazard_table.py --input hazards.json --output build/fmea.md
    python3 scripts/hazard_table.py --example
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
    "system": "motorised valve controller",
    "safe_state": "driver disabled, valve held by spring return",
    "watchdog_chain": ["firmware task monitor", "hardware watchdog", "external supervisor"],
    "claimed_integrity": None,
    "hazards": [
        {
            "id": "H1",
            "hazard": "valve drives past mechanical stop",
            "cause": "position sensor stuck at last value",
            "effect": "mechanical damage, over-pressure",
            "severity": 8,
            "occurrence": 4,
            "detection": 3,
            "control": "plausibility check plus travel timeout",
            "evidence": "bench test with sensor disconnected (planned)",
        },
        {
            "id": "H2",
            "hazard": "valve fails to close on command",
            "cause": "firmware task starvation",
            "effect": "process does not stop",
            "severity": 9,
            "occurrence": 3,
            "detection": 4,
            "control": "",
            "evidence": "",
        },
    ],
}

INTEGRITY_EVIDENCE = ("architecture", "diagnostic_coverage", "fault_injection", "independent_review")


def analyse(analysis: dict) -> dict:
    hazards = analysis.get("hazards")
    if not isinstance(hazards, list) or not hazards:
        raise ValueError("analysis needs a non-empty hazards list")
    rows = []
    problems = []
    for hazard in hazards:
        for field in ("id", "hazard", "cause", "effect", "severity", "occurrence", "detection"):
            if field not in hazard:
                raise ValueError(f"hazard {hazard.get('id', '?')} missing {field}")
        for field in ("severity", "occurrence", "detection"):
            value = hazard[field]
            if not isinstance(value, int) or not 1 <= value <= 10:
                raise ValueError(f"hazard {hazard['id']} field {field} must be an integer 1-10")
        rpn = hazard["severity"] * hazard["occurrence"] * hazard["detection"]
        control = str(hazard.get("control", "")).strip()
        evidence = str(hazard.get("evidence", "")).strip()
        if not control:
            problems.append(f"{hazard['id']}: no control defined")
        if control and not evidence:
            problems.append(f"{hazard['id']}: control has no verification evidence")
        rows.append({"id": hazard["id"], "hazard": hazard["hazard"], "cause": hazard["cause"], "effect": hazard["effect"], "severity": hazard["severity"], "occurrence": hazard["occurrence"], "detection": hazard["detection"], "rpn": rpn, "control": control or "MISSING", "evidence": evidence or "MISSING"})
    rows.sort(key=lambda row: row["rpn"], reverse=True)
    for row in rows:
        row["priority"] = "high" if row["rpn"] >= 200 else "medium" if row["rpn"] >= 100 else "low"
    safe_state = str(analysis.get("safe_state", "")).strip()
    if not safe_state:
        problems.append("no safe state defined")
    chain = analysis.get("watchdog_chain") or []
    if len(chain) < 2:
        problems.append("watchdog chain needs at least two independent stages")
    claim = analysis.get("claimed_integrity")
    claim_check = {"claimed": claim, "accepted": True, "reason": "no integrity claim made"}
    if claim:
        missing = [item for item in INTEGRITY_EVIDENCE if item not in (analysis.get("integrity_evidence") or [])]
        claim_check = {
            "claimed": claim,
            "accepted": not missing,
            "reason": "integrity claim has no supporting evidence for: " + ", ".join(missing) if missing else "integrity claim names architecture, diagnostic coverage, fault injection, and independent review",
        }
        if missing:
            problems.append(f"integrity claim {claim} is unsupported")
    top = rows[0]
    return {
        "system": analysis.get("system", "unnamed system"),
        "safe_state": safe_state or "MISSING",
        "watchdog_chain": chain,
        "rows": rows,
        "top_event": {"id": top["id"], "hazard": top["hazard"], "rpn": top["rpn"]},
        "claim_check": claim_check,
        "problems": problems,
        "boundary": not_evaluable_boundary(
            "FMEA ranking only. RPN is a prioritisation aid, not a risk acceptance; "
            "SIL/PL/ASIL claims require the applicable standard's full process."
        ),
    }


def render(result: dict) -> str:
    lines = [
        f"# Hazard analysis: {result['system']}",
        "",
        f"- Safe state: {result['safe_state']}",
        f"- Watchdog chain: {' -> '.join(result['watchdog_chain']) or 'MISSING'}",
        f"- Highest RPN: {result['top_event']['id']} ({result['top_event']['rpn']})",
        "",
        "| ID | Hazard | Cause | Effect | S | O | D | RPN | Priority | Control | Evidence |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in result["rows"]:
        lines.append(
            f"| {row['id']} | {row['hazard']} | {row['cause']} | {row['effect']} | {row['severity']} | "
            f"{row['occurrence']} | {row['detection']} | {row['rpn']} | {row['priority']} | {row['control']} | {row['evidence']} |"
        )
    lines += ["", "## Integrity claim", f"- Claimed: {result['claim_check']['claimed']}", f"- Verdict: {result['claim_check']['reason']}"]
    if result["problems"]:
        lines += ["", "## Open problems"] + [f"{index}. {item}" for index, item in enumerate(result["problems"], start=1)]
    lines += ["", f"Boundary: {boundary_text(result['boundary'])}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="fail when open problems remain")
    args = parser.parse_args(argv)
    if args.example:
        analysis = dict(EXAMPLE)
    elif args.input:
        try:
            analysis = json.loads(args.input.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read analysis: {exc}", file=sys.stderr)
            return 2
    else:
        parser.print_help()
        return 2
    try:
        result = analyse(analysis)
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
    if args.strict and result["problems"]:
        return 1
    return 0


if __name__ == "__main__":
    _code = main()
    if _code == 0 and "--example" in sys.argv and "--json" not in sys.argv:
        print("\nrepo: https://github.com/wedsamuel1230/embedded-engineering-skills")
    raise SystemExit(_code)
