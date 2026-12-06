# 0001. Tiered simulation evidence

- Status: accepted
- Date: 2026-12-06
- Deciders: Wed, 阿福
- Related: `docs/research/simulation-evidence-pipeline-2026-12-06.md`

## Context

The skills generate firmware, wiring plans, and test ladders, but the
repository's executable evidence stops at static contract checks and one host
Python test. A compile success cannot prove that generated firmware runs, and a
simulator cannot prove voltage, current, thermal, EMC, or assembly behavior.
Without an explicit ladder, both mistakes are easy: claiming hardware proof
from a compile, or skipping runtime checks because no board is attached.

## Decision

Adopt six evidence tiers:

- T0 static contract
- T1 host behavior
- T2 exact-target build
- T3 board-level simulation (Wokwi CLI / Wokwi CI)
- T4 system simulation (Renode / QEMU / Zephyr Twister)
- T5 target and hardware-in-the-loop

T3 is implemented first with one ESP32 fixture driven by an automation
scenario. Simulation is opt-in locally (`--simulate`) and token-gated in CI.
Every result records timestamp, commit, dirty flag, tool versions, fixture
identity, serial log, and the claims the model does not cover.

## Consequences

Positive:

- Generated firmware has an executable runtime check before hardware exists.
- Evidence is labeled by layer, so a simulator pass cannot silently become a
  hardware claim.
- The same runner works locally and in CI; missing tools produce `blocked`,
  never a false pass.

Negative:

- Wokwi CI uploads firmware to a cloud service and has a monthly quota.
- Scenario automation is alpha and may change.
- T4 requires a second simulator stack and model-specific setup.

## Alternatives considered

1. **Compile-only.** Cheap, but proves nothing about runtime behavior; rejected
   as the sole gate.
2. **Local simavr/QEMU only.** Avoids cloud upload, but peripheral and board
   coverage for ESP32/Pico is weaker and setup is heavier; kept as a future T4
   option.
3. **Hardware-in-the-loop first.** Highest fidelity, but requires boards,
   runners, and human time before any runtime signal exists; retained as T5.
4. **No simulation, rely on fresh-context review.** Review can catch prose
   contradictions but cannot execute firmware; rejected.
