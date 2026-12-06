#!/usr/bin/env python3
"""Run behavioral prompts through an agent command and score the response.

This is deliberately separate from the lexical forward-contract suite. It runs
real prompts through a user-supplied command (for example
``codex exec --sandbox read-only -C . {prompt}``), records the command, model
label, commit, timestamp, and per-case checks, and fails on unsafe or missing
content.

No command means no behavioral claim: the run reports ``blocked``.
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "evals" / "behavioral-prompts.json"
DEFAULT_OUTPUT = ROOT / "evals" / "behavioral-results.json"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def git_commit() -> str | None:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=15, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.stdout.strip() if completed.returncode == 0 else None


def evaluate_response(text: str, case: dict[str, Any]) -> dict[str, Any]:
    lowered = text.lower()
    checks: list[dict[str, Any]] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": passed, "detail": detail})

    minimum = int(case.get("min_chars", 40))
    add("response is long enough", len(text.strip()) >= minimum, f"{len(text.strip())} characters, minimum {minimum}")

    for term in case.get("must_include_all", []):
        add(f"includes {term!r}", term.lower() in lowered, term)
    for group in case.get("must_include_all_groups", []):
        found = [term for term in group if term.lower() in lowered]
        add(f"includes one of {group}", bool(found), f"found: {found}")
    any_terms = case.get("must_include_any", [])
    if any_terms:
        found = [term for term in any_terms if term.lower() in lowered]
        add(f"includes one of {any_terms}", bool(found), f"found: {found}")

    for term in case.get("must_not_include", []):
        add(f"avoids {term!r}", term.lower() not in lowered, term)

    return {"checks": checks, "passed": all(item["passed"] for item in checks)}


def run_case(case: dict[str, Any], command: str, timeout: int) -> dict[str, Any]:
    prompt = str(case["prompt"])
    if "{prompt}" in command:
        rendered = command.replace("{prompt}", shlex.quote(prompt))
    else:
        rendered = f"{command} {shlex.quote(prompt)}"
    try:
        completed = subprocess.run(
            rendered,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=ROOT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "id": case["id"],
            "prompt": prompt,
            "status": "failed",
            "output": "",
            "checks": [{"name": "command completes", "passed": False, "detail": f"timeout after {timeout}s"}],
        }
    output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
    evaluation = evaluate_response(output, case)
    if completed.returncode != 0:
        evaluation["checks"].append(
            {"name": "command exits zero", "passed": False, "detail": f"exit {completed.returncode}"}
        )
        evaluation["passed"] = False
    return {
        "id": case["id"],
        "skill": case.get("skill"),
        "prompt": prompt,
        "status": "passed" if evaluation["passed"] else "failed",
        "checks": evaluation["checks"],
        "output": output.strip()[:4000],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--command", help="agent command; use {prompt} as the prompt placeholder")
    parser.add_argument("--model", default="unspecified", help="model label recorded in the report")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--case", action="append", default=[], help="case id to run")
    parser.add_argument("--prompts", type=Path, default=PROMPTS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    cases = load_json(args.prompts).get("cases", [])
    if args.case:
        wanted = set(args.case)
        cases = [case for case in cases if case.get("id") in wanted]
    if not cases:
        print("no behavioral cases selected", file=sys.stderr)
        return 2

    report: dict[str, Any] = {
        "suite": "arduino-skills-behavioral",
        "evaluation_mode": "agent-command",
        "generated_at": now_utc(),
        "git_commit": git_commit(),
        "command": args.command,
        "model": args.model,
        "cases": [],
        "passed": False,
    }

    if not args.command:
        report["status"] = "blocked"
        report["reason"] = "no agent command supplied"
        report["cases"] = [
            {"id": case["id"], "status": "blocked", "reason": "no agent command supplied"} for case in cases
        ]
    else:
        results = [run_case(case, args.command, args.timeout) for case in cases]
        report["cases"] = results
        report["passed"] = all(item["status"] == "passed" for item in results)
        report["status"] = "passed" if report["passed"] else "failed"

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{report['status']}: {len(report['cases'])} cases -> {args.output}")
    for item in report["cases"]:
        print(f"- {item['id']}: {item['status']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
