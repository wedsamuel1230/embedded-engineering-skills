---
name: runtime-and-control
description: Own code generation, non-blocking scheduling, RTOS task design, and control-loop deadline budgets for embedded firmware. Use when a request needs firmware structure, timing behavior, task and queue ownership, or generated code for a specific board pattern.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - generate a sketch or code pattern
    - avoid blocking delay in the loop
    - FreeRTOS task, queue, priority, or stack sizing
    - control loop deadline or jitter budget
    - watchdog and safe-state behavior
    - multi-task ownership on ESP32 or RP2040
---

# Runtime and Control

Runtime structure is one decision: who owns the actuator, what each activity must
finish before, and how a missed deadline is handled. Generation, scheduling, and
RTOS primitives are three surfaces of that decision.

Read `../../docs/arduino-skill-contract.md` first, and the board profile before
choosing pins, APIs, or library calls.

## Generate

```bash
uv run --no-project scripts/generate_snippet.py --list
uv run --no-project scripts/generate_snippet.py --pattern i2c --board rp2040 --output scanner.ino
```

Nine patterns (config, buttons, i2c, filtering, csv, scheduler, state machine,
hardware detection, data logging) across `uno`, `esp32`, and `rp2040`, each with a
worked example in `examples/`. The `--board` flag is a template selector, not
evidence that the code works on a similar board. Detail:
`references/code-generation.md`.

## Schedule without blocking

1. List each periodic or event-driven task with period, deadline, and worst-case
   work; name every blocking library call.
2. Replace `delay()` with wrap-safe elapsed checks:
   `if (static_cast<unsigned long>(now - last) >= period)`.
3. Model multi-step work as an explicit state machine with bounded transitions;
   no waits hidden in helpers.
4. Debounce with a stable-state timer, and bound serial parsing, retries, and
   sensor conversion waits.
5. Define watchdog ownership, output inhibit, timeout, and recovery.
6. Measure loop latency and jitter under logging, radio, storage, and actuator
   load. Detail: `references/non-blocking-patterns.md`.

## RTOS tasks

One actuator owner; other activities pass bounded data or requests to it. For
each task record period, deadline, observed worst-case run time, priority,
affinity, stack location, blocking calls, and failure response. Queue depth and
overflow policy are deliberate decisions: latest-value snapshots suit state,
lossless event order needs a different path. Keep hot control data and stacks out
of PSRAM just because it exists. Detail: `references/freertos-patterns.md`.

## Control deadlines

Produce a task/resource ownership table plus an evidence-backed timing budget.
Data age is a separate metric from task execution time. Keep I2C waits, logging,
sockets, flash/NVS writes, and unbounded allocation out of a time-sensitive tick
unless the blocking time is measured and budgeted. Reserve CPU headroom for radio,
interrupts, idle, and watchdog work. Define stale-sensor, deadline-miss, and
lost-command behavior before tuning. A sampled dashboard can miss a short
transition — use a bounded event trace when action timing matters. Detail:
`references/realtime-control.md`.

## Anti-rationalization

| Shortcut | Response |
|---|---|
| "A shorter delay is fine." | Still blocking; show the deadline and replace it. |
| "It is fast on USB power." | Measure with radio, storage, and actuators active. |
| "The enum makes it a state machine." | Require timed transitions, entry/exit, timeouts. |
| "Feed the watchdog everywhere." | Define one owner and fail-safe behavior. |
| "`millis()` never wraps." | Use unsigned subtraction and test the wrap boundary. |
| "Give it the highest priority." | Priority is not a deadline; show the budget and headroom. |

## Ownership

- `quality-and-testing` owns the test ladder and claim audit; this skill supplies
  the timing and state-machine tests.
- `connectivity-and-deployment` owns transport and OTA gates; this skill owns the
  actuator coordination around them.
- `linux-sbc-runtime` owns process-level scheduling on Linux SBCs; POSIX
  priorities do not make a control loop hard real-time.

## Verification

No unbounded blocking call remains in a deadline path without a documented reason
and timeout; debounce, wraparound, timeout, and missed-deadline cases have tests;
exact-target compile proof and timing evidence are labeled separately; outputs
enter a safe state on task, sensor, or link timeout.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
