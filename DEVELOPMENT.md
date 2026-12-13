# Development Guide

Welcome! This guide explains how to set up the Arduino Skills workspace, run automation scripts, create skills, and contribute to the project.

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/wedsamuel1230/embedded-engineering-skills.git
cd embedded-engineering-skills
```

### 2. Install Dependencies

Arduino Skills uses Python automation scripts with `uv` for dependency management.

**Option A: Using uv (Recommended)**
```bash
# Install uv if not present
curl -LsSf https://astral.sh/uv/install.sh | sh

# Run scripts with uv (no setup required)
uv run skills/runtime-and-control/scripts/generate_snippet.py --board uno --pattern timer
uv run skills/build-and-project-workflow/scripts/scaffold_project.py --type environmental-monitor --board esp32
```

**Option B: Using Python directly**
```bash
python skills/runtime-and-control/scripts/generate_snippet.py --board uno --pattern timer
python skills/build-and-project-workflow/scripts/scaffold_project.py --type environmental-monitor --board esp32
```

### 3. Verify Installation

```bash
# Test code generator
python skills/runtime-and-control/scripts/generate_snippet.py --help

# Test project builder
python skills/build-and-project-workflow/scripts/scaffold_project.py --help

# Validate Agent Skills structure and the shared Arduino workflow contract
python3 scripts/validate_agent_skills.py
python3 scripts/validate_arduino_skill_contract.py
python3 scripts/validate_arduino_plugin.py
python3 scripts/run_arduino_evals.py
python3 scripts/run_simulation_evals.py --check
git diff --check
```

The forward suite includes `loop-engine-evidence-contract`, the board
identity/resolver checks, sensor measurement scenarios, and one case per 3.0
domain. It currently passes 29/29 cases and validates a complete durable loop
state and append-only ledger, while proving that an incomplete fixture is
rejected. This is contract evidence only; it does not replace user-supplied
measurements or target-board tests.

### Simulation Evidence

Tier 0 (static fixture contract), Tier 2 (exact-target compile), and Tier 3
(board simulation) are separate gates. A missing tool or token reports
`blocked`, never `passed`.

```bash
# T0 only: validate sim/* fixture contracts without a toolchain
python3 scripts/run_simulation_evals.py --check

# T0 + T2: compile the fixture with arduino-cli
python3 scripts/run_simulation_evals.py --compile

# T0 + T2 + T3: run the Wokwi scenario (needs wokwi-cli and WOKWI_CLI_TOKEN)
python3 scripts/run_simulation_evals.py --simulate --require-simulation
```

Results are written to `evals/simulation-results.json` with the timestamp, git
commit, dirty flag, tool versions, fixture hash, and per-stage checks. The
GitHub workflow runs T0+T2 on every matching change and runs T3 only when the
`WOKWI_CLI_TOKEN` secret exists; fork pull requests therefore never fake a
simulation pass. See
[docs/research/simulation-evidence-pipeline-2026-12-06.md](docs/research/simulation-evidence-pipeline-2026-12-06.md)
and [the ADR](docs/adr/0001-tiered-simulation-evidence.md).

## Workspace Structure

```
embedded-engineering-skills/
├── README.md                    # Main documentation
├── CONTRIBUTING.md              # Contribution guidelines
├── DEVELOPMENT.md               # This file
├── CHANGELOG.md                 # Version history
├── LICENSE                      # MIT license
├── docs/design-principles.md    # Design principles & constraints
├── docs/
│   ├── board-support/           # Shared board-family references
│   ├── diagrams/                # Documentation assets
│   ├── research/                # Archived discovery notes
│   └── workflows/               # Archived PRD/plan/test-map artifacts
├── scripts/
│   ├── validate_agent_skills.py # Agent Skills schema validator
│   ├── validate_arduino_skill_contract.py # Cross-skill workflow validator
│   ├── validate_arduino_plugin.py # Plugin, reference, and fixture validator
│   ├── resolve_board_profile.py # Exact board lookup and identity gate
│   ├── run_arduino_evals.py     # Deterministic forward-contract runner
│   ├── run_behavioral_evals.py  # Real-agent prompt checks
│   ├── run_compile_matrix.py    # Multi-target compile evidence
│   └── run_simulation_evals.py  # Tiered static/build/Wokwi evidence runner
├── sim/                         # Wokwi fixtures and automation scenarios
├── evals/                       # Scenarios, fixtures, results, fresh review
├── references/boards/           # Board-family facts and source links
├── references/parts/            # Curated, source-backed part catalog
└── skills/                      # 27 skills; catalog/index.json is the index
    ├── embedded-project-router/ # routing, durable loop, evidence ledger
    ├── hardware-selection-and-layout/
    ├── analog-front-end-design/
    ├── power-rail-design/
    ├── runtime-and-control/
    ├── arduino-cli-skill/
    └── ...                      # Each skill owns its own SKILL.md/resources
