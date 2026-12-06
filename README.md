# Embedded Engineering Skills

![Embedded Engineering Skills logo](assets/embedded-engineering-logo.png)

Package/repository ID: `embedded-engineering-skills`. Executable support is
scoped to recorded framework, target and host fixtures.

![Status](https://img.shields.io/badge/version-2.1.0-blue)
![Skills](https://img.shields.io/badge/skills-43%20packages-brightgreen)
![Platform](https://img.shields.io/badge/platform-Arduino%20%7C%20embedded-blue)

![License](https://img.shields.io/badge/license-MIT-green)

> Professional Arduino/embedded systems skills and maker tools for development, education, and prototyping.  
> v2.1.0 release candidate: explicit multi-framework routing,
> board-aware Arduino skills with plugin packaging,
> physical-world evidence gates, and composable lifecycle workflows for OTA deployment, calibration,
> field-power triage, and I2C bring-up.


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

### How the system helps

```mermaid
flowchart LR
  pain["Your symptom"] --> router["arduino-workflow-router"]
  router --> loop["embedded-project-loop<br/>goal + evidence + gate"]
  router --> specialist["Specialist skill<br/>board, power, wiring, fault, OTA"]
  specialist --> tools["maker_tools.py<br/>feasibility, wiring, soak, claim audit"]
  tools --> evidence["Evidence stage<br/>build / simulation / hardware / system"]
  evidence --> gate["Physical gate<br/>measure, log, photo, or blocked"]
```

The router picks the smallest specialist set. `embedded-project-loop` owns the
durable goal and physical gate. `maker_tools.py` turns project JSON into a
feasibility packet, wiring export, soak audit, enclosure, OTA scaffold, claim
ledger, or hardware candidate list. Every skill separates build, simulation,
upload, hardware, system, and deployment proof.

## Table of Contents

- [Embedded Engineering Skills](#embedded-engineering-skills)
  - [📋 Table of Contents](#-table-of-contents)
  - [🔍 Overview](#-overview)
  - [🤖 How Skills Work](#-how-skills-work)
  - [📦 Installation](#-installation)
    - [Quick Install (Recommended and Easiest)](#quick-install-recommended-and-easiest)
    - [Manual Setup](#manual-setup)
  - [🚀 Quick Start](#-quick-start)
    - [Generate Code Snippets](#generate-code-snippets)
    - [Scaffold Complete Projects](#scaffold-complete-projects)
  - [🔧 Arduino Core Skills](#-arduino-core-skills)
    - [Pattern Relationships](#pattern-relationships)
  - [🛠️ Maker Tools](#️-maker-tools)
    - [Tool Scripts](#tool-scripts)
  - [🏗️ Project Builders](#️-project-builders)
    - [Code Generator Workflow](#code-generator-workflow)
    - [Project Builder Workflow](#project-builder-workflow)
  - [📱 Platform Support](#-platform-support)
    - [Board-Specific Optimization](#board-specific-optimization)
  - [🏛️ Architecture](#️-architecture)
    - [Directory Structure](#directory-structure)
    - [Release And Tags](#release-and-tags)
    - [Design Principles](#design-principles)
  - [🤝 Contributing](#-contributing)
    - [Quick Submission Checklist](#quick-submission-checklist)
  - [📖 Documentation](#-documentation)
  - [📄 License](#-license)
  - [📋 Changelog](#-changelog)

---

## 🔍 Overview

This collection provides focused engineering workflows for existing embedded projects:

- **Arduino Core Skills** - Hardware patterns, timing, communication, FreeRTOS, and CLI workflows
- **Maker Tools** - Debugging, serial monitoring, BOM generation, power planning, documentation, diagrams
- **Project Builders** - Code generation and project scaffolding with automation scripts
- **Board Support** - AI-facing exact-board lookup, source status, capability tags, and safe pin handoff
- **Workflow Router** - Board/toolchain intake and combined firmware, electronics, power, networking, enclosure, and deployment workflows

The workflow is toolchain-neutral across Arduino IDE, Arduino CLI, PlatformIO,
and vendor-specific tools. The exact board, framework, versions, and hardware
evidence determine what can be claimed for a task.

All skills follow a consistent structure with:
- ✅ Explicit target/framework boundaries and reproducible verification commands
- ✅ Verification steps with expected outputs
- ✅ Common pitfalls with corrections
- ✅ Engineering rationale explaining "why"

---

## 🤖 How Skills Work

**Embedded Engineering Skills** uses the **Agent Skills** open format for self-contained,
interoperable agent capabilities. Each skill is a folder containing:

- **SKILL.md** — Instructions with YAML frontmatter (`name`,
  `description`, optional spec fields)
- **scripts/** — Python automation tools with PEP 723 inline dependencies
- **references/** — Code examples, patterns, and templates
- **assets/** — Diagrams, datasheets, and resources

Skills follow progressive disclosure:

1. Discovery loads only `name` and `description`
2. Activation loads the main `SKILL.md`
3. Detailed references and scripts are loaded only when needed

The main `SKILL.md` should stay focused. Heavy examples, troubleshooting, and
deep reference material belong in `references/`, `scripts/`, or `assets/`.

For a complete request, start with `arduino-workflow-router`. For any request
that spans physical hardware, recovery, measurements, or multiple sessions,
load `embedded-project-loop` first. It creates the durable goal, one next todo,
evidence ledger, rollback path, and user-owned physical gate before the router
composes specialists. For a named board reference or capability lookup, start
with `board-support`; for choosing or replacing a board from requirements, use
`board-selection`. Neither entry point assumes Arduino IDE, a particular
board family, or a successful compile as proof of system behavior.


---

## 📦 Installation

### Quick Install (Recommended and Easiest)

```bash
npx skills add wedsamuel1230/embedded-engineering-skills
```

### Plugin Hosts

The repository has one shared `skills/` source of truth and thin adapters for
the major hosts:

| Host | Install or test command | Adapter |
|---|---|---|
| Agent Skills CLI | `npx skills add wedsamuel1230/embedded-engineering-skills` | `skills/` |
| Codex | `codex plugin marketplace add /path/to/embedded-engineering-skills` then `codex plugin add embedded-engineering-skills@embedded-engineering-skills` | `.codex-plugin/` |
| Claude Code | `claude --plugin-dir /path/to/embedded-engineering-skills` | `.claude-plugin/` |
| Cursor | Open/install the repo as a plugin | `.cursor-plugin/` |

See [docs/plugin-distribution.md](docs/plugin-distribution.md) for published
marketplace flows, wrapper conventions, and validation commands.

### Manual Setup
1. **Clone the Repository**

```bash
git clone https://github.com/wedsamuel1230/embedded-engineering-skills.git
cd embedded-engineering-skills

```

2. **Copy Skills to Extensions Directory**
```bash
# Example: install into Codex's local skills directory
mkdir -p ~/.codex/skills

# Copy all skills
cp -r skills/* ~/.codex/skills/
```
---


## 🚀 Quick Start

### Generate Code Snippets

```bash
# List available patterns
uv run skills/arduino-code-generator/scripts/generate_snippet.py --list

# Generate I2C scanner for ESP32
uv run skills/arduino-code-generator/scripts/generate_snippet.py --pattern i2c --board esp32

# Interactive mode
uv run skills/arduino-code-generator/scripts/generate_snippet.py --interactive
```

### Scaffold Complete Projects

```bash
# List project types
uv run skills/arduino-project-builder/scripts/scaffold_project.py --list

# Create environmental monitor for ESP32
uv run skills/arduino-project-builder/scripts/scaffold_project.py \
    --type environmental --board esp32 --name "WeatherStation"

# Interactive mode
uv run skills/arduino-project-builder/scripts/scaffold_project.py --interactive
```

### Route A Complete Workflow

Use `arduino-workflow-router` when the request combines implementation with
board constraints, power, networking, calibration, enclosure, upload, OTA, or
maintenance. The router selects the smallest useful sequence and keeps build,
upload, hardware, system, and deployment evidence separate.

---

## 🔧 Arduino Core Skills

| Pattern | Path | Description |
|-------|------|-------------|
| Button Debouncing | `arduino-code-generator/` | Software debouncing with press/release/long-press detection |
| Config Management | `arduino-code-generator/` | Multi-board hardware abstraction with conditional compilation |
| CSV Output | `arduino-code-generator/` | Structured data logging for Serial/SD/Excel analysis |
| Data Logging | `arduino-code-generator/` | EEPROM with CRC, SD card CSV, wear leveling |
| ADC Filtering | `arduino-code-generator/` | Moving average, median, and Kalman filters for noisy sensors |
| Hardware Detection | `arduino-code-generator/` | Auto-detect boards, sensors, adaptive configuration |
| I2C Communication | `arduino-code-generator/` | Device scanning, address detection, bus diagnostics |
| Non-blocking Scheduler | `arduino-code-generator/` | millis()-based timing, priority task scheduling |
| State Machine | `arduino-code-generator/` | Enum-based FSM for complex behavior control |

### Pattern Relationships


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

## Hardware and evidence coverage

| Layer | Covered today | Evidence |
|---|---|---|
| Skills | 43 packages | 31-skill structural baseline plus platform/debug bundles |
| Board profiles | 13 profiles: Uno R3/R4, Mega 2560, Nano Every, Nano ESP32, classic ESP32, ESP32-C3, ESP32-C6, ESP32-S3, Pico/Pico W, Pico 2, Raspberry Pi 5, UNO Q | Schema and source-ledger checks |
| Parts catalog | 16 curated parts across sensors, power, interface, motor, wireless, and SBCs | Two source URLs per part |
| Behavioral | 12 prompt cases | 12/12 in a batched `omp` run; see `evals/behavioral-results.json` |
| Compile matrix | UNO, classic ESP32, ESP32-C6 snippets/projects/OTA | 8/8 pass; see `evals/compile-matrix.json` |
| Simulation | Wokwi ESP32 Tier 3 fixture | Refreshed T3 pass; see `evals/simulation-results.json` |

Parts: [references/parts/README.md](references/parts/README.md). Schema:
[docs/maker-project-schema.md](docs/maker-project-schema.md).

## 📱 Platform Support

See [the evidence-scoped support matrix](docs/platform-support.md). A named
framework or board profile is reference support; only a recorded build/host or
hardware test earns that stronger claim. There is no blanket all-platform badge.

| Framework/platform | Current scope |
|---|---|
| Arduino ESP32-S3 N16R8 | pinned compile fixture; see acceptance record |
| Native ESP-IDF ESP32-S3 N16R8 | pinned PlatformIO compile fixture; see acceptance record |
| Arduino AVR/Renesas and RP2040 | existing board/skill references; target builds must be run |
| Zephyr 4.3 / STM32Cube F4 / Pico SDK 2.2 / MicroPython Unix | native procedures and dedicated build fixtures; exact evidence in matrix |

### Native, control and wireless workflows

| Skill | Useful output |
|---|---|
| [embedded-build-workflow](skills/embedded-build-workflow/SKILL.md) | project/environment matrix, offline intake, SDK/memory provenance checks |
| [realtime-control-design](skills/realtime-control-design/SKILL.md) | task/resource ownership, action/deadline budget and overload plan |
| [wireless-telemetry](skills/wireless-telemetry/SKILL.md) | transport/freshness contract, AP+STA coexistence and explicit CSV analysis |

```sh
uv run skills/embedded-build-workflow/scripts/inspect_build.py --project tests/fixtures/mixed-frameworks
uv run skills/wireless-telemetry/scripts/analyze_trace.py TRACE.csv
```

Native OTA and desktop-console guidance extends the existing OTA guardian and
serial monitor. One shared bench-lease contract owns command authority. See
[research and changes](docs/research/2026-10-15-plugin-evolution.md) and the
[identity migration](docs/identity-migration.md).

### Board-Specific Optimization

The board table below is a set of reference profiles, not an exhaustive support
claim. Always confirm the exact model, revision, pin map, memory, peripherals,
voltage/current limits, protocols, framework, and recovery path before applying
board-specific advice.

The exact-profile inventory is maintained in
[`references/boards/index.json`](references/boards/index.json), including
Mega 2560 Rev3, Nano Every, Nano ESP32, and ESP32-C3-DevKitC-02. A profile is
documentation support, not a claim that the current checkout has been built,
uploaded, wired, or measured on that board.

For AI retrieval, the index carries compact aliases, MCU/architecture, logic
level, capability tags, risk tags, identity contracts, toolchain families, and
evidence status. Resolve names with the deterministic
`scripts/resolve_board_profile.py` helper, then read the linked Markdown
profile and the [AI reference schema](references/boards/ai-reference-schema.md)
before assigning pins or making electrical claims. A generic family match is
not a variant confirmation.


|Arduino UNO (2KB)     |ESP32 (520KB)       |RP2040(264KB)   |
|----------------------|--------------------|----------------|
| F() for strings      | WiFi/BLE patterns  | Multicore tasks|
| Small buffers        | FreeRTOS tasks     | PIO for timing |
| Avoid String class   | Large JSON buffers | USB host mode  |
| 9600 baud            | 115200 baud        | 115200 baud    |

The profile set now also covers Mega 2560 Rev3, Nano Every, Nano ESP32, and
ESP32-C3-DevKitC-02. Use `references/boards/index.json` for the exact
board-to-profile inventory; this table is only a family-level orientation.


---

## 🏛️ Architecture

### Directory Structure

```
.
├── README.md
├── CONTRIBUTING.md
├── DEVELOPMENT.md
├── CHANGELOG.md
├── plugin.json                         # portable plugin metadata
├── .codex-plugin/plugin.json           # Codex plugin manifest
├── .claude-plugin/                     # Claude Code adapter and marketplace
├── .cursor-plugin/                     # Cursor adapter and marketplace
├── .agents/plugins/marketplace.json    # Codex repository marketplace
├── AGENTS.md / CLAUDE.md / GEMINI.md   # thin host wrappers
├── arduino-skills.md
├── docs/
│   ├── board-support/                # Shared board-family support references
│   ├── diagrams/                     # Mermaid diagram sources
│   ├── plugin-distribution.md         # Host install and source-of-truth rules
│   ├── releases/                      # Versioned release notes
│   ├── research/                     # Archived discovery and pain-point research
│   └── workflows/                    # Archived PRD, plan, and test-map artifacts
├── scripts/
│   ├── validate_agent_skills.py      # Agent Skills schema validator
│   ├── validate_arduino_skill_contract.py # Cross-skill lifecycle contract validator
│   ├── validate_arduino_plugin.py     # Plugin, reference, and eval validator
│   └── resolve_board_profile.py       # Exact board lookup and identity gate
├── evals/
│   ├── evals.json                     # Prompt and routing scenarios
│   └── fixtures/loop-engine/          # Durable-loop positive/negative fixtures
└── skills/
    ├── arduino-workflow-router/      # Concise universal router
    ├── board-support/                # AI-facing exact-board reference lookup
    ├── board-selection/
    ├── pin-assignment/
    ├── wiring-safety-check/
    ├── non-blocking-patterns/
    ├── library-selection/
    ├── memory-budgeting/
    ├── hardware-tdd/
    ├── embedded-project-loop/
    ├── arduino-code-generator/
    ├── arduino-project-builder/
    ├── arduino-cli-skill/
    ├── ota-deployment-guardian/
    ├── sensor-calibration-workbench/
    ├── field-power-and-connectivity-triager/
    ├── i2c-bringup-diagnostician/
    └── ...                           # Remaining Arduino and maker skills
```

### Release And Tags

`SKILL.md` is the canonical source of truth for skill authoring and discovery.
`skills/` is also the single content source for the Codex, Claude Code, Cursor,
and Agent Skills CLI adapters.
Before publishing a release, run:

```bash
uv run --frozen python scripts/validate_agent_skills.py
uv run --frozen python scripts/validate_arduino_skill_contract.py
uv run --frozen python scripts/validate_arduino_plugin.py
uv run --frozen python scripts/run_arduino_evals.py
uv run --frozen python -m unittest discover -s tests -p test_embedded_workflows.py
git diff --check
```

Version 2.1.0 is a review candidate. Publication and tags need a separate authorized release. The user requested
repository/plugin identity migration; see the [migration record](docs/identity-migration.md)
for source, remote and installed-host state.

Suggested repository topics for hosting platforms:

- `arduino`
- `embedded`
- `agent-skills`
- `makers`
- `esp32`
- `rp2040`
- `uno-r4`
- `ota`
- `i2c`
- `calibration`

### Design Principles

All skills follow these rules from `arduino-skills.md` and the shared contract:

1. **Verifiable Output** - Every example includes test procedures and expected results
2. **Avoid delay() Blocking** - Use `millis()` and state machines for timing
3. **Hardware Abstraction** - All board-specific code in `config.h` with `#if defined()`
4. **Toolchain Neutrality** - Name the exact IDE, CLI, PlatformIO environment, or vendor tool and its versions
5. **Evidence Separation** - Keep build, upload, hardware, system, and deployment proof distinct
6. **Secure Maintenance** - Redact secrets and name update, rollback, dependency, and decommissioning controls

---

## 🤝 Contributing

We welcome contributions. Before you start, read:

- **[CONTRIBUTING.md](CONTRIBUTING.md)** — Skill submission process, code quality checklist, and pull request workflow
- **[DEVELOPMENT.md](DEVELOPMENT.md)** — Setup guide, skill creation walkthrough, and automation scripts

### Quick Submission Checklist

- [ ] Compiles without warnings on Arduino IDE
- [ ] Records the exact board/revision, framework, toolchain, versions, pins, memory, power, and protocols
- [ ] Names whether evidence is build, upload, hardware, system, or deployment proof
- [ ] Uses `unsigned long` for millis() timing
- [ ] Bounds checking on all arrays
- [ ] F() macro for string constants on UNO
- [ ] No hardcoded pins (use config.h)
- [ ] SKILL.md has complete sections and YAML frontmatter
- [ ] Tested on the exact target (or documents the unverified limitation)
- [ ] Recovery path and connected-device secret/update handling are documented when relevant

See [CONTRIBUTING.md](CONTRIBUTING.md#submitting-a-new-skill) for the complete process.

---

## 📖 Documentation

| Document | Purpose |
|----------|---------|
| [README.md](README.md) | Main project documentation (this file) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Skill submission guidelines and checklist |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Setup, skill creation, automation scripts |
| [arduino-skills.md](arduino-skills.md) | Design principles and constraints |
| [docs/arduino-skill-contract.md](docs/arduino-skill-contract.md) | Shared intake, toolchain, evidence, output, security, and lifecycle contract |
| [docs/board-support/board-profile-template.md](docs/board-support/board-profile-template.md) | Board and hardware intake template |
| [references/boards/index.json](references/boards/index.json) | Machine-readable board discovery inventory |
| [references/boards/ai-reference-schema.md](references/boards/ai-reference-schema.md) | AI board lookup fields, evidence, and maintenance rules |
| [docs/board-support/trigger-evaluation.md](docs/board-support/trigger-evaluation.md) | Held-out board-support activation evaluation contract |
| [docs/releases/v1.8.0.md](docs/releases/v1.8.0.md) | Current release notes and verification boundary |
| [docs/releases/v1.7.0.md](docs/releases/v1.7.0.md) | Previous release notes and verification boundary |
| [evals/evals.json](evals/evals.json) | Prompt-level routing and loop-engine evaluation cases |
| [CHANGELOG.md](CHANGELOG.md) | Version history and release notes |
| [docs/research/](docs/research/) | Archived discovery notes and pain-point research |
| [docs/research/2026-10-15-plugin-evolution.md](docs/research/2026-10-15-plugin-evolution.md) | Current research, consultation and acceptance record |

---

## 📄 License

These skills are provided under the **MIT** license.  
Suitable for development, research, and prototyping.
See [LICENSE](LICENSE) for details.

## 📋 Changelog

See [CHANGELOG.md](CHANGELOG.md) for the complete version history and release notes.

---


## Platforms, debugging and catalogue (2.0)

The requested package/repository identity is `embedded-engineering-skills`.
[Migration status](docs/identity-migration.md) distinguishes source, remote and
installed-host state. The 43 bundles include native Zephyr, STM32Cube, Pico SDK
and MicroPython procedures. Rust is deferred; historical research is retained
only for source lineage.

Browse [catalog/README.md](catalog/README.md): actual category folders index
platforms, debugging/recovery, build/workflow, runtime/connectivity,
hardware/power, sensors/memory, and documentation. Canonical entrypoints remain
`skills/<name>/SKILL.md` to avoid relying on host-specific recursive discovery.

Six new debugging jobs cover probe/GDB sessions, architecture-scoped fault
forensics, SPI/UART/CAN transactions, boot/flash recovery, runtime memory/timing
and USB. Existing I2C, serial and circuit diagnosis retain their own scope.
See [validated platform combinations](docs/platform-support.md) and
[build-only fixture commands](tests/fixtures/platforms/README.md).

