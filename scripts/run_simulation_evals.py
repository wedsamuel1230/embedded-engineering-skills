#!/usr/bin/env python3
"""Run tiered simulation evidence checks for Wokwi fixtures.

Tiers:
  T0 static fixture contract (always)
  T2 exact-target compile with arduino-cli (--compile / --simulate)
  T3 board-level simulation with wokwi-cli (--simulate)

The runner never reports a stage as passed unless it actually ran. Missing
tools or a missing token produce ``blocked``, not a pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SIM_DIR = ROOT / "sim"
DEFAULT_OUTPUT = ROOT / "evals" / "simulation-results.json"
DEFAULT_CHECK_OUTPUT = ROOT / "evals" / "simulation-check.json"
DEFAULT_ARTIFACTS = ROOT / "evals" / "simulation-artifacts"
REQUIRED_MANIFEST_KEYS = ("id", "fqbn", "sketch", "scenario")
STATUS_ORDER = {"passed": 0, "skipped": 1, "blocked": 2, "failed": 3}
PART_ID_RE = re.compile(r"part-id:\s*['\"]?([A-Za-z0-9_.-]+)")


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(name: str, status: str, detail: str) -> dict[str, str]:
    return {"name": name, "status": status, "detail": detail}


def worst(statuses: list[str]) -> str:
    return max(statuses, key=STATUS_ORDER.__getitem__, default="passed")


def safe_relative(value: Any, label: str, errors: list[str]) -> Path | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label} is missing or empty")
        return None
    path = Path(value)
    if path.is_absolute() or value.startswith(("/", "\\")) or (len(value) > 1 and value[1] == ":") or "\\" in value or ".." in path.parts:
        errors.append(f"{label} must be a relative POSIX path: {value!r}")
        return None
    return path


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_fixture(fixture: Path) -> list[str]:
    """Return contract errors for one fixture. Pure filesystem work."""
    errors: list[str] = []
    toml_path = fixture / "wokwi.toml"
    if not toml_path.is_file():
        return [f"missing {toml_path.name}"]

    try:
        config = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, OSError) as exc:
        return [f"invalid wokwi.toml: {exc}"]

    wokwi = config.get("wokwi")
    if not isinstance(wokwi, dict):
        errors.append("wokwi.toml must contain a [wokwi] table")
        wokwi = {}
    if wokwi.get("version") != 1:
        errors.append("wokwi.toml [wokwi].version must be 1")
    for key in ("firmware", "elf"):
        safe_relative(wokwi.get(key), f"wokwi.toml [wokwi].{key}", errors)

    diagram_path = fixture / "diagram.json"
    part_ids: set[str] = set()
    if not diagram_path.is_file():
        errors.append("missing diagram.json")
    else:
        try:
            diagram = load_json(diagram_path)
        except (json.JSONDecodeError, OSError) as exc:
            errors.append(f"invalid diagram.json: {exc}")
            diagram = {}
        parts = diagram.get("parts")
        if not isinstance(parts, list) or not parts:
            errors.append("diagram.json parts must be a non-empty list")
            parts = []
        for index, part in enumerate(parts):
            if not isinstance(part, dict):
                errors.append(f"diagram part {index} is not an object")
                continue
            part_id = part.get("id")
            if not isinstance(part_id, str) or not part_id:
                errors.append(f"diagram part {index} has no id")
                continue
            if part_id in part_ids:
                errors.append(f"duplicate diagram part id: {part_id}")
            part_ids.add(part_id)
            if not isinstance(part.get("type"), str) or not part["type"]:
                errors.append(f"diagram part {part_id} has no type")

        connections = diagram.get("connections", [])
        if not isinstance(connections, list):
            errors.append("diagram.json connections must be a list")
            connections = []
        for index, connection in enumerate(connections):
            if not isinstance(connection, list) or len(connection) < 2:
                errors.append(f"diagram connection {index} is not an endpoint pair")
                continue
            for endpoint in connection[:2]:
                if not isinstance(endpoint, str) or ":" not in endpoint:
                    errors.append(f"diagram connection {index} has an invalid endpoint: {endpoint!r}")
                    continue
                part_id = endpoint.split(":", 1)[0]
                if part_id.startswith("$"):
                    continue
                if part_id not in part_ids:
                    errors.append(f"diagram connection {index} names unknown part: {part_id}")

    manifest_path = fixture / "manifest.json"
    manifest: dict[str, Any] = {}
    if not manifest_path.is_file():
        errors.append("missing manifest.json")
    else:
        try:
            manifest = load_json(manifest_path)
        except (json.JSONDecodeError, OSError) as exc:
            errors.append(f"invalid manifest.json: {exc}")
            manifest = {}
        if not isinstance(manifest, dict):
            errors.append("manifest.json must be an object")
            manifest = {}
        for key in REQUIRED_MANIFEST_KEYS:
            if not manifest.get(key):
                errors.append(f"manifest.json missing {key}")

    sketch = manifest.get("sketch")
    if isinstance(sketch, str) and sketch:
        sketch_dir = fixture / sketch
        if not sketch_dir.is_dir():
            errors.append(f"sketch directory not found: {sketch}")
        elif not list(sketch_dir.glob("*.ino")):
            errors.append(f"sketch directory has no .ino file: {sketch}")

    scenario = manifest.get("scenario")
    if isinstance(scenario, str) and scenario:
        scenario_path = fixture / scenario
        if not scenario_path.is_file():
            errors.append(f"scenario not found: {scenario}")
        else:
            referenced = set(PART_ID_RE.findall(scenario_path.read_text(encoding="utf-8")))
            for part_id in sorted(referenced - part_ids):
                errors.append(f"scenario references unknown part: {part_id}")
    return errors


def tool_version(name: str, args: tuple[str, ...]) -> str | None:
    path = shutil.which(name)
    if not path:
        return None
    try:
        completed = subprocess.run(
            [path, *args], capture_output=True, text=True, timeout=15, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = (completed.stdout or completed.stderr).strip().splitlines()
    return lines[0].strip() if lines else path


def git_metadata() -> dict[str, Any]:
    def run(args: list[str]) -> str | None:
        try:
            completed = subprocess.run(
                ["git", *args], capture_output=True, text=True, timeout=15, check=False
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        return completed.stdout.strip() if completed.returncode == 0 else None

    commit = run(["rev-parse", "HEAD"])
    status = run(["status", "--porcelain"])
    return {"commit": commit, "dirty": bool(status)}


def compile_fixture(fixture: Path, manifest: dict[str, Any]) -> dict[str, str]:
    cli = shutil.which("arduino-cli")
    if not cli:
        return check("exact-target compile", "blocked", "arduino-cli not found")

    fqbn = str(manifest["fqbn"])
    sketch_dir = fixture / str(manifest["sketch"])
    build_dir = fixture / "build"
    command = [
        cli,
        "compile",
        "--fqbn",
        fqbn,
        "--output-dir",
        str(build_dir),
        str(sketch_dir),
    ]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, timeout=600, check=False
        )
    except subprocess.TimeoutExpired:
        return check("exact-target compile", "failed", "arduino-cli compile timed out")
    if completed.returncode != 0:
        tail = (completed.stderr or completed.stdout).strip()[-1200:]
        return check("exact-target compile", "failed", tail or f"exit {completed.returncode}")

    try:
        config = tomllib.loads((fixture / "wokwi.toml").read_text(encoding="utf-8"))
        firmware = fixture / str(config["wokwi"]["firmware"])
    except (OSError, KeyError, tomllib.TOMLDecodeError) as exc:
        return check("exact-target compile", "failed", f"firmware path unreadable: {exc}")
    if not firmware.is_file():
        return check(
            "exact-target compile",
            "failed",
            f"compiled but firmware path is missing: {firmware.relative_to(fixture)}",
        )
    return check(
        "exact-target compile",
        "passed",
        f"{fqbn}; {firmware.relative_to(fixture)} ({firmware.stat().st_size} bytes)",
    )


def simulate_fixture(
    fixture: Path, manifest: dict[str, Any], artifact_dir: Path
) -> dict[str, str]:
    cli = shutil.which("wokwi-cli")
    if not cli:
        return check("board-level simulation", "blocked", "wokwi-cli not found")
    token = os.environ.get("WOKWI_CLI_TOKEN", "")
    if not token:
        return check("board-level simulation", "blocked", "WOKWI_CLI_TOKEN is not set")
    if not token.startswith("wok_") or len(token) != 44:
        return check(
            "board-level simulation",
            "blocked",
            "WOKWI_CLI_TOKEN does not match the expected wok_ + 40 character format",
        )

    artifact_dir.mkdir(parents=True, exist_ok=True)
    serial_log = artifact_dir / "serial.log"
    timeout_ms = int(manifest.get("timeout_ms", 30000))
    command = [
        cli,
        str(fixture),
        "--scenario",
        str(manifest["scenario"]),
        "--timeout",
        str(timeout_ms),
        "--serial-log-file",
        str(serial_log),
        "--quiet",
    ]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, timeout=max(120, timeout_ms // 1000 + 60), check=False
        )
    except subprocess.TimeoutExpired:
        return check("board-level simulation", "failed", "wokwi-cli timed out")

    if completed.returncode != 0:
        tail = (completed.stderr or completed.stdout).strip()[-1200:]
        serial_tail = serial_log.read_text(encoding="utf-8", errors="replace")[-800:] if serial_log.is_file() else ""
        detail = tail or f"wokwi-cli exit {completed.returncode}"
        if serial_tail:
            detail = f"{detail}; serial tail: {serial_tail}"
        return check("board-level simulation", "failed", detail)

    serial_text = serial_log.read_text(encoding="utf-8", errors="replace") if serial_log.is_file() else ""
    missing = [marker for marker in manifest.get("serial_expect", []) if marker not in serial_text]
    if missing:
        return check(
            "board-level simulation",
            "failed",
            f"simulation ended but serial is missing: {missing}",
        )
    return check(
        "board-level simulation",
        "passed",
        f"scenario {manifest['scenario']} met all serial markers",
    )


def run_fixture(
    fixture: Path,
    *,
    do_compile: bool,
    do_simulate: bool,
    artifacts_root: Path,
) -> dict[str, Any]:
    manifest: dict[str, Any] = {}
    try:
        manifest = load_json(fixture / "manifest.json")
    except (OSError, json.JSONDecodeError):
        pass
    fixture_id = manifest.get("id", fixture.name) if isinstance(manifest, dict) else fixture.name

    errors = validate_fixture(fixture)
    checks = [
        check(
            "static fixture contract",
            "failed" if errors else "passed",
            "; ".join(errors) if errors else "config, diagram, manifest, scenario, and sketch agree",
        )
    ]

    if errors:
        checks.append(check("exact-target compile", "skipped", "static contract failed"))
        checks.append(check("board-level simulation", "skipped", "static contract failed"))
    else:
        if do_compile:
            compiled = compile_fixture(fixture, manifest)
            checks.append(compiled)
        else:
            checks.append(check("exact-target compile", "skipped", "--compile not requested"))

        compile_status = checks[-1]["status"]
        if do_simulate and compile_status == "passed":
            checks.append(simulate_fixture(fixture, manifest, artifacts_root / fixture_id))
        elif do_simulate:
            checks.append(check("board-level simulation", "skipped", "compile did not pass"))
        else:
            checks.append(check("board-level simulation", "skipped", "--simulate not requested"))

    statuses = [item["status"] for item in checks]
    result: dict[str, Any] = {
        "id": fixture_id,
        "fixture": str(fixture.relative_to(ROOT)),
        "board": manifest.get("board") if isinstance(manifest, dict) else None,
        "fqbn": manifest.get("fqbn") if isinstance(manifest, dict) else None,
        "manifest_sha256": sha256(fixture / "manifest.json")
        if (fixture / "manifest.json").is_file()
        else None,
        "checks": checks,
        "status": worst(statuses),
        "simulation_status": checks[-1]["status"],
    }
    return result


def describe(fixture: dict[str, Any]) -> str:
    lines = [f"{fixture['id']}: {fixture['status']}"]
    for item in fixture["checks"]:
        lines.append(f"  {item['name']}: {item['status']} — {item['detail']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="static fixture validation only (default)"
    )
    parser.add_argument("--compile", action="store_true", help="compile each fixture with arduino-cli")
    parser.add_argument("--simulate", action="store_true", help="compile and run wokwi-cli")
    parser.add_argument(
        "--require-simulation",
        action="store_true",
        help="fail unless every fixture's simulation stage passed",
    )
    parser.add_argument("--fixture", action="append", default=[], help="fixture directory to run")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--artifacts", type=Path, default=DEFAULT_ARTIFACTS)
    args = parser.parse_args(argv)

    do_compile = args.compile or args.simulate
    do_simulate = args.simulate

    if args.fixture:
        fixtures = [Path(item).resolve() for item in args.fixture]
    else:
        fixtures = [path.parent for path in sorted(SIM_DIR.glob("*/wokwi.toml"))]
    if not fixtures:
        print(f"no fixtures found under {SIM_DIR}", file=sys.stderr)
        return 2

    results = [
        run_fixture(
            fixture,
            do_compile=do_compile,
            do_simulate=do_simulate,
            artifacts_root=args.artifacts,
        )
        for fixture in fixtures
    ]

    if do_simulate:
        passed = all(
            item["status"] != "failed" and item["simulation_status"] == "passed"
            for item in results
        )
    elif do_compile:
        passed = all(
            any(
                check["name"] == "exact-target compile" and check["status"] == "passed"
                for check in item["checks"]
            )
            for item in results
        )
    else:
        passed = all(item["status"] != "failed" for item in results)
    if args.require_simulation:
        passed = passed and all(item["simulation_status"] == "passed" for item in results)

    report = {
        "suite": "arduino-skills-simulation",
        "evaluation_mode": "tiered-simulation-evidence",
        "generated_at": now_utc(),
        "git": git_metadata(),
        "python": sys.version.split()[0],
        "tools": {
            "arduino_cli": tool_version("arduino-cli", ("version",)),
            "wokwi_cli": tool_version("wokwi-cli", ("--version",)),
        },
        "requested": {
            "compile": do_compile,
            "simulate": do_simulate,
            "require_simulation": args.require_simulation,
        },
        "fixtures": results,
        "passed": passed,
    }

    args.output = args.output or (
        DEFAULT_OUTPUT if do_compile or do_simulate else DEFAULT_CHECK_OUTPUT
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for item in results:
        print(describe(item))
    print(f"wrote {args.output} (passed={passed})")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
