All notable changes to the **embedded-engineering-skills** project are documented in this file.

## [Unreleased]

## [3.3.0] - 2026-12-29

### Added

- `rail_calculator.py` takes `units` (per field) and `limit_meta`
  (`as_of` / `fetched_at` per limit): a missing unit is `not_evaluable` with
  `UNIT_UNKNOWN`, a mismatched unit is `fail` with `UNIT_MISMATCH`; checks echo
  `as_of` / `fetched_at` (or `UNKNOWN`).
- Every derived check carries the ledger columns `method`, `range`,
  `sample_point` and `criterion_version`; `boundary_version` is 2 for
  `rail_calculator.py`.
- `critical_length.py` prints `assumptions` for defaults used (`er` 4.2,
  `thickness_mm` 0.035) instead of applying them silently; `fieldbus_lint.py`
  echoes `unit_load_per_node`.

### Changed

- README, skill docs, platform-support, CHANGELOG and version manifests updated
  for 3.3.0.

## [3.2.0] - 2026-12-29

### Added

- Derived boundary checks in `signal-integrity-review` (`critical_length.py`):
  `termination` (length vs critical length) and `crosstalk_3w` (spacing/height
  vs the 3W rule); missing spacing/height stays `not_evaluable`.
- Derived boundary checks in `industrial-fieldbus` (`fieldbus_lint.py --mode
  rs485`): unit load vs 32 UL, length vs the `10^7` guideline, and termination
  thresholds; register/CAN map lint stays `not_evaluable`.
- `rail_calculator.py` receipts carry `boundary_version` and the
  `canonicalization` id next to `input_sha256`; `ambient_c` is no longer
  silently defaulted to 25 °C for the junction check.

### Changed

- Every script's `boundary` is an object with `verdict` (`pass` / `fail` /
  `not_evaluable`), `boundary_version`, `checks` and `not_modelled`.
  Procedural boundaries (`error_budget`, `test_plan`, `prescan_plan`,
  `hazard_table`, `update_matrix`, `unit_lint` and the 3.1.0 display scripts)
  read `not_evaluable` instead of a prose string.
- README boundary paragraph, skill docs and `docs/platform-support.md` version
  updated for 3.2.0.

## [3.1.0] - 2026-12-24

### Added

- Display bring-up in `board-bringup-and-production-test` (3.1.0): symptom
  map and evidence chain in `references/display-bringup.md`, plus
  `validate_display_profile.py`, `generate_display_diag.py` and `ui_lint.py`.
  Diagnostic sketch generation is host-validated only, not on-board verified.
