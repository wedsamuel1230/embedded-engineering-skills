# Simulation evidence pipeline

Status: proposed and partially implemented (2026-12-06)
Scope: executable evidence between host tests and physical hardware for the
skills in this repository.

## Question

How should this repository prove that generated firmware and wiring advice
actually run, when no board is attached, without mistaking a compile log or a
model for physical hardware?

## Method

Primary documentation and public example repositories were read for Wokwi,
Renode, Zephyr Twister, ESP-IDF pytest-embedded, PlatformIO unit testing, and
Arduino CLI. Claims below name the source; no simulator was treated as a
substitute for target evidence.

## Industry practice

| Simulator / runner | Layer | Targets in scope | How CI uses it | Evidence produced | Known limits |
|---|---|---|---|---|---|
| Wokwi CI | Board-level | AVR, ESP32 family, RP2040/Pico, STM32 | `wokwi-cli` locally, `wokwi/wokwi-ci-action@v1` on GitHub Actions | Serial assertions, virtual buttons/sensors, pin checks, screenshots, VCD, ESP-IDF heap samples | Cloud simulation, 5-minute session cap on free/hobby plans, model-specific peripherals, no analog/EMC/thermal proof |
| Renode | System-level | ARM and RISC-V, multi-core, multi-node | `renode-test`, Renode GitHub Action | Deterministic multi-node system behavior, UART/GPIO/peripheral traces | Board models must exist; setup and scripting cost |
| QEMU | System-level | ARM/RISC-V boards | Zephyr Twister, ESP-IDF `pytest-embedded` | Boot and test results on emulated machines | Limited board/peripheral coverage |
| PlatformIO Unity | Host / unit | Host and embedded targets | `pio test -e native`, `pio test -e <env>` | Pure logic and driver behavior | No wiring, voltage, or real-time proof |
| Arduino CLI | Build | All installed Arduino cores | `arduino-cli compile --fqbn ... --output-dir ...` | Exact-FQBN compile and image size | No runtime behavior |

Adoption signals:

