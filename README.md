# Embedded Engineering Skills

![Embedded Engineering Skills logo](assets/embedded-engineering-logo.png)

`embedded-engineering-skills` — 27 agent skills for firmware and hardware work.
Executable support is scoped to recorded framework, target and host fixtures.

![Status](https://img.shields.io/badge/version-3.3.0-blue)
![Skills](https://img.shields.io/badge/skills-27%20domains-brightgreen)
![Platform](https://img.shields.io/badge/platform-Arduino%20%7C%20embedded-blue)

![License](https://img.shields.io/badge/license-MIT-green)
[![GitHub stars](https://img.shields.io/github/stars/wedsamuel1230/embedded-engineering-skills?style=social)](https://github.com/wedsamuel1230/embedded-engineering-skills/stargazers)

> 27 skills for the whole of embedded engineering: firmware, analog front end,
> power rails, signal integrity, EMC prep, fieldbus, functional safety, secure
> updates, production test, and embedded Linux — with explicit evidence for
> every claim.
>
> 3.0 consolidation: 43 narrow entries became 18 owned domains, plus 9 new
> domains the 2.x set never covered.

**Built for embedded engineers shipping boards** — every number ships with the
formula that produced it, and every claim ships with the point where it stops
being true.

## 30-second demo

No install, no toolchain, no API key — stdlib Python only:

```bash
git clone --depth 1 https://github.com/wedsamuel1230/embedded-engineering-skills
cd embedded-engineering-skills
python3 skills/power-rail-design/scripts/rail_calculator.py --example buck
```

![Terminal output of the rail calculator example](assets/quickstart-terminal.png)

`--example` prints the numbers **and** the formulas behind them, then states what
the model does not cover (saturation, loop stability, thermal, inrush). The same
pattern runs across the 27 domains — analog error budget, fieldbus lint, test
plan, secure-update matrix, sensor calibration.

## Start with the pain

| What you are seeing | Load these skills | What they give you |
|---|---|---|
| Upload fails, port missing, or board not recognized | `arduino-cli-skill`, `runtime-and-error-diagnostics` | Port, boot mode, cable, core, FQBN, and the exact error class before changing code |
| Uploads but nothing happens | `quality-and-testing`, `runtime-and-error-diagnostics`, `fault-and-boot-recovery` | Expected serial output, reset reason, wiring, and the first measurement |
| Works on USB, fails on battery or a real supply | `power-and-battery-systems`, `power-rail-design` | Supply-path triage, sleep-current floor, headroom, dissipation, USB-C PD checks |
| Device dies after hours or days, resets, or panics | `fault-and-boot-recovery`, `quality-and-testing`, `embedded-project-router` | Reset reason, panic decode, coredump, heap floor, brownout, watchdog, soak audit |
| I2C sensor or OLED is not detected | `interface-and-bus-debugging`, `hardware-selection-and-layout` | Pull-ups, voltage, address, bus recovery, exact-board pin risks |
| AI wrote 500 lines and it does not work | `quality-and-testing`, `runtime-and-error-diagnostics`, `embedded-project-router` | Claim audit, review rubric, bounded next test, evidence ledger |
| Choose an MCU, board, SBC, module, or part | `hardware-selection-and-layout`, `references/parts/` | Exact-board profiles, source-backed parts, explicit gaps |
| Wiring, pin map, or enclosure | `hardware-selection-and-layout`, `bom-and-enclosure` | Pin conflict checks, level shifting, BOM, OpenSCAD case and cutouts |
| OTA or remote update | `connectivity-and-deployment`, `secure-update-and-keys` | OTA-safe sketch, rollback, port recovery, signing and anti-rollback |
| Battery runtime is wrong | `power-and-battery-systems` | Duty-cycle math, converter efficiency, quiescent current, chemistry limits |
| Sensor readings drift or are not trustworthy | `sensing-and-measurement`, `analog-front-end-design` | Warm-up, calibration, coefficients, filters, gain/excitation/offset budget |
| Plan before buying parts | `embedded-project-router`, `bom-and-enclosure`, `power-and-battery-systems` | Feasibility packet, pin/power/mechanical risks, buy list, first experiments |
| Board must go from prototype to production | `board-bringup-and-production-test`, `quality-and-testing` | Test points, ICT/EOL, programming jig, serialization, pass criteria |
| Product must pass EMC or survive ESD | `emc-precompliance`, `signal-integrity-review` | Filter corners, clamps, pre-scan plan, termination and return paths |
| Motor, valve, or heater can hurt someone | `safety-hazard-analysis`, `runtime-and-control` | Safe state, watchdog chain, FMEA ranking, honest integrity claims |
| Device talks Modbus, CAN, or 4–20 mA | `industrial-fieldbus`, `interface-and-bus-debugging` | Register map and DBC lint, termination, biasing, loop compliance |

### How the system helps

```mermaid
flowchart LR
  pain["Your symptom"] --> router["embedded-project-router<br/>route + evidence ledger"]
  router --> design["design<br/>analog · rail · SI · EMC · fieldbus"]
  router --> runtime["runtime<br/>control · connectivity"]
  router --> test["verify<br/>quality · bring-up · safety"]
  design --> evidence["evidence stage<br/>build / simulation / upload / hardware / system / deployment"]
  runtime --> evidence
  test --> evidence
  evidence --> gate["physical gate<br/>measure, log, photo, or blocked"]
```

The router picks the smallest specialist set and owns the durable goal.
Design skills produce numbers with a formula and a boundary; test skills decide
whether a claim is allowed. Every skill separates build, simulation, upload,
hardware, system, and deployment proof — and says `unverified` when a stage was
not run.

## 3.0 domain map

| Domain | Answers | Deterministic artifact |
|---|---|---|
| `analog-front-end-design` | bridge/RTD/thermocouple chains, op-amp topology, PGA, excitation, CMRR, offset and drift | `error_budget.py` — input-referred RSS budget, dominant term |
| `power-rail-design` | buck/boost/LDO choice, headroom, ripple, inductor, inrush, ORing, dissipation | `rail_calculator.py` — headroom, junction rise, ripple, inrush energy |
| `signal-integrity-review` | edge rate, critical length, termination, crosstalk, return path, decoupling | `critical_length.py` — critical length, termination style, coupling |
| `emc-precompliance` | emissions and immunity plan, filter corner, clamp choice, pre-scan | `prescan_plan.py` — per-port plan, filter start point, checklist |
| `board-bringup-and-production-test` | first article, test points, ICT/EOL, programming jig, serialization | `test_plan.py` — bring-up and EOL plan with pass criteria |
| `safety-hazard-analysis` | safe state, watchdog chain, FMEA/FTA, integrity honesty | `hazard_table.py` — RPN ranking, missing controls, claim check |
| `secure-update-and-keys` | signing, secure boot, key custody, anti-rollback, provisioning | `update_matrix.py` — control matrix, key-storage verdict, checklist |
| `industrial-fieldbus` | CAN/CAN-FD, Modbus RTU/TCP, RS-485, 4–20 mA, register maps | `fieldbus_lint.py` — map/DBC lint, unit load and length budget |
| `linux-sbc-runtime` | systemd, libgpiod, watchdog, read-only rootfs, SD wear, image update | `unit_lint.py` — unit and runtime-profile findings |

Every artifact prints the formula or rule it used and a boundary. Where the
inputs decide a threshold (`rail_calculator.py`, `critical_length.py`,
`fieldbus_lint.py`), the boundary is computed: each check returns `pass` /
`fail` / `not_evaluable`, and a missing limit is never a pass. A procedural
boundary stays `not_evaluable` with its claims in `not_modelled`, not in a
verified denominator. `rail_calculator.py` also records `input_sha256`, the
`canonicalization` id and `boundary_version`; its `units` map gates the numeric
checks (`UNIT_UNKNOWN` when missing, `UNIT_MISMATCH` when wrong) and
`limit_meta` carries `as_of` / `fetched_at` into each check. Every check emits
`method`, `range`, `sample_point` and `criterion_version`, and `--strict` exits
1 on `fail`. The output is a design estimate, never a measurement.

## Skill inventory (27)

| Category | Skills |
|---|---|
| Routing, build, docs | `embedded-project-router`, `build-and-project-workflow`, `documentation-and-diagrams` |
| Hardware, analog, power design | `hardware-selection-and-layout`, `analog-front-end-design`, `power-rail-design`, `signal-integrity-review`, `emc-precompliance`, `industrial-fieldbus` |
| Power, safety, update trust | `power-and-battery-systems`, `safety-hazard-analysis`, `secure-update-and-keys` |
| Runtime, connectivity, testing | `runtime-and-control`, `connectivity-and-deployment`, `quality-and-testing`, `board-bringup-and-production-test` |
| Diagnostics and recovery | `runtime-and-error-diagnostics`, `interface-and-bus-debugging`, `fault-and-boot-recovery`, `linux-sbc-runtime` |
| Sensing, BOM, enclosure | `sensing-and-measurement`, `bom-and-enclosure` |
| Platforms | `arduino-cli-skill`, `zephyr-development`, `stm32-development`, `pico-sdk-development`, `micropython-development` |

The browsable index is [catalog/README.md](catalog/README.md). Skill
entrypoints stay flat at `skills/<name>/SKILL.md` for portable discovery.

### What 3.0 consolidated

| 3.0 skill | Absorbed 2.x entries |
|---|---|
| `embedded-project-router` | arduino-workflow-router, embedded-project-loop |
| `build-and-project-workflow` | embedded-build-workflow, arduino-project-builder, library-selection |
| `quality-and-testing` | code-review-facilitator, hardware-tdd |
| `runtime-and-control` | arduino-code-generator, non-blocking-patterns, freertos-patterns, realtime-control-design |
| `connectivity-and-deployment` | wireless-telemetry, ota-deployment-guardian |
| `power-and-battery-systems` | battery-selector, power-budget-calculator, field-power-and-connectivity-triager |
| `hardware-selection-and-layout` | board-selection, board-support, pin-assignment, wiring-safety-check, datasheet-interpreter |
| `bom-and-enclosure` | bom-generator, enclosure-designer |
| `sensing-and-measurement` | sensor-calibration-workbench, sensor-signal-filtering |
| `runtime-and-error-diagnostics` | arduino-serial-monitor, error-message-explainer, memory-timing-debugging, memory-budgeting |
| `interface-and-bus-debugging` | i2c-bringup-diagnostician, bus-debugging, usb-debugging, circuit-debugger |
| `fault-and-boot-recovery` | fault-forensics, boot-flash-recovery, probe-debugging |
| `documentation-and-diagrams` | readme-generator, mermaid-diagram-generator |

The five platform skills stayed separate: pinned toolchains with independent
fixtures. Rationale: [research record](docs/research/3.0-embedded-engineering-expansion-2026-12-07.md).

## Install

```bash
# Agent Skills CLI
npx skills add wedsamuel1230/embedded-engineering-skills

# Codex
codex plugin marketplace add /path/to/embedded-engineering-skills
codex plugin add embedded-engineering-skills@embedded-engineering-skills

# Claude Code
claude --plugin-dir /path/to/embedded-engineering-skills
```

Cursor and other hosts load the same `skills/` tree as a plugin directory.

## Quick start

```bash
# Route a combined request and open the durable loop
python3 skills/embedded-project-router/scripts/feasibility_check.py project.json

# Board identity, never fuzzy
python3 scripts/resolve_board_profile.py --query "ESP32-C5 DevKitC" --purpose pin --identity devkit_revision=v1.2

# Design numbers
python3 skills/analog-front-end-design/scripts/error_budget.py --example
python3 skills/power-rail-design/scripts/rail_calculator.py --example buck
python3 skills/signal-integrity-review/scripts/critical_length.py --rise-ns 2 --length-mm 100

# Production and trust
python3 skills/board-bringup-and-production-test/scripts/test_plan.py --example
python3 skills/secure-update-and-keys/scripts/update_matrix.py --example --strict
python3 skills/industrial-fieldbus/scripts/fieldbus_lint.py --mode rs485 --nodes 12 --length-m 300 --baud 19200

# Generate and scaffold
uv run --no-project skills/runtime-and-control/scripts/generate_snippet.py --list
uv run --no-project skills/build-and-project-workflow/scripts/scaffold_project.py --type iot --board esp32c3 --name Node
```

## Coverage and evidence

| Layer | Covered today | Status |
|---|---|---|
| Skills | 27 | Structure, contract link, triggers, and ≤500-line limit validated |
| Board profiles | 17 | Source-backed, index + ledger validated, `physical_status: unverified` |
| Parts catalog | 26 | Two primary sources, manufacturer host, part-number provenance validated |
| Parts buy list | 15 targets | Dated list with the evidence stage each unlocks |
| Forward-contract evals | 29 cases | All passing locally |
| Compile matrix | 11 targets | Requires `arduino-cli` and PlatformIO on the host |
| Simulation | Wokwi ESP32 Tier 3 fixture | Recorded Tier 3 pass, model limits stated |

Board coverage includes Uno R3/R4, Mega 2560, Nano Every, Nano ESP32, classic
ESP32, C3, C5, C6, H2, S3, P4X EV, Pico/Pico W, Pico 2, Raspberry Pi 5, CM5,
and UNO Q. See [references/boards/README.md](references/boards/README.md).

## Platform support

Sourced procedures, pre-generated artifacts, and executed fixtures are separate
claims. Arduino ESP32-S3 N16R8, native ESP-IDF, Zephyr 4.3, STM32Cube F4, Pico
SDK 2.2, and MicroPython have dedicated fixtures; every other row is
reference-only until a build or measurement exists. Exact scope:
[docs/platform-support.md](docs/platform-support.md).

## Documentation

- [Shared skill contract](docs/arduino-skill-contract.md) — output sections, evidence stages, pin convention, physical gate
- [Maker project schema](docs/maker-project-schema.md) — input shape for feasibility, BOM, enclosure, claim audit
- [Board profiles](references/boards/README.md) — index, ledger, AI reference schema
- [Parts catalog](references/parts/README.md) — source rules and entries
- [3.0 research record](docs/research/3.0-embedded-engineering-expansion-2026-12-07.md)
- [3.0 target buy list](docs/research/3.0-target-buy-list-2026-12-07.md)
- [CHANGELOG](CHANGELOG.md)

## License

MIT. See [LICENSE](LICENSE).

If this saved you a debug session, star the repo so the next engineer finds it.
