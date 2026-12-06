---
name: power-and-battery-systems
description: Own battery chemistry, charging, power budgets, regulator selection, and field power-fault triage for embedded devices. Use when a request involves runtime estimates, battery choice, LDO or converter headroom, brownout, sleep current, or a device that works on USB but fails on its intended supply.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - how long will the battery last
    - which battery or charger should I use
    - works on USB but not on battery
    - brownout, reset, or Wi-Fi fails on field power
    - LDO headroom or converter efficiency
    - sleep current is far above the datasheet
---

# Power and Battery Systems

The supply path is one system: source capacity, converter topology, quiescent
current, peak load, and protection. Sizing any one of them in isolation produces
a device that works on the bench and resets in the field.

Read `../../docs/arduino-skill-contract.md` first, and the exact board profile
before quoting a current limit.

## Budget

```bash
uv run --no-project scripts/calculate_power.py --json assets/example-project.json --output report.md
uv run --no-project scripts/calculate_power.py --component ESP32 --mode deep_sleep --duty 95
```

Model every consumer with an active and a sleep current, a duty cycle, and a
converter efficiency. A sleep budget is the sum of MCU sleep, regulator
quiescent current, USB-serial bridge, power LED, and sensor standby — measured at
the battery, not read from the MCU datasheet. Detail:
`references/power-budget.md`, component data in
`references/component-database.md`.

## Chemistry and charging

```bash
uv run --no-project scripts/compare_batteries.py --current 50 --hours 24 --rechargeable
```

Decide by load, temperature, and charge topology, not by capacity alone:

- Check the C-rate against the actual peak: a small LiPo that fits the average
  current can still sag under a radio or motor burst.
- Reject a coin cell for radio loads. CR2032-class cells cannot supply Wi-Fi or
  BLE bursts; "it works for a while" is a voltage-sag symptom, not a design.
- Match the charger to the chemistry and cell count; a TP4056-class linear
  charger is not a buck charger, and its dissipation at high input voltage is a
  thermal fact.
- Add protection (over-current, over-discharge, reverse polarity) explicitly.
  Detail: `references/battery-chemistry-and-charging.md`,
  `references/safety-guidelines.md`.

## Regulator and topology

- LDO: require headroom above dropout at the *peak* current, and add the
  dissipation `(Vin - Vout) x I` to the thermal budget. An LDO that is fine at
  idle can shut down under a radio burst.
- Buck/boost: ripple, inductor saturation, switching frequency, and inrush are
  design values. Efficiency at your actual load, not the datasheet peak point.
- Level shifting: a 5 V device driving a 3.3 V input needs real level shifting.
  Reverse level-shift (3.3 V driving a 5 V input) is a separate question with a
  different mechanism, not a mirror of the first.
- For regulator topology, ripple, ORing, and inrush as a design task, route to
  `power-rail-design`; this skill sizes the load and the source.

## Field triage

```text
works on USB -> fails on intended supply
```

1. Classify the supply path (USB vs VIN vs 3V3) with
   `references/power-path-triage.md`.
2. If a radio is involved, read `references/wifi-and-peak-current.md`; startup
   peaks are first-class suspects.
3. Capture the measurements in `references/measurement-checklist.md` before
   blaming firmware: voltage during the failing phase, current at boot, during
   association, and under load.
4. For a USB-C source that behaves differently from an A-to-C cable, check CC1/CC2
   and the 5.1 kΩ Rd resistors before replacing the supply.
5. Confirm whether the failure happens at boot, during association, or later under
   load. Detail: `references/field-power-triage.md`.

## Core rules

- "Works on USB" is evidence about the power path, not proof the code is sound.
- Nominal voltage and idle current never prove peak-current safety.
- Sensor instability under field power is a power-integrity suspect until
  measurements say otherwise.
- A battery recommendation without a duty cycle and a measured sleep current is
  a guess.

## Ownership

`power-rail-design` owns regulator topology, ripple, inrush, and ORing.
`analog-front-end-design` owns reference and excitation budgets.
`hardware-selection-and-layout` owns pin and wiring safety.
`runtime-and-control` owns the software sleep state; this skill owns the hardware
current it produces.

## Verification

Confirm the failure reproduces only on the intended power path; record voltage and
current during the failing phase; state which numbers are measured and which are
datasheet-derived; keep runtime claims at the hardware stage until a discharge
test exists.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
