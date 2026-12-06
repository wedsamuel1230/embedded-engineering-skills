---
name: runtime-and-error-diagnostics
description: Own runtime log reading, compiler and upload error explanation, memory and timing diagnosis, and RAM/flash budgeting for embedded firmware. Use when a build fails, an upload fails, a serial log looks wrong, the device runs out of memory, or timing jitter must be explained.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - compile error or upload error message
    - serial output is garbage or silent
    - out of memory, heap, or stack overflow
    - jitter, dropped ticks, or a stalled task
    - read this log and tell me what failed
    - memory budget for flash, RAM, or OTA slots
---

# Runtime and Error Diagnostics

Five questions that look different and share one method: keep build, device, and
physical evidence separate, change one causal variable, and say where the
evidence stops.

Read `../../docs/arduino-skill-contract.md` first.

## Logs

Capture raw bytes first: port, baud, DTR/RTS behavior, and whether the board is
a native USB device or a UART bridge. Uncleared boot output, a reset loop, and a
wrong baud rate produce the same garbage. Keep the unfiltered log from first boot
as the reference capture and record the exact build that produced it.

Prefer structured lines that survive parsing, for example
`level=INFO event=boot board=uno-r4 fw=0.3.1`, over prose. Redact secrets,
passwords, tokens, and private network identifiers before sharing a log, and never
copy a credential into a fixture. Detail: `references/serial-and-runtime-logs.md`.

## Compiler and upload errors

Classify before suggesting a fix:

| Class | Signature | First check |
|---|---|---|
| Missing header/library | `fatal error: X.h: No such file` | installed core/library and include path for that FQBN |
| API drift | `no matching function`, deprecated | core/library version versus the code's target |
| Board/FQBN mismatch | pin or register undefined | exact FQBN and variant, not a similar board |
| Linker | `undefined reference`, region overflow | declared vs defined symbols, linker script, partition table |
| Upload transport | `avrdude`/`esptool` failure, port busy | boot mode, port ownership, cable, driver |
| Permission | `Permission denied` on the port | OS group, another process holding the port |

Never format the same error into a different error. Detail and the full catalogue:
`references/compiler-and-upload-errors.md`.

## Memory

Budget separately: static data, code/flash, heap, task stacks, interrupt state,
filesystem, bootloader, and both OTA slots. Capture compiler size output, minimum
free heap, largest free block, stack high-water marks (in the port's units), queue
depth and drops, and allocation failures under representative load. A free-heap
total does not prove an allocation fits; fragmentation and DMA-capable internal
memory are separate constraints. Every budget needs a margin and a failure
response, and runtime memory evidence must name the exact target and version. On
AVR keep literals in flash with `F()` and prefer bounded buffers; on ESP32 and
RP2040 still bound every buffer and distinguish heap, stack, flash, and
filesystem. Detail: `references/memory-budgeting.md`.

## Timing

Separate release interval, execution duration, blocking duration, data age, and
interrupt latency. Tracing and synchronous logging change the measurement —
compare with tracing on and off. Record the clock basis, wrap behavior, and missed
samples. Check lock order and priority inheritance before touching priorities;
never hide a deadlock behind a spin loop. Detail:
`references/memory-and-timing.md`.

## Core rules

- Preserve the failing build and the exact versions before editing anything.
- One change per iteration; a fixed symptom with an unexplained cause is not a fix.
- A debugger or log line is evidence about that session, not proof of the field
  behavior.
- Do not raise a buffer size, heap size, or task priority to mask an unbounded
  path; bound it and prove the maximum.

## Ownership

`fault-and-boot-recovery` owns panics, fault registers, boot loops, and flash
recovery. `interface-and-bus-debugging` owns a bus that does not answer.
`runtime-and-control` owns the revised timing design; `quality-and-testing` owns
the test that closes the finding. `build-and-project-workflow` owns build
configuration and dependency choice.

## Verification

Name the target, core/framework and tool versions, the failing command, and the
observed output. State which layer the evidence reaches, and keep runtime and
hardware claims at their own stage.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
