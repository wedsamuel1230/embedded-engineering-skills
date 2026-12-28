---
name: signal-integrity-review
description: Review digital and mixed-signal nets for edge rate, termination, crosstalk, return path, decoupling, and differential-pair rules. Use when a design needs a layout review before fabrication, when a bus works on the bench but fails at speed or temperature, or when a stackup and termination plan must be justified.
license: MIT
metadata:
  version: 3.3.0
  triggers:
    - signal integrity or layout review
    - do I need termination resistors
    - crosstalk between traces
    - return path or ground plane split
    - decoupling capacitor placement
    - differential pair routing rules
---

# Signal Integrity Review

Signal integrity questions are geometric questions with a frequency answer. A net
that is short at 1 kHz is a transmission line at 100 MHz, and the only thing that
changed is the edge rate.

Read `../../docs/arduino-skill-contract.md` first. Take the net's actual driver
and receiver from the board profile or datasheet, not from a family habit.

## Critical length

```bash
python3 scripts/critical_length.py --rise-ns 1.5 --length-mm 120 --er 4.2
python3 scripts/critical_length.py --interactive-json net.json
```

The tool reports propagation delay per length, the rise length, the rule-of-thumb
critical length, and whether termination is required, plus optional series or
parallel values and a first-order crosstalk ratio. It is a rule of thumb, not a
field solver.

Its `boundary` is computed: `termination` compares `length_mm` with the
rule-of-thumb critical length, and `crosstalk_3w` compares spacing/height with
the 3W rule; either is `fail`, `pass`, or `not_evaluable` (no spacing/height
supplied means `not_evaluable`, never `pass`). Each check carries `method`,
`range`, `sample_point` and `criterion_version`; defaults used for `er` (4.2)
or `thickness_mm` (0.035) are printed in `assumptions` instead of being
silent.

Rules that survive review:

1. **Terminate by edge rate, not by clock frequency.** A 2 ns edge on a 100 mm
   trace is already a transmission line at any clock rate.
2. **Series termination** back-matches a point-to-point net; **parallel
   termination** suits multi-drop buses and costs DC current.
3. **Return path first.** A signal crossing a plane split has no defined return;
   no amount of termination fixes that.
4. **Crosstalk is spacing over height.** Keep 3× the dielectric height between
   aggressive nets, or add a ground guard.
5. **Differential pairs** need matched length, constant spacing, and a reference
   plane under both conductors; skew shows up as common-mode conversion.

## Decoupling

- One small capacitor per power pin, placed at the pin, with the shortest possible
  loop to the ground plane.
- Bulk capacitance covers the load step; the small capacitors cover the edge. One
  large capacitor does not do both.
- Ferrite beads between rails can create a resonance with the decoupling; check
  the bead's impedance at the switching frequency, not just at 100 MHz.

## Review output

For each net in scope, record: driver, receiver, edge rate, length, stackup
dielectric height, reference plane, termination, and the verdict with its basis.
A review finding is `design` evidence. Only a measurement on the fabricated board
promotes it.

```text
net: SPI_SCK   driver: MCU PA5   edge: 2 ns   length: 85 mm
stackup: 4-layer, h = 0.2 mm, er = 4.2
critical length: 41 mm -> terminate or shorten
verdict: shorten to < 40 mm, or add 22 ohm series at the driver
basis: rule of thumb, verify with a scope at the receiver
```

## Not this skill

- Not `emc-precompliance`: that skill owns filter corners, clamps, and the
  pre-scan test plan.
- Not `analog-front-end-design`: that skill owns sensor accuracy and noise.
- Not `power-rail-design`: that skill owns regulator ripple and thermal design.
- Not a compliance test: passing this review is not a CISPR or IEC result.

## Verification

State the stackup assumptions, the edge rate source, and the measurement that
would confirm the finding. Where a scope or VNA capture exists, report the
observed overshoot, ringing, or eye opening instead of the prediction.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