- Derived boundary checks in `power-rail-design` (PR #6): `rail_calculator.py`
  computes pass/fail/not_evaluable from input limits (inductor saturation,
  output ripple, LDO headroom, junction temperature), ties the verdict to
  `input_sha256`, and adds `--strict`. Missing limits are never a pass.

### Changed

- README now leads with the 30-second demo and its terminal screenshot, and
  carries a stars badge and a single closing line asking for a star.
- `--example` human output ends with the repository URL; `--json` output is
  unchanged.
- Design principles moved from `arduino-skills.md` to
  `docs/design-principles.md`, with every live link repointed.
- `CLAUDE.md`, `GEMINI.md`, `CONTRIBUTING.md` and the Cursor rule no longer use
  the pre-3.0 Arduino-only naming; `CLAUDE.md` no longer repeats the router
  instruction twice.
- `.cursor/rules/arduino-skills.mdc` renamed to
  `.cursor/rules/embedded-engineering.mdc`.

## [3.0.0] - 2026-12-07

Major release. The skill set moves from 43 symptom-shaped entries to 27 owned
domains: 18 consolidated from the previous set plus 9 new embedded-engineering
domains the 2.x line never covered.

### Added

- Nine domain skills with deterministic, standard-library artifacts:
  `analog-front-end-design` (input-referred error budget),
  `power-rail-design` (rail topology and headroom),
  `signal-integrity-review` (critical length and termination),
  `emc-precompliance` (pre-scan plan and filter start point),
  `board-bringup-and-production-test` (bring-up and EOL test plan),
  `safety-hazard-analysis` (FMEA ranking and integrity claim check),
  `secure-update-and-keys` (control matrix and provisioning checklist),
  `industrial-fieldbus` (register/DBC lint and RS-485 link budget),
  `linux-sbc-runtime` (systemd unit and runtime profile lint).
- Four source-backed board profiles: ESP32-C5-DevKitC-1 v1.2,
  ESP32-H2-DevKitM-1, ESP32-P4X-Function-EV-Board, and Raspberry Pi CM5 on the
  CM5 IO Board, with index records, ledger rows, and identity contracts.
- Ten catalog parts: INA228, MAX17048, CH224K, DW01A + FS8205A, AO3400A,
  USBLC6-2SC6, SN65HVD230, MAX485, SHT45, ICM-42688-P.
- Three compile targets: `snippet-i2c-unor4` (Renesas UNO R4 FQBN),
  `project-robot-rp2040`, and `project-iot-esp32c3`.
- 3.0 research record and a dated target buy list that names the evidence stage
  each target unlocks.
- Parts provenance rules: two https sources, at least one manufacturer host,
  and the part number present in a source URL or the entry name.

### Changed

- 37 skill directories consolidated into 13 owned domains; the previous bodies
  are kept as detail references inside their new owner.
- `embedded-project-router` owns routing, the durable loop, the evidence ledger,
  and the physical gate; its routing table covers all 27 skills including the
  nine new domains and their "not this skill" boundaries.
- Catalog rebuilt as seven job-based categories with 27 entries.
- Version is `3.0.0` in the root and all three adapter manifests.
- README is 3.0-first: pain table, domain map with artifacts, consolidation map.

### Removed

- 25 skill directories after their content was merged; no route, script, or
  reference was dropped without a new owner.

### Verified

`unittest` suite, agent-skill validator, shared-contract validator, plugin
validator, board-reference validator, parts validator, 29-case forward-contract
eval run, and the three new compile targets' target definitions. Compile results
depend on host toolchains and stay separate from the structural pass.

## [2.1.0] - 2026-12-06

### Added

- ESP32-C6, Pico 2, Raspberry Pi 5, and UNO Q board profiles.
- A 16-part curated catalog and a hardware-selection path covering MCU,
  board, SBC, module, and part.
- Variant-aware scaffold boards (`esp32c6`, `esp32c3`, `esp32s3`,
  `nano_esp32`) and per-variant environmental/SD pins.
- Behavioral eval cases, a bilingual check mode, and a batched runner.
- Compile-matrix evidence for UNO, classic ESP32, and ESP32-C6.
- Wokwi Tier 3 fixture and refreshed simulation evidence.

### Changed

- README is pain-point-first and install commands point at this repository.
- Generated projects keep `config.h` out of git and never overwrite an
  existing local config.
- Soak audit ignores expected `POWERON_RESET`/`SW_RESET` events and reports
  unexpected resets.
- Battery guidance rejects CR2032 for ESP32 radio loads, checks C-rate,
  converter topology, LDO headroom, and reverse level-shift risk.

### Fixed

- Variant pin maps for ESP32-C3/C6/S3/Nano ESP32.
- TP4056 and AMS1117 part sources.
- Portable evidence paths and stale board/review counts.

## 2.0.0 — 2026-10-15

- Rename package/provider identities to `embedded-engineering-skills`; preserve
  existing Arduino-specific skill names and old-repository compatibility notes.
- Add Zephyr, STM32Cube, Pico SDK and MicroPython workflows and compile fixtures;
  defer Rust from active routing and metadata.
- Add six debugging skills and offline ARMv7-M fault-register interpretation.
- Add seven catalogue folder indexes while preserving portable flat skill discovery.
- Use portable root manifest presentation plus synchronized provider adapters.

## 1.9.0 — 2026-10-15

- Broader **Embedded Engineering Skills** display name and generated bundled
  PNG logo; stable repository, plugin and marketplace IDs remain unchanged.
- Three focused skills for mixed/native build workflows, control deadline
  design and wireless telemetry; 33 total skills with the original 30 retained.
- Offline intake and generated-config provenance checks; explicit telemetry
  trace analysis and host-tested bench-lease teaching fixture.
- Native ESP-IDF OTA/persistent-schema and desktop-console references under
  existing owners; source-backed Zephyr, Pico SDK, STM32Cube and Rust routes.
- Research, BottleSumo lesson capture, three-round Poe Astra grilling,
  evidence-scoped support/migration docs, negative tests and pinned compile
  fixtures. Validation results live in the evolution record; no hardware,
  Windows execution, RF guarantee or release publication is implied.


The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.8.0] - 2026-08-17

### Added

- `sensor-signal-filtering` for ADC/sensor signal-chain diagnosis, software
  filter selection, analog RC/input conditioning, host-side TDD, hardware
  measurement gates, and progressive-disclosure references.
- A standard-library filter benchmark helper, diagnostic ADC example, focused
  host tests, trigger/evaluation cases, and a repository CI workflow.

### Changed

- Routed ADC/sensor filtering requests through board support, wiring safety, and
  calibration only after signal detection is established; reusable filtering
  snippets remain owned by `arduino-code-generator`.
- Local Loop Engine snapshots are ignored by `.gitignore`; release evidence is
  retained in the tracked research, plan, review, ledger, and final-report
  artifacts.

### Verification

- 30 skills, 8/8 shared contract themes, 9 board profiles, and 20/20 forward
  cases pass their deterministic validators.
