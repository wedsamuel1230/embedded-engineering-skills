#!/usr/bin/env python3
"""Repository-root entrypoint for the shared maker tools.

The implementation lives in the arduino-workflow-router skill so a skill-set
install carries the tool. Run this wrapper from the repository root.
"""

from pathlib import Path
import runpy

TARGET = Path(__file__).resolve().parents[1] / "skills" / "embedded-project-router" / "scripts" / "maker_tools.py"
runpy.run_path(str(TARGET), run_name="__main__")
