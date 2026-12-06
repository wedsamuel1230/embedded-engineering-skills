#!/usr/bin/env python3
"""Audit a claims ledger against the evidence stages."""

from pathlib import Path
import runpy
import sys

TOOL = Path(__file__).resolve().parents[3] / "skills" / "arduino-workflow-router" / "scripts" / "maker_tools.py"
sys.argv[1:1] = ["claim-audit"]
runpy.run_path(str(TOOL), run_name="__main__")