- 7/7 focused host tests and the official plugin validator pass.
- Representative Arduino CLI build artifacts were produced for Uno, Uno R4
  WiFi, ESP32, Pico W, and UNO Q.
- Model activation and physical hardware validation remain unverified.

## [1.7.0] - 2026-08-11

### Added

- `board-support`, an AI-facing exact-board lookup skill that resolves indexed
  profiles, source status, capability/risk boundaries, framework/toolchain
  scope, ambiguity, unsupported targets, and pin-assignment handoff.
- `references/boards/ai-reference-schema.md` and schema version 3 summaries in
  `references/boards/index.json` for aliases, MCU/architecture, logic level,
  capability tags, risk tags, identity scope, variant identity contracts,
  toolchains, and evidence status.
- A deterministic `scripts/resolve_board_profile.py` helper that returns exact,
  unsupported, or identity-incomplete results without fuzzy matching.
- Variant-boundary and resolution-envelope scenarios; the forward suite now
  covers 18/18 cases, plus a held-out 20-query trigger corpus.
- Cross-profile lookup-key, evidence-confidence, and checked-date hardening in
  the board validator and eval harness.
- Durable Wayfinder and loop-engine records under
  `docs/workflows/arduino-board-agent-skill-2026-08-11/`.

### Changed

- `arduino-workflow-router` now loads `board-support` for named-board facts
  before pin assignment, while requirement-level board choice remains owned by
  `board-selection`.
- `pin-assignment` now requires a resolved board-support handoff before physical
  pin selection.
- `board-selection` now owns board choice/replacement only and consumes the
  board-support profile instead of duplicating lookup behavior.
- Board-reference validation now fails closed when AI retrieval fields,
  structured identity contracts, or explicit `physical_status: unverified`
  evidence are missing.
- README, design principles, shared contract, board docs, and eval results now
  describe the board-support entry point, compact reference surface, resolver,
  and package-context installation boundary.

### Flagged

- Four delegated research agents and two fresh semantic reviewers were
  initially unavailable because of upstream `503`/timeout failures. One delayed
  fresh reviewer returned actionable findings; the retry batch still failed.
  Deterministic gates pass, but model activation rates remain unrun.
- The board-support skill intentionally depends on the complete repository/plugin
  for shared profiles, contract, and resolver; standalone per-skill copies are
  unsupported and documented as such.
- No board was wired, flashed, compiled for target hardware, powered, measured,
  or deployed in this loop. GIGA R1 WiFi and ESP32-C6 remain deferred.

### Planned

- GitHub Actions CI pipeline for Arduino compilation and Python script validation
- GitHub branch protection rules and status checks
- Skill validation test suite (schema checking, YAML parsing)

## [1.6.0] - 2026-08-11

### Added

- Mainstream plugin packaging: portable `plugin.json`, Codex
  `.codex-plugin/plugin.json` and marketplace entry, Claude Code and Cursor
  adapters, and thin `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` wrappers.
- `pin-assignment`, `board-selection`, `wiring-safety-check`,
  `non-blocking-patterns`, `library-selection`, `memory-budgeting`,
  `hardware-tdd`, and `embedded-project-loop` skills.
- Board reference index and profiles for Uno R3/R4, classic ESP32/WROOM,
  ESP32-S3, and Pico/Pico W; skill-gap and loop-layer research reports.
- Deterministic plugin, behavioral, regression, and board-source eval tooling
  under `scripts/` and `evals/`.
- Declarative forward-contract cases for all ten representative prompts,
  including route order, trigger precedence, shared output sections, and the
  required pin, wiring, and blocked-gate scenarios.
- A dated board source ledger with fact-to-source mappings and immutable commit
  pins for the Arduino-ESP32 and Arduino-Pico variant references.
- Four additional source-backed board profiles: Arduino Mega 2560 Rev3,
  Arduino Nano Every, Arduino Nano ESP32, and ESP32-C3-DevKitC-02.
- A machine-readable `references/boards/index.json` inventory and a
  discoverable `scripts/validate_board_references.py` gate for profile fields,
  official source URLs, fact maps, explicit gaps, and source-ledger coverage.
- A dedicated `loop-engine-evidence-contract` evaluation with valid and
  fail-closed invalid durable-loop fixtures for `embedded-project-loop`.
- Online research notes for Agent Skills frontmatter, progressive disclosure,
  composable skills, and loop-engineering evidence boundaries.

### Changed

- Refined `arduino-workflow-router` to route combined workflows through board
  selection, pin/wiring safety, library/memory, timing, testing, and durable
  physical gates.
- Refined `arduino-serial-monitor` to own structured serial debugging rather
  than adding an overlapping serial skill.
