---
name: embedded-project-router
description: Entry point for complete, combined, or underspecified embedded requests. Use when a request spans several domains, needs routing to the right specialist, or requires a durable goal, evidence ledger, and physical gate across sessions.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - combined or cross-discipline embedded request
    - which skill should I use
    - multi-session project with hardware gates
    - evidence ledger or project goal state
    - design to deployment lifecycle
---

# Embedded Project Router

One entrypoint for two jobs that always ran together: choosing the smallest
specialist set, and keeping a durable goal with an evidence ledger until the
physical gate closes. For a single-stage request with a confirmed board and
toolchain, load the specialist directly instead of this skill.

## Load First

1. Read `../../docs/arduino-skill-contract.md` — the authoritative output
   contract, evidence stages, pin convention, and physical-world gate.
2. If the work spans sessions, hardware, or recovery, create the loop state in
   `references/loop-engine.md` before implementation and keep it open.
3. Fill `../../docs/board-support/board-profile-template.md`, or state why the
   task is board-independent.
4. Resolve any named board through `hardware-selection-and-layout` and
   `../../references/boards/index.json` before pins or electrical advice.
5. Read `references/board-intake.md` for board and hardware checks.
6. Read `references/toolchain-selection.md` for Arduino IDE, Arduino CLI,
   PlatformIO, or vendor-specific version and library compatibility.
7. Pick specialists from the routing table. Read `references/failure-recovery.md`
   before upload, boot, power, or firmware recovery, and
   `references/connected-device-security.md` for any networked or updateable
   device.

This is the load-first order. Load on demand: a reference is opened only when
its trigger applies, which keeps this router under 500 lines and pushes detail
into progressive disclosure.

## Trigger precedence

- For combined, underspecified, or cross-discipline requests, this router owns
  the first route. Load it before any overlapping specialist, including
  `build-and-project-workflow` or `hardware-selection-and-layout`.
- For physical or multi-session requests, the loop reference in
  `references/loop-engine.md` comes first, then this router for the specialist
  route.
- For a single-stage request with a confirmed board and toolchain, load the
  narrowest specialist directly.
- For a named-board reference or capability lookup,
  `hardware-selection-and-layout` owns the exact identity and source-backed
  profile. It also owns choosing or replacing a board from requirements; the two
  jobs share one intake but must not be confused in the answer.
- A board-choice request without implementation, wiring, or lifecycle work may
  start at `hardware-selection-and-layout`; once another discipline appears,
  return here and preserve the combined-workflow order.
- Do not load two diagnostics skills for one symptom: pick the log, bus, or
  fault owner first, then escalate.

## Intake gate

Never invent a pin, voltage, current limit, memory size, peripheral, protocol,
library version, or upload command. Ask for the value, or proceed with a labeled
assumption plus a verification step. Record the exact board, revision, module
suffix, framework, toolchain, host, dependency versions, and desired proof stage.

## Routing table

| Need | Load next | Evidence focus |
|---|---|---|
| Complete application, scaffolding, dependency choice, mixed-framework build | `build-and-project-workflow` | build |
| Named board, pin map, GPIO planning, wiring safety, datasheet fact | `hardware-selection-and-layout` | design and hardware |
| Review, test strategy, simulation tier, hardware acceptance | `quality-and-testing` | build through system |
| Code pattern, non-blocking schedule, RTOS task, control deadline | `runtime-and-control` | build and system |
| Wireless telemetry, packet freshness, OTA, rollback, recovery | `connectivity-and-deployment` | system and deployment |
| Battery chemistry, runtime budget, regulator, field brownout | `power-and-battery-systems` | design and hardware |
| Sensor chain: bridge/RTD/thermocouple, gain, excitation, offset budget | `analog-front-end-design` | design and hardware |
| Buck/boost/LDO topology, ripple, inrush, ORing, dissipation | `power-rail-design` | design and hardware |
| Edge rate, termination, crosstalk, return path, decoupling | `signal-integrity-review` | design |
| Filter corner, clamp choice, pre-scan plan, EMC test prep | `emc-precompliance` | design and system |
| First-article bring-up, test points, ICT/EOL, programming jig | `board-bringup-and-production-test` | hardware and system |
| Hazard analysis, safe state, watchdog chain, FMEA/FTA, integrity claim | `safety-hazard-analysis` | design and system |
| Signing, secure boot, key storage, anti-rollback, provisioning | `secure-update-and-keys` | system and deployment |
| CAN/CAN-FD, Modbus RTU/TCP, RS-485, 4–20 mA, register map | `industrial-fieldbus` | build and hardware |
| systemd unit, libgpiod, watchdog, read-only rootfs, SBC image | `linux-sbc-runtime` | system and deployment |
| Runtime log, compiler/upload error, heap/stack/jitter, deadlock | `runtime-and-error-diagnostics` | build and system |
| I2C/SPI/UART/CAN/USB transaction, circuit-level fault | `interface-and-bus-debugging` | hardware |
| Panic decode, fault register, boot loop, flash recovery, SWD/JTAG | `fault-and-boot-recovery` | hardware |
| BOM, sourcing list, mechanical envelope, enclosure, cutouts | `bom-and-enclosure` | design |
| Warm-up, calibration, filtering, aliasing, reference measurement | `sensing-and-measurement` | hardware and system |
| README, diagram, handoff documentation | `documentation-and-diagrams` | maintenance |
| Arduino CLI core, FQBN, library, upload command | `arduino-cli-skill` | build and upload |
| Zephyr, STM32Cube, Pico SDK, MicroPython toolchain | `zephyr-development`, `stm32-development`, `pico-sdk-development`, `micropython-development` | build |

