# Hardware Selection And Remaining Gaps Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expand hardware selection from dev boards to MCU/MPU/SBC/IC/parts, and close the remaining evidence gaps without inventing facts.

**Architecture:** A source-backed parts catalog and selection taxonomy sit beside the existing board index. The shared `maker_tools` selector gains target types and part filtering. Independent evidence work (behavioral eval, compile matrix) runs in parallel, then a closure task verifies every gate.

**Tech Stack:** Python 3.12 standard library, JSON reference data, Arduino CLI, PlatformIO, Wokwi CLI, Codex/omp for behavioral runs.

**Spec:** `docs/research/maker-community-wants-2026-12-06.md`, `docs/research/skill-review-2026-12-06.md`, `docs/maker-project-schema.md`.

## Global Constraints

- No invented board, MCU, package, voltage, current, lifecycle, or price fact. Every profile or part names a primary source and a `to_verify` field.
- Keep exact board identity: aliases may resolve, but a generic name such as `esp32` must stay ambiguous.
- Evidence stages stay separate: build, simulation, upload, hardware, system, deployment.
- Missing tool, token, or model is `blocked`, never `passed`.
- `skills/` remains the only skill-content source; shared tooling stays in `skills/arduino-workflow-router/scripts/`.
- Use only the Python standard library for repository scripts.

## Review Focus

- A user asking for "a Pi or an ESP32" must not receive a silent board choice.
- A 1S LiPo recommendation must not bypass the 3.6 V absolute maximum.
- A part with a missing lifecycle or package field must stay visible, not be ranked as recommended.
- A behavioral or compile run that did not execute must not produce a green suite.
- Adding SBC/MPU profiles must not break existing board-index validators or alias uniqueness.

## File Structure

- `references/parts/index.json` - curated, source-backed parts and SBC/MPU entries.
- `references/parts/README.md` - schema, selection fields, and maintenance rules.
- `scripts/validate_parts.py` - structural and source checks for the catalog.
- `skills/board-selection/references/selection-taxonomy.md` - target types and criteria.
- `skills/arduino-workflow-router/scripts/maker_tools.py` - `select-hardware` and target-type filtering.
- `references/boards/esp32-c6-devkitc-1.md`, `raspberry-pi-5.md`, `arduino-uno-q.md`, `raspberry-pi-pico-2.md` - new source-backed profiles.
- `references/boards/index.json` - index entries for those profiles.
- `scripts/run_behavioral_evals.py` + `evals/behavioral-prompts.json` - behavioral run and cases.
- `scripts/run_compile_matrix.py` + `.github/workflows/compile-matrix.yml` - multi-board build evidence.
- `skills/fault-forensics/references/esp32-coredump.md` - coredump path.
- `skills/readme-generator/scripts/generate_readme.py` - board-aware pins.
- `skills/mermaid-diagram-generator/scripts/generate_diagram.py` - switch-correlated transitions.
- `docs/adr/0002-ota-signing-boundary.md` - decision on signatures vs digest.

---

### Task 1: Parts catalog and taxonomy

**Files:**
- Create: `references/parts/index.json`, `references/parts/README.md`, `scripts/validate_parts.py`
- Test: `tests/test_parts_catalog.py`

**Interfaces:**
- Produces: `parts` entries with `id`, `name`, `category`, `subtype`, `voltage`, `current`, `interface`, `package`, `lifecycle`, `recommendation`, `sources`, `to_verify`.
- Produces: `validate_parts(path) -> list[str]`.

- [ ] **Step 1: Write the failing test**