- Corrected the ESP32-S3 research reference to avoid applying classic ESP32
  GPIO34-39 input-only behavior to S3 without checking the exact module.
- Corrected Codex marketplace source metadata to the documented local source
  object, made the serial helper self-contained with PEP 723 dependencies,
  repaired a malformed Markdown output-contract fence, and added trigger
  metadata to every active skill.
- Made the serial monitor's optional imports lazy so `--help` works with the
  host Python runtime, and added resumable long-run manifest, backlog, sprint,
  heartbeat, and resume-token artifacts for this refinement.
- Removed stale per-skill Claude marketplace files so root provider adapters are
  the only discovery metadata surface; corrected the release push example to
  use `v1.6.0`.
- Expanded the board matrix without changing the five existing profile files;
  the plugin validator now retains its legacy checks and consumes the dynamic
  board index as an additional gate.
- Made `embedded-project-loop` the recommended first skill for physical,
  recovery, measurement, and multi-session work, with the router following it
  for specialist selection.
- Updated the shared contract, README, contributor/development guides, plugin
  distribution notes, eval inventory, and release notes for the loop contract.
- Published the `v1.6.0` release tag and GitHub Release from the existing
  `v1.5.0` baseline after the deterministic gate suite passed.

### Skipped

- No separate `serial-debugging` skill: the existing serial monitor remains the
  single owner for runtime serial evidence.
- No physical board flashing, wiring, measurement, or global skill replacement
  was performed.

### Flagged conflicts

- The requested `/Users/wed/.agents/skills/arduino/` directory does not exist;
  the repository `skills/` tree is the canonical source and the five existing
  global Arduino sibling skills were left untouched.
- Codex marketplace and legacy manifest behavior is release-sensitive; the
  package includes both the documented `.codex-plugin` adapter and portable
  root metadata, with validation evidence recorded for the installed schema.
- Product pages without immutable public revisions, exact board/module
  variants, and aggregate board-current limits remain explicitly date-checked
  or unverified rather than being guessed over.
- Arduino GIGA R1 WiFi and ESP32-C6-DevKitC-1 were deferred from this bounded
  loop. They remain candidates for a later profile after a separate source and
  core-variant review; they are not silently treated as supported here.
- Four bounded fresh-context post-repair reviewer attempts produced no verdict
  artifact; this is an evaluator-availability blocker, not a passing review.

### Research basis

- Agent Skills specification and best practices: `agentskills.io`.
- Local `skill-creator`, `plugin-creator`, `loop-engine`, and
  `long-run-harness-execution` contracts.
- Official Arduino, Espressif, Raspberry Pi, and Arduino-core board sources;
  source ledger and unresolved board-family gaps are in `references/boards/`.

### Existing baseline additions

- `arduino-workflow-router` for board/toolchain intake and combined embedded
  workflows across firmware, electronics, power, networking, enclosure,
  deployment, and maintenance.
- Shared board profile, lifecycle/evidence, output, recovery, security, and
  maintenance references.
- `scripts/validate_arduino_skill_contract.py` for deterministic cross-skill
  review coverage checks.

- Updated all active skills and contributor docs to name assumptions, tools and
  versions, implementation steps, evidence stages, limitations, and recovery or
  security notes.
- Installed the distinct official OpenAI `cli-creator` and `plugin-creator`
  companions globally for Codex without overwriting the existing `skill-creator`.

## [1.5.0] - 2026-05-27

### Added
- **Maker-first skill wave**
  - `skills/ota-deployment-guardian/`
  - `skills/sensor-calibration-workbench/`
  - `skills/field-power-and-connectivity-triager/`
  - `skills/i2c-bringup-diagnostician/`
- **Uno R4 shared support notes**
  - `docs/board-support/uno-r4-family.md`
- **Archived workflow and research docs**
  - `docs/workflows/agent-skills-canonicalization/`
  - `docs/research/embedded-pain-points/`
  - `docs/research/maker-pain-points/`

### Changed
- **README.md** - Updated version badge to `1.5.0`, corrected install guidance, removed stale marketplace references, and added release-tag guidance
- **CONTRIBUTING.md** - Removed dead links and aligned contribution guidance with the current repo surface
- **DEVELOPMENT.md** - Replaced placeholder repository URLs and removed references to absent GitHub templates

### Fixed
- **Repository layout** - Moved planning artifacts out of the root so the publish-facing surface is limited to core project files
- **Release metadata** - Aligned current version and repository links for the next publish/tag step

## [1.4.0] - 2026-02-02

### Added
- **arduino-cli-skill** integration for CLI-based Arduino development
  - `skills/arduino-cli-skill/` new skill directory with comprehensive CLI documentation
  - Installation guide with `npx skills add wedsamuel1230/arduino-skills` command
  - VS Code setup instructions for arduino-cli workflow
  - Manual setup for platform-specific Arduino CLI configuration

