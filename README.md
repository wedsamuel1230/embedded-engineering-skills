# embedded-engineering-skills

![Status](https://img.shields.io/badge/version-1.9.0-blue)
![Skills](https://img.shields.io/badge/skills-31%20packages%20on%20main-brightgreen)
![Boards](https://img.shields.io/badge/board%20profiles-13-blue)
![Parts](https://img.shields.io/badge/curated%20parts-16-green)
![License](https://img.shields.io/badge/license-MIT-green)

> Pain-first embedded engineering skills for Arduino, ESP32, Pico, Linux SBCs,
> and the parts around them. Each skill names what it proves, what it cannot
> prove, and the next physical measurement.

## Start with the pain

| What you are seeing | Load these skills | What they give you |
|---|---|---|
| Upload fails, port missing, or board not recognized | `arduino-cli-skill`, `error-message-explainer`, `board-support` | Port, boot mode, cable, core, and exact-board checks before changing code |
| Uploads but nothing happens | `hardware-tdd`, `arduino-serial-monitor`, `fault-forensics` | Expected serial output, reset reason, wiring, and the first measurement |
| Works on USB, fails on battery or a real supply | `field-power-and-connectivity-triager`, `battery-selector`, `power-budget-calculator` | Supply-path triage, sleep-current floor, regulator and battery sizing, USB-C PD checks |
| Device dies after hours or days, resets, or panics | `fault-forensics`, `hardware-tdd`, `embedded-project-loop` | Reset reason, panic decode, coredump, heap floor, brownout, watchdog, soak audit |
| I2C sensor or OLED is not detected | `i2c-bringup-diagnostician`, `wiring-safety-check`, `board-support` | Pull-ups, voltage, address, bus recovery, exact-board pin risks |
| AI wrote 500 lines and it does not work | `hardware-tdd`, `code-review-facilitator`, `arduino-workflow-router` | Compile/simulation/hardware claim audit, blocking and memory review, next bounded test |
| Choose an MCU, board, SBC, module, or part | `board-selection`, `board-support`, `references/parts/` | Exact-board profiles, source-backed parts, target-type filtering, explicit gaps |
| Wiring, pin map, or enclosure | `pin-assignment`, `wiring-safety-check`, `enclosure-designer` | Pin conflict checks, Mermaid netlist, BOM, OpenSCAD case and cutouts |
| OTA or remote update | `ota-deployment-guardian`, `field-power-and-connectivity-triager` | OTA-safe sketch, rollback, network-port recovery, self-hosted release scaffold |
| Battery runtime is wrong | `power-budget-calculator`, `battery-selector` | Duty-cycle math, converter efficiency, regulator Iq, chemistry and charging limits |
| Sensor readings drift or are not trustworthy | `sensor-calibration-workbench`, `sensor-signal-filtering` | Warm-up, reference measurement, coefficient storage, filter and ADC checks |
| Plan before buying parts | `arduino-workflow-router`, `bom-generator`, `power-budget-calculator` | Feasibility packet, pin/power/mechanical risks, buy list, first three experiments |

## How the system helps

```mermaid
flowchart LR
  pain["Your symptom"] --> router["arduino-workflow-router"]
  router --> loop["embedded-project-loop<br/>goal + evidence + gate"]
  router --> specialist["Specialist skill<br/>board, power, wiring, fault, OTA"]
  specialist --> tools["maker_tools.py<br/>feasibility, wiring, soak, claim audit"]
  tools --> evidence["Evidence stage<br/>build / simulation / hardware / system"]
  evidence --> gate["Physical gate<br/>measure, log, photo, or blocked"]
```

- The **router** picks the smallest specialist set.
- **embedded-project-loop** owns the durable goal, next action, rollback, and
  physical gate when work spans sessions or hardware.
- **board-support** resolves an exact board before pin or voltage advice.
- **maker_tools.py** turns a project JSON into a feasibility packet, wiring
  export, soak audit, enclosure, OTA scaffold, claim ledger, or hardware
  candidate list.
- Every skill separates **build, simulation, upload, hardware, system, and
  deployment** proof. A compile is not a run; a simulator is not a board.

## Install

### Agent Skills CLI (recommended)

```bash
npx skills add wedsamuel1230/embedded-engineering-skills
```

### Plugin hosts

| Host | Command | Adapter |
|---|---|---|
| Codex | `codex plugin marketplace add /path/to/repo` then `codex plugin add arduino-skills@arduino-skills` | `.codex-plugin/` |
| Claude Code | `claude --plugin-dir /path/to/repo` | `.claude-plugin/` |
| Cursor | Open/install the repository as a plugin | `.cursor-plugin/` |

### Full checkout

`skills/` is the only skill-content source, but the package also needs
`references/boards/`, `references/parts/`, `docs/`, and `scripts/` beside it.
Do not copy only `skills/*` into an agent directory: the shared board index,
parts catalog, contract, and wrappers will be missing.

```bash
git clone https://github.com/wedsamuel1230/embedded-engineering-skills.git
cd embedded-engineering-skills
python3 scripts/validate_agent_skills.py
```

See [docs/plugin-distribution.md](docs/plugin-distribution.md) for the full
package-context rules.

## What is covered

| Layer | Covered today | Not covered |
|---|---|---|
| Board profiles | Uno R3/R4, Mega 2560, Nano Every, Nano ESP32, classic ESP32, ESP32-S3, ESP32-C3, ESP32-C6, Pico/Pico W, Pico 2, Raspberry Pi 5, UNO Q | STM32, ESP8266, Teensy, RP2350 bare chips, custom silicon |
| Parts catalog | Sensors, ADCs, LDOs, buck-boost, chargers, level shifters, motor drivers, wireless modules, SBCs | Prices, stock, distributor links, mechanical CAD |
| Code generators | Uno, ESP32, RP2040 templates | Vendor SDK projects, Zephyr, ESP-IDF component trees |
| Simulation | One Wokwi ESP32 Tier 3 fixture | Uno/Pico simulation, Renode/QEMU, HIL |
| Evidence | Static contract, multi-board compile matrix, T3 fixture, behavioral harness | Authenticated behavioral run, field data, EMC/thermal |

Do not infer support for an unlisted board or framework from a similar name.
Add a source-backed profile or part first.

## Verification status

- 31 skills pass structural, contract, plugin, and board-reference validation.
- 13 board profiles and 16 curated parts, each with a source record.
- The forward-contract suite passes 20/20 cases; it checks repository
  instructions and fixtures, not model behavior.
- The Wokwi Tier 3 fixture exists; run it locally and record the artifact.
- The compile matrix covers UNO, classic ESP32, and ESP32-C6 snippets, projects, and OTA.
- 12/12 behavioral cases passed in a batched `omp` run; timeouts count as
  failures. See `evals/behavioral-results.json` for per-case checks.
- Generated UNO robot, ESP32 IoT, UNO I2C, and ESP32 OTA sketches compile.

These are separate gates. A green build is not a hardware claim.

## Maker tools

```bash
python3 skills/arduino-workflow-router/scripts/feasibility_check.py project.json
python3 skills/pin-assignment/scripts/plan_wiring.py project.json --format mermaid
python3 skills/fault-forensics/scripts/soak_report.py serial.log --min-heap 60000
python3 skills/ota-deployment-guardian/scripts/scaffold_ota.py --output build/ota --owner OWNER --repo REPO
python3 skills/enclosure-designer/scripts/enclosure_from_project.py project.json --output build/case
python3 skills/hardware-tdd/scripts/claim_audit.py claims.json
python3 skills/board-selection/scripts/select_hardware.py requirements.json
```

Schema: [docs/maker-project-schema.md](docs/maker-project-schema.md).
Parts: [references/parts/README.md](references/parts/README.md).

## Evidence model

1. **Build proof** - source and dependencies compile for the exact target.
2. **Simulation proof** - firmware runs on a named simulator model; record what
   the model does not represent.
3. **Upload proof** - the intended device accepts the image and the image
   identity is recorded.
4. **Hardware proof** - measured voltage, current, timing, pins, or bus traffic.
5. **System proof** - integrated behavior under representative load, network,
   timing, and failure conditions.
6. **Deployment proof** - update, rollback, recovery, observability, and
   maintenance work in the field.

Compilation never substitutes for simulation, hardware, or system proof.
Simulation never substitutes for a measurement. A photo is not a rail
measurement. See [docs/arduino-skill-contract.md](docs/arduino-skill-contract.md).

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -q
python3 scripts/validate_agent_skills.py
python3 scripts/validate_arduino_skill_contract.py
python3 scripts/validate_arduino_plugin.py
python3 scripts/validate_board_references.py
python3 scripts/validate_parts.py
python3 scripts/run_arduino_evals.py
python3 scripts/run_simulation_evals.py --check
python3 scripts/run_compile_matrix.py
python3 scripts/run_behavioral_evals.py --command 'omp -p --no-session --no-tools --tools=read,grep,glob --no-lsp --cwd . {prompt}'
```

See [DEVELOPMENT.md](DEVELOPMENT.md) for the workspace layout and
[CONTRIBUTING.md](CONTRIBUTING.md) for the skill contract.

## License

MIT. See [LICENSE](LICENSE).
