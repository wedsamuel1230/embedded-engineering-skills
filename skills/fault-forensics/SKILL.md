---
name: fault-forensics
description: Analyze embedded panic logs, Cortex-M fault registers, core dumps, reset reasons and long-run soak failures against the matching firmware ELF. Use when requests involve HardFault, BusFault, UsageFault, panic, brownout, watchdog, hang, or a device that dies after hours; no unsupported CPU decoding.
metadata:
  triggers: "Fault Forensics, embedded diagnosis, reset reason, panic, Guru Meditation, brownout, watchdog, soak test, device dies after a day"
---

# Fault Forensics

Read [the shared embedded contract](../../docs/arduino-skill-contract.md) and
keep source/build, device and physical evidence separate.

Read [capture and architecture](references/workflow.md). Preserve the original
log/register dump, reset reason, exact ELF/map, revision, build options and
architecture before rebooting or rebuilding. Never symbolize against a newer
binary merely because its filename matches.

For ARMv7-M Cortex-M3/M4/M7, run the offline
`uv run scripts/decode_cortex_fault.py CAPTURE.json` on the documented schema. It
reports set bits, valid fault addresses and unresolved cause. It does not read
hardware or establish that a stacked PC identifies the initiating instruction.
Cortex-M0/M0+ and ARMv8-M have different fault facilities; ESP32 Xtensa/RISC-V
panic formats use the matching vendor decoder instead.

Correlate CFSR/HFSR, stack-frame integrity, EXC_RETURN and the matching ELF.
Check precise versus imprecise bus errors, failed stack/unstack, and valid
MMFAR/BFAR bits before treating an address as evidence. A HardFault escalation
is not a root cause. Use the selected toolchain `addr2line` offline and retain
its version and unknown-address output.

## Reset and soak failures

Use `arduino-serial-monitor` for ordinary capture. Use this path when the log
contains a reset, panic, watchdog, brownout, hang, or a failure that appears
only after hours. Use `field-power-and-connectivity-triager` when the failure
follows the power or network path.

1. Capture a boot-to-failure log with boot identity, reset reason, heap floor,
   brownout, and watchdog lines.
2. Audit the log:

   ```bash
   python3 scripts/soak_report.py serial.log --min-heap 60000
   ```

   A cold-boot `POWERON_RESET` is not a fault. The report fails on unexpected
   resets, brownouts, panics, watchdog resets, a heap floor, or a missing boot
   identity.
3. Decode a panic with the ELF of the exact build:
   `addr2line -pfiaC -e build/app.elf <pc> ...`. For a flash coredump, use
   `references/esp32-coredump.md` and keep the matching ELF.
4. Reproduce with a Wokwi scenario before changing code. The failing build must
   fail the scenario, and the fixed build must pass it.
5. Ask a physical gate for the measurement that only the board can provide:
   rail voltage at boot, reset line, or current peak.

### Evidence

- boot ID and firmware identity
- reset reason counts, excluding expected power-on/sw reset
- minimum heap and sample count
- brownout and watchdog counts
- panic text plus decoded source line
- failing scenario and passing regression scenario
- physical measurement or explicit `blocked: <reason>`

### Anti-rationalization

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

See [platform coverage](../../docs/platform-support.md) for the exact tested
combination. A source procedure is not a claim that every target was tested.
