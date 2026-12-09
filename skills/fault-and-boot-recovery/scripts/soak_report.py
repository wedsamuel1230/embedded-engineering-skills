#!/usr/bin/env python3
"""Run the soak-log audit from the fault-forensics skill."""

from pathlib import Path
import runpy
import sys

TOOL = Path(__file__).resolve().parents[3] / "skills" / "embedded-project-router" / "scripts" / "maker_tools.py"
sys.argv[1:1] = ["soak"]
runpy.run_path(str(TOOL), run_name="__main__")
