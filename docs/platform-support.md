# Embedded Engineering Skills platform coverage

Package/repository identity: `embedded-engineering-skills` (3.0.0).
Four additional platform procedures have dedicated build fixtures; exact
coverage does not imply all boards or host combinations work. Rust is deferred.
The 3.0 board profiles for ESP32-C5, ESP32-H2, ESP32-P4X, and Raspberry Pi CM5 are
reference-only: they carry source-backed facts and no executed build.

| Framework/target | Procedure and fixture | Evidence scope |
|---|---|---|
| Arduino-ESP32 3.3.8 / ESP32-S3 DevKitC-1 N16R8 | existing pinned pioarduino fixture | macOS compile from 1.9 work; unchanged firmware input |
| ESP-IDF 6.0.1 / DevKitC-1 N16R8 | existing PlatformIO 7.0.1 fixture | macOS compile from 1.9 work; unchanged firmware input |
| STM32Cube F4 1.28.3 / Nucleo F401RE | stm32-development; platform fixture | macOS cross-compile, exact resolved packages in acceptance record |
| Zephyr 4.3.0 / Nucleo F401RE | zephyr-development; PlatformIO fixture | result and resolved modules recorded in acceptance record; west procedures separately sourced |
| Pico SDK 2.2.0 / RP2040 pico | pico-sdk-development; native CMake fixture | macOS ELF build, USB/UART stdio disabled |
| MicroPython v1.26.1 / Unix minimal with Darwin pthread option | micropython-development; native Make fixture | macOS interpreter build + smoke; not MCU pin/driver proof |
| MicroPython / ESP32, STM32, RP2 | port/board-specific instructions + mpremote 1.26.0 host tool | no MCU firmware/device session claimed by Unix smoke |
| Other Arduino AVR/Renesas/RP2040 | retained board/skill references | reproduce requested exact FQBN/core/library build |

## 3.0 board profiles: reference-only until a build exists

| Target | Profile | Status | What is missing |
|---|---|---|---|
| ESP32-C5-DevKitC-1 v1.2 | `references/boards/esp32-c5-devkitc-1.md` | reference-only | no fixture, no upload, no RF measurement |
| ESP32-H2-DevKitM-1 | `references/boards/esp32-h2-devkitm-1.md` | reference-only | no fixture, no 802.15.4 link measurement |
| ESP32-P4X-Function-EV-Board | `references/boards/esp32-p4x-function-ev-board.md` | reference-only | no fixture, no display/camera pipeline evidence |
| Raspberry Pi CM5 on CM5 IO Board | `references/boards/raspberry-pi-cm5.md` | reference-only | no image, no latency or thermal measurement |

The compile matrix adds three build-stage targets: `snippet-i2c-unor4`
(`arduino:renesas_uno:minima`), `project-robot-rp2040`, and
`project-iot-esp32c3`. A passing compile is build evidence for that FQBN or
PlatformIO environment only; it proves nothing about upload, pins, or behavior.

## 3.0 platform-level skills

The nine new domains (`analog-front-end-design`, `power-rail-design`,
`signal-integrity-review`, `emc-precompliance`,
`board-bringup-and-production-test`, `safety-hazard-analysis`,
`secure-update-and-keys`, `industrial-fieldbus`, `linux-sbc-runtime`) are
platform-neutral procedures plus one standard-library artifact each. They make
no target claim; a measurement on a named board is what promotes their output.

## Evidence and promotion

Reference guidance includes official source/version and an exact target when
known. Build/host validation names the fixture, source/tool versions, inputs,
command and exit. Hardware validation needs dated measurements for that exact
board and behavior. A debugger connection, successful build, USB enumeration
or Unix interpreter run does not establish actuator, bus, timing or OTA safety.

See [fixture commands](../tests/fixtures/platforms/README.md),
[research](research/2026-10-15-platform-expansion.md), and
[2.0 acceptance record](research/2026-10-15-platform-expansion-implementation.md).
Windows/Linux CI definitions are intended tests until executed. No powered
hardware, RF latency/loss, actual flash recovery or Windows build claim is made.

## Catalogue and routing

[Category folders](../catalog/README.md) group platforms, debugging/recovery,
build/workflow, runtime/connectivity, hardware/power, sensors/memory and docs.
Entrypoints remain flat `skills/<name>/SKILL.md` for portable host discovery.
A platform route never supplies a missing pin map or probe identity.
