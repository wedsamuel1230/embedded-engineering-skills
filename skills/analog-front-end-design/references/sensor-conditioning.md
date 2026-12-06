# Sensor Conditioning

Reference detail for `analog-front-end-design`: what each sensor family needs
before it reaches an ADC.

## Bridge sensors (strain, pressure, load cell)

- Output is ratiometric: `Vout = Vex * S * strain`, so an unstable excitation is
  a direct gain error. Drive the bridge from the ADC reference or measure the
  excitation with a second channel and divide.
- Bridge impedance (typically 350 Ω to 5 kΩ) loads the excitation source; check
  the drop across the wiring and the regulator's load regulation.
- Four-wire (Kelvin) connection removes lead resistance from the measurement;
  three-wire leaves a fixed offset that must be trimmed or measured.
- A 2 mV/V bridge on 2.5 V excitation gives 5 mV full scale. That is 5 mV, not
  5 V: the entire error budget lives in microvolts.

## RTDs (PT100, PT1000)

- Prefer ratiometric current excitation through a precision reference resistor;
  the reference resistor's tolerance and tempco become gain error.
- Keep excitation current low enough that self-heating stays inside the accuracy
  budget (a PT100 dissipates `I² × 100 Ω`).
- Three-wire cancels equal lead resistance only; four-wire cancels it entirely.
- Callendar-Van Dusen linearization needs the coefficients from the sensor
  standard, not a generic polynomial.

## Thermocouples

- Output is tens of microvolts per degree, so offset drift, input bias current,
  and cold-junction error dominate.
- Cold-junction compensation needs a real temperature sensor at the connector
  isothermal block, measured to better than the accuracy target.
- Provide an input bias-current return path; a floating thermocouple drifts to a
  rail.
- Keep the connector isothermal; a temperature gradient across the terminals is
  a thermocouple of its own.

## Current shunts

- Kelvin-connect the shunt; solder-joint resistance is inside the measurement.
- Check the amplifier's common-mode range at the rail the shunt sits on; a
  high-side shunt at 24 V needs a part rated for it.
- Thermal EMF across the shunt is a DC offset that changes with load history.

## High-impedance sensors (pH, photodiode, electrochemical)

- Guard the input node; humidity and flux residue are leakage paths.
- Cable capacitance sets the transimpedance stability limit.
- Input bias current, not offset voltage, usually decides the part.
- Shield driven at the reference potential, not at earth, when the measurement
  is single-supply.

## Verification that actually closes the chain

1. Short the input: residual reading is offset plus noise.
2. Apply a known reference (calibrator, precision resistor, ice point): residual
   is gain plus linearity.
3. Change the temperature: residual is drift.
4. Change the common-mode voltage: residual is CMRR.
5. Only then compare against a second instrument and record the difference.