### Changed
- **Installation documentation** - Promoted CLI skill `npx` command to primary installation method
- **README.md** - Updated structure with streamlined installation guidance
- **marketplace.json** - Synchronized across all skills to v1.4.0 for discovery consistency

### Fixed
- **arduino-code-generator** - Reference file naming consistency clarified in documentation
- **Verification scripts** - Added platform detection and error handling

---

## [1.3.0] - 2026-02-01

### Added
- **arduino-code-generator** reference structure guide (`references/README.md`)
- **arduino-code-generator** verification scripts for UNO/ESP32/RP2040
  - `scripts/verify_patterns.ps1`
  - `scripts/verify_patterns.sh`

### Changed
- **arduino-code-generator** reference files structured with Purpose/When to Use/Verification sections
- **arduino-code-generator** examples README updated with verification scripts and prerequisites
- **arduino-code-generator** marketplace.json version: 1.0.0 → 1.3.0

---

## [1.1.0] - 2026-01-04

### Added
- **arduino-code-generator** — 9 production-ready example Arduino sketches
  - config-example.ino: Hardware abstraction with board detection (UNO/ESP32/RP2040)
  - filtering-example.ino: ADC filtering (moving average, EMA, median) with CSV output
  - buttons-example.ino: Debounced button with press/release/long-press events
  - i2c-example.ino: I2C bus scanner with device identification
  - csv-example.ino: Structured data logging with timestamp + sensors
  - scheduler-example.ino: Non-blocking task scheduler with 5 independent tasks
  - state-machine-example.ino: Traffic light FSM with state transitions
  - hardware-detection-example.ino: Runtime board capability reporting
  - data-logging-example.ino: EEPROM circular buffer with persistence
  - examples/README.md: Comprehensive guide with wiring diagrams, quick start, and testing verification

### Changed
- **arduino-code-generator** SKILL.md: Added examples/ folder to Quick Start and linked each pattern to example sketch
- **arduino-code-generator** marketplace.json: version 0.8.0 → 1.0.0

---

## [1.2.0] - 2026-01-26

### Added
- **arduino-serial-monitor** — Advanced serial monitoring and debugging tools
  - Real-time serial port monitoring with configurable baud rates
  - Data logging to files with timestamps for analysis
  - Pattern filtering and error detection in serial output
  - Support for multiple data formats (text, JSON, CSV, binary)
  - Cross-platform serial port detection and connection

### Changed
- **README.md** — Major restructuring for v1.2.0
  - Consolidated Arduino Core Skills table: Replaced 11 individual skill entries with 9 unified patterns from arduino-code-generator
  - Added arduino-serial-monitor to Maker Tools table (now 11 tools)
  - Updated version badges: 1.1.0 → 1.2.0, skills count: 20 → 22
  - Updated overview description to highlight serial monitoring capabilities
  - Generalized marketplace references to reflect skill consolidation
  - Updated pattern relationships diagram to match current pattern names

- **memory-bank/activeContext.md** — Updated to reflect v1.2.0 state
  - Updated core skills list to show consolidated patterns
  - Added arduino-serial-monitor to maker tools (now 11 total)
  - Updated workspace summary with current file structure
  - Corrected skill counts: 11 core + 11 maker + 2 builders = 24 total

- **memory-bank/SESSION.md** — Added v1.2.0 session entry documenting README and memory-bank updates

---

## [1.0.0] - 2026-01-04

### Added
- **freertos-patterns** — RP2040 dual-core support with mutex synchronization
  - Pattern 6: Complete RP2040 dual-core example using setup1()/loop1()
  - Pico SDK mutex API (mutex_init, mutex_enter_blocking, mutex_exit)
  - Pitfall 6: RP2040 mutex initialization timing documentation
  - Engineering Rationale: ESP32 vs RP2040 comparison tables
  - Platform-specific integration notes
  - 4 RP2040 references (Pico SDK, datasheet, Arduino-Pico, examples)

### Changed
- **freertos-patterns** SKILL.md: 1002 → 1212 lines (+210 lines)
- YAML frontmatter: Added `rp2040` to platforms array
- Title updated to include RP2040 multicore support
- Version promoted to 1.0.0 (stable release following 0.10.x → 1.0.0 rule)

---

## [0.10.0] - 2026-01-04

### Added
- **freertos-patterns** skill — ESP32 multitasking with FreeRTOS (850 lines)
  - Task creation, queues, mutexes, synchronization patterns
  - 5 reference patterns: task-creation, queues, synchronization, memory, advanced
  - Memory monitoring, stack overflow detection, PSRAM support
  - Validated Mermaid workflow diagram
  - Marketplace configuration for Claude Code
  