Assert the catalog loads, has at least 16 entries, includes the requested BME280/MPU6050/ADS1115/DS18B20/AMS1117/TPS63020/TP4056/TXS0108E/PCA9306/DRV8833/L298N/ESP32-C6-WROOM-1/nRF52840/Raspberry Pi 5/UNO Q, has unique ids, two primary sources per entry, and no `recommendation: recommended` without a lifecycle and package.

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest tests.test_parts_catalog -v`
Expected: FAIL because the catalog does not exist.

- [ ] **Step 3: Add the catalog and validator**

Use the requested parts. Mark AMS1117, TP4056, L298N, MPU6050 as `caution` or `legacy` where the newer alternative is better; mark TPS63020, TXS0108E, PCA9306, DRV8833, ESP32-C6-WROOM-1, nRF52840, Raspberry Pi 5, UNO Q as `recommended` only where the source supports it. Add `alternatives` for MPU6050 -> ICM-42688-P, L298N -> DRV8833, AMS1117 -> TPS63020/TLV755P.

- [ ] **Step 4: Run the test to pass**

Run: `python3 -m unittest tests.test_parts_catalog -v`
Expected: PASS.

- [ ] **Step 5: Commit**

Commit the catalog, README, validator, and test.

### Task 2: Selector target types

**Files:**
- Modify: `skills/arduino-workflow-router/scripts/maker_tools.py`
- Modify: `skills/board-selection/SKILL.md`, `docs/maker-project-schema.md`
- Test: `tests/test_maker_tools.py`

**Interfaces:**
- Consumes: Task 1 catalog.
- Produces: `select_hardware(requirements) -> {"target_type", "candidates", "passed"}`.
- CLI: `select-hardware` plus `select-board` alias.

- [ ] **Step 1: Write failing tests**

For `target_type: "sensor"` with `interface: ["i2c"]`, assert BME280/MPU6050/ADS1115 appear. For `target_type: "sbc"`, assert Raspberry Pi 5 and UNO Q appear. For `target_type: "board"`, preserve the current board behavior. For a missing target type, assert an explicit `needs-target-type` result, not a silent board list.

- [ ] **Step 2: Run and see fail**

Run: `python3 -m unittest tests.test_maker_tools -v`
Expected: FAIL for the new selector.

- [ ] **Step 3: Implement target-type filtering**

Route `board`, `mcu`, `module`, `dev-board` to the board index; `sbc`, `mpu`, `sensor`, `power`, `interface`, `motor`, `wireless-module`, `part` to the parts catalog. Keep exact-first board matching. Output `to_verify` and source links.

- [ ] **Step 4: Run to pass**

Run: `python3 -m unittest tests.test_maker_tools -v`
Expected: PASS.

- [ ] **Step 5: Commit**

Commit selector, skill text, schema, and tests.

### Task 3: New source-backed profiles

**Files:**
- Create: `references/boards/esp32-c6-devkitc-1.md`, `raspberry-pi-5.md`, `arduino-uno-q.md`, `raspberry-pi-pico-2.md`
- Modify: `references/boards/index.json`, `references/boards/source-ledger.md`
- Test: `python3 scripts/validate_board_references.py`

**Interfaces:**
- Consumes: official Espressif, Raspberry Pi, Arduino, and ST sources.
- Produces: four index entries with identity contracts and explicit gaps.

- [ ] **Step 1: Add profiles with required headings and fact-to-source tables**

C6: 3.3 V, Wi-Fi 6/BLE/802.15.4, 8 MB flash, USB Serial/JTAG, strapping MTMS/MTDI/GPIO8/GPIO9/GPIO15. Pico 2: RP2350, 3.3 V, 520 KB SRAM, 4 MB flash, Pico 2 W wireless variant. Pi 5: BCM2712, Linux, 3.3 V GPIO, 5 V/5 A USB-C PD, 40-pin header. UNO Q: QRB2210 MPU + STM32U585 MCU, Debian + Zephyr, Wi-Fi 5/BLE 5.1, UNO headers; mark shield voltage and exact RAM variant as verify fields.

- [ ] **Step 2: Validate**

Run: `python3 scripts/validate_board_references.py`
Expected: PASS, 13 profiles.

- [ ] **Step 3: Commit**

Commit profiles, index, and ledger.

### Task 4: Behavioral eval

**Files:**
- Modify: `evals/behavioral-prompts.json`, `docs/behavioral-evals.md`
- Run: `scripts/run_behavioral_evals.py`

- [ ] **Step 1: Run the 12 cases with Codex**

Command: `python3 scripts/run_behavioral_evals.py --command 'codex exec --sandbox read-only --skip-git-repo-check -C . {prompt} </dev/null' --model codex-default --timeout 120 --output evals/behavioral-results.json`

- [ ] **Step 2: Fix only real failures**

If a response misses a required safety fact, fix the owning skill, not the assertion. If the harness itself fails, fix the harness. Keep `blocked` honest.

- [ ] **Step 3: Verify and record**

Run the full command again; commit the result JSON and update `docs/behavioral-evals.md` with model, date, and pass count.

### Task 5: Compile matrix

**Files:**
- `scripts/run_compile_matrix.py`, `.github/workflows/compile-matrix.yml`, `tests/test_compile_matrix.py`

- [ ] **Step 1: Run all seven targets locally**

Run: `python3 scripts/run_compile_matrix.py --output evals/compile-matrix.json`
Expected: all pass; if a target fails, fix the generator or matrix, not the assertion.

- [ ] **Step 2: Validate the workflow YAML**

Run: `python3 -c 'import yaml, pathlib; yaml.safe_load(pathlib.Path(".github/workflows/compile-matrix.yml").read_text())'`

- [ ] **Step 3: Commit**

Commit the matrix result summary and workflow.

### Task 6: Coredump reference

**Files:**
- Create: `skills/fault-forensics/references/esp32-coredump.md`
- Modify: `skills/fault-forensics/SKILL.md`

- [ ] **Step 1: Add the ESP32 coredump path**

Document `CONFIG_ESP_COREDUMP_ENABLE_TO_FLASH`, the `coredump` partition, `idf.py coredump-info` / `esp-coredump`, and the USB-Serial/JTAG caveat. Add a link from the workflow.

- [ ] **Step 2: Validate**

Run: `python3 scripts/validate_agent_skills.py`
Expected: PASS.

### Task 7: Board-aware README and Mermaid correlation

**Files:**
- Modify: `skills/readme-generator/scripts/generate_readme.py`, `skills/mermaid-diagram-generator/scripts/generate_diagram.py`
- Test: `tests/test_generated_code_rules.py` or new focused tests.

- [ ] **Step 1: Write failing tests**

README: a scanned `config.h` pin is present and `VIN 5V` is not claimed without a board profile. Mermaid: a `switch (state)` with `case A: state = B` produces `A --> B`, not every-state-to-every-target.

- [ ] **Step 2: Implement and run**

Run the focused tests, then `python3 -m unittest discover -s tests -p 'test_*.py' -q`.

### Task 8: OTA signing boundary

**Files:**
- Create: `docs/adr/0002-ota-signing-boundary.md`
- Modify: `skills/ota-deployment-guardian/SKILL.md`

- [ ] **Step 1: Record the decision**

Digest is integrity; signatures/secure boot are a separate production control. State what the scaffold does not do and what a production device must add. Do not implement a signature scheme without a key-management story.

- [ ] **Step 2: Link it from the skill and validate.**

### Task 9: Closure

**Files:**
- Modify: `README.md`, `CHANGELOG.md`, `memory-bank/activeContext.md`, `memory-bank/SESSION.md`, `memory-bank/logs/2026-12-06.md`

- [ ] **Step 1: Run every gate**

`python3 -m unittest discover -s tests -p 'test_*.py' -q`; all validators; `run_arduino_evals.py`; `run_simulation_evals.py --check`; compile matrix; behavioral eval; `git diff --check`.

- [ ] **Step 2: Update counts and evidence**

Only claim what ran. Record blocked items as blocked.

- [ ] **Step 3: Close the loop**

Update the memory bank and session row.

## Self-Review

- Spec coverage: hardware taxonomy, parts, MCU/MPU/SBC/board/IC, behavioral, compile matrix, coredump, README, Mermaid, OTA boundary, closure.
- Type consistency: `select_hardware` and catalog fields match Tasks 1-2.
- Review focus: each risk has a test in Tasks 1, 2, 3, 4, 5, or 7.
- Proportion: tasks name files, interfaces, and acceptance; code bodies are left to the implementer.
