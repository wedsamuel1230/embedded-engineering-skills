#!/usr/bin/env python3
"""Lint a systemd unit and an SBC runtime profile for embedded Linux use.

Standard library only. Findings are static checks of a unit file and a JSON
profile; whether the service actually survives a reboot, a watchdog event, or a
power cut is hardware evidence.

Example:
    python3 scripts/unit_lint.py --unit app.service --profile profile.json
    python3 scripts/unit_lint.py --example
"""

from __future__ import annotations

import argparse
import configparser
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

EXAMPLE_UNIT = """[Unit]
Description=Sensor node daemon
After=network-online.target

[Service]
ExecStart=/usr/local/bin/sensor-node
Restart=always
RestartSec=2
User=sensor
WatchdogSec=30
NoNewPrivileges=true
ReadOnlyPaths=/usr

[Install]
WantedBy=multi-user.target
"""

EXAMPLE_PROFILE = {
    "distro": "Raspberry Pi OS Lite",
    "rootfs": "read-write",
    "boot_media": "eMMC",
    "gpio_access": "libgpiod-character-device",
    "watchdog_device": "/dev/watchdog",
    "logging": "journald-persistent",
    "update_method": "A/B image with signed artifacts",
    "power_loss_tested": False,
}


def parse_unit(text: str) -> dict:
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        raise ValueError(f"unit file is not parseable: {exc}") from exc
    service = dict(parser["Service"]) if parser.has_section("Service") else {}
    return {"service": service, "has_install": parser.has_section("Install")}


def lint(unit_text: str, profile: dict) -> dict:
    parsed = parse_unit(unit_text)
    service = parsed["service"]
    problems: list[str] = []
    notes: list[str] = []

    if not service.get("ExecStart"):
        problems.append("no ExecStart: the unit starts nothing")
    restart = service.get("Restart", "no").lower()
    if restart not in {"always", "on-failure", "on-abnormal"}:
        problems.append(f"Restart={restart}: a power-cycle-safe daemon needs an explicit restart policy")
    if service.get("User", "root").lower() == "root":
        problems.append("service runs as root: create a dedicated user")
    if str(service.get("NoNewPrivileges", "false")).lower() != "true":
        problems.append("NoNewPrivileges is not enabled")
    if "ReadOnlyPaths" not in service and "ProtectSystem" not in service:
        problems.append("no ProtectSystem/ReadOnlyPaths: a writable system partition wears the SD/eMMC and widens the blast radius")
    if "watchdog_device" in profile and "WatchdogSec" not in service:
        problems.append("watchdog device declared but the unit does not arm WatchdogSec")
    if "WatchdogSec" in service and "RuntimeMaxSec" not in service:
        notes.append("WatchdogSec is armed without RuntimeMaxSec; a hung-but-responsive process will not be restarted")
    for field in ("MemoryMax", "CPUQuota", "TasksMax"):
        if field not in service:
            notes.append(f"{field} not set; the daemon can starve the rest of the system")
    if parsed["has_install"]:
        install = service.get("WantedBy")
        notes.append("Install section present; enable the unit explicitly, do not rely on a manual start")
    else:
        notes.append("no Install section: the unit will not start at boot through multi-user.target")

    if str(profile.get("rootfs", "")).lower().startswith("read-write"):
        problems.append("rootfs is read-write: prefer a read-only rootfs and a separate data partition")
    if str(profile.get("gpio_access", "")).lower() in {"sysfs", "/sys/class/gpio"}:
        problems.append("GPIO access via sysfs is deprecated; use libgpiod character devices")
    if not str(profile.get("watchdog_device", "")).strip():
        problems.append("no hardware watchdog device declared")
    if str(profile.get("logging", "")).lower() in {"none", "volatile"}:
        notes.append("volatile logging loses the evidence of a field reset; make journald persistent or ship logs")
    if not profile.get("power_loss_tested"):
        problems.append("power loss has not been tested: an embedded Linux device must survive unannounced power removal")
    if not str(profile.get("update_method", "")).strip():
        problems.append("no update method declared; an SBC in the field needs a signed, recoverable update path")

    return {
        "service_user": service.get("User", "root"),
        "restart": restart,
        "watchdog_s": service.get("WatchdogSec"),
        "problems": problems,
        "notes": notes,
        "boundary": not_evaluable_boundary(
            "Static unit and profile lint. Boot survival, watchdog behaviour, and "
            "power-loss recovery are hardware evidence and must be tested on the device."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unit", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(argv)
    if args.example:
        unit_text = EXAMPLE_UNIT
        profile = dict(EXAMPLE_PROFILE)
    else:
        if not args.unit:
            parser.print_help()
            return 2
        try:
            unit_text = args.unit.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"cannot read unit: {exc}", file=sys.stderr)
            return 2
        profile = {}
        if args.profile:
            try:
                profile = json.loads(args.profile.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                print(f"cannot read profile: {exc}", file=sys.stderr)
                return 2
    try:
        result = lint(unit_text, profile)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"service_user: {result['service_user']}")
        print(f"restart: {result['restart']}")
        print(f"watchdog_s: {result['watchdog_s']}")
        print(f"problems: {len(result['problems'])}")
        for item in result["problems"]:
            print(f"  - {item}")
        print(f"notes: {len(result['notes'])}")
        for item in result["notes"]:
            print(f"  - {item}")
        print(f"boundary: {boundary_text(result['boundary'])}")
    if args.strict and result["problems"]:
        return 1
    return 0


if __name__ == "__main__":
    _code = main()
    if _code == 0 and "--example" in sys.argv and "--json" not in sys.argv:
        print("\nrepo: https://github.com/wedsamuel1230/embedded-engineering-skills")
    raise SystemExit(_code)
