---
name: power-rail-design
description: Own regulator topology, ripple, inductor choice, inrush, ORing, dissipation, and rail protection for embedded boards. Use when a design needs a buck, boost, LDO, or power mux decision, a ripple or thermal check, or protection against inrush and reverse current.
license: MIT
metadata:
  version: 3.3.0
  triggers:
    - buck, boost, or LDO for this rail
    - regulator ripple, inductor, or capacitor sizing
    - inrush or soft-start
    - rail ORing or power mux
    - regulator overheating or dropout
    - reverse current and protection diodes
---

# Power Rail Design

A rail is a set of numbers that must all hold at once: input range, output
tolerance, load step, ripple, dissipation, inrush, and fault behavior. Sizing any
one of them alone produces a board that works until the load changes.

Read `../../docs/arduino-skill-contract.md` first. `power-and-battery-systems`
sizes the source and the load; this skill turns that into a regulator design.

## Decide the topology

| Input vs output | Topology | First questions |
|---|---|---|
| Vin always above Vout, small drop, low current | LDO | Headroom at peak current, dissipation, quiescent current |
| Vin above Vout, more than ~0.5 W dissipated | Buck | Switching frequency, inductor saturation, layout loop area |
| Vin below Vout | Boost | Input current at low Vin, startup into load, output disconnect |
| Vin can be either side | Buck-boost / SEPIC | Mode transition behavior, output ripple |
| Two sources, one rail | Ideal-diode ORing or power mux | Reverse conduction, priority, switchover transient |

```bash
python3 scripts/rail_calculator.py --example ldo
python3 scripts/rail_calculator.py --example buck
python3 scripts/rail_calculator.py --input rail.json
```

The calculator prints headroom and dropout comparison, worst-case dissipation and
junction estimate, buck duty and ripple, and inrush energy, with the formula used
for each. It is a first-order estimate, not a thermal simulation.

### Boundary checks come from the input

`boundary` is computed, not a fixed line. Supply the limits you have — `dropout_v`
(ldo), `inductor_isat_a` and `vout_ripple_budget_v` (buck), `max_junction_c` — and
each becomes a check with `pass`, `fail`, or `not_evaluable`. A limit you do not
supply is `not_evaluable`, never `pass`; `verdict` is `pass` only when at least
one check ran and none failed. `--strict` exits 1 on `fail`. Every result carries
`input_sha256` (canonical JSON of the input) so a verdict can be tied to the exact
numbers that produced it, plus `boundary_version` and the `canonicalization` id.
Give each input field a unit in `units` (for example `{"i_out_max": "A",
"inductor_isat_a": "A"}`): a missing unit makes the check `not_evaluable` with
code `UNIT_UNKNOWN`, a wrong unit makes it `fail` with `UNIT_MISMATCH`; a bare
float never passes by default. Put datasheet provenance in `limit_meta` per
limit field (`{"inductor_isat_a": {"as_of": "DS rev C 2024-03-01",
"fetched_at": "2026-12-29"}}`); checks echo `as_of` / `fetched_at` and report
`UNKNOWN` when absent. Each check also carries `method`, `range`,
`sample_point`, `criterion_version`. The `junction` check requires `ambient_c`
in the input — a missing ambient is `not_evaluable`, not 25 °C. Not modelled
whatever the inputs: loop stability, the real board's thermal resistance,
inrush through real parasitics.

## Rules that decide whether it works

- **LDO headroom is a peak-current property.** Check dropout at the maximum load
  and the minimum input, including input ripple and connector drop.
- **Dissipation is thermal.** `(Vin - Vout) × I` at the worst case, multiplied by
  the real board's thermal resistance; a 3.3 V rail from 12 V at 300 mA is 2.6 W
  in a SOT-23.
- **Inductor saturation, not inductance alone.** The ripple current peak must stay
  below saturation at the maximum load and the maximum input.
- **Loop area is the layout.** Input capacitor, switch node, and inductor ground
  return must be a small loop; a good schematic with a bad loop radiates.
- **Inrush is a capacitor problem.** `E = ½CV²` into the load capacitance plus the
  source's ESR sets the peak; add soft-start or a series element rather than a
  bigger regulator.
- **Protection is explicit.** Reverse polarity, over-voltage clamp, and current
  limit are separate parts, and each has its own voltage drop at the load.

## Fault behavior

Define before layout: what happens on short circuit, on input loss, on reverse
feed from a battery, and on a hot-plug event. A rail that browns out the MCU
during a radio burst is a design defect, not a firmware bug — see
`power-and-battery-systems` for the measurement path.

## Not this skill

- Not `power-and-battery-systems`: that skill owns chemistry, runtime budgets,
  and field power triage.
- Not `analog-front-end-design`: that skill owns reference and excitation
  accuracy.
- Not `signal-integrity-review`: that skill owns digital edge and crosstalk
  behavior.
- Not `emc-precompliance`: that skill owns filter and pre-scan planning.

## Verification

State input range, load range, ambient, and which numbers are datasheet versus
measured. Bench checks that close a rail design: output at min/max input and
min/max load, ripple with a scope at the load, thermal rise at worst case,
startup into the real load capacitance, and behavior on input loss.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
