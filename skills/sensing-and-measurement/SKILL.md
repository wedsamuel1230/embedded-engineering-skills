---
name: sensing-and-measurement
description: Own warm-up, calibration, filtering, aliasing, and ADC diagnosis for embedded sensor work. Use when readings drift, are noisy, disagree with a reference, or when a measurement chain needs a defensible accuracy claim.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - sensor readings drift or are noisy
    - calibrate this sensor
    - is this ADC reading trustworthy
    - choose a filter for sensor data
    - reference measurement and coefficient storage
    - sampling rate and aliasing
---

# Sensing and Measurement

A reading becomes a measurement only when the chain is named: sensor, reference,
gain, sampling, filter, and the error that remains. This skill owns that chain
after detection is proven, with deterministic host checks for the filter algorithm
and a measurement on the exact board for the hardware claim; a sensor that never
answered belongs to `interface-and-bus-debugging`.

Read `../../docs/arduino-skill-contract.md` first.

## Intake gate

Record sensor exact part and revision, supply and reference voltage, interface and
address, the sampling rate, expected range and resolution, the accuracy the
decision needs, ambient conditions, and whether a reference instrument is
available. Keep the raw samples next to any filtered result so the filter can be
re-run and the Nyquist limit of the sampling rate stays visible. An accuracy claim
without a reference is a preference.

## Calibration

1. Warm up for the time the datasheet requires, and record it; a cold reading is
   a different sensor.
2. Take a reference measurement with a known instrument or a known physical state
   (ice point, saturated salt, known mass).
3. Fit offset and gain (and nonlinearity only when the data supports it) and state
   the residual error.
4. Store coefficients with their schema version, the raw method, the reference
   used, and the date. Never store a coefficient without its provenance.
5. Re-validate after a firmware, sensor, or supply change. Detail:
   `references/calibration-flow.md`, `references/calibration-workbench.md`,
   `references/persistence-and-revalidation.md`.

## Filtering and ADC

```bash
python3 scripts/filter_benchmark.py --filter median --window 5 --input samples.csv
```

- Moving average: cheap, smooths noise, adds lag (latency) proportional to the window.
- Median: rejects isolated spikes, keeps edges better, costs a sort.
- EMA: minimal memory, tunable lag, sensitive to outliers.

Pick by the property that matters (spike immunity vs lag vs memory), then state
the lag it adds to the controlled variable. Detail:
`references/filtering-and-adc.md`, `references/filter-selection.md`.

ADC checks that explain most "noisy sensor" reports:

1. Reference and attenuation setting versus the actual input range.
2. Source impedance and sample-and-hold time: ADC acquisition/settling must fit
   the source impedance, and an RC cutoff at the input must not slow a signal a
   high-impedance divider already weakened.
3. Aliasing: a filter is not an anti-alias filter unless it sits before the
   sampling decision.
4. Ground and return path: a shared ground with a motor or radio is a noise
   injector, not a sensor fault.
5. Missing bits: `analogRead` resolution and any averaging the core already does.

For the analog front end itself — bridge, RTD, thermocouple, PGA, excitation,
CMRR, offset and drift budget — route to `analog-front-end-design`. Common
failure patterns: `references/common-failure-patterns.md`; verification and TDD
shape: `references/verification-and-tdd.md`.

## Ownership

`interface-and-bus-debugging` owns a device that does not answer;
`analog-front-end-design` owns the conditioning circuit;
`power-and-battery-systems` owns supply-induced instability;
`runtime-and-control` owns how the filtered value is scheduled and used.

## Verification

State measured versus datasheet values, the reference instrument, and the ambient
conditions. A calibration is hardware evidence for that unit and that date only.
A filter benchmark on host data proves the algorithm, not the ADC: hardware proof
needs a measurement on the exact board.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
