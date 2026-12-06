---
name: safety-hazard-analysis
description: Own hazard identification, safe-state definition, watchdog chain design, FMEA/FTA tables, and honest safety-integrity claims for embedded control. Use when a device can hurt someone or damage equipment, when a watchdog or safe state must be designed, or when a SIL/PL/ASIL claim is being made.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - hazard analysis or FMEA
    - safe state and watchdog chain
    - functional safety or IEC 61508
    - can this hurt someone
    - fault tree for a control loop
    - SIL or performance level claim
---

# Safety Hazard Analysis

Safety work is not "add a watchdog". It is: name the hazard, name the safe state,
prove the path to the safe state is independent of the failure, and say honestly
what has not been proven.

Read `../../docs/arduino-skill-contract.md` first.

## Build the table

```bash
python3 scripts/hazard_table.py --input hazards.json --output build/fmea.md
python3 scripts/hazard_table.py --example --strict
```

For each hazard record: id, hazard, cause, effect, severity, occurrence,
detection, control, and the evidence that the control works. The tool ranks by
RPN, names the top event, and refuses to pass silently when a hazard has no
control, a control has no evidence, no safe state is defined, or the watchdog
chain has fewer than two independent stages.

RPN is a prioritisation aid, not a risk acceptance. Do not delete a hazard because
its RPN is low; delete it because the design changed.

## Safe state

1. Define the safe state in physical terms: output de-energized, valve closed by
   spring, motor braked, relay open. "Firmware stops" is not a safe state.
2. Make the path to it independent of the failing element: an external supervisor,
   a hardware comparator, or a series element that fails safe.
3. Verify the safe state with the fault injected — pull the sensor, starve the
   task, hold the bus, remove the clock. A safe state nobody tested is a belief.
4. Specify what happens on recovery: automatic re-arm, manual reset, or latched
   fault. Autonomous re-arm after an unproven condition is a repeated hazard.

## Watchdog chain

| Stage | Detects | Independence |
|---|---|---|
| Task monitor | starved or deadlocked task | same MCU, so same clock and power |
| Hardware watchdog | firmware stopped servicing | independent counter, same MCU |
| External supervisor | MCU dead, rail out of range, or no heartbeat | separate part, separate supply ideally |
| Output inhibit | final element cannot be driven | hardware path, no firmware |

Feeding the watchdog from every task hides the failure it exists to catch. One
owner, one deadline, and a defined response when the deadline is missed.

## Integrity honesty

A SIL, PL, or ASIL claim is a process claim, not a firmware feature. If a claim is
made, the analysis must name the architecture (single channel, 1oo2, 2oo3), the
diagnostic coverage, the fault-injection evidence, and the independent review.
The tool marks an unsupported claim as unsupported rather than dropping it.

Applicable standards are named, not paraphrased: IEC 61508, ISO 13849-1, IEC
60730 Annex H for appliance software classes, MISRA C:2012 for language subsets.
Reading about them is not compliance with them.

## Not this skill

- Not `quality-and-testing`: that skill owns test evidence for features.
- Not `secure-update-and-keys`: security integrity (signing, rollback) is a
  different argument from functional safety.
- Not `emc-precompliance`: immunity is a contributing cause, not a safety proof.
- Not a certification body: this skill produces analysis, not a certificate.

## Verification

State for each hazard which evidence exists, which is planned, and which is
absent. Report the safe-state test result as hardware evidence with the injected
fault named. Mark an integrity claim `unsupported` until every element of the
process exists.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
