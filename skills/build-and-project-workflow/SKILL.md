---
name: build-and-project-workflow
description: Own mixed-framework build intake, project scaffolding, and dependency selection for Arduino, PlatformIO, ESP-IDF, Zephyr, STM32Cube, Pico SDK and MicroPython requests. Use when a request must produce or inspect a project, choose a library, or decide which build manager owns the target.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - scaffold a project or generate a sketch skeleton
    - PlatformIO vs Arduino CLI vs native SDK
    - which library should I use
    - inspect an existing embedded build
    - dependency, version, or license choice
    - CI build matrix for an embedded project
---

# Build and Project Workflow

One owner for three decisions that used to be spread over three skills: what
framework and manager the project really uses, what files the project starts
with, and which dependency version is allowed in. A framework name is neither
target support nor a successful build.

Read `../../docs/arduino-skill-contract.md` first: it fixes the evidence stages,
the toolchain branches, and the required output sections.

## Intake

Record before writing a file:

- exact board/carrier revision, module suffix, flash and PSRAM population;
- framework and build manager (Arduino IDE, Arduino CLI, PlatformIO, ESP-IDF,
  Zephyr/west, STM32Cube, Pico SDK CMake, MicroPython port);
- host OS, compiler, SDK/board-package versions, dependency versions;
- the program set in scope and the environment names that must build;
- whether execution is authorized, or inspection only.

Never translate one manager's command into another silently. A ROM bootloader
technique is not a build system, and `pio run` is not `idf.py build`.

## Build intake

Run the offline inspector; it never builds, flashes, opens ports, installs
packages, or executes project scripts, and it returns argument arrays:

```bash
uv run scripts/inspect_build.py --project PATH
uv run scripts/check_memory_config.py --project PATH --profile PATH
```

Treat custom build scripts as code to review before a separately authorized
build. When PlatformIO uses `extra_configs`, `extends`, or interpolation, obtain
its native computed configuration instead of guessing, and never share a computed
config that contains credentials. For ESP32-S3 memory work, keep flash and PSRAM
as separate facts with generated-config provenance; the four allowed outcomes are
`confirmed-mismatch`, `consistent-with-inspected-evidence`, `unresolved`, and
`not-applicable`. Detail: `references/build-intake.md`.

## Project scaffolding

```bash
uv run --no-project scripts/scaffold_project.py --type environmental --board esp32 --name "WeatherStation"
uv run --no-project scripts/scaffold_project.py --type robot --board rp2040 --output ./my-robot
```

Boards: `uno`, `esp32`, `rp2040`, `esp32c3`, `esp32c6`, `esp32s3`,
`arduino_nano_esp32`. Types: `environmental`, `robot`, `iot`. The generator keeps
`config.h` out of git, never overwrites an existing local config, and writes a
PlatformIO INI whose board id matches the selected variant. Detail:
`references/project-scaffolding.md`.

## Dependency selection

A library is part of the firmware and hardware contract. Record upstream source,
release/tag, license, supported architectures, transitive dependencies, flash/SRAM
impact, blocking behavior, bus and pull-up assumptions, and error/recovery paths.
Stars and install counts are not compatibility proof, and "it worked on AVR" is
not a port. Pin the version, record the rationale, and name the unsupported
branches. Detail and the anti-rationalization table:
`references/dependency-selection.md`.

## Ownership

- `arduino-cli-skill` owns Arduino CLI commands, core installation, FQBN, and
  upload invocation. Native and mixed projects stay here.
- `hardware-selection-and-layout` resolves board identity and pins; this skill
  never makes an electrical claim from an inspector result.
- `runtime-and-control` owns scheduling and timing; `quality-and-testing` owns the
  test ladder and the claim audit.
- Platform mechanics stay in the platform skills:
  `../zephyr-development/SKILL.md`, `../stm32-development/SKILL.md`,
  `../pico-sdk-development/SKILL.md`, `../micropython-development/SKILL.md`.
  Rust has no active route.

## Verification

1. Static: the inspector's argument arrays and unresolved inheritance list.
2. Build: every declared environment compiled with its own manager, exact
   versions recorded; reuse the same matrix in CI.
3. Memory: the four memory outcomes above, never a single "fits" claim.
4. Upload, physical population, and runtime behavior stay `unverified` until
   separately evidenced.

`python3 scripts/validate_platforms.py` checks the platform support declarations.
Tests of the helper prove its output and uncertainty handling, not a firmware
build; run the trusted compile fixtures separately before claiming build proof.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