```

## Plugin Packaging And Evaluation

`skills/` is the only content source of truth. The root `plugin.json`,
`.codex-plugin/`, `.claude-plugin/`, `.cursor-plugin/`, marketplace manifests,
and `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` files are host adapters or routing
wrappers. Do not duplicate skill bodies in them. See
[docs/plugin-distribution.md](docs/plugin-distribution.md) for install commands.

For local development, validate the package before publishing:

```bash
uv run --frozen python scripts/validate_agent_skills.py
uv run --frozen python scripts/validate_arduino_skill_contract.py
uv run --frozen python scripts/validate_arduino_plugin.py
uv run --frozen python scripts/run_arduino_evals.py
uv run --frozen python -m unittest discover -s tests -p test_embedded_workflows.py
c++ -std=c++17 -Wall -Wextra -Werror tests/lease_guard_test.cpp -o /tmp/lease-test
/tmp/lease-test
git diff --check
```

The C++ command uses a POSIX compiler host. On Windows, use an available C++17
compiler and a local output path; that host execution has not been verified.
For the two reviewed, non-actuating compile fixtures:

```bash
uv sync --frozen --group firmware
uv run --frozen --group firmware platformio run --project-dir tests/fixtures/mixed-frameworks/arduino -e arduino-n16r8
uv run --frozen --group firmware platformio run --project-dir tests/fixtures/mixed-frameworks/native -e native-n16r8
```

The retained 20 deterministic contract cases and the new parser/trace tests
check bounded software behavior. They do not prove wiring, RF performance,
actuator stopping, OTA power-failure recovery or deployment. The seven frozen
prompts in `evals/embedded-heldout.json` are a small routing probe, not an
activation-accuracy benchmark. See the current
[acceptance record](docs/research/2026-10-15-plugin-evolution.md).

Use the repository validators for this layout. Some third-party skill-package
helpers assume `.agents/skills` and a different plugin identity; those are not
valid substitutes for this package's canonical `skills/` tree. An available
host creator validator is optional; record its absence instead of claiming it
ran.

## Creating a New Skill

### Step 1: Plan Your Skill

Answer these questions:
- **Problem:** What does this skill teach or solve?
- **Exact target:** board/revision, MCU, pins, memory, peripherals, voltage,
  current, protocols, and recovery path?
- **Toolchain:** Arduino IDE, Arduino CLI, PlatformIO, or vendor-specific tool?
- **Versions:** host, framework/board package, compiler, libraries, and upload tool?
- **Complexity:** Beginner, intermediate, or advanced?
- **Dependencies:** What libraries or hardware required?

### Step 2: Create the Folder

```bash
mkdir -p skills/my-skill-name/scripts
mkdir -p skills/my-skill-name/references
```

### Step 3: Write SKILL.md

Use this template (also in [CONTRIBUTING.md](CONTRIBUTING.md)):

```yaml
---
name: my-skill-name
description: Explain what the skill does and when to use it. Include concrete trigger phrases when helpful.
compatibility: Optional. Include only if the skill has specific runtime or tool requirements.
---
```

Recommended body shape:

- concise overview
- workflow or checklist
- examples
- targeted references to `references/...`, `scripts/...`, or `assets/...`
- verification and failure notes

Use [the shared Arduino skill contract](docs/arduino-skill-contract.md) for
assumptions, required tools and versions, implementation steps, evidence stages,
limitations, recovery, and security. Keep detailed board or toolchain branches
in directly linked references.

### Step 4: Add Code Examples

Place working code in `SKILL.md` Implementation section. Ensure:
- ✅ Compiles without warnings
- ✅ Uses `unsigned long` for timing
- ✅ Bounds checking on arrays
- ✅ F() macro on UNO for strings
- ✅ No hardcoded pins (use config.h)

### Step 5: Create Python Scripts (Optional)

If adding automation scripts:

```python
#!/usr/bin/env python3
# /// script
# requires-python = ">=3.8"
# dependencies = [
#   "requests",  # Add dependencies here
# ]
# ///

"""Generate my-skill artifacts."""
import argparse

def main():
    parser = argparse.ArgumentParser(description="Generate my-skill code")
    parser.add_argument("--board", choices=["uno", "esp32", "rp2040"], required=True)
    args = parser.parse_args()
    
    print(f"Generating for {args.board}...")
    # Your logic here

if __name__ == "__main__":
    main()
```

**Key points:**
- PEP 723 frontmatter with inline dependencies
- No external `requirements.txt`
- Run with: `uv run script.py` or `python script.py`
- Always include `--help` support

### Step 6: Test Thoroughly

Before submitting:

```bash
# Test code compiles
# Copy code from SKILL.md into Arduino IDE
# Test on each supported platform

# For Python scripts
uv run scripts/resolve_board_profile.py --help
python scripts/resolve_board_profile.py --query "ESP32-C5 DevKitC" --purpose pin
```

### Step 7: Submit a Pull Request

1. Push to your fork: `git push origin skills/my-skill-name`
2. Create PR with title: `feat(skill): my-skill-name — [description]`
3. Run the repo-local validator and any affected scripts before opening the PR
4. Wait for review and feedback

See [CONTRIBUTING.md](CONTRIBUTING.md#pull-request-workflow) for full details.

## Running Automation Scripts

### Code Generator

Generate Arduino code snippets for common patterns:

```bash
# Interactive mode (prompts for options)
uv run skills/runtime-and-control/scripts/generate_snippet.py

