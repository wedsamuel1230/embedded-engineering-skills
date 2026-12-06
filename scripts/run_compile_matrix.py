#!/usr/bin/env python3
"""Run a multi-board compile matrix for generated snippets, projects, and OTA.

Each target is independent. CI can run one target per job or the whole matrix
locally. Results carry command, duration, exit code, and a short output tail.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "evals" / "compile-matrix.json"
SNIPPET = ROOT / "skills" / "runtime-and-control" / "scripts" / "generate_snippet.py"
SCAFFOLD = ROOT / "skills" / "build-and-project-workflow" / "scripts" / "scaffold_project.py"
OTA = ROOT / "skills" / "connectivity-and-deployment" / "scripts" / "scaffold_ota.py"

TARGETS: dict[str, dict[str, Any]] = {
    "snippet-i2c-uno": {"kind": "snippet", "pattern": "i2c", "board": "uno", "fqbn": "arduino:avr:uno"},
    "snippet-i2c-esp32": {"kind": "snippet", "pattern": "i2c", "board": "esp32", "fqbn": "esp32:esp32:esp32"},
    "snippet-scheduler-uno": {"kind": "snippet", "pattern": "scheduler", "board": "uno", "fqbn": "arduino:avr:uno"},
    "snippet-i2c-unor4": {"kind": "snippet", "pattern": "i2c", "board": "uno", "fqbn": "arduino:renesas_uno:minima"},
    "project-robot-uno": {"kind": "project", "type": "robot", "board": "uno", "name": "RobotMatrix"},
    "project-environmental-esp32": {"kind": "project", "type": "environmental", "board": "esp32", "name": "EnvMatrix"},
    "project-iot-esp32": {"kind": "project", "type": "iot", "board": "esp32", "name": "IotMatrix"},
    "project-iot-esp32c6": {"kind": "project", "type": "iot", "board": "esp32c6", "name": "IotC6Matrix"},
    "project-robot-rp2040": {"kind": "project", "type": "robot", "board": "rp2040", "name": "RobotPicoMatrix"},
    "project-iot-esp32c3": {"kind": "project", "type": "iot", "board": "esp32c3", "name": "IotC3Matrix"},
    "ota-esp32": {"kind": "ota", "fqbn": "esp32:esp32:esp32:PartitionScheme=min_spiffs"},
}


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def run(command: list[str], cwd: Path, timeout: int = 600) -> dict[str, Any]:
    started = time.monotonic()
    try:
        completed = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False)
        duration = round(time.monotonic() - started, 1)
        output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
        return {
            "command": " ".join(command),
            "exit": completed.returncode,
            "duration_s": duration,
            "passed": completed.returncode == 0,
            "tail": output.strip()[-1200:],
        }
    except FileNotFoundError:
        return {"command": " ".join(command), "exit": 127, "duration_s": 0, "passed": False, "tail": "command not found"}
    except subprocess.TimeoutExpired:
        return {"command": " ".join(command), "exit": 124, "duration_s": timeout, "passed": False, "tail": "timeout"}


def prepare(name: str, target: dict[str, Any], work: Path) -> Path:
    kind = target["kind"]
    if kind == "snippet":
        sketch = work / name
        sketch.mkdir(parents=True, exist_ok=True)
        run([sys.executable, str(SNIPPET), "--pattern", target["pattern"], "--board", target["board"], "--output", str(sketch / f"{name}.ino")], ROOT)
        return sketch
    if kind == "project":
        run(
            [
                sys.executable,
                str(SCAFFOLD),
                "--type",
                target["type"],
                "--board",
                target["board"],
                "--name",
                target["name"],
                "--output",
                str(work / name),
            ],
            ROOT,
        )
        return work / name
    if kind == "ota":
        run(
            [
                sys.executable,
                str(OTA),
                "--output",
                str(work / name),
                "--owner",
                "compile-matrix",
                "--repo",
                "fixture",
                "--version",
                "0.1.0",
            ],
            ROOT,
        )
        return work / name / "ota_github"
    raise ValueError(f"unknown target kind: {kind}")


def compile_command(name: str, target: dict[str, Any], path: Path, build: Path) -> list[str]:
    if target["kind"] in ("snippet", "ota"):
        return ["arduino-cli", "compile", "--fqbn", target["fqbn"], "--output-dir", str(build), str(path)]
    return ["pio", "run", "-d", str(path)]


def run_target(name: str, work: Path) -> dict[str, Any]:
    target = TARGETS[name]
    path = prepare(name, target, work)
    build = work / f"{name}-build"
    command = compile_command(name, target, path, build)
    result = run(command, ROOT)
    return {
        "id": name,
        "kind": target["kind"],
        "path": str(path.relative_to(work)),
        **result,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", action="append", default=[], choices=sorted(TARGETS))
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    if args.list:
        for name, target in TARGETS.items():
            print(f"{name}: {target}")
        return 0

    selected = args.target or list(TARGETS)
    report: dict[str, Any] = {
        "suite": "arduino-skills-compile-matrix",
        "generated_at": now_utc(),
        "targets": [],
        "passed": False,
    }
    with tempfile.TemporaryDirectory(prefix="compile-matrix-") as temp:
        work = Path(temp)
        report["targets"] = [run_target(name, work) for name in selected]
    report["passed"] = all(item["passed"] for item in report["targets"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for item in report["targets"]:
        print(f"{item['id']}: {'pass' if item['passed'] else 'fail'} ({item['duration_s']}s)")
    print(f"wrote {args.output} (passed={report['passed']})")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
