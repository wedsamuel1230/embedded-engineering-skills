---
name: board-bringup-and-production-test
description: Own first-article bring-up, test points, ICT and end-of-line test, programming jigs, and serialization for embedded boards. Use when a prototype must become a buildable product, a board needs a bring-up checklist, or a production test and provisioning plan is missing.
license: MIT
metadata:
  version: 3.1.0
  triggers:
    - first article bring-up
    - test points and flying probe
    - end-of-line or ICT test plan
    - programming jig and provisioning
    - serialization and unit identity
    - design for test review
    - display black screen bring-up
---

# Board Bring-Up and Production Test

A board that boots on your desk is a prototype. A board that can be tested,
programmed, and identified by someone else is a product. This skill builds the
gap between them.

Read `../../docs/arduino-skill-contract.md` first.

## Generate the plan

```bash
python3 scripts/test_plan.py --input project.json --output build/test-plan.md
python3 scripts/test_plan.py --example
```

The generator produces two stages: first-article bring-up (continuity, rails,
clock, boot identity, programming path) and end-of-line (functional, bus scan,
calibration read-back, serialization, current draw, safe state on fault), each
with pass criteria and the evidence required. Project-specific notes cover test
points, interface loops, actuator inhibit, and the serialization method.

## First article

Order matters; each step assumes the previous one passed:

1. **Power off.** Continuity and isolation: no rail-to-ground short, correct
   polarity, protection parts oriented.
2. **Current-limited power-up.** Set a current limit below the expected draw.
   An unexpected draw is a stop, not a warm-up.
3. **Rails.** Measure at the test point, at no load and at maximum load, against
   the tolerance in the design.
4. **Reset and boot.** Confirm the reset reason and the boot identity from the
   running firmware, not from a heartbeat LED.
5. **Programming.** The production method must write, verify, and read back an
   image hash.
6. **Buses and peripherals.** Scan, then exercise each interface with a
   datasheet-defined transaction.
7. **Actuators last**, with the safe state verified before the first motion.

## Display bring-up

A black screen with normal logs means the profile does not match the panel,
not that the code is wrong. Apply the contract physical-world gate: no photo,
no display claim. Detail, symptom map and UI rubric:
`references/display-bringup.md`.

```bash
python3 scripts/validate_display_profile.py --input display.json
python3 scripts/generate_display_diag.py --input display.json --output diag.ino
python3 scripts/ui_lint.py --input ui.c --tokens tokens.json
```

Order: validate the JSON display profile (pins, offsets, invert, colour
order, SPI frequency, touch address), flash the generated layered diagnostic
(backlight, solids, bars and border, gradient, touch scan), photograph each
stage. Framebuffer dumps prove what code drew, not what the panel shows.
Bring up SPI at 10 MHz; raise it only after the picture is proven.

## Design for test

Every rail, reset, boot strap, and bus needs a probe-accessible test point with a
silkscreen label. A test point inside a connector shadow is not a test point.
Add a fixture-friendly ground, keep the programming connector reachable with the
enclosure fitted, and reserve a serial header for the field.

ICT (in-circuit test) needs isolation resistors on nets that would otherwise be
shorted by the fixture; flying probe needs a pad, not a via. State which method
the board is designed for.

## Programming and serialization

- Record the exact programmer, firmware image hash, option bytes and fuse state,
  and whether readout protection is applied at programming time.
- Serialization: MCU unique id, EEPROM/NVS record, or printed label. Write once,
  verify, and store the mapping outside the firmware source.
- Provisioning keys belong to `secure-update-and-keys`; a jig that writes private
  keys must log the unit id, never the key.

## Not this skill

- Not `quality-and-testing`: that skill owns test strategy and the claim audit
  for a feature; this skill owns the physical build and test process.
- Not `hardware-selection-and-layout`: that skill owns the schematic and pin
  plan.
- Not `secure-update-and-keys`: that skill owns signing and key custody.
- Not `bom-and-enclosure`: that skill owns sourcing and the mechanical envelope.

## Verification

A plan row becomes hardware evidence only when a fixture or a person records the
measurement. Record the fixture id, the firmware hash, the unit id, and the
date. An unticked row is not a pass, and a passing run on one unit is not a
production capability.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
