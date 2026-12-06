# Power Path Triage

Use this reference to classify the real supply path before deeper debugging.

## Identify The Path

- USB port
- VIN pin
- regulated 3V3 input
- battery plus onboard regulation
- external regulator feeding peripherals and board together

Each path has different risk points.

## Common Failure Shapes

### USB Works, VIN Fails

Possible causes:

- weak external source
- wrong VIN voltage
- poor wiring path
- regulator headroom or heat issues

### USB Works, 3V3 Injection Fails

Possible causes:

- bypassing the board's intended regulation path
- unstable external 3V3 rail
- insufficient transient response

### Sensors Drift Only Off USB

Possible causes:

- noisier supply
- grounding differences
- regulator interaction with analog front ends

### USB-C: A-to-C Works, C-to-C Fails

A USB-C source only supplies 5 V after the sink presents Rd on CC1 and CC2.
Many maker boards and bare connectors omit the two 5.1 kΩ resistors.

Check:

- CC1 and CC2 to GND resistance (about 5.1 kΩ each on a sink)
- the same board with an A-to-C cable and a known 5 V source
- Vbus at the board input, not only at the charger

Do not assume a C-to-C charger is faulty before checking Rd.

### Battery Runs Days, Not Months

The MCU sleep current is not the board sleep current. Measure at the battery and
sum:

- MCU deep-sleep current
- regulator quiescent current (an AMS1117 can be several mA)
- USB-serial bridge and power LED
- sensor standby current
- battery self-discharge

If the sum is mA, fix the board or add a load switch before tuning software.

## First Measurements

- supply voltage at source
- voltage at board input during load
- voltage at 3V3 rail during radio or sensor activity
- whether the board resets or just fails to connect