## Not this skill

- Not a calculator: every number comes from the owning skill's script.
- Does not review code (`quality-and-testing`), design a rail
  (`power-rail-design`), or decode a panic (`fault-and-boot-recovery`).
- Does not promote evidence. A router artifact is a plan, never a proof.

Boundary for each 3.0 domain: this router routes the request and keeps the
ledger; the owning skill makes the technical decision.

| Domain | Not this skill — the boundary |
|---|---|
| `analog-front-end-design` | not calibration or filter selection (`sensing-and-measurement`), not regulator design (`power-rail-design`) |
| `power-rail-design` | not battery chemistry, runtime, or field triage (`power-and-battery-systems`), not EMC filtering (`emc-precompliance`) |
| `signal-integrity-review` | not EMC test planning (`emc-precompliance`), not analog accuracy (`analog-front-end-design`) |
| `emc-precompliance` | not a certification, not signal integrity per net (`signal-integrity-review`), not functional safety (`safety-hazard-analysis`) |
| `board-bringup-and-production-test` | not feature test strategy (`quality-and-testing`), not provisioning keys (`secure-update-and-keys`) |
| `safety-hazard-analysis` | not security integrity (`secure-update-and-keys`), not a SIL/PL certificate |
| `secure-update-and-keys` | not OTA transport or slots (`connectivity-and-deployment`), not recovery of a bricked unit (`fault-and-boot-recovery`) |
| `industrial-fieldbus` | not bus fault diagnosis (`interface-and-bus-debugging`), not bus protection (`emc-precompliance`) |
| `linux-sbc-runtime` | not MCU memory or log diagnosis (`runtime-and-error-diagnostics`), not a real-time guarantee |

## Combined workflows

Skills **can be used together**. One owner per decision; pass its artifact on.
For a combined request the default combined order is

Default combined order: `embedded-project-router` ->
`hardware-selection-and-layout` -> `sensing-and-measurement` ->
`runtime-and-control` -> `runtime-and-error-diagnostics` ->
`quality-and-testing`. The serial log owner is `runtime-and-error-diagnostics`;
it holds the structured runtime evidence route, so no second serial skill exists.

Start with the loop reference when the work spans sessions or physical gates,
then keep its next-todo and evidence ledger open through the later stages.

- **Battery-powered Wi-Fi sensor**: intake -> datasheet -> power ->
  `power-rail-design` -> project build -> code -> OTA security ->
  `secure-update-and-keys` -> maintenance README.
- **Uno R4 upload incident**: board profile -> CLI discovery -> runtime
  diagnostics -> interface and power checks -> `fault-and-boot-recovery` ->
  upload proof -> runtime proof. See `../../docs/board-support/uno-r4-family.md`.
- **Industrial controller**: board intake -> rail and analog design ->
  `industrial-fieldbus` -> `safety-hazard-analysis` -> bring-up and EOL test.
- **Product prototype going to production**: design review -> SI/EMC review ->
  `board-bringup-and-production-test` -> `secure-update-and-keys` ->
  `linux-sbc-runtime` when an SBC carries the product.

A table row is not proof that a skill ran. Report which skills were used, which
artifacts they produced, and which evidence stages remain unverified.

## Executable feasibility packet

Turn intake into a checkable artifact before buying parts. Shape:
`assets/example-project.json`; schema and subcommands:
`../../docs/maker-project-schema.md`.

```bash
python3 scripts/feasibility_check.py project.json
python3 scripts/maker_tools.py --help
```

`feasibility_check.py` checks board identity, logic voltage, current budget,
battery runtime, duplicate pins, classic ESP32 flash/input-only/strapping/ADC2
rules, interface support, OTA/network consistency, and enclosure clearance. It
prints a risk table, open questions, a buy list, and three next experiments.
`maker_tools.py` adds wiring export, soak audit, claim audit, and hardware
candidate selection. A blocker means stop; a question means do not guess.

## Durable loop

Keep `.arduino/` (or a user-chosen evidence directory) with `goal.md`,
`next-todo.md`, `board-profile.md`, `evidence/{build,upload,hardware,system,deployment}/`,
`experiment-log.jsonl`, and `resume-token.md`. One causal change per iteration.
The ledger is append-only and records hypothesis, command, result, gate,
decision, revert evidence, lesson, and next candidate.
`scripts/validate_loop.py` checks the state and ledger against the contract.
Keep secrets and unredacted personal data out of these files.

## Physical gate

If the next action requires wiring, soldering, flashing, powering, measuring, or
a photo, stop and ask one specific question naming the board/revision, action,
power state, and evidence path, phrased as `Expected: <observable result>`. Accept a measurement, log,
photo, or `blocked: <reason>`. An unverified yes is not evidence, and neither is
a heartbeat, a compile log, or a plan.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
