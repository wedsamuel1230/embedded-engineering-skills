---
name: quality-and-testing
description: Own code review, host and off-target test strategy, simulation tiers, hardware acceptance, and claim auditing for embedded firmware. Use when a request asks for a review, a test plan, a simulation check, or evidence that a feature is actually done.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - review this firmware or sketch
    - test plan or hardware acceptance
    - is this claim actually verified
    - simulation or Wokwi evidence
    - AI-generated code that does not work
    - definition of done for an embedded feature
---

# Quality and Testing

Review and evidence in one place, because a review finding without a test is an
opinion and a test without a stage label is a false claim.

Read `../../docs/arduino-skill-contract.md` first. Its six stages — build,
simulation, upload, hardware, system, deployment — are the only labels allowed
when reporting evidence.

## Review

Eight categories, each with concrete smells. Detail and before/after examples:
`references/code-review-rubric.md`.

1. **Structure** — god `loop()`, mixed concerns, unclear names, duplicated init.
2. **Memory safety** — `String` in the loop, unbounded `strcpy`, large stack
   locals, `malloc` without `free`, ISR-shared globals without `volatile`.
3. **Magic numbers** — pins, thresholds, and timings named and documented.
4. **Error handling** — every bus read, write, and allocation checked; failure
   path visible, not swallowed.
5. **Timing** — blocking `delay()` in a deadline path, missing timeout, unsigned
   wrap-safe arithmetic.
6. **Hardware interaction** — pin mode, pull-ups, level shifting, back-EMF,
   inrush, reserved/strapping pins.
7. **Network and communication** — secret handling, retry with bound, payload
   freshness, reconnection storm.
8. **Power** — always-on radios, unneeded regulators, sleep entry/exit, measured
   versus assumed current.

Report as Critical / Important / Nice-to-have, name file and line, and pair each
finding with the test that would catch it.

## Test ladder

| Layer | Example | Proves | Does not prove |
|---|---|---|---|
| Host | debounce, state machine, packet parser | deterministic logic | pin voltage or wiring |
| Simulation | modeled sensor, LED, UART | modeled interactions | regulator, clone, EMI, thermal |
| Build | exact FQBN/environment | source and dependency compile | upload or behavior |
| Target | serial, meter, scope, photo | observed hardware behavior | field reliability |
| System | integrated load and failure case | requirement under a scenario | deployment safety |

Host tests need thin hardware adapters with fakes for time, serial, sensors, and
actuators. A simulator earns only what its model represents: record the model
version and its omissions. The repository simulation gate is
`python3 scripts/run_simulation_evals.py --simulate` over `sim/*`; the tier model
is in `../../docs/research/simulation-evidence-pipeline-2026-12-06.md`.

## Claim audit

Write the claims down and let the tool enforce the boundary:

```bash
python3 scripts/claim_audit.py claims.json
python3 scripts/run_compile_matrix.py --target snippet-i2c-uno
```

A `build` or `simulation` claim must point at an existing artifact; a simulation
claim must point at a report with a passed T3 fixture; `hardware`, `system`, and
`deployment` claims need a real artifact kind; an electrical claim is never
verified by a photo alone; a blocked claim must state why. Schema:
`../../docs/maker-project-schema.md`. Detail:
`references/hardware-acceptance.md`.

## Anti-rationalization

| Shortcut | Response |
|---|---|
| "The unit test passed." | Physical and system stages stay open. |
| "Wokwi matches the board." | List what the model omits; verify those on hardware. |
| "The sketch compiled." | Require upload identity and target observation. |
| "The photo proves it works." | Require board identity, measurement context, result. |
| "Mark it done, test later." | Keep the item blocked until evidence exists. |

## Ownership

- `runtime-and-error-diagnostics` explains a failure; this skill decides what
  evidence would close it.
- `build-and-project-workflow` owns build configuration; this skill owns the
  build test matrix and its labels.
- `embedded-project-router` owns the durable loop and the physical gate wording.

## Verification

Every requirement maps to a test, a proof stage, and an artifact path. Failed and
unverified cases stay visible. Physical-only steps emit the physical gate format
from `references/hardware-acceptance.md`, and the user's observation is the only
evidence that closes it.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
