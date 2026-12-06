<!-- Absorbed from the 2.1.0 `arduino-workflow-router` skill during the 3.0 consolidation. Detail reference; the owning skill is `embedded-project-router`. -->

# Embedded Workflow Router

Use this skill as the concise entrypoint for complete or cross-discipline
embedded work. For a focused task with a confirmed board and one stage, load the
specialist skill directly.

## Recommended lifecycle entry

For any physical or multi-session request, open
[the loop engine](loop-engine.md) first. It establishes the goal, one next
action, evidence boundary, rollback path, and user-owned physical gate. Then
return to `../SKILL.md` for board and toolchain routing.

## Load First

1. Read `../../docs/arduino-skill-contract.md`.
2. If the work spans sessions or physical actions, open
   [the loop engine](loop-engine.md) and create its goal/next-todo state before
   implementation; keep it open until the evidence gate is satisfied.
3. Fill `../../docs/board-support/board-profile-template.md` or state why it is
   unnecessary.
4. When a named board or board family must be resolved, load
   `../hardware-selection-and-layout/SKILL.md` and its indexed profile before selecting pins.
5. Read `references/board-intake.md` for board and hardware checks.
6. Read `references/toolchain-selection.md` for IDE, CLI, PlatformIO, or vendor
   version and library compatibility.
7. Select specialist skills from the routing table in `../SKILL.md`.
8. Read `references/failure-recovery.md` before upload, boot, power, or firmware
   recovery actions; read `references/connected-device-security.md` for any
   networked or updateable device.

This is the load-first order. Load on demand: references are loaded only when
their trigger applies, so the router stays under 500 lines and detailed
variants remain progressive disclosure.

## Executable feasibility packet

For a complete project, turn the intake into a checkable artifact before
buying parts. Use `assets/example-project.json` as the shape.

```bash
python3 scripts/feasibility_check.py project.json
```

The tool checks board identity, logic voltage, current budget, battery runtime,
duplicate pins, classic ESP32 flash/input-only/strapping/ADC2 rules, interface
support, OTA/network consistency, and enclosure clearance. It prints a risk
table, open questions, a buy list, and three next experiments. A blocker means
stop and fix the plan; a question means do not guess.

Schema and all subcommands: `../../docs/maker-project-schema.md`.

## Trigger precedence

- For combined, underspecified, or cross-discipline requests, this router owns
  the first route. Load it before any overlapping specialist, including
  `build-and-project-workflow` or `hardware-selection-and-layout`.
- For physical or multi-session requests, open [the loop engine](loop-engine.md)
  before the specialist route, then return to `../SKILL.md` for it.
- For a single-stage request with a confirmed board and toolchain, load the
  narrowest specialist directly.
- For a named-board reference or capability lookup,
  `hardware-selection-and-layout` owns the exact identity and source-backed
  profile; the same skill owns choosing or replacing a board from requirements,
  so keep the two jobs distinct in the answer.
- A board-choice request without implementation, wiring, or lifecycle work may
  start at `hardware-selection-and-layout`; once another discipline appears,
  return to this router and preserve the combined-workflow order.
- Do not load two serial-debugging skills: `runtime-and-error-diagnostics` owns
  structured runtime evidence.

## Intake Gate

Do not invent a pin, voltage, current limit, memory size, peripheral, protocol,
library version, or upload command. Ask for the missing value or proceed with a
clearly labeled assumption and a verification step. Record the exact board,
framework, toolchain, host, dependency versions, and desired proof stage.

## Routing Table

The live routing table is the one in [`../SKILL.md`](../SKILL.md); it covers all
27 skills and the 3.0 domain boundaries. This file intentionally does not
duplicate it: two tables drifted apart in 2.x, and one owner per decision is the
rule. Use the SKILL.md table and report which skills actually ran.

## Combined Workflows

Toolchain precedence: when a repository selects PlatformIO or a native SDK,
`build-and-project-workflow` owns build intake. Do not route native `app_main`,
Zephyr, Pico SDK or Rust projects to Arduino CLI by default. See the
[support matrix](../../docs/platform-support.md) before claiming a framework,
target or host is validated. Consult the active
[BottleSumo lessons](../../docs/research/2026-10-15-bottlesumo-lessons.md) for mixed
builds, separate flash/PSRAM settings, wireless evidence, OTA and bench control.

Skills **can be used together**. Keep one owner for each decision and pass its
artifacts to the next skill. For a combined request, use this concise default
order:

`loop (if long-running) -> board selection/intake -> wiring safety ->
library/memory -> project/code/timing -> toolchain build/upload -> serial and
hardware tests -> system/calibration -> deployment/security/maintenance`

Default combined order: `embedded-project-router` ->
`hardware-selection-and-layout` -> `sensing-and-measurement` ->
`runtime-and-control` -> `runtime-and-error-diagnostics` ->
`quality-and-testing`. Open [the loop engine](loop-engine.md) when the work spans
sessions or physical gates, then keep its next-todo and evidence ledger open
through the later stages.

A pin or electrical answer always starts from the resolved profile inside
`hardware-selection-and-layout`; a supplied board identity skips only the
board-choice step, never the profile resolution.

- **Battery-powered Wi-Fi sensor**: board intake -> datasheet -> power ->
  project builder -> code generator -> toolchain -> serial/calibration -> OTA
  security -> maintenance README.
- **Uno R4 WiFi upload incident**: board-family reference -> IDE/CLI discovery
  -> serial and error diagnosis -> USB/power checks -> boot recovery -> upload
  proof -> runtime/system proof. See `../../docs/board-support/uno-r4-family.md`.
- **Robot controller**: board intake -> project builder -> power/BOM -> circuit
  and code -> serial/system tests -> enclosure -> signed update and rollback.
- **Multi-board sensor library**: board profiles -> datasheets/protocol bringup
  -> code generator -> IDE/CLI/PlatformIO branches -> per-board build proof and
  documented unsupported behavior.
- **Four-button ESP32 controller**: board selection -> pin assignment -> wiring
  safety -> non-blocking debounce -> code generator -> build proof -> hardware
  gate -> serial/system evidence.

Do not treat a table row as proof that a skill was run. Report which skills were
actually used, which artifacts they produced, and which evidence stages remain
unverified.

## Output Contract

Use `../../docs/arduino-skill-contract.md`: state assumptions, required tools and
versions, implementation steps, tests/evidence by proof stage, known
limitations, and recovery/security notes.
