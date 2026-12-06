---
name: analog-front-end-design
description: Own the analog conditioning chain for sensors - bridge, RTD, thermocouple, op-amp topology, PGA gain, excitation, CMRR, offset and drift budgets. Use when a measurement needs a defensible accuracy claim, a signal is too small or too noisy for the ADC, or a sensor chain must be designed rather than copied.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - design an analog front end
    - bridge, RTD, thermocouple, or load-cell conditioning
    - which op-amp topology or PGA gain
    - excitation current or voltage
    - CMRR, offset, drift, or noise budget
    - signal too small for the ADC
---

# Analog Front End Design

The ADC is the last step. What decides accuracy is the chain in front of it:
what the sensor produces, what the amplifier adds, what the reference does not
hold, and what the layout injects.

Read `../../docs/arduino-skill-contract.md` first, and the exact board profile
before assuming a reference or input range.

## Chain first

Write the chain down before choosing a part:

```text
sensor -> excitation -> amplifier/PGA -> filter -> ADC -> reference
```

For each stage record gain, input and output range, source impedance, bandwidth,
and the error it contributes. If a stage has no number, it is a gap, not a
default.

## Topology by sensor

| Sensor | Typical topology | What decides the design |
|---|---|---|
| Resistive bridge (strain, pressure) | Instrumentation amplifier or delta-sigma with PGA, ratiometric excitation | Excitation stability, bridge impedance vs. settling, common-mode range |
| RTD (PT100/PT1000) | Ratiometric 3- or 4-wire, or current excitation | Lead resistance, self-heating current, reference resistor tolerance |
| Thermocouple | Low-drift instrumentation amplifier plus cold-junction sensor | Microvolt-level signal, cold-junction compensation, common-mode, input bias return |
| Current shunt | Difference amplifier or current-sense amp (see `power-rail-design`) | Common-mode range, shunt Kelvin wiring, gain error |
| Photodiode, pH, electrochemical | Transimpedance or high-impedance buffer | Input bias current, guarding, cable capacitance |

Two rules that prevent most redesigns: keep the excitation and the ADC reference
ratiometric when the sensor is a bridge, and never let the source impedance
approach the ADC sample-and-hold limit without a buffer.

## Error budget

```bash
python3 scripts/error_budget.py --example
python3 scripts/error_budget.py --input chain.json
```

The calculator refers offset, gain error, CMRR leakage, drift, noise, and ADC
quantization to the input, prints the share of each term, and names the dominant
one. A chain whose dominant term is ADC quantization does not need a better
amplifier; one whose dominant term is CMRR leakage does not need a faster ADC.
Treat the output as a design estimate and verify with a reference measurement.
Detail: `references/op-amp-topologies.md`,
`references/sensor-conditioning.md`.

## Layout and reference

- Keep the analog return separate from motor, radio, and switching-regulator
  return currents; a shared return injects what no filter removes.
- Place the anti-alias filter before the sampling decision, not after.
- Use the ADC's own reference for ratiometric designs; an LDO reference adds its
  drift and noise directly to the result.
- Guard high-impedance nodes; cable capacitance and humidity leakage are part of
  the circuit.

## Not this skill

- Not `sensing-and-measurement`: that skill calibrates, filters, and validates a
  chain after it exists.
- Not `power-rail-design`: that skill owns converter topology and dissipation.
- Not `signal-integrity-review`: that skill owns edge rate, termination, and
  crosstalk on digital nets.
- Not an EMC qualification: `emc-precompliance` owns the filter and pre-scan plan.

## Verification

State which terms came from a datasheet, which from a measurement, and the
reference instrument for any accuracy claim. A calculated budget is design
evidence; only a reference measurement promotes it.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
