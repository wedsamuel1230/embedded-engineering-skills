---
name: emc-precompliance
description: Plan EMC pre-compliance work - filter corners, clamp and TVS choice, return-path review, and a pre-scan test plan - before booking a lab. Use when a product needs emissions or immunity preparation, a port needs protection, or a failing pre-scan must be turned into a bounded test.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - EMC pre-compliance or pre-scan
    - CISPR or IEC 61000 preparation
    - ESD, surge, or burst protection
    - filter corner and ferrite choice
    - radiated emissions from a cable or PCB
    - TVS and clamp selection
---

# EMC Pre-Compliance

Two different problems share one plan: what the product emits, and what it
survives. Neither is solved by adding parts at the end — both are decided by
return paths, cable routing, and connector protection.

Read `../../docs/arduino-skill-contract.md` first.

## Plan

```bash
python3 scripts/prescan_plan.py --example
python3 scripts/prescan_plan.py --input product.json --output build/emc-plan.md
```

The generator lists the emissions and immunity tests implied by the declared
ports, the first-line protection for each port, a filter starting point derived
from the fastest clock and edge, and a pre-scan checklist. It is a plan: only an
accredited lab run against the named standard produces a compliance result.

## Emissions

Order of leverage, highest first:

1. **Return path and loop area.** A switching regulator's input loop and a fast
   digital net's return are the antennas. Fix the geometry before adding filters.
2. **Cable common-mode current.** Most radiated failures leave through cables;
   a ferrite at the connector or a proper chassis bond is the first move.
3. **Clock and edge harmonics.** Compute the harmonic that lands in the failing
   band; slow the edge, spread the clock, or filter at the source.
4. **Shielding.** Only meaningful once 1-3 are done; a plastic enclosure makes
   cables and PCB the radiators.

Filter corner rule of thumb: keep the corner at or below one third of the fastest
clock so the fundamental passes and harmonics are attenuated. A single-pole RC is
20 dB/decade; state the attenuation you actually need at the measured frequency.

## Immunity and protection

| Threat | Test family | First-line protection |
|---|---|---|
| ESD (contact/air) | IEC 61000-4-2 | TVS array at the connector, low-capacitance for data lines |
| Electrical fast transient | IEC 61000-4-4 | common-mode choke plus TVS, keep the transient path off the MCU |
| Surge | IEC 61000-4-5 | MOV plus TVS, series impedance, isolation where warranted |
| Conducted RF | IEC 61000-4-6 | filter at the connector, verify with the cable attached |
| Radiated RF | IEC 61000-4-3 | enclosure and cable shielding; check radio desense separately |

Choose the clamp by standoff voltage, clamping voltage at the surge current,
capacitance at the data rate, and package thermal capability — in that order.
A TVS that protects the MCU but distorts the signal is not a fix.

## Pre-scan discipline

Measure before booking: near-field probe sweep at 1 m, worst-case operating mode,
every cable at its maximum length, and the highest harmonic of the fastest clock.
A pre-scan that differs from the lab setup in cable length or operating mode does
not predict the lab result.

## Not this skill

- Not `signal-integrity-review`: that skill owns termination, crosstalk, and
  return-path geometry per net.
- Not `power-rail-design`: that skill owns regulator topology and thermal design.
- Not a certification: pre-scan data is evidence of preparation, not compliance.
- Not `safety-hazard-analysis`: functional safety is a separate argument.

## Verification

State the standard and revision, the test level, the operating mode, and the
cable configuration. A pre-scan is `system`-stage evidence for that setup only.
Report the measured profile, not the predicted one.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