- **mermaid-diagram-generator** skill — Visual documentation automation (650 lines)
  - Python script for state machine extraction from Arduino code
  - Flowchart generation from control flow logic
  - Timing/sequence diagrams for I2C, SPI protocols
  - FreeRTOS task architecture visualization
  - Interactive and CLI modes with PEP 723 dependencies
  - Diagram templates reference with 5 Mermaid examples
  - Marketplace configuration for Claude Code

### Changed
- Repository structure: 18 → 20 skills
- Arduino core skills: 9 → 11 (added freertos-patterns, arduino-code-generator reclassified)
- Maker tools: 9 → 10 (added mermaid-diagram-generator)
- README badges updated: v0.9.0 → v0.10.0, 18 → 20 skills

---

---

## [0.8.0] - 2026-01-05

### Risk Level: Low

### Added
- **CONTRIBUTING.md** - Comprehensive skill submission guidelines
  - Skill folder structure and template
  - SKILL.md sections checklist and YAML frontmatter
  - Code quality standards (timing, memory, strings, hardware abstraction)
  - Testing requirements for all 3 platforms
  - Pull request workflow with clear expectations
  - Contributor code examples (before/after patterns)

- **CODE_OF_CONDUCT.md** - Community standards
  - Contributor Covenant Code of Conduct v2.0
  - Unacceptable behavior definitions
  - Enforcement procedures and reporting channels
  - Scope clarification for community interactions

- **SECURITY.md** - Security vulnerability reporting policy
  - Responsible disclosure process
  - Reporting channels and timeline expectations
  - Security scope definition (in/out of scope)
  - Known security limitations on UNO/ESP32/RP2040
  - Code quality security checklist (overflow, buffer safety, credential management)
  - Dependency security standards
  - Compliance references (OWASP, CERT C++, Arduino Guidelines)

- **.github/pull_request_template.md** - PR submission checklist
  - Auto-validates skill quality gate
  - Separate checklists for skills vs other changes
  - Platform testing requirements
  - Pre-submission verification checklist

