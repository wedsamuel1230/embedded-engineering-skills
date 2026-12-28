---
name: industrial-fieldbus
description: Own CAN/CAN-FD, Modbus RTU/TCP, RS-485 and 4-20 mA interface design for industrial equipment. Use when a device must speak an industrial protocol, a register map or DBC must be defined, a bus needs termination and biasing, or a loop-powered sensor must be read.
license: MIT
metadata:
  version: 3.3.0
  triggers:
    - CAN or CAN-FD interface
    - Modbus RTU or Modbus TCP
    - RS-485 termination and biasing
    - 4-20 mA current loop
    - register map or DBC
    - industrial protocol choice
---

# Industrial Fieldbus

Industrial protocols fail on the physical layer long before the protocol layer,
and on the register map long before the application. Both are design decisions.

Read `../../docs/arduino-skill-contract.md` first.

## Choose the link

| Need | Link | Notes |
|---|---|---|
| Multi-drop, short frames, deterministic priority | CAN / CAN-FD | Needs a transceiver, 120 Ω termination at both ends, common ground |
| Simple master/slave over twisted pair | Modbus RTU on RS-485 | Needs DE/RE timing, biasing, unique slave ids |
| Existing Ethernet/IP network | Modbus TCP | No CRC on the transport; unit id still matters |
| Analog process signal, long cable | 4-20 mA | Loop powered, immune to voltage drop, needs a sense resistor and compliance voltage |
| Deterministic automation with profiles | CANopen (CiA 301/402) | Objects, EDS, NMT state machine — not "raw CAN with nicer names" |

CAN-FD changes the frame, the bit-rate switching, and the transceiver
requirements; a classic 5 kbit/s transceiver does not carry an FD data phase.

## Lint the map before the firmware

```bash
python3 scripts/fieldbus_lint.py --mode registers --input registers.json
python3 scripts/fieldbus_lint.py --mode can --input dbc.json
python3 scripts/fieldbus_lint.py --mode rs485 --nodes 12 --length-m 300 --baud 19200
```

Register lint: overlapping addresses, addresses outside the holding-register
space, missing scale/unit/description (a raw value with no unit is not a
contract). CAN lint: duplicate ids, signals that exceed the DLC, overlapping bit
ranges. RS-485: unit load above the classic 32 UL limit, length × baud above the
`10^7` guideline, termination and failsafe biasing reminders. The RS-485
`boundary` is computed (`unit_load`, `length_guideline`, `termination_length`,
`termination_baud` → `pass` / `fail` / `not_evaluable`), with `method` / `range`
/ `sample_point` / `criterion_version` per check; the assumed
`unit_load_per_node` is echoed in the result. Register and CAN map lint stays
`not_evaluable` because no link threshold is in the input.

## Physical layer rules

- RS-485: 120 Ω termination at both physical ends only, failsafe bias once per
  segment, common ground or galvanic isolation, and no long stubs.
- CAN: 120 Ω split termination with a capacitor to ground reduces emissions;
  keep the bus a single line, and check the transceiver's loop delay against the
  bit timing you chose.
- 4-20 mA: the sense resistor and the loop supply must satisfy the transmitter's
  compliance voltage at the maximum loop resistance; a 250 Ω shunt at 20 mA is
  5 V, which no 3.3 V ADC reads directly.
- Ground potential difference between distant nodes is a real fault path; isolate
  or equalize it deliberately.

## Protocol rules

- Modbus: big-endian registers, 32-bit values span two registers, and endianness
  within the pair is a documented decision. State it.
- CANopen: use the standard object dictionary and NMT states rather than inventing
  a proprietary protocol over CAN frames.
- Every map needs a version, a change log, and a rule for unknown registers
  (typically an exception response, not silence).

## Not this skill

- Not `interface-and-bus-debugging`: that skill diagnoses a bus that does not
  answer.
- Not `signal-integrity-review`: that skill owns terminal, crosstalk, and
  return-path analysis.
- Not `emc-precompliance`: that skill owns surge, burst, and ESD protection.
- Not `safety-hazard-analysis`: a fieldbus is not a safety function unless the
  safety analysis says it is.

## Verification

A lint result is design evidence. Bench evidence needs two physical nodes, the
real cable, the configured bit timing, and a recorded frame trace. Compatibility
with a third-party device needs that device.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
