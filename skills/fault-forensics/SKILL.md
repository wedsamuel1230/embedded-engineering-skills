---
name: fault-forensics
description: Use when an Arduino, ESP32, Pico, or other embedded device resets, hangs, browns out, panics, or fails after hours or days. Decode reset reasons and backtraces, reproduce with a simulator, audit a soak log, and separate a plausible cause from measured evidence.
metadata:
  triggers: "reset reason, panic, Guru Meditation, brownout, watchdog, soak test, device dies after a day"
---

# Fault Forensics

Diagnose a device that fails after boot, not a sketch that fails to compile.
Compile success, a plausible log line, and a photo are separate evidence.

## Boundary

Use `arduino-serial-monitor` for ordinary log capture and structured serial
output. Use this skill when the log contains a reset, panic, watchdog, brownout,
hang, or a failure that only appears after hours. Use
`field-power-and-connectivity-triager` when the failure follows the power or
network path.

## Intake

Record the exact board and revision, framework/core, power source, boot path,
firmware version, reset reason, panic text, heap samples, watchdog lines, and
how long the device ran. Keep the build artifact, not only the source, because
addresses move after a rebuild.

## Process

1. Capture a boot-to-failure log with boot identity, reset reason, heap floor,
   brownout, and watchdog lines.
2. Audit the log:

   ```bash
   python3 scripts/soak_report.py serial.log --min-heap 60000
   ```

   The report fails on unexpected resets, brownouts, panics, watchdog resets, a
   heap floor, or a missing boot identity.
3. Decode a panic with the ELF of the exact build:
   `addr2line -pfiaC -e build/app.elf <pc> ...`. For a flash coredump, use
   `references/esp32-coredump.md` and keep the matching ELF.
4. Reproduce with a Wokwi scenario before changing code. The public Wokwi
   recipes cover panic decode, scripted inputs, VCD bus capture, and GDB
   without a probe: <https://docs.wokwi.com/wokwi-ci/agent-skills>.
5. Make the failure bite: the failing build must fail the scenario, and the
   fixed build must pass it. A soak that never failed is not known to detect the
   bug.
6. Ask a physical gate for the measurement that only the board can provide:
   rail voltage at boot, reset line, or current peak.

## Evidence

- boot ID and firmware identity
- reset reason counts
- minimum heap and sample count
- brownout and watchdog counts
- panic text plus decoded source line
- failing scenario and passing regression scenario
- physical measurement or explicit `blocked: <reason>`

## Anti-rationalization

| Shortcut | Response |
|---|---|
| "The device rebooted, so it is a watchdog." | Read the reset reason before naming a cause. |
| "Free heap looked fine once." | Sample over the workload and report the floor. |
| "It works after a power cycle." | That is a symptom, not a root cause. |
| "The simulator reproduced it, so the board is fine." | Simulation proves modeled behavior only; keep the physical gate open. |
| "A photo shows the LED on." | It does not prove rail stability, timing, or current. |

## Verification

- The report has a boot identity and a reset reason.
- The failing build and the fixed build were both run.
- Heap, brownout, and watchdog claims have log lines.
- Physical-only claims remain open until measured.

## Shared output contract

Use [the shared Arduino skill contract](../../docs/arduino-skill-contract.md):
state assumptions, required tools and versions, implementation steps,
tests/evidence by proof stage, known limitations, and recovery/security notes.
