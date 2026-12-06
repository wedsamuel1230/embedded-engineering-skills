---
name: interface-and-bus-debugging
description: Own I2C, SPI, UART, CAN and USB transaction debugging plus circuit-level diagnosis for embedded hardware. Use when a device is not detected, a bus transfer fails, a signal looks wrong on a scope, or a board must be traced to a faulty node.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - I2C device not found
    - SPI or UART transfer is wrong
    - USB device does not enumerate
    - CAN or RS-485 frames are missing
    - scope or logic analyzer capture interpretation
    - find the faulty node on this board
---

# Interface and Bus Debugging

One method for four buses and one circuit: identify the exact controller,
peripheral, voltage domain, pins, clock, and capture point, then separate
electrical, framing, driver, and application layers. A decoded trace is not a
voltage-margin measurement.

Read `../../docs/arduino-skill-contract.md` first.

## I2C bring-up

Order of checks, cheapest first:

1. **Power and reference** — device supply present, common ground, correct rail
   voltage at the device pin, not at the regulator.
2. **Pull-ups** — value versus bus capacitance and clock rate; internal pull-ups
   are usually too weak. Three states to distinguish: no pull-ups (bus reads low),
   excessive capacitance (edges rounded), wrong slave address.
3. **Address** — 7-bit versus 8-bit notation, strap pins, address collisions
   between two devices. A scanner that finds *something* is not a working device.
4. **Wiring** — SDA/SCL swap, missing common ground, long stub, series resistor.
5. **Bus recovery** — a slave holding SDA low needs clock pulses, not a reboot.
6. **Driver/API** — initialization order, clock-stretching support, timeout.

Detail: `references/i2c-bringup.md`,
`references/esp32-and-board-quirks.md` (classic ESP32 input-only and ADC2 pins,
strapping pins, board-specific bus maps).

## Transactions

Choose a minimal transaction with a datasheet-defined response. Compare the wire
capture against the requested byte order, edges, framing, and timeout. For DMA,
check buffer lifetime, alignment and cache coherency, completion/error path, and
concurrent ownership before adding delays. A scan or transfer can write to a
device: keep actuators in their safe state first. Detail:
`references/bus-transactions.md`, `references/usb-debugging.md`.

USB has its own layer split: no electrical connection, failed enumeration,
missing driver/interface, port ownership, application protocol. Native USB often
disappears during reset or a halted core while a UART bridge stays enumerated.
Close conflicting serial monitors before a REPL or debug session.

## Circuit level

```bash
python3 scripts/generate_debug_sketch.py --help
```

For a dead or misbehaving board: verify rails in order (input, regulator output,
MCU supply, IO rail), then reset and boot straps, then clock, then the bus that
does not answer. Isolate by removing loads rather than by changing firmware
until the fault follows a node. Keep a written before/after per intervention.
Detail: `references/circuit-level-diagnosis.md`.

## Core rules

- An analyzer trace proves framing, not signal integrity; a scope proves edges,
  not protocol intent.
- Never "fix" an unknown electrical fault by reinstalling drivers or erasing
  firmware.
- Record the exact board revision, module, pull-up population, and bus speed with
  every capture; a different revision can carry a different bus map.
- A bus that answers at one speed and fails at another is a timing or capacitance
  finding, not a library bug.

## Ownership

`hardware-selection-and-layout` owns pins, voltage domains, and wiring safety;
`fault-and-boot-recovery` owns readout-protected targets and probe access;
`runtime-and-error-diagnostics` owns software-side timing and memory;
`industrial-fieldbus` owns CANopen/Modbus/4–20 mA protocol and register design.

## Verification

Deliver the annotated expected-versus-observed transaction, the capture file, the
instrument settings, and the next check. State plainly what remains electrically
unmeasured.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