# Batch mode (specify all options)
uv run skills/runtime-and-control/scripts/generate_snippet.py \
  --board esp32 \
  --pattern "wifi-state-machine" \
  --output my_sketch.ino

# List supported patterns
uv run skills/runtime-and-control/scripts/generate_snippet.py --help
```

**Patterns:**
- timer, scheduler, state-machine, adc-filter
- button-debounce, i2c-scanner, csv-logger
- eeprom-manager, wifi, hardware-detect

**Boards:**
- uno (Arduino UNO/Nano, 2KB SRAM)
- esp32 (ESP32, 520KB SRAM)
- rp2040 (RP2040, 264KB SRAM)

### Project Builder

Scaffold complete Arduino projects:

```bash
# Interactive mode
uv run skills/build-and-project-workflow/scripts/scaffold_project.py

# Batch mode
uv run skills/build-and-project-workflow/scripts/scaffold_project.py \
  --type "environmental-monitor" \
  --board "esp32" \
  --output "my_project"

# List supported types
uv run skills/build-and-project-workflow/scripts/scaffold_project.py --help
```

**Project Types:**
- environmental-monitor (sensors + data logging)
- robot-controller (motors + sensors + state machine)
- iot-device (WiFi + cloud communication)

## Design Principles Reference

All code must follow the 3 core rules in [docs/design-principles.md](docs/design-principles.md):

### Rule 1: Verifiable Output
- Code must produce observable results
- Serial.print/println for text
- LED blinking for visual feedback
- Motor spinning for physical feedback

### Rule 2: Avoid delay() Blocking
- Only non-blocking patterns
- Use millis() for timing
- Use state machines for sequences
- Use event-driven architecture

### Rule 3: Hardware Abstraction
- Pin definitions in config.h, never hardcoded
- Platform-specific code in #ifdef blocks
- Graceful degradation on limited platforms

## Testing Your Changes

### Manual Verification

1. **Build proof:**
   ```bash
   # Copy code into Arduino IDE
   # Select board: Tools > Board > [Your Board]
   # Click Verify (Ctrl+R)
   # Record the exact target, versions, build flags, and output.
   ```

2. **Upload and hardware proof:**
   ```bash
   # Upload to board
   # Open Serial Monitor (Tools > Serial Monitor, 9600 baud)
   # Verify output matches expected behavior
   ```

3. **System and deployment proof:**
   - Test representative integrated behavior and failure conditions
   - Test update, rollback, and recovery when the device is connected or field deployed
   - Document every unverified stage and exact target limitation

### Linting (Optional)

If you have linting tools:

```bash
# YAML validation
python3 scripts/validate_agent_skills.py
python3 scripts/validate_arduino_skill_contract.py

# Markdown validation
markdownlint SKILL.md

# Python linting
python -m pylint scripts/generate_*.py
```

## Common Development Tasks

### Adding a Skill Variant

To add a new platform variant to an existing skill:

1. Update the `description` and any required support references
2. Add platform-specific code in #ifdef blocks
3. Test on new platform
4. Update Integration Notes

### Updating Documentation

1. Edit the file directly
2. Test Markdown rendering: `markdownlint file.md`
3. Commit and create PR

### Reporting Issues

Found a bug? Help us improve:

1. Check [existing issues](https://github.com/wedsamuel1230/embedded-engineering-skills/issues)
2. Open a new issue or discussion with the relevant reproduction details
3. Include platform, board, and reproduction steps

## Frequently Asked Questions

**Q: Can I use delay() for timing?**
A: No. Use millis() and state machines instead. delay() blocks all other code.

**Q: What's config.h?**
A: A header file with board-specific pin definitions. Prevents hardcoding pins.

**Q: Do I need to test on all board families?**
A: No. Test the exact target and toolchain in scope, then document every
unverified board, framework, and proof stage clearly.

**Q: Can I use external libraries (e.g., Adafruit)?**
A: Yes, but document in SKILL.md and verify they work on target platforms.

**Q: How do I handle memory constraints on UNO?**
A: Use F() macro for strings, limit arrays, avoid serial prints in loops.

## Resources

- **[README.md](README.md)** — Main project documentation
- **[docs/design-principles.md](docs/design-principles.md)** — Design principles
- **[CONTRIBUTING.md](CONTRIBUTING.md)** — Contribution guidelines
- **[CHANGELOG.md](CHANGELOG.md)** — Version history
- **[Arduino Reference](https://www.arduino.cc/reference/)** — Arduino API docs
- **[PlatformIO](https://platformio.org/)** — Alternative IDE with better testing

## Need Help?

- Check existing [issues](https://github.com/wedsamuel1230/embedded-engineering-skills/issues)
- Read [CONTRIBUTING.md](CONTRIBUTING.md#questions)
- Ask in a GitHub [discussion](https://github.com/wedsamuel1230/embedded-engineering-skills/discussions)

---

**Happy developing!** 🚀