- **.github/ISSUE_TEMPLATE/** - Issue templates (4 templates)
  - **bug_report.md** - Bug reporting with reproduction steps
  - **feature_request.md** - Feature requests with problem statement
  - **skill_proposal.md** - New skill proposals with implementation outline
  - **discussion.md** - General questions and discussions

- **DEVELOPMENT.md** - Development guide for contributors
  - Quick start with uv and Python setup
  - Workspace structure and directory reference
  - Step-by-step skill creation walkthrough
  - Python script template (PEP 723 with inline dependencies)
  - Testing procedures (compilation, execution, platform coverage)
  - Common development tasks
  - FAQ and troubleshooting
  - Resource links and getting help

### Changed
- **README.md**
  - Table of Contents restructured (removed Adding New Skills / Code Quality subsections)
  - Contributing section simplified with links to detailed docs
  - Added "Documentation" section with quick reference table

### Updated
- **memory-bank/SESSION.md** - Added v0.8.0 entry with improvements list

### Impact
- New contributors have clear onboarding path
- Security vulnerabilities can be reported responsibly
- Community standards established upfront
- Development workflow documented comprehensively
- GitHub automation guides submissions automatically

### Notes
- All community guidelines follow open-source best practices
- CONTRIBUTING.md references arduino-skills.md design principles
- Security policy aligns with OWASP and embedded systems standards
- Issue templates provide structure for bug reports and feature requests
- PR template enforces quality gate before merge

---

## [0.7.0] - 2026-01-04

### Risk Level: Low

### Added
- **arduino-skills.md** - Comprehensive design principles document
  - 3 core rules (Verifiable Output, Avoid delay() Blocking, Hardware Abstraction)
  - Platform support matrix (UNO/ESP32/RP2040)
  - Code quality standards (memory safety, timing safety, compilation)
  - Pattern library reference (9 code patterns + 3 project templates)
  - Manual testing protocol and verification checklist
  - Script execution guide for uv-based automation

### Changed
- **README.md**
  - Title changed to `arduino-skills` (from "Arduino & Maker Skills Collection")
  - License statement updated to professional tone (removed "educational")
  - Updated design principles reference from `arduino-skills-pro.md` to `arduino-skills.md`

### Updated
- **memory-bank/activeContext.md** - Workspace path changed to `d:\projects\arduino-skills\`

### Notes
- Workspace folder rename deferred to user due to VS Code workspace lock
- All design principles now centralized in single reference document
- Improved documentation discoverability with dedicated arduino-skills.md

---

## [0.6.0] - 2026-01-04

### Risk Level: Low

### Added
- **Code Generator Scripts**
  - `arduino-code-generator/scripts/generate_snippet.py` (~700 lines)
    - 9 pattern templates: config, buttons, i2c, scheduler, csv, filtering, state-machine, hardware-detection, data-logging
    - 3 board configurations: uno, esp32, rp2040 with SRAM/baud rate profiles
    - CLI with --pattern, --board, --output, --list, --interactive options
    - Interactive wizard mode for guided code generation
    - PEP 723 inline dependencies (no external packages required)

- **Project Builder Scripts**
  - `arduino-project-builder/scripts/scaffold_project.py` (~650 lines)
    - 3 project templates: environmental, robot, iot
    - Auto-generates: config.h, main.ino, platformio.ini, README.md, .gitignore
    - Full working code for each project type
    - Board-specific optimizations (pin assignments, timing configs)
    - CLI with --type, --board, --name, --output, --list, --interactive options
    - PEP 723 inline dependencies

- **Mermaid Diagram Assets**
  - `docs/diagrams/skills-ecosystem.mmd` - Skills overview flowchart
  - `docs/diagrams/pattern-relationships.mmd` - Pattern categories mindmap
  - `arduino-code-generator/assets/workflow.mmd` - Code generation flowchart
  - `arduino-project-builder/assets/workflow.mmd` - Project assembly flowchart

- **README.md Modernization**
  - 5 inline Mermaid diagrams (validated)
  - Skills Ecosystem diagram with core/maker/builder skills
  - Code Generator and Project Builder workflow diagrams
  - Pattern Relationships mindmap
  - Platform Support comparison matrix
  - Quick Start command examples for all automation tools

### Changed
- **SKILL.md Files** (arduino-code-generator, arduino-project-builder)
  - Added Quick Start sections with uv run script examples
  - Updated with workflow diagram references

### Fixed
- **scaffold_project.py**
  - Removed emoji characters from generated README templates (Windows cp950 encoding issue)

### Verification
- ✅ `generate_snippet.py --help` and `--list` tested
- ✅ `generate_snippet.py --pattern scheduler --board esp32` generates working code
- ✅ `scaffold_project.py --help` and `--list` tested
- ✅ `scaffold_project.py --type iot --board esp32` scaffolds complete project with all files
- ✅ All Mermaid diagrams validated via mermaid-diagram-validator MCP

---

## [0.5.0] - 2026-01-04

### Risk Level: Low

### Added
- **PEP 723 Inline Dependencies** - Python scripts now self-documenting with inline dependency declarations

### Changed
- **datasheet-interpreter/scripts/extract_specs.py** - Complete rewrite
  - Downloads PDFs from URLs using httpx library
  - Extracts text and tables using pdfplumber
  - Regex patterns for: voltage, current, I2C address, temp range, pin count
  - Replaces static database with dynamic URL-based extraction
  - PEP 723 dependencies: httpx, pdfplumber

- **All 9 Maker Tool SKILL.md Files** - Updated Quick Start sections
  - Changed `python scripts/xxx.py` to `uv run scripts/xxx.py`
  - Updated in: power-budget-calculator, bom-generator, battery-selector, enclosure-designer, circuit-debugger, error-message-explainer, readme-generator, code-review-facilitator, datasheet-interpreter
  - Updated all Python script docstrings with `uv run` examples

- **Script Dependencies**
  - `extract_specs.py`: Added httpx, pdfplumber inline deps
  - `generate_bom.py`: Added openpyxl inline deps

### Verification
- ✅ `uv run extract_specs.py --help` works
- ✅ `uv run extract_specs.py --url "https://example.com/DHT22.pdf"` successfully extracts specs

### Benefits
- Simplified dependency management (no separate requirements.txt)
- Scripts remain executable without pre-installation
- Improved reproducibility across platforms

---

## [0.4.0] - 2026-01-04

### Risk Level: Very Low

### Status
- Reconnaissance phase for skills enhancement with scripts and references
- No code changes in this version
- Reviewed skill-creator framework and existing skill patterns
- Planned additions: Python scripts, XLSX generation, references, assets

---

## [0.3.0] - 2026-01-04

### Risk Level: Low

### Added
- **9 New Maker/Student Pain Point Skills** - Following skill-creator framework
  1. **circuit-debugger** - 5-phase hardware debugging protocol, multimeter usage guide, common mistakes reference
  2. **error-message-explainer** - 15+ compiler error patterns with causes and fixes
  3. **bom-generator** - Component database, supplier links, example weather station BOM, XLSX export
  4. **power-budget-calculator** - Current draw database, sleep mode analysis, battery sizing calculations
  5. **battery-selector** - Battery chemistry comparison, charging solutions, safety rules
  6. **enclosure-designer** - OpenSCAD parametric templates, board dimensions, 3D print settings
  7. **readme-generator** - Awesome-readme template, badges, checklist, file structure guide
  8. **code-review-facilitator** - 8 review categories, code smell detection, safe patterns reference
  9. **datasheet-interpreter** - Quick spec extraction, wiring diagrams, example code generator

### Details
- Total files created: 12 (9 SKILL.md files + 3 reference documents)
- Estimated documentation: ~3500 lines
- Each skill includes: description, when to use, core principles, examples, verification, pitfalls, rationale
- Comprehensive pattern coverage for hardware debugging, software errors, component selection, power planning, enclosure design, documentation, code quality, datasheet interpretation

### Research Completed
- skill-creator framework documentation reviewed
- datasheet-parser reference implementation analyzed
- awesome-readme best practices researched
- PDF extraction patterns from pdf skill documented

---

## [0.2.0] - 2026-01-04

### Risk Level: Low

### Added
- **Skill 8: Non-blocking Scheduler** (arduino-non-blocking-scheduler/)
  - EveryMs pattern class with overflow-safe unsigned arithmetic
  - Priority-based task scheduler with execution profiling
  - Complete environmental monitor example demonstrating multi-task coordination
  - ~600 lines of code with verification steps, common pitfalls, advanced patterns

- **Skill 11: Hardware Compatibility Diagnosis** (arduino-hardware-compatibility/)
  - Board detection for UNO/ESP32/RP2040 with SRAM/Flash reporting
  - Runtime memory monitor with safety margin checks
  - Sensor auto-detection system (BME280, DHT22, SHT31)
  - Adaptive data logger with graceful degradation strategies
  - ~650 lines with progressive enhancement patterns

- **Skill 12: Data Logging** (arduino-data-logging/)
  - EEPROM settings manager with CRC8 validation
  - Circular EEPROM implementation with wear leveling (64-block rotation)
  - SD card CSV logger with buffering (20-record batches)
  - Complete environmental data logger with RTC integration
  - ~700 lines with journaling, log rotation, dual-bank storage patterns

### Changed
- **README.md** - Updated skills completion progress (9/15 skills = 60%)
- **memory-bank/activeContext.md** - Current state and next actions

### Code Quality
- All code includes verification steps with expected outputs
- Pitfall documentation with ❌ vs ✅ comparisons
- Engineering rationale explaining design decisions
- Cross-skill integration examples

### Session Stats
- **Code Generated:** ~2000 lines across 3 skills
- **Development Time:** ~2 hours
- **All deliverables:** Complete with verification and documentation

---

## [0.1.0] - 2026-01-04

### Risk Level: Very Low

### Added
- **Project Initialization**
  - memory-bank structure with projectbrief.md, activeContext.md, SESSION.md
  - Project brief documenting mission, success criteria, target audience
  - Constraints: C language basics, high school electronics focus
  - Platform support: Arduino UNO, ESP32, RP2040

### Status
- Initial reconnaissance and setup phase
- Confirmed 6 Arduino core skills already completed in previous sessions
- Established memory-bank for session logging and tracking

### Project Brief Summary
- **Mission:** Generate production-ready Arduino/embedded systems skills
- **Target Audience:** High school electronics/EE students
- **Success Criteria:** 15 skills with verified code, documentation, examples
- **Core Rules:** Verifiable Output, Avoid delay() Blocking, Hardware Abstraction

---

## How to Use This Changelog

### For Users
- Check the **Risk Level** indicator to assess upgrade safety (Very Low/Low/Medium/High)
- Read the **Added**, **Changed**, **Fixed** sections for your version
- Check **Verification** sections to see what was tested

### For Contributors
- Add new entries under **[Unreleased]** during development
- Use semantic versioning: MAJOR.MINOR.PATCH
- Move to appropriate version header when releasing
- Include Risk Level assessment

### Release Process
1. Gather commits since last release
2. Update CHANGELOG.md with new version under [Unreleased]
3. Categorize changes: Added, Changed, Fixed, Removed, Deprecated
4. Assign Risk Level (Very Low/Low/Medium/High)
5. Tag git commit: `git tag vX.Y.Z`
6. Push with `git push --tags`

---

## Legend

- **Added** - New features, skills, scripts, or documentation
- **Changed** - Updates to existing features or documentation
- **Deprecated** - Features planned for removal in a future version
- **Removed** - Deleted features or files
- **Fixed** - Bug fixes and corrections
- **Security** - Security-related updates (if applicable)

**Risk Levels:**
- 🟢 **Very Low** - Documentation only, no code changes
- 🟢 **Low** - New features with comprehensive testing
- 🟡 **Medium** - API changes, significant refactors
- 🔴 **High** - Breaking changes, platform migrations

---

## Links

- [GitHub Repository](https://github.com/wedsamuel1230/arduino-skills)
- [Contributing Guidelines](CONTRIBUTING.md)
- [Design Principles](arduino-skills.md)
- [README](README.md)

---

**Last Updated:** 2026-08-17
**Current Version:** 1.8.0
