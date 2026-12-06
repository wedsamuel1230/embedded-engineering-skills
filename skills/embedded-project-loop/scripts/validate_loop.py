#!/usr/bin/env python3
"""Validate a durable loop state and ledger against the repository contract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from run_arduino_evals import validate_loop_artifacts  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    try:
        state = json.loads(args.state.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"state error: {exc}")
        return 1
    try:
        ledger = args.ledger.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ledger error: {exc}")
        return 1
    errors = validate_loop_artifacts(state, ledger, args.state.parent)
    if errors:
        for error in errors:
            print(f"- {error}")
        return 1
    print("loop contract: pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