- **Consumer electronics:** Google's ChromeOS embedded-controller test suite
  runs in Renode for consumer products
  ([Google Open Source Blog, 2023](https://opensource.googleblog.com/2023/08/chromeos-ec-testing-suite-renode-for-consumer-products.html)).
- **Semiconductor / edge AI:** Analog Devices uses Renode to accelerate
  embedded software development
  ([Antmicro, 2026](https://antmicro.com/blog/2026/09/how-adi-is-leveraging-renode-to-accelerate-embedded-intelligence)).
- **Automotive:** Antmicro runs heterogeneous, multi-node automotive scenarios
  in Renode
  ([Antmicro, 2023](https://antmicro.com/blog/2023/12/multi-node-development-in-renode-for-automotive-use-cases)).
- **RTOS ecosystem:** Zephyr's Twister runs test suites on QEMU, native
  simulators, and emulators, selected per `testcase.yaml`
  ([Zephyr Twister](https://docs.zephyrproject.org/latest/develop/twister)).
- **Vendor SDK:** Espressif's `pytest-embedded` provides QEMU target testing
  and the ESP-IDF CI workflow
  ([pytest-embedded-qemu](https://docs.espressif.com/projects/pytest-embedded/en/latest/apis/pytest-embedded-qemu.html),
  [ESP-IDF pytest guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/contribute/esp-idf-tests-with-pytest.html)).
- **Prototyping / education:** Wokwi maintains CI examples for Pico SDK,
  PlatformIO ESP32, STM32 HAL, ESP32-C6 I2C, and ESP32-S3 heap leaks
  ([Wokwi GitHub Actions](https://docs.wokwi.com/wokwi-ci/github-actions#examples)).

Wokwi names its methodology **Wokwi in the Loop (WITL)**: run firmware on a
modeled board, drive virtual inputs, and assert serial output, between host
unit tests and real hardware
([Wokwi CI introduction](https://docs.wokwi.com/wokwi-ci/getting-started)).

## What each layer proves

| Layer | Proves | Does not prove |
|---|---|---|
| Static contract | Files, routes, fixtures, and declared evidence agree | Anything executes |
| Host tests | Pure logic, parsers, filters, state machines | Pin mux, voltage, timing under load |
| Exact-target build | Source and dependencies compile for the named FQBN/environment | Upload, runtime, wiring |
| Board simulation | Modeled GPIO, serial, buses, and UI behavior | Regulator, clone, EMI, thermal, analog fidelity |
| System simulation | Multi-node/RTOS integration on modeled machines | Physical assembly or field reliability |
| Target / HIL | Observed voltage, current, timing, and runtime on the real board | Field reliability unless loaded |

The repository's shared contract already separates build, upload, hardware,
system, and deployment proof
([`docs/arduino-skill-contract.md`](../arduino-skill-contract.md)). This note
adds simulation as an explicit layer instead of letting "it ran in a simulator"
silently stand in for hardware proof.

## Proposed tiers

| Tier | Name | Tool | Runtime | Gate |
|---|---|---|---|---|
| T0 | Static contract | `scripts/validate_*.py`, fixture validators | < 5 s | Every PR |
| T1 | Host behavior | `unittest`, PlatformIO `native`, host C++ tests | Seconds | Every PR |
| T2 | Exact-target build | `arduino-cli compile`, `pio run` | Tens of seconds | Every PR touching firmware generators |
| T3 | Board simulation | Wokwi CLI / Wokwi CI action | 5–30 s simulated | PR when `WOKWI_CLI_TOKEN` exists; nightly |
| T4 | System simulation | Renode, QEMU, Zephyr Twister | Minutes | Nightly / release for supported platforms |
| T5 | Target and HIL | Real board, meter, scope, self-hosted runner | Human-owned | Release acceptance; never inferred |

Rules:

1. A higher tier never retroactively proves a lower tier was skipped.
2. A simulator result records model, version, scenario, and serial artifact.
3. T5 remains a physical gate with a concrete measurement question; simulation
   never closes it.
4. T3 failures block a release that claims simulation evidence, but T3 success
   does not claim hardware success.

## Implementation in this repository

```
sim/
  esp32-blink/
    manifest.json          # board, FQBN, timeout, claims, serial expectations
    wokwi.toml             # firmware/ELF paths produced by arduino-cli
    diagram.json           # Wokwi circuit: ESP32 DevKit V1, button, LED
    button.test.yaml       # automation scenario
    esp32_blink/           # Arduino sketch
scripts/run_simulation_evals.py
tests/test_run_simulation_evals.py
.github/workflows/simulation.yml
```

Runner stages:

```bash
# T0: static fixture contract only, no toolchain or network
python3 scripts/run_simulation_evals.py --check

# T0 + T2: exact-FQBN compile
python3 scripts/run_simulation_evals.py --compile

# T0 + T2 + T3: requires wokwi-cli and WOKWI_CLI_TOKEN
python3 scripts/run_simulation_evals.py --simulate --require-simulation
```

Exit codes: `0` when no check failed and required stages ran; `1` when a check
failed or `--require-simulation` was set and simulation was blocked/skipped.
Results carry timestamp, git commit, dirty flag, Python version, and tool
versions so a snapshot is traceable.

The GitHub workflow installs the ESP32 core, always runs T0+T2, and runs T3
only when the `WOKWI_CLI_TOKEN` secret is present. Fork pull requests do not
receive repository secrets, so they still get static and build evidence without
silently claiming simulation.

### Quota and cost

Wokwi's free tier allows 50 simulation minutes per rolling 30 days and a
5-minute wall-clock session
([Wokwi limits](https://docs.wokwi.com/wokwi-ci/getting-started#simulation-time-and-limits)).
One 15-second fixture run is 0.25 minutes. Nightly runs for 30 days cost about
7.5 minutes; three fixtures cost about 22.5 minutes, still inside the free
tier. `--timeout` bounds each test and prevents a hung scenario from consuming
the session cap.

## Failure modes and mitigations

| Risk | Mitigation |
|---|---|
| Firmware uploaded to a cloud simulator | Use only public fixtures; for customer firmware request on-premise Wokwi deployment or keep T3 out |
| Token leaked or over-scoped | Repository secret only; never print the value; runner reports `set`/`unset` only |
| Fork PR cannot simulate | Workflow skips T3 explicitly; job still runs T0+T2; no false pass |
| Scenario API is alpha | Pin the CLI version in CI; keep static validation and compile fallback |
| Simulator differs from the board | `manifest.json` lists `does_not_prove`; T5 remains open |
| Flaky timing | Wait on serial markers, not fixed delays, except the minimum input hold |
| Snapshot drift | Results include timestamp, commit, dirty flag, fixture hash, and tool versions |

## Phased plan

| Phase | Work | Exit criterion |
|---|---|---|
| P0 (this change) | Wokwi fixture, tiered runner, unit tests, token-gated CI | `--check` and `--compile` pass locally; `--simulate` reports `blocked` without a token |
| P1 | Add token, run T3 nightly, store results as CI artifact | Three consecutive green T3 runs on the same fixture |
| P2 | Add Renode/QEMU fixtures for STM32/Zephyr/Pico paths already present in the skill set | A system-tier test fails when a modeled peripheral regresses |
| P3 | Add a self-hosted HIL runner for one exact board | Target observations attach to a loop-engine ledger entry |
| P4 | Extend T3 to serial-monitor, I2C, and non-blocking scenarios | Each claimed skill has a scenario whose failure is meaningful |

Verification update 2026-12-06: three consecutive real T3 runs passed after moving the
button assertion before the release step. The scenario now waits for the serial
line immediately after the press; a `wait-serial` placed after a later step can
miss a line that already printed.


## Recommendation

Adopt T0–T3 now. Treat Wokwi as the cheap board-level tier, Renode/QEMU as the
system tier when a fixture needs RTOS or multi-node behavior, and keep physical
acceptance human-owned. Compile-only evidence remains useful but is not
simulation evidence, and simulation evidence is not hardware evidence.

## References

- Wokwi CI introduction and limits: https://docs.wokwi.com/wokwi-ci/getting-started
- Wokwi CLI usage: https://docs.wokwi.com/wokwi-ci/cli-usage
- Wokwi automation scenarios: https://docs.wokwi.com/wokwi-ci/automation-scenarios
- Wokwi project configuration: https://docs.wokwi.com/vscode/project-config
- Wokwi GitHub Actions: https://docs.wokwi.com/wokwi-ci/github-actions
- Renode GitHub Action: https://antmicro.com/blog/2024/10/renode-github-action-for-automated-testing-in-simulation
- Zephyr Twister: https://docs.zephyrproject.org/latest/develop/twister
- ESP-IDF pytest: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/contribute/esp-idf-tests-with-pytest.html
- PlatformIO Unity: https://docs.platformio.org/en/latest/advanced/unit-testing/frameworks/unity.html
