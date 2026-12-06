#!/usr/bin/env python3
"""Executable helpers for maker planning, wiring, reliability, OTA, and claims.

Subcommands:
  feasibility   project JSON -> risk table, buy list, next experiments
  wiring        project JSON -> pin table, Mermaid netlist, BOM
  soak          serial log -> reset/heap/brownout verdict
  ota-scaffold  generate a self-hosted GitHub Releases OTA sketch
  enclosure     project JSON -> OpenSCAD enclosure + connector cutouts
  claim-audit   claims JSON -> verified / unverified / blocked ledger
  select-board  requirements JSON -> candidate boards from the source index

The tool is deliberately conservative: a missing input becomes a question or a
blocker, never a silent pass.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
BOARD_INDEX = ROOT / "references" / "boards" / "index.json"
PARTS_INDEX = ROOT / "references" / "parts" / "index.json"
ENCLOSURE_GENERATOR = ROOT / "skills" / "bom-and-enclosure" / "scripts" / "generate_enclosure.py"
SEVERITY_ORDER = {"blocker": 3, "warning": 2, "info": 1}
GITHUB_ROOT_CA = """-----BEGIN CERTIFICATE-----
MIIDRjCCAsugAwIBAgIQGp6v7G3o4ZtcGTFBto2Q3TAKBggqhkjOPQQDAzCBiDEL
MAkGA1UEBhMCVVMxEzARBgNVBAgTCk5ldyBKZXJzZXkxFDASBgNVBAcTC0plcnNl
eSBDaXR5MR4wHAYDVQQKExVUaGUgVVNFUlRSVVNUIE5ldHdvcmsxLjAsBgNVBAMT
JVVTRVJUcnVzdCBFQ0MgQ2VydGlmaWNhdGlvbiBBdXRob3JpdHkwHhcNMjEwMzIy
MDAwMDAwWhcNMzgwMTE4MjM1OTU5WjBfMQswCQYDVQQGEwJHQjEYMBYGA1UEChMP
U2VjdGlnbyBMaW1pdGVkMTYwNAYDVQQDEy1TZWN0aWdvIFB1YmxpYyBTZXJ2ZXIg
QXV0aGVudGljYXRpb24gUm9vdCBFNDYwdjAQBgcqhkjOPQIBBgUrgQQAIgNiAAR2
+pmpbiDt+dd34wc7qNs9Xzjoq1WmVk/WSOrsfy2qw7LFeeyZYX8QeccCWvkEN/U0
NSt3zn8gj1KjAIns1aeibVvjS5KToID1AZTc8GgHHs3u/iVStSBDHBv+6xnOQ6Oj
ggEgMIIBHDAfBgNVHSMEGDAWgBQ64QmG1M8ZwpZ2dEl23OA1xmNjmjAdBgNVHQ4E
FgQU0SLaTFnxS18mOKqd1u7rDcP7qWEwDgYDVR0PAQH/BAQDAgGGMA8GA1UdEwEB
/wQFMAMBAf8wHQYDVR0lBBYwFAYIKwYBBQUHAwEGCCsGAQUFBwMCMBEGA1UdIAQK
MAgwBgYEVR0gADBQBgNVHR8ESTBHMEWgQ6BBhj9odHRwOi8vY3JsLnVzZXJ0cnVz
dC5jb20vVVNFUlRydXN0RUNDQ2VydGlmaWNhdGlvbkF1dGhvcml0eS5jcmwwNQYI
KwYBBQUHAQEEKTAnMCUGCCsGAQUFBzABhhlodHRwOi8vb2NzcC51c2VydHJ1c3Qu
Y29tMAoGCCqGSM49BAMDA2kAMGYCMQCMCyBit99vX2ba6xEkDe+YO7vC0twjbkv9
PKpqGGuZ61JZryjFsp+DFpEclCVy4noCMQCwvZDXD/m2Ko1HA5Bkmz7YQOFAiNDD
49IWa2wdT7R3DtODaSXH/BiXv8fwB9su4tU=
-----END CERTIFICATE-----
"""
PIN_FIELDS = ("pin", "gpio", "number")


@dataclass
class Risk:
    severity: str
    area: str
    message: str
    fix: str

    def as_dict(self) -> dict[str, str]:
        return {
            "severity": self.severity,
            "area": self.area,
            "message": self.message,
            "fix": self.fix,
        }


@dataclass
class ProjectReport:
    project: str
    board: dict[str, Any] | None
    verdict: str
    risks: list[Risk] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    buy_list: list[str] = field(default_factory=list)
    experiments: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "project": self.project,
            "board": self.board.get("id") if self.board else None,
            "verdict": self.verdict,
            "risks": [item.as_dict() for item in self.risks],
            "questions": self.questions,
            "buy_list": self.buy_list,
            "experiments": self.experiments,
        }


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def parse_voltage(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"(\d+(?:\.\d+)?)\s*V", str(value), re.IGNORECASE)
    return float(match.group(1)) if match else None


def parse_pin(value: Any) -> int | str | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip()
    match = re.search(r"(\d+)$", text)
    return int(match.group(1)) if match else text.lower() or None


def board_profiles() -> list[dict[str, Any]]:
    data = load_json(BOARD_INDEX)
    return list(data.get("profiles", []))


def board_match(query: str, profiles: list[dict[str, Any]] | None = None) -> tuple[dict[str, Any] | None, str, list[dict[str, Any]]]:
    profiles = profiles or board_profiles()
    target = normalize(query)
    if not target:
        return None, "unsupported", []

    def names(profile: dict[str, Any]) -> list[str]:
        values = [profile.get("id", ""), profile.get("name", "")]
        values.extend(profile.get("aliases", []))
        return [name for name in values if name]

    exact = [profile for profile in profiles if any(normalize(name) == target for name in names(profile))]
    if len(exact) == 1:
        return exact[0], "resolved", exact
    if len(exact) > 1:
        return None, "ambiguous", exact

    partial = [profile for profile in profiles if any(target in normalize(name) or normalize(name) in target for name in names(profile))]
    if len(partial) == 1:
        return partial[0], "resolved", partial
    if len(partial) > 1:
        return None, "ambiguous", partial
    return None, "unsupported", []


def resolve_board(query: str, profiles: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    return board_match(query, profiles)[0]


def project_peripherals(project: dict[str, Any]) -> list[dict[str, Any]]:
    items = project.get("peripherals", [])
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def infer_interface(entry: dict[str, Any]) -> str:
    interface = interface_tag(entry.get("interface"))
    if interface:
        return interface
    signal = normalize(str(entry.get("signal", "")))
    if "sda" in signal or "scl" in signal:
        return "i2c"
    if "mosi" in signal or "miso" in signal or "sck" in signal or "cs" in signal:
        return "spi"
    if "tx" in signal or "rx" in signal:
        return "uart"
    return ""


def shared_signal(previous: dict[str, Any], current: dict[str, Any]) -> bool:
    previous_interface = infer_interface(previous)
    current_interface = infer_interface(current)
    if previous_interface != current_interface or previous_interface not in ("i2c", "spi", "uart", "can"):
        return False
    previous_signal = normalize(str(previous.get("signal", "")))
    current_signal = normalize(str(current.get("signal", "")))
    return bool(previous_signal and current_signal and (previous_signal in current_signal or current_signal in previous_signal))


def pin_conflicts(entries: list[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    seen: dict[Any, dict[str, Any]] = {}
    conflicts: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for entry in entries:
        pin = entry["pin"]
        if pin is None:
            continue
        previous = seen.get(pin)
        if previous and not shared_signal(previous, entry):
            conflicts.append((previous, entry))
        elif not previous:
            seen[pin] = entry
    return conflicts


def pin_entries(project: dict[str, Any]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for item in project.get("pins", []) if isinstance(project.get("pins"), list) else []:
        if not isinstance(item, dict):
            continue
        pin = next((item[key] for key in PIN_FIELDS if key in item), None)
        entries.append(
            {
                "pin": parse_pin(pin),
                "raw": pin,
                "signal": item.get("signal", ""),
                "direction": item.get("direction", "unknown"),
                "owner": "project",
            }
        )
    for peripheral in project_peripherals(project):
        pins = peripheral.get("pins", {})
        if isinstance(pins, dict):
            for signal, pin in pins.items():
                entries.append(
                    {
                        "pin": parse_pin(pin),
                        "raw": pin,
                        "signal": str(signal),
                        "direction": peripheral.get("direction", "unknown"),
                        "owner": peripheral.get("name", "peripheral"),
                        "interface": peripheral.get("interface", ""),
                    }
                )
        elif isinstance(pins, list):
            for pin in pins:
                entries.append(
                    {
                        "pin": parse_pin(pin),
                        "raw": pin,
                        "signal": peripheral.get("interface", "signal"),
                        "direction": peripheral.get("direction", "unknown"),
                        "owner": peripheral.get("name", "peripheral"),
                        "interface": peripheral.get("interface", ""),
                    }
                )
    return entries


def classic_esp32_rules() -> dict[str, set[int]]:
    return {
        "strapping": {0, 2, 5, 12, 15},
        "input_only": set(range(34, 40)),
        "flash": set(range(6, 12)),
        "adc2": {0, 2, 4, 12, 13, 14, 15, 25, 26, 27},
    }


def esp32_c3_rules() -> dict[str, set[int]]:
    return {
        "strapping": {2, 8, 9},
        "input_only": set(),
        "flash": set(range(12, 18)),
        "adc2": set(),
    }


def esp32_c6_rules() -> dict[str, set[int]]:
    return {
        "strapping": {4, 5, 8, 9, 15},
        "input_only": set(),
        "flash": set(),
        "adc2": set(),
    }


def board_pin_rules(board: dict[str, Any] | None) -> dict[str, set[int]]:
    if not board:
        return {}
    board_id = board.get("id")
    if board_id == "esp32-c3-devkitc-02":
        return esp32_c3_rules()
    if board_id == "esp32-c6-devkitc-1":
        return esp32_c6_rules()
    if board_id == "esp32-devkit" or board.get("mcu") == "ESP32":
        return classic_esp32_rules()
    return {}


def board_logic_voltage(board: dict[str, Any] | None) -> float | None:
    if not board:
        return None
    return parse_voltage(board.get("logic_level"))


def board_baseline_current_ma(board: dict[str, Any] | None) -> float:
    if not board:
        return 50.0
    mcu = str(board.get("mcu", "")).lower()
    if "esp32" in mcu or "esp8266" in mcu:
        return 80.0
    if "rp2040" in mcu:
        return 30.0
    if "atmega" in mcu or "avr" in str(board.get("architecture", "")).lower():
        return 20.0
    return 30.0


def interface_tag(interface: Any) -> str:
    return str(interface or "").strip().lower()


def capability_ok(board: dict[str, Any], interface: str) -> bool:
    tags = {str(tag).lower() for tag in board.get("capability_tags", [])}
    if interface in ("", "gpio", "digital", "power", "motor", "relay", "analog"):
        return interface != "analog" or "adc" in tags
    return interface in tags


def feasibility(project: dict[str, Any]) -> ProjectReport:
    project_name = str(project.get("project") or project.get("name") or "unnamed project")
    board, board_status, board_matches = board_match(str(project.get("board", "")))
    report = ProjectReport(project=project_name, board=board, verdict="needs-info")

    if not project.get("board"):
        report.risks.append(Risk("blocker", "board", "No exact board is named.", "Name the board module, revision, and framework."))
    elif board_status == "ambiguous":
        ids = ", ".join(profile["id"] for profile in board_matches[:4])
        report.risks.append(
            Risk(
                "blocker",
                "board",
                f"Board name is ambiguous across: {ids}.",
                "Use an exact profile id and confirm the revision/module suffix.",
            )
        )
    elif not board:
        report.risks.append(
            Risk(
                "blocker",
                "board",
                f"Board '{project.get('board')}' is not in the source-backed index.",
                "Use hardware-selection-and-layout to add a sourced profile before pin or voltage advice.",
            )
        )
    else:
        identity = project.get("identity", {}) if isinstance(project.get("identity"), dict) else {}
        required = board.get("identity_contract", {}).get("required_for_pin_advice", [])
        missing = [key for key in required if not identity.get(key)]
        if missing:
            report.questions.append("Confirm board identity: " + ", ".join(missing))

    logic = board_logic_voltage(board)
    supply = project.get("supply", {}) if isinstance(project.get("supply"), dict) else {}
    supply_voltage = parse_voltage(supply.get("voltage")) or 5.0
    current_limit = float(supply.get("current_limit_ma") or 500.0)
    average_ma = board_baseline_current_ma(board)
    level_shifter_needed = False

    for peripheral in project_peripherals(project):
        name = str(peripheral.get("name") or "unnamed peripheral")
        voltage = parse_voltage(peripheral.get("voltage"))
        if voltage is None:
            report.questions.append(f"{name}: what is its supply and signal voltage?")
        elif logic is not None and voltage > logic + 0.3:
            interface = interface_tag(peripheral.get("interface"))
            if interface in ("i2c", "spi", "uart", "gpio", "pwm", "adc", "digital"):
                if peripheral.get("level_shifter") or peripheral.get("tolerant"):
                    report.risks.append(
                        Risk(
                            "info",
                            "voltage",
                            f"{name} is {voltage:g} V on a {logic:g} V logic board, with a declared shifter/tolerance.",
                            "Verify the shifter direction, speed, and ground reference.",
                        )
                    )
                else:
                    level_shifter_needed = True
                    report.risks.append(
                        Risk(
                            "blocker",
                            "voltage",
                            f"{name} is {voltage:g} V but the board logic is {logic:g} V; its signals need a level shifter.",
                            "Add a level shifter or divider for every signal, not only power.",
                        )
                    )
        elif logic is not None and voltage < logic - 0.3 and peripheral.get("signal_direction", "bidirectional") in ("input", "bidirectional"):
            report.risks.append(
                Risk(
                    "warning",
                    "voltage",
                    f"{name} is {voltage:g} V but the board drives {logic:g} V logic into it.",
                    "Check the input's absolute maximum; add a divider or level shifter if it is not 5 V tolerant.",
                )
            )
        elif voltage > supply_voltage + 0.3:
            report.risks.append(
                Risk(
                    "warning",
                    "power",
                    f"{name} needs {voltage:g} V but the stated supply is {supply_voltage:g} V.",
                    "Add the correct rail, driver, or regulator and state its current budget.",
                )
            )
        current = peripheral.get("current_ma")
        if current is None:
            report.questions.append(f"{name}: what is the active and standby current?")
        else:
            duty = float(peripheral.get("duty_cycle_percent") or 100.0)
            qty = int(peripheral.get("qty") or 1)
            average_ma += float(current) * max(0.0, min(100.0, duty)) / 100.0 * qty
        if board and not capability_ok(board, interface_tag(peripheral.get("interface"))):
            report.risks.append(
                Risk(
                    "blocker",
                    "interface",
                    f"{name} uses {peripheral.get('interface')}, which the board profile does not list.",
                    "Choose a board with that peripheral, or add an external controller and document it.",
                )
            )

    if average_ma > current_limit * 0.8:
        report.risks.append(
            Risk(
                "blocker",
                "power",
                f"Average estimate {average_ma:.0f} mA exceeds 80% of the {current_limit:.0f} mA supply limit.",
                "Raise the supply rating or reduce load; include startup peaks separately.",
            )
        )
    elif average_ma > current_limit * 0.5:
        report.risks.append(
            Risk(
                "warning",
                "power",
                f"Average estimate {average_ma:.0f} mA is over half of the {current_limit:.0f} mA supply limit.",
                "Check regulator headroom and peak current at boot and radio transmit.",
            )
        )

    battery_mah = supply.get("battery_mah")
    target_hours = supply.get("target_hours")
    if battery_mah:
        usable_mah = float(battery_mah) * 0.8
        runtime = usable_mah / average_ma if average_ma > 0 else 0
        if target_hours and runtime < float(target_hours):
            report.risks.append(
                Risk(
                    "warning",
                    "battery",
                    f"Estimated runtime {runtime:.0f} h is below the {float(target_hours):.0f} h target.",
                    "Measure deep-sleep current, regulator quiescent current, and sensor standby.",
                )
            )
        report.experiments.append(
            f"Measure the real sleep current and compare it with the {runtime:.0f} h estimate."
        )
    elif supply.get("source", "").lower() in ("battery", "lipo", "li-ion", "18650", "aa"):
        report.questions.append("Battery projects need capacity (mAh), chemistry, and a target runtime.")

    entries = pin_entries(project)
    for previous, current in pin_conflicts(entries):
        report.risks.append(
            Risk(
                "blocker",
                "pins",
                f"Pin {current['raw']} is used by both {previous['owner']} and {current['owner']}.",
                "Assign a unique pin or document a shared bus with one owner.",
            )
        )

    rules = board_pin_rules(board)
    if rules:
        for entry in entries:
            pin = entry["pin"]
            if not isinstance(pin, int):
                continue
            if pin in rules["flash"]:
                report.risks.append(
                    Risk("blocker", "pins", f"Pin {pin} is reserved for SPI flash on this board.", "Pick a header GPIO that the profile lists as free.")
                )
            if pin in rules["input_only"] and str(entry.get("direction", "")).lower() in ("output", "out"):
                report.risks.append(
                    Risk("blocker", "pins", f"Pin {pin} is input-only but is used as an output.", "Use a capable GPIO.")
                )
            if pin in rules["strapping"]:
                report.risks.append(
                    Risk(
                        "warning",
                        "pins",
                        f"Pin {pin} is a strapping pin on this ESP32 variant.",
                        "Check the boot-time level and what the external load does at reset.",
                    )
                )
            if (
                project.get("connectivity", {}).get("wifi")
                and interface_tag(entry.get("interface")) == "adc"
                and pin in rules["adc2"]
            ):
                report.risks.append(
                    Risk(
                        "blocker",
                        "pins",
                        f"Pin {pin} is ADC2 and is unavailable while WiFi is active on classic ESP32.",
                        "Move the analog input to ADC1 (GPIO32-39).",
                    )
                )

    connectivity = project.get("connectivity", {}) if isinstance(project.get("connectivity"), dict) else {}
    firmware = project.get("firmware", {}) if isinstance(project.get("firmware"), dict) else {}
    if board:
        tags = {str(tag).lower() for tag in board.get("capability_tags", [])}
        if connectivity.get("wifi") and not ({"wifi", "wifi-variant"} & tags):
            report.risks.append(Risk("blocker", "connectivity", "WiFi is required but the board profile has no WiFi.", "Choose a wireless board or add a radio."))
        if connectivity.get("ble") and not ({"ble", "ble-variant"} & tags):
            report.risks.append(Risk("blocker", "connectivity", "BLE is required but the board profile has no BLE.", "Choose a BLE board or add a radio."))
        if connectivity.get("ota") and not (connectivity.get("wifi") or connectivity.get("ble")):
            report.risks.append(Risk("blocker", "ota", "OTA is requested without a network path.", "Add WiFi/BLE or remove the OTA requirement."))
        if connectivity.get("ota") and not firmware.get("ota"):
            report.risks.append(Risk("warning", "ota", "Connectivity asks for OTA but no firmware OTA path is planned.", "Use connectivity-and-deployment before deployment."))
    if firmware.get("toolchain") and board:
        toolchains = normalize(" ".join(board.get("toolchains", [])))
        if normalize(str(firmware["toolchain"])) not in toolchains and toolchains:
            report.risks.append(
                Risk("warning", "toolchain", f"{firmware['toolchain']} is not listed for this board.", "Check the exact core/framework version before committing.")
            )

    mechanical = project.get("mechanical", {}) if isinstance(project.get("mechanical"), dict) else {}
    if mechanical.get("enclosure"):
        for key in ("board_width_mm", "board_depth_mm", "board_height_mm"):
            if not mechanical.get(key):
                report.questions.append(f"Enclosure: provide {key} before generating a case.")
        max_w = mechanical.get("max_width_mm")
        max_d = mechanical.get("max_depth_mm")
        if max_w and mechanical.get("board_width_mm") and float(max_w) < float(mechanical["board_width_mm"]) + 10:
            report.risks.append(Risk("warning", "mechanical", "Enclosure width leaves less than 5 mm per side.", "Add connector and print clearance."))
        if max_d and mechanical.get("board_depth_mm") and float(max_d) < float(mechanical["board_depth_mm"]) + 10:
            report.risks.append(Risk("warning", "mechanical", "Enclosure depth leaves less than 5 mm per side.", "Add connector and print clearance."))

    if not report.risks and not report.questions:
        report.verdict = "ready-for-bench"
    elif any(item.severity == "blocker" for item in report.risks):
        report.verdict = "blocked"
    else:
        report.verdict = "needs-info"

    report.buy_list.append(f"Board: {board.get('name') if board else project.get('board')}")
    for peripheral in project_peripherals(project):
        qty = peripheral.get("qty", 1)
        report.buy_list.append(f"{peripheral.get('name', 'peripheral')} x{qty}")
    if level_shifter_needed:
        report.buy_list.append("Level shifter(s) for every mismatched signal")
    if supply.get("source"):
        report.buy_list.append(f"Supply: {supply['source']}")

    if not report.experiments:
        report.experiments = []
    for risk in sorted(report.risks, key=lambda item: -SEVERITY_ORDER[item.severity]):
        if any(risk.message in existing or risk.fix in existing for existing in report.experiments):
            continue
        experiment = f"Verify {risk.area}: {risk.message} -> {risk.fix}"
        if experiment not in report.experiments:
            report.experiments.append(experiment)
        if len(report.experiments) >= 3:
            break
    for fallback in (
        "Power the board alone and measure the rail before attaching any load.",
        "Attach one peripheral at a time and capture the first failing observation.",
        "Compile the smallest sketch that exercises the riskiest interface.",
    ):
        if len(report.experiments) >= 3:
            break
        if fallback not in report.experiments:
            report.experiments.append(fallback)
    report.experiments = report.experiments[:3]
    return report


def feasibility_markdown(report: ProjectReport) -> str:
    lines = [f"# Feasibility: {report.project}", "", f"Verdict: **{report.verdict}**", ""]
    lines.append("## Risks")
    if report.risks:
        lines.append("| Severity | Area | Finding | Fix |")
        lines.append("|---|---|---|---|")
        for item in sorted(report.risks, key=lambda r: -SEVERITY_ORDER[r.severity]):
            lines.append(f"| {item.severity} | {item.area} | {item.message} | {item.fix} |")
    else:
        lines.append("No blockers found in the stated inputs.")
    lines.append("")
    lines.append("## Open questions")
    lines.extend(f"- {question}" for question in report.questions) if report.questions else lines.append("- None.")
    lines.append("")
    lines.append("## Buy list")
    lines.extend(f"- {item}" for item in report.buy_list) if report.buy_list else lines.append("- None.")
    lines.append("")
    lines.append("## Next three experiments")
    lines.extend(f"{index}. {item}" for index, item in enumerate(report.experiments, 1))
    lines.append("")
    lines.append("This is a planning artifact. Compile, simulation, upload, and hardware proof remain separate.")
    return "\n".join(lines) + "\n"


def wiring_data(project: dict[str, Any]) -> dict[str, Any]:
    board = resolve_board(str(project.get("board", "")))
    entries = pin_entries(project)
    duplicates = sorted({current["pin"] for _, current in pin_conflicts(entries)})
    return {"board": board, "entries": entries, "duplicates": duplicates}


def mermaid_wiring(project: dict[str, Any]) -> str:
    data = wiring_data(project)
    board = data["board"]
    board_label = (board.get("name") if board else project.get("board")) or "board"
    lines = ["flowchart LR", f'  board["{board_label}"]']
    for index, peripheral in enumerate(project_peripherals(project), 1):
        node = f"p{index}"
        name = str(peripheral.get("name") or f"peripheral {index}").replace('"', "'")
        lines.append(f'  {node}["{name}"]')
        pins = peripheral.get("pins", {})
        if isinstance(pins, dict):
            for signal, pin in pins.items():
                lines.append(f'  board -- "{signal} GPIO{pin}" --> {node}')
        elif isinstance(pins, list):
            for pin in pins:
                lines.append(f'  board -- "GPIO{pin}" --> {node}')
    return "\n".join(lines) + "\n"


def wiring_markdown(project: dict[str, Any]) -> str:
    data = wiring_data(project)
    lines = [f"# Wiring: {project.get('project', 'project')}", "", "## Pin map", "| Owner | Signal | Pin | Direction |", "|---|---|---|---|"]
    for entry in data["entries"]:
        lines.append(f"| {entry.get('owner')} | {entry.get('signal')} | {entry.get('raw')} | {entry.get('direction')} |")
    if data["duplicates"]:
        lines.extend(["", f"**Duplicate pins:** {', '.join(str(pin) for pin in data['duplicates'])}"])
    lines.extend(["", "## Mermaid", "```mermaid", mermaid_wiring(project).strip(), "```", ""])
    lines.append("## BOM")
    lines.append("| Item | Qty |")
    lines.append("|---|---|")
    lines.append(f"| {data['board'].get('name') if data['board'] else project.get('board')} | 1 |")
    for peripheral in project_peripherals(project):
        lines.append(f"| {peripheral.get('name', 'peripheral')} | {peripheral.get('qty', 1)} |")
    return "\n".join(lines) + "\n"


def soak_report(text: str, *, min_heap: int | None, max_resets: int, max_brownouts: int, require_boot_id: bool) -> dict[str, Any]:
    esp_reasons = re.findall(r"rst:0x[0-9a-fA-F]+ \(([^)]+)\)", text)
    generic_reasons = re.findall(
        r"(?im)^\s*(?:reset_reason|reset cause|reset_cause|mcureset)\s*[:=]\s*([A-Za-z0-9_ -]+)",
        text,
    )
    ignored = {"POWERON_RESET", "SW_RESET", "DEEPSLEEP_RESET", "EXT_RESET"}
    reasons = Counter(
        reason
        for reason in esp_reasons + [value.strip() for value in generic_reasons]
        if reason.upper() not in ignored
    )
    boots = len(re.findall(r"\bboot_count=\d+", text))
    heap_values = [int(value) for value in re.findall(r"(?:free_heap|heap_free|free heap)[=: ]+(\d+)", text, re.IGNORECASE)]
    panic = bool(
        re.search(
            r"Guru Meditation|abort\(\) was called|assert failed|HardFault|MemManage|BusFault|UsageFault|stack canary",
            text,
            re.IGNORECASE,
        )
    )
    brownout_count = len(
        re.findall(r"brownout(?!\s*[=:]\s*(?:0|none|false|no)\b)", text, re.IGNORECASE)
    )
    brownout = brownout_count > 0
    watchdog = bool(
        re.search(
            r"Task watchdog got triggered|RTCWDT|TG[01]WDT|WDT reset|watchdog reset",
            text,
            re.IGNORECASE,
        )
    )
    boot_id = bool(re.search(r"\bboot_id=[A-Za-z0-9-]+", text) or boots)
    reset_events = sum(reasons.values())
    failures: list[str] = []
    if reset_events > max_resets:
        failures.append(f"{reset_events} reset event(s) exceed the {max_resets} allowed")
    if brownout_count > max_brownouts:
        failures.append(f"{brownout_count} brownout event(s) exceed the {max_brownouts} allowed")
    if panic:
        failures.append("panic observed")
    if watchdog:
        failures.append("watchdog observed")
    if min_heap is not None:
        if not heap_values:
            failures.append("minimum heap was requested but no heap samples were found")
        elif min(heap_values) < min_heap:
            failures.append(f"minimum heap {min(heap_values)} is below {min_heap}")
    if require_boot_id and not boot_id:
        failures.append("no boot identity found")
    return {
        "resets": dict(reasons),
        "boots": boots,
        "heap_min": min(heap_values) if heap_values else None,
        "heap_samples": len(heap_values),
        "panic": panic,
        "brownout": brownout,
        "watchdog": watchdog,
        "boot_id": boot_id,
        "failures": failures,
        "passed": not failures,
    }


def soak_markdown(result: dict[str, Any]) -> str:
    lines = ["# Soak report", "", f"Verdict: **{'pass' if result['passed'] else 'fail'}**", ""]
    lines.append(f"- resets: {result['resets'] or 'none'}")
    lines.append(f"- boots: {result['boots']}")
    lines.append(f"- minimum heap: {result['heap_min']} ({result['heap_samples']} samples)")
    lines.append(f"- panic: {result['panic']}")
    lines.append(f"- brownout: {result['brownout']}")
    lines.append(f"- watchdog: {result['watchdog']}")
    lines.append(f"- boot identity: {result['boot_id']}")
    if result["failures"]:
        lines.extend(["", "## Failures"])
        lines.extend(f"- {item}" for item in result["failures"])
    return "\n".join(lines) + "\n"


def make_ota_scaffold(output: Path, owner: str, repo: str, version: str) -> list[Path]:
    output.mkdir(parents=True, exist_ok=True)
    sketch_dir = output / "ota_github"
    sketch_dir.mkdir(parents=True, exist_ok=True)
    header = f'''// Generated by maker_tools.py ota-scaffold. Review before deploying.
#pragma once

#include <Arduino.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <Update.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <esp_ota_ops.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <mbedtls/sha256.h>
#include <time.h>

#include "ota_ca.h"

#define OTA_OWNER "{owner}"
#define OTA_REPO "{repo}"
#define OTA_VERSION "{version}"
#define OTA_CHECK_INTERVAL_MS (6UL * 60UL * 60UL * 1000UL)
#define OTA_MIN_FREE_HEAP 60000

class GithubOta {{
 public:
  using Validator = bool (*)();

  GithubOta() = default;

  void confirmBoot(Validator validator) {{
    const esp_partition_t* running = esp_ota_get_running_partition();
    esp_ota_img_states_t state;
    if (!running || esp_ota_get_state_partition(running, &state) != ESP_OK || state != ESP_OTA_IMG_PENDING_VERIFY) {{
      Serial.println("level=INFO event=ota_validation state=not_pending");
      return;
    }}
    bool ok = validator && validator();
    if (ok) {{
      esp_ota_mark_app_valid_cancel_rollback();
      Serial.println("level=INFO event=ota_validation state=valid");
    }} else {{
      Serial.println("level=ERROR event=ota_validation state=invalid action=rollback");
      esp_ota_mark_app_invalid_rollback_and_reboot();
    }}
  }}

  void begin() {{
    Preferences prefs;
    prefs.begin("ota", true);
    ssid_ = prefs.getString("ssid", "");
    password_ = prefs.getString("password", "");
    token_ = prefs.getString("token", "");
    prefs.end();
    if (ssid_.isEmpty()) {{
      Serial.println("level=WARN event=ota_config state=missing_ssid");
      return;
    }}
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid_.c_str(), password_.c_str());
    unsigned long start = millis();
    unsigned long lastDot = start;
    while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {{
      if (millis() - lastDot > 500) {{
        Serial.print('.');
        lastDot = millis();
      }}
      yield();
    }}
    Serial.printf("level=INFO event=wifi state=%s ip=%s\\n", WiFi.status() == WL_CONNECTED ? "connected" : "failed", WiFi.localIP().toString().c_str());
    if (WiFi.status() == WL_CONNECTED) {{
      configTime(0, 0, "pool.ntp.org", "time.nist.gov");
      unsigned long waitStart = millis();
      time_t now = time(nullptr);
      while (now < 1700000000 && millis() - waitStart < 10000) {{
        yield();
        now = time(nullptr);
      }}
      Serial.printf("level=INFO event=time epoch=%ld\\n", (long)now);
    }}
  }}

  void loop() {{
    if (WiFi.status() != WL_CONNECTED) return;
    if (millis() - lastCheck_ < OTA_CHECK_INTERVAL_MS) return;
    lastCheck_ = millis();
    check();
  }}

  void check() {{
    if (ESP.getFreeHeap() < OTA_MIN_FREE_HEAP) {{
      Serial.printf("level=WARN event=ota_skip reason=heap free=%u\\n", ESP.getFreeHeap());
      return;
    }}
    WiFiClientSecure client;
    client.setCACert(kGithubRootCa);
    HTTPClient http;
    String url = String("https://api.github.com/repos/") + OTA_OWNER + "/" + OTA_REPO + "/releases/latest";
    http.begin(client, url);
    http.addHeader("Accept", "application/vnd.github+json");
    if (!token_.isEmpty()) http.addHeader("Authorization", "Bearer " + token_);
    int code = http.GET();
    if (code != 200) {{
      Serial.printf("level=WARN event=ota_metadata status=%d\\n", code);
      http.end();
      return;
    }}
    String payload = http.getString();
    http.end();
    String tag = jsonStringAfter(payload, "tag_name");
    String asset = findBinAsset(payload);
    if (tag.isEmpty() || asset.isEmpty()) {{
      Serial.println("level=WARN event=ota_metadata state=missing_fields");
      return;
    }}
    if (!isNewer(tag, OTA_VERSION)) {{
      Serial.printf("level=INFO event=ota state=current version=%s latest=%s\\n", OTA_VERSION, tag.c_str());
      return;
    }}
    String digest = findDigest(payload, asset);
    install(asset, tag, digest);
  }}

 private:
  static String jsonStringAfter(const String& payload, const char* key) {{
    String needle = String("\\\"") + key + "\\\"";
    int keyPos = payload.indexOf(needle);
    if (keyPos < 0) return "";
    int colon = payload.indexOf(':', keyPos + needle.length());
    int first = payload.indexOf('"', colon + 1);
    int second = payload.indexOf('"', first + 1);
    if (colon < 0 || first < 0 || second < 0) return "";
    return payload.substring(first + 1, second);
  }}

  static String findBinAsset(const String& payload) {{
    int pos = 0;
    while (true) {{
      int keyPos = payload.indexOf("\\\"browser_download_url\\\"", pos);
      if (keyPos < 0) return "";
      String needle = "\\\"browser_download_url\\\"";
      int colon = payload.indexOf(':', keyPos + needle.length());
      int first = payload.indexOf('"', colon + 1);
      int second = payload.indexOf('"', first + 1);
      if (colon >= 0 && first >= 0 && second >= 0) {{
        String url = payload.substring(first + 1, second);
        if (url.endsWith(".bin")) return url;
      }}
      pos = keyPos + 1;
    }}
  }}

  static String findDigest(const String& payload, const String& assetUrl) {{
    int assetPos = payload.indexOf(assetUrl);
    if (assetPos < 0) return "";
    int start = assetPos > 2000 ? assetPos - 2000 : 0;
    int end = assetPos + 4000 < (int)payload.length() ? assetPos + 4000 : payload.length();
    String region = payload.substring(start, end);
    int keyPos = region.indexOf("\\\"digest\\\"");
    if (keyPos < 0) return "";
    int colon = region.indexOf(':', keyPos);
    int first = region.indexOf('"', colon + 1);
    int second = region.indexOf('"', first + 1);
    if (colon < 0 || first < 0 || second < 0) return "";
    return region.substring(first + 1, second);
  }}

  static bool isNewer(const String& candidate, const String& current) {{
    int c[3] = {{0, 0, 0}};
    int k[3] = {{0, 0, 0}};
    parse(candidate, c);
    parse(current, k);
    for (int i = 0; i < 3; ++i) {{
      if (c[i] != k[i]) return c[i] > k[i];
    }}
    return false;
  }}

  static void parse(const String& text, int out[3]) {{
    int start = text.startsWith("v") ? 1 : 0;
    int index = 0;
    int value = 0;
    for (int i = start; i <= (int)text.length() && index < 3; ++i) {{
      char c = i < (int)text.length() ? text[i] : '.';
      if (c >= '0' && c <= '9') {{
        value = value * 10 + (c - '0');
      }} else if (c == '.' || i == (int)text.length()) {{
        out[index++] = value;
        value = 0;
      }}
    }}
  }}

  void install(const String& url, const String& tag, const String& digest) {{
    WiFiClientSecure client;
    client.setCACert(kGithubRootCa);
    HTTPClient http;
    http.begin(client, url);
    if (!token_.isEmpty()) http.addHeader("Authorization", "Bearer " + token_);
    int code = http.GET();
    if (code != 200) {{
      Serial.printf("level=ERROR event=ota_download status=%d\\n", code);
      http.end();
      return;
    }}
    int length = http.getSize();
    if (length <= 0 || !Update.begin(length)) {{
      Serial.println("level=ERROR event=ota_begin state=failed");
      http.end();
      return;
    }}

    mbedtls_sha256_context sha;
    mbedtls_sha256_init(&sha);
    mbedtls_sha256_starts(&sha, 0);
    uint8_t buffer[1024];
    size_t written = 0;
    WiFiClient* stream = http.getStreamPtr();
    while (http.connected() && written < (size_t)length) {{
      size_t available = stream->available();
      if (!available) {{
        yield();
        continue;
      }}
      int read = stream->readBytes(buffer, available > sizeof(buffer) ? sizeof(buffer) : available);
      if (read <= 0) break;
      if (Update.write(buffer, read) != (size_t)read) break;
      mbedtls_sha256_update(&sha, buffer, read);
      written += read;
    }}
    uint8_t hash[32];
    mbedtls_sha256_finish(&sha, hash);
    mbedtls_sha256_free(&sha);
    http.end();

    String actual;
    char hex[3];
    for (size_t i = 0; i < sizeof(hash); ++i) {{
      snprintf(hex, sizeof(hex), "%02x", hash[i]);
      actual += hex;
    }}
    String expected = digest.startsWith("sha256:") ? digest.substring(7) : digest;
    if (expected.isEmpty()) {{
      Serial.println("level=WARN event=ota_digest state=missing action=refuse");
      Update.abort();
      return;
    }}
    if (actual != expected) {{
      Serial.printf("level=ERROR event=ota_digest state=mismatch actual=%s\\n", actual.c_str());
      Update.abort();
      return;
    }}
    bool ok = written == (size_t)length && Update.end(true) && Update.isFinished();
    if (!ok) {{
      Serial.printf("level=ERROR event=ota_flash written=%u expected=%d\\n", (unsigned)written, length);
      return;
    }}
    Serial.printf("level=INFO event=ota state=installed version=%s digest=sha256 rebooting=1\\n", tag.c_str());
    ESP.restart();
  }}

  String ssid_;
  String password_;
  String token_;
  uint32_t lastCheck_ = 0;
}};
'''
    ca_header = f'''// Generated CA bundle for GitHub API. Replace if the chain changes.
#pragma once
static const char kGithubRootCa[] PROGMEM = R"EOF(
{GITHUB_ROOT_CA.strip()}
)EOF";
'''
    sketch = '''// Generated by maker_tools.py ota-scaffold. Review before deploying.
#include "ota_github.h"

GithubOta ota;

bool validateRuntime() {
  // Replace with a real health check: sensor read, output state, bus scan.
  return WiFi.status() == WL_CONNECTED;
}

void setup() {
  Serial.begin(115200);
  ota.begin();
  ota.confirmBoot(validateRuntime);
  Serial.println("level=INFO event=boot ota=ready");
}

void loop() {
  ota.loop();
  vTaskDelay(pdMS_TO_TICKS(20));
}
'''
    readme = f'''# {repo} OTA scaffold

Generated by `scripts/maker_tools.py ota-scaffold`.

## What it does

- Reads WiFi and GitHub token from NVS namespace `ota` (`ssid`, `password`, `token`).
- Checks the latest GitHub release and compares `tag_name` with `{version}`.
- Downloads the first release asset and flashes it with `Update`.
- Runs `validateRuntime()` after the next boot; a failed check marks the image
  invalid and rolls back.
- Refuses the TLS check below 60 KB free heap.

## Before flashing

1. Create a GitHub release with a `.bin` asset built for the same board and
   partition scheme. Use an OTA-capable partition table such as
   `PartitionScheme=min_spiffs`.
2. Provision NVS once over serial:
   `preferences.putString("ssid", "...")`, `preferences.putString("password", "...")`,
   `preferences.putString("token", "...")` in namespace `ota`.
3. Do not commit the token. Prefer a fine-grained token limited to the repo.
4. Replace `validateRuntime()` with a real health check before trusting rollback.

## Build

```bash
cd ota_github
arduino-cli compile --fqbn 'esp32:esp32:esp32:PartitionScheme=min_spiffs' .
```

## Limits

- GitHub release assets must be firmware images, not source archives.
- TLS needs roughly 40-60 KB of heap; check your display/BLE budget.
- The device syncs time over SNTP before the first HTTPS check; certificate
  validity needs a plausible clock on Arduino-ESP32 4.x.
- The selected `.bin` asset must include a `sha256:` digest. A missing or
  mismatched digest refuses installation. A digest is integrity, not
  authenticity; use signed updates for a hostile network.
- The embedded CA is a root certificate. If GitHub changes its chain, update
  `ota_ca.h` or the device stops trusting the endpoint.
- This is a scaffold, not a signed-update or secure-boot implementation.
'''
    files = {
        sketch_dir / "ota_github.h": header,
        sketch_dir / "ota_ca.h": ca_header,
        sketch_dir / "ota_github.ino": sketch,
        output / "README.md": readme,
    }
    written: list[Path] = []
    for name, content in files.items():
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)
    return written


def load_enclosure_module():
    spec = importlib.util.spec_from_file_location("maker_enclosure_generator", ENCLOSURE_GENERATOR)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {ENCLOSURE_GENERATOR}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BOARD_TO_PCB = {
    "arduino-uno-r3": "Arduino Uno",
    "arduino-uno-r4": "Arduino Uno",
    "arduino-mega-2560": "Arduino Mega",
    "esp32-devkit": "ESP32 DevKit",
    "pico-pico-w": "Raspberry Pi Pico",
}


def enclosure_from_project(project: dict[str, Any], output: Path, clearance: float = 5.0) -> list[Path]:
    module = load_enclosure_module()
    board = resolve_board(str(project.get("board", "")))
    board_id = board.get("id") if board else None
    pcb_name = BOARD_TO_PCB.get(board_id or "", "Custom")
    mechanical = project.get("mechanical", {}) if isinstance(project.get("mechanical"), dict) else {}

    if pcb_name == "Custom":
        width = float(mechanical.get("board_width_mm") or 70)
        depth = float(mechanical.get("board_depth_mm") or 50)
        height = float(mechanical.get("board_height_mm") or 20)
        config = module.EnclosureConfig(
            inner_width=width + clearance * 2,
            inner_depth=depth + clearance * 2,
            inner_height=height + clearance,
            cable_hole=True,
            cable_hole_position="left",
        )
    else:
        config = module.config_from_pcb(pcb_name, clearance)

    if mechanical.get("battery"):
        config.inner_height += 10.0
    scad = module.generate_full_scad(config, pcb_name if pcb_name != "Custom" else None)

    connectors = mechanical.get("connectors", []) if isinstance(mechanical.get("connectors"), list) else []
    cutout_lines = []
    for index, connector in enumerate(connectors):
        if isinstance(connector, str):
            connector = {"name": connector}
        if not isinstance(connector, dict):
            continue
        name = connector.get("name", f"connector {index}")
        wall = connector.get("wall", "left")
        width = float(connector.get("width_mm") or 12)
        height = float(connector.get("height_mm") or 8)
        offset = float(connector.get("offset_mm") or 12 + index * 14)
        if wall in ("left", "right"):
            x = -1 if wall == "left" else config.inner_width + 2 * config.wall_thickness - config.wall_thickness + 1
            cutout_lines.append(
                f"  // {name}\n  translate([{x}, {offset}, {config.inner_height / 2:.2f}]) cube([{config.wall_thickness + 2}, {width}, {height}], center=true);"
            )
        else:
            y = -1 if wall == "front" else config.inner_depth + 2 * config.wall_thickness - config.wall_thickness + 1
            cutout_lines.append(
                f"  // {name}\n  translate([{offset}, {y}, {config.inner_height / 2:.2f}]) cube([{width}, {config.wall_thickness + 2}, {height}], center=true);"
            )

    project_scad = f'''// Generated by maker_tools.py enclosure. Base: {pcb_name}
use <enclosure.scad>

module connector_cutouts() {{
{chr(10).join(cutout_lines) if cutout_lines else "  // no connectors declared"}
}}

difference() {{
  union() {{
    base_box();
    standoffs();
  }}
  vent_slots();
  cable_hole();
  connector_cutouts();
}}

translate([{config.inner_width + 2 * config.wall_thickness + 10}, 0, 0]) {{
  difference() {{
    lid();
    display_cutout();
  }}
}}
'''
    output.mkdir(parents=True, exist_ok=True)
    base_path = output / "enclosure.scad"
    project_path = output / "enclosure_project.scad"
    base_path.write_text(scad, encoding="utf-8")
    project_path.write_text(project_scad, encoding="utf-8")
    return [base_path, project_path]


def claim_audit(claims: dict[str, Any], base: Path) -> dict[str, Any]:
    allowed_stages = {"build", "simulation", "upload", "hardware", "system", "deployment"}
    allowed_status = {"verified", "unverified", "blocked", "unknown"}
    results = []
    for index, claim in enumerate(claims.get("claims", [])):
        if not isinstance(claim, dict):
            results.append({"id": f"claim-{index}", "status": "invalid", "reasons": ["not an object"]})
            continue
        stage = str(claim.get("stage", "")).lower()
        status = str(claim.get("status", "unknown")).lower()
        reasons: list[str] = []
        if stage not in allowed_stages:
            reasons.append(f"unknown stage: {stage or 'missing'}")
        if status not in allowed_status:
            reasons.append(f"unknown status: {status}")
        if status == "blocked" and not claim.get("blocked_reason"):
            reasons.append("blocked claim needs blocked_reason")
        if status == "verified":
            evidence = claim.get("evidence")
            path = (base / evidence).resolve() if evidence else None
            if not evidence or not path or not path.is_file():
                reasons.append("verified claim needs an existing evidence path")
            elif not path.is_relative_to(base.resolve()):
                reasons.append("evidence path escapes the claims directory")
            elif stage == "simulation":
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    reasons.append(f"simulation evidence is not JSON: {exc}")
                else:
                    fixtures = data.get("fixtures", []) if isinstance(data, dict) else []
                    if not data.get("passed") or not any(item.get("simulation_status") == "passed" for item in fixtures):
                        reasons.append("simulation evidence does not show a passed T3 run")
                    fixture_id = claim.get("fixture_id")
                    if fixture_id and not any(item.get("id") == fixture_id and item.get("simulation_status") == "passed" for item in fixtures):
                        reasons.append(f"simulation evidence has no passed fixture named {fixture_id}")
            elif stage in ("hardware", "system", "deployment"):
                kind = str(claim.get("evidence_kind", "")).lower()
                if kind not in ("measurement", "scope", "meter", "serial", "photo", "log"):
                    reasons.append("physical claim needs evidence_kind measurement/scope/meter/serial/photo/log")
                if claim.get("electrical") and kind not in ("measurement", "scope", "meter"):
                    reasons.append("electrical claim needs a measurement/scope/meter artifact")
        results.append(
            {
                "id": claim.get("id", f"claim-{index}"),
                "claim": claim.get("claim", ""),
                "stage": stage,
                "status": status,
                "evidence": claim.get("evidence"),
                "reasons": reasons,
                "valid": not reasons,
            }
        )
    counts = Counter(item["status"] for item in results)
    verified = counts.get("verified", 0)
    return {
        "project": claims.get("project", ""),
        "claims": results,
        "counts": dict(counts),
        "verified_claims": verified,
        "passed": all(item["valid"] for item in results) and verified > 0,
    }


def claim_markdown(report: dict[str, Any]) -> str:
    lines = [f"# Claim audit: {report.get('project', 'project')}", "", f"Verdict: **{'pass' if report['passed'] else 'fail'}**", ""]
    lines.append("| ID | Stage | Status | Evidence | Valid | Reason |")
    lines.append("|---|---|---|---|---|---|")
    for item in report["claims"]:
        lines.append(
            f"| {item['id']} | {item['stage']} | {item['status']} | {item.get('evidence') or '-'} | "
            f"{'yes' if item['valid'] else 'no'} | {'; '.join(item['reasons']) or '-'} |"
        )
    return "\n".join(lines) + "\n"


def select_boards(requirements: dict[str, Any]) -> dict[str, Any]:
    profiles = board_profiles()
    wanted_logic = parse_voltage(requirements.get("logic_level")) if requirements.get("logic_level") else None
    buses = [str(item).lower() for item in requirements.get("buses", [])]
    wireless = bool(requirements.get("wireless"))
    adc = bool(requirements.get("adc"))
    toolchain = str(requirements.get("toolchain", "")).lower()
    framework = str(requirements.get("framework", "")).lower()
    candidates = []
    for profile in profiles:
        tags = {str(tag).lower() for tag in profile.get("capability_tags", [])}
        logic = parse_voltage(profile.get("logic_level"))
        if wanted_logic is not None and logic is not None and abs(logic - wanted_logic) > 0.3:
            continue
        if wireless and not ({"wifi", "ble", "wifi-variant", "ble-variant"} & tags):
            continue
        if any(bus not in tags for bus in buses):
            continue
        if adc and "adc" not in tags:
            continue
        tool_text = " ".join(profile.get("toolchains", [])).lower()
        if toolchain and toolchain not in tool_text:
            continue
        if framework:
            framework_text = " ".join(profile.get("frameworks", [])).lower()
            if framework not in framework_text:
                continue
        score = 0
        score += 3 if wanted_logic is not None and logic == wanted_logic else 0
        score += 2 if wireless and ({"wifi", "ble", "wifi-variant", "ble-variant"} & tags) else 0
        score += len(buses)
        score += 1 if adc and "adc" in tags else 0
        candidates.append(
            {
                "id": profile["id"],
                "name": profile["name"],
                "score": score,
                "mcu": profile.get("mcu"),
                "logic_level": profile.get("logic_level"),
                "capability_tags": sorted(tags),
                "risk_tags": profile.get("risk_tags", []),
                "toolchains": profile.get("toolchains", []),
                "physical_status": profile.get("evidence", {}).get("physical_status"),
                "to_verify": ["GPIO count", "price and availability", "exact module revision"],
            }
        )
    candidates.sort(key=lambda item: (-item["score"], item["id"]))
    return {"requirements": requirements, "candidates": candidates, "passed": bool(candidates)}


def select_markdown(report: dict[str, Any]) -> str:
    lines = ["# Board selection", "", f"Candidates: **{len(report['candidates'])}**", ""]
    if not report["candidates"]:
        lines.append("No source-backed profile matches every hard constraint. Add a profile or relax a requirement.")
        return "\n".join(lines) + "\n"
    lines.append("| Score | Board | MCU | Logic | Capabilities | Physical | To verify |")
    lines.append("|---|---|---|---|---|---|---|")
    for item in report["candidates"]:
        lines.append(
            f"| {item['score']} | {item['name']} | {item['mcu']} | {item['logic_level']} | "
            f"{', '.join(item['capability_tags'])} | {item['physical_status']} | {', '.join(item['to_verify'])} |"
        )
    return "\n".join(lines) + "\n"




BOARD_TARGET_TYPES = {"board", "mcu", "module", "dev-board"}
PART_TARGET_TYPES = {
    "sensor": "sensor",
    "power": "power",
    "interface": "interface",
    "motor": "motor",
    "wireless": "wireless-module",
    "wireless-module": "wireless-module",
    "sbc": "sbc",
    "mpu": "sbc",
    "part": None,
}


def parts_catalog() -> list[dict[str, Any]]:
    data = load_json(PARTS_INDEX)
    return list(data.get("parts", []))


def voltage_range(text: Any) -> tuple[float, float] | None:
    numbers = [float(value) for value in re.findall(r"\d+(?:\.\d+)?", str(text))]
    if not numbers:
        return None
    if len(numbers) == 1:
        return numbers[0], numbers[0]
    return min(numbers), max(numbers)


def select_parts(requirements: dict[str, Any], category: str | None) -> dict[str, Any]:
    wanted_voltage = parse_voltage(requirements.get("logic_level") or requirements.get("voltage"))
    wanted_interfaces = [str(item).lower() for item in requirements.get("interfaces", requirements.get("buses", []))]
    recommended_only = bool(requirements.get("recommended_only"))
    candidates = []
    for part in parts_catalog():
        if category and part.get("category") != category:
            continue
        if recommended_only and part.get("recommendation") != "recommended":
            continue
        interfaces = {str(item).lower() for item in part.get("interface", [])}
        if any(interface not in interfaces for interface in wanted_interfaces):
            continue
        if wanted_voltage is not None:
            bounds = voltage_range(part.get("voltage", ""))
            if bounds and not (bounds[0] - 0.05 <= wanted_voltage <= bounds[1] + 0.05):
                continue
        score = 3 if part.get("recommendation") == "recommended" else 0
        score += 1 if part.get("lifecycle") == "active" else 0
        score += len(interfaces & set(wanted_interfaces))
        candidates.append(
            {
                "id": part["id"],
                "name": part["name"],
                "category": part.get("category"),
                "recommendation": part.get("recommendation"),
                "lifecycle": part.get("lifecycle"),
                "voltage": part.get("voltage"),
                "current": part.get("current"),
                "interfaces": sorted(interfaces),
                "package": part.get("package"),
                "score": score,
                "notes": part.get("notes"),
                "alternatives": part.get("alternatives", []),
                "sources": part.get("sources", []),
                "to_verify": part.get("to_verify", []),
            }
        )
    candidates.sort(key=lambda item: (-item["score"], item["id"]))
    return {"requirements": requirements, "target_type": requirements.get("target_type"), "candidates": candidates, "passed": bool(candidates)}


def select_hardware(requirements: dict[str, Any]) -> dict[str, Any]:
    target = str(requirements.get("target_type", "")).lower()
    if not target:
        return {"requirements": requirements, "target_type": None, "candidates": [], "passed": False, "needs_target_type": True}
    if target in BOARD_TARGET_TYPES:
        report = select_boards(requirements)
        report["target_type"] = target
        return report
    if target in PART_TARGET_TYPES:
        return select_parts(requirements, PART_TARGET_TYPES[target])
    return {"requirements": requirements, "target_type": target, "candidates": [], "passed": False, "unsupported_target_type": True}


def hardware_markdown(report: dict[str, Any]) -> str:
    if report.get("needs_target_type"):
        return "# Hardware selection\n\nVerdict: **needs-target-type**\n\nAdd `target_type` (`board`, `mcu`, `dev-board`, `sbc`, `sensor`, `power`, `interface`, `motor`, `wireless-module`, or `part`).\n"
    lines = [f"# Hardware selection: {report.get('target_type')}", "", f"Candidates: **{len(report['candidates'])}**", ""]
    if not report["candidates"]:
        lines.append("No source-backed candidate matches every hard constraint. Add a profile/part or relax a requirement.")
        return "\n".join(lines) + "\n"
    lines.append("| Score | Name | Category | Recommendation | Voltage | Current | Interfaces | To verify |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for item in report["candidates"]:
        lines.append(
            f"| {item['score']} | {item['name']} | {item.get('category')} | {item.get('recommendation')} | "
            f"{item.get('voltage')} | {item.get('current')} | {', '.join(item.get('interfaces', []))} | "
            f"{', '.join(item.get('to_verify', []))} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("feasibility", help="audit a project JSON")
    p.add_argument("project", type=Path)
    p.add_argument("--format", choices=("md", "json"), default="md")
    p.add_argument("--output", type=Path)

    p = sub.add_parser("wiring", help="export pin map, Mermaid netlist, and BOM")
    p.add_argument("project", type=Path)
    p.add_argument("--format", choices=("md", "json", "mermaid"), default="md")
    p.add_argument("--output", type=Path)

    p = sub.add_parser("soak", help="audit a serial log")
    p.add_argument("log", type=Path)
    p.add_argument("--min-heap", type=int)
    p.add_argument("--max-resets", type=int, default=0)
    p.add_argument("--max-brownouts", type=int, default=0)
    p.add_argument("--require-boot-id", action="store_true")
    p.add_argument("--format", choices=("md", "json"), default="md")

    p = sub.add_parser("ota-scaffold", help="generate a GitHub Releases OTA sketch")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--owner", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--version", default="0.1.0")

    p = sub.add_parser("enclosure", help="generate an enclosure from a project JSON")
    p.add_argument("project", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--clearance", type=float, default=5.0)

    p = sub.add_parser("claim-audit", help="audit claims and evidence")
    p.add_argument("claims", type=Path)
    p.add_argument("--format", choices=("md", "json"), default="md")

    p = sub.add_parser("select-board", help="filter source-backed board profiles")
    p.add_argument("requirements", type=Path)
    p.add_argument("--format", choices=("md", "json"), default="md")

    p = sub.add_parser("select-hardware", help="select boards, SBCs, MCUs, ICs, or parts")
    p.add_argument("requirements", type=Path)
    p.add_argument("--format", choices=("md", "json"), default="md")

    args = parser.parse_args(argv)

    if args.command == "feasibility":
        report = feasibility(load_json(args.project))
        text = json.dumps(report.as_dict(), indent=2) + "\n" if args.format == "json" else feasibility_markdown(report)
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        else:
            print(text, end="")
        return 0 if report.verdict != "blocked" else 1

    if args.command == "wiring":
        project = load_json(args.project)
        if args.format == "mermaid":
            text = mermaid_wiring(project)
        elif args.format == "json":
            text = json.dumps(wiring_data(project), indent=2, default=str) + "\n"
        else:
            text = wiring_markdown(project)
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        else:
            print(text, end="")
        return 0

    if args.command == "soak":
        result = soak_report(
            args.log.read_text(encoding="utf-8", errors="replace"),
            min_heap=args.min_heap,
            max_resets=args.max_resets,
            max_brownouts=args.max_brownouts,
            require_boot_id=args.require_boot_id,
        )
        print(json.dumps(result, indent=2) + "\n" if args.format == "json" else soak_markdown(result), end="")
        return 0 if result["passed"] else 1

    if args.command == "ota-scaffold":
        for path in make_ota_scaffold(args.output, args.owner, args.repo, args.version):
            print(path)
        return 0

    if args.command == "enclosure":
        for path in enclosure_from_project(load_json(args.project), args.output, args.clearance):
            print(path)
        return 0

    if args.command == "claim-audit":
        claims_path = args.claims.resolve()
        report = claim_audit(load_json(claims_path), claims_path.parent)
        print(json.dumps(report, indent=2) + "\n" if args.format == "json" else claim_markdown(report), end="")
        return 0 if report["passed"] else 1

    if args.command == "select-board":
        report = select_boards(load_json(args.requirements))
        print(json.dumps(report, indent=2) + "\n" if args.format == "json" else select_markdown(report), end="")
        return 0 if report["passed"] else 1

    if args.command == "select-hardware":
        report = select_hardware(load_json(args.requirements))
        print(json.dumps(report, indent=2) + "\n" if args.format == "json" else hardware_markdown(report), end="")
        return 0 if report["passed"] else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
