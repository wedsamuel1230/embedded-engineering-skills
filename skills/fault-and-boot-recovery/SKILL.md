---
name: fault-and-boot-recovery
description: Own panic and fault-register decoding, boot loop and flash recovery, and SWD/JTAG probe debugging for embedded targets. Use when a device panics, resets repeatedly, will not boot, has a locked or corrupted flash, or needs a debugger session.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - HardFault or panic decode
    - reset loop or will not boot
    - flash a bricked or locked board
    - SWD or JTAG probe will not attach
    - readout protection or image load address
    - reset reason after hours of running
---

# Fault and Boot Recovery

Three stages of the same failure: the device faults, it will not boot, or it
cannot be written. Recovery is destructive by default, so the first rule is to
preserve evidence and the second is to choose the least destructive action the
exact target supports.

Read `../../docs/arduino-skill-contract.md` first.

## Panic and fault decode

Preserve the original log or register dump, reset reason, exact ELF/map,
revision, build options, and architecture **before** rebooting or rebuilding.
Never symbolize against a newer binary because the filename matches.

```bash
uv run scripts/decode_cortex_fault.py CAPTURE.json
python3 scripts/soak_report.py serial.log --min-heap 60000
addr2line -pfiaC -e build/app.elf <pc>
```

`decode_cortex_fault.py` covers ARMv7-M (Cortex-M3/M4/M7) and reports set bits,
valid fault addresses, and unresolved causes. It does not read hardware, and a
stacked PC is not automatically the initiating instruction. Cortex-M0/M0+ and
ARMv8-M have different fault facilities; Xtensa/RISC-V panics need the vendor
decoder. Check precise versus imprecise bus errors, failed stack/unstack, and
whether MMFAR/BFAR are valid before treating an address as evidence. A HardFault
escalation is not a root cause. Detail:
`references/panic-and-fault-decode.md`, `references/esp32-coredump.md`.

`soak_report.py` fails on unexpected resets, brownouts, panics, watchdog resets, a
heap floor, or a missing boot identity. A cold-boot `POWERON_RESET` is normal.

## Boot and flash

1. Identify board/chip, boot chain, image format, flash map, security state, and
   intended firmware.
2. Inspect ELF/bin/hex/UF2 metadata offline and compare partition and linker
   addresses, vector-table placement, slot limits, and image headers against the
   exact target. File extension and length do not establish a load address.
3. Check supply, reset, boot straps, and host port/probe ownership separately.
4. Choose the least destructive recovery the board supports. Mass erase,
   unprotect, factory reset, fuse change, and bootloader replacement have
   different effects and are never an automatic first repair.
5. Protect calibration, provisioning, user files, and keys. A failed upload never
   authorizes removing protection or bypassing signature and anti-rollback
   checks.
6. Verify after reset with the same artifact identity. Detail:
   `references/boot-and-flash-recovery.md`,
   `references/workflow-boot-flash-recovery.md`.

## Probe sessions

Confirm MCU/core, board and probe revision, target reference voltage, SWD/JTAG
wiring, probe serial, server/runner version, and the exact ELF. Inspect the
existing launch config or runner instead of guessing an OpenOCD board file; bind
the server to loopback and select the probe explicitly. Attach, reset,
breakpoint, and register writes can halt or change the target — a debugger
connection is not read-only, so stop or disable actuators with the target owner
first. Use named hypothesis checks: PC and backtrace, disassembly at the fault,
registers and stack bounds, watchpoint on a suspected overwrite. Optimized code
can inline away variables, so keep the failing binary. `load`, `program`, erase,
and unprotect are separate writes and never belong in an attach-only recipe.
Detail: `references/probe-debugging.md`,
`references/workflow-probe-debugging.md`.

## Ownership

`runtime-and-error-diagnostics` owns logs, compiler errors, and memory/timing;
`interface-and-bus-debugging` owns bus and circuit faults;
`connectivity-and-deployment` owns update-slot and persistent-schema
compatibility; `secure-update-and-keys` owns key and anti-rollback state during
recovery.

## Verification

Return the evidence preserved, the exact artifact/target/address, the commands
actually run and their effect, and a separate post-reset verification. If a stage
was not run, say so.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
