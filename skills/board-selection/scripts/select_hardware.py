#!/usr/bin/env python3
"""Select boards, SBCs, MCUs, ICs, or parts from source-backed catalogs."""

from pathlib import Path
import runpy
import sys

TOOL = Path(__file__).resolve().parents[3] / "skills" / "arduino-workflow-router" / "scripts" / "maker_tools.py"
sys.argv[1:1] = ["select-hardware"]
runpy.run_path(str(TOOL), run_name="__main__")
