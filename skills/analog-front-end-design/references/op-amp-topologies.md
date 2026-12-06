# Op-Amp and Amplifier Topologies

Reference detail for `analog-front-end-design`. Every number here is a design
consideration; the datasheet of the selected part decides the actual limits.

## Choosing by sensor impedance and common mode

| Topology | Use when | Watch |
|---|---|---|
| Difference amplifier (4 resistors) | Low common-mode range, single-supply, cost-sensitive | Resistor matching sets CMRR; input impedance is low |
| Three-op-amp instrumentation amp | High source impedance, wide common-mode, bridge sensors | Gain-set resistor tolerance, output swing near rails |
| Two-op-amp instrumentation amp | Single supply, common-mode near ground | Cannot swing below its reference; CMRR degrades at high gain |
| Delta-sigma ADC with integrated PGA | Slow signals (temperature, pressure, weight) | Input bias current, settling after a channel change, 50/60 Hz rejection |
| Chopper/zero-drift amplifier | Microvolt DC signals (thermocouple, shunt) | Charge injection, output ripple, bandwidth limit |
| Transimpedance amplifier | Photodiode, electrochemical sensor | Input bias current, feedback capacitance stability, guarding |

## Gain and range

1. Size the gain so the full-scale sensor output fills 70-80 % of the ADC input
   range, not 100 %: headroom absorbs excitation tolerance and drift.
2. Check the amplifier's output swing at the actual load, not the rail-to-rail
   marketing claim.
3. Check the common-mode input range at the actual gain; many PGAs lose range as
   gain rises.
4. A higher gain does not improve CMRR unless the source impedance is matched.

## Error terms and where they come from

| Term | Datasheet parameter | Notes |
|---|---|---|
| Offset | Input offset voltage, and its drift | Referred to input; do not double-count after gain |
| Gain error | Gain error %, resistor tolerance | Includes the gain-set resistor, not just the amplifier |
| CMRR leakage | CMRR in dB at the relevant frequency | Divide the common-mode voltage by the rejection |
| Noise | Input voltage noise density, current noise | Integrate over the actual bandwidth, not DC |
| Bias current | Input bias current | Turns source impedance into an offset |
| Reference drift | ADC reference and excitation drift | Ratiometric designs cancel most of it |

## Stability and filtering

- A capacitive load on an amplifier output needs isolation or a modelled loop;
  an unstable buffer is a symptom that looks like sensor noise.
- Place the anti-alias filter between the amplifier and the ADC input, and size
  it against the ADC's sampling time.
- Keep the filter's source impedance low enough for the sample-and-hold; a
  high-value series resistor with a small capacitor is a slow, noisy divider.
