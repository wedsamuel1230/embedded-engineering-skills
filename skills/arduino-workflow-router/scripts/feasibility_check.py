#!/usr/bin/env python3
"""Run the project feasibility packet from the router skill."""

from pathlib import Path
import runpy
import sys

TOOL = Path(__file__).resolve().parents[3] / "skills" / "arduino-workflow-router" / "scripts" / "maker_tools.py"
sys.argv[1:1] = ["feasibility"]
runpy.run_path(str(TOOL), run_name="__main__")
