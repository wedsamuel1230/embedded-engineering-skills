#!/usr/bin/env python3
"""Lint CAN/Modbus register maps and check RS-485 termination and unit load.

Standard library only. Findings are static checks against the declared map or
link budget; they do not prove that a bus works.

Examples:
    python3 scripts/fieldbus_lint.py --mode registers --input registers.json
    python3 scripts/fieldbus_lint.py --mode can --input dbc.json
    python3 scripts/fieldbus_lint.py --mode rs485 --nodes 12 --length-m 300 --baud 19200
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TYPE_WIDTH = {
    "u8": 1, "i8": 1, "u16": 2, "i16": 2, "u32": 4, "i32": 4, "f32": 4, "bit": 1,
}
MAX_REGISTERS = 65536


def lint_registers(document: dict) -> dict:
    registers = document.get("registers")
    if not isinstance(registers, list) or not registers:
        raise ValueError("registers must be a non-empty list")
    problems: list[str] = []
    occupied: dict[int, str] = {}
    rows = []
    for index, register in enumerate(registers):
        for field in ("address", "name", "type"):
            if field not in register:
                raise ValueError(f"register {index} missing {field}")
        address = register["address"]
        width = TYPE_WIDTH.get(str(register["type"]))
        if width is None:
            problems.append(f"{register['name']}: unknown type {register['type']!r}")
            continue
        if not isinstance(address, int) or address < 0 or address + width > MAX_REGISTERS:
            problems.append(f"{register['name']}: address {address} outside the 0-65535 holding-register space")
            continue
        if "scale" not in register and str(register["type"]) not in {"bit"}:
            problems.append(f"{register['name']}: no scale defined, so the raw value has no unit")
        if "unit" not in register and str(register["type"]) not in {"bit"}:
            problems.append(f"{register['name']}: no unit defined")
        if not str(register.get("description", "")).strip():
            problems.append(f"{register['name']}: no description; a register map without semantics is not a contract")
        for offset in range(width):
            holder = occupied.get(address + offset)
            if holder:
                problems.append(f"{register['name']}: overlaps {holder} at address {address + offset}")
            else:
                occupied[address + offset] = str(register["name"])
        rows.append({"name": register["name"], "address": address, "type": register["type"], "span": width, "unit": register.get("unit", "MISSING"), "scale": register.get("scale", "MISSING")})
    rows.sort(key=lambda row: row["address"])
    return {"mode": "registers", "registers": rows, "problems": problems, "boundary": "Static map lint only; verify with a real master and the device's actual endianness."}


def lint_can(document: dict) -> dict:
    messages = document.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty list")
    problems: list[str] = []
    seen: dict[int, str] = {}
    rows = []
    for message in messages:
        for field in ("id", "name", "dlc", "signals"):
            if field not in message:
                raise ValueError(f"message {message.get('name', '?')} missing {field}")
        message_id = message["id"]
        if message_id in seen:
            problems.append(f"duplicate CAN id {message_id:#x}: {seen[message_id]} and {message['name']}")
        seen[message_id] = message["name"]
        dlc = int(message["dlc"])
        if not 1 <= dlc <= 64:
            problems.append(f"{message['name']}: DLC {dlc} outside 1-64")
        max_bit = dlc * 8
        used: dict[int, str] = {}
        for signal in message["signals"]:
            for field in ("name", "start", "length"):
                if field not in signal:
                    raise ValueError(f"signal in {message['name']} missing {field}")
            start = int(signal["start"])
            length = int(signal["length"])
            if length <= 0:
                problems.append(f"{message['name']}.{signal['name']}: length must be positive")
                continue
            if start < 0 or start + length > max_bit:
                problems.append(f"{message['name']}.{signal['name']}: bits {start}..{start + length - 1} exceed DLC {dlc}")
            for bit in range(start, min(start + length, max_bit)):
                holder = used.get(bit)
                if holder:
                    problems.append(f"{message['name']}.{signal['name']}: overlaps {holder} at bit {bit}")
                else:
                    used[bit] = str(signal["name"])
        rows.append({"id": f"{message_id:#x}", "name": message["name"], "dlc": dlc, "signals": len(message["signals"]), "bits_used": len(used)})
    rows.sort(key=lambda row: int(row["id"], 16))
    return {"mode": "can", "messages": rows, "problems": problems, "boundary": "Map lint only; bus timing, transceiver, and termination need bench evidence."}


def rs485(nodes: int, length_m: float, baud: int, unit_load: float = 1.0) -> dict:
    if nodes < 2:
        raise ValueError("an RS-485 bus needs at least two nodes")
    load = nodes * unit_load
    max_load = 32.0
    length_rule = 1000.0 / baud * 1e6 if baud else None
    problems = []
    if load > max_load:
        problems.append(f"unit load {load:.1f} exceeds the 32 UL classic limit; use half-load or quarter-load transceivers")
    if length_rule is not None and length_m > length_rule:
        problems.append(f"length {length_m} m exceeds the {length_rule:.0f} m guideline at {baud} baud (length x baud <= 10^7)")
    return {
        "mode": "rs485",
        "nodes": nodes,
        "unit_load_total": round(load, 2),
        "max_nodes_classic": int(max_load / unit_load) if unit_load else None,
        "recommended_termination_ohm": 120,
        "termination_required": length_m > 1.0 or baud > 100_000,
        "bias_note": "add a failsafe bias network (one per segment) so the idle bus is a defined mark state",
        "length_guideline_m": None if length_rule is None else round(length_rule),
        "problems": problems,
        "boundary": "Link budget only; stub length, cable impedance, and ground potential need measurement.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("registers", "can", "rs485"))
    parser.add_argument("--input", type=Path)
    parser.add_argument("--nodes", type=int)
    parser.add_argument("--length-m", type=float)
    parser.add_argument("--baud", type=int)
    parser.add_argument("--unit-load", type=float, default=1.0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.mode == "rs485":
        if args.nodes is None or args.length_m is None or args.baud is None:
            print("rs485 needs --nodes, --length-m and --baud", file=sys.stderr)
            return 2
        result = rs485(args.nodes, args.length_m, args.baud, args.unit_load)
    else:
        if not args.input:
            print(f"{args.mode} needs --input", file=sys.stderr)
            return 2
        try:
            document = json.loads(args.input.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read map: {exc}", file=sys.stderr)
            return 2
        try:
            result = lint_registers(document) if args.mode == "registers" else lint_can(document)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for key, value in result.items():
            if isinstance(value, list) and value and isinstance(value[0], dict):
                print(f"{key}: {len(value)} row(s)")
                for row in value:
                    print(f"  {row}")
            elif isinstance(value, list):
                print(f"{key}: {len(value)} finding(s)")
                for item in value:
                    print(f"  - {item}")
            else:
                print(f"{key}: {value}")
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
