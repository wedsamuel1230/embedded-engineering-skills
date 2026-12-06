# Skill-set review synthesis

Date: 2026-12-06
Scope: whole repository and every skill, after the maker-tooling and simulation
round.

## Method

Six independent read-only judges:

- two whole-set judges (structure, routing, evidence, usability)
- three per-skill judges covering all 31 skills in three batches
- two freshness judges covering current APIs, boards, libraries, and safety
  claims

Then two TypeSafe/Jev rankings over the findings (Noul probability that an item
belongs in the top three). Jev is a ranking signal, not a decision authority; the
final choice weighed safety and available evidence.

## Jev rankings

Round 1 (coarse opportunities):

| Item | Probability |
|---|---:|
| P1 project feasibility packet | 0.650 |
| P3 reliability soak harness | 0.590 |
| P2 pin/wiring planner | 0.570 |
| P6 AI claim audit | 0.490 |
| P5 enclosure co-design | 0.320 |
| P4 self-hosted OTA kit | 0.190 |

Round 2 (remaining gaps after fixes):

| Item | Probability |
|---|---:|
| C power calculator regulator/battery safety | 0.710 |
| I OTA digest/signature verification | 0.520 |
| A behavioral eval coverage | 0.410 |
| F board-aware README generator | 0.400 |
| E fault coredump + Wokwi debug | 0.390 |

## Fixes applied from the reviews

- Simulation runner now fails closed when compile or simulation is blocked; a
  `blocked` stage cannot produce a top-level pass.
- Soak audit counts reset events, fails when a heap floor is requested but no
  heap samples exist, and honors brownout thresholds.
- Claim audit rejects evidence outside the claims directory and can bind a
  simulation claim to a named fixture; a ledger with no verified claim is
  incomplete.
- Board matching is exact-first and reports ambiguous names; identity fields
  become open questions, not silent assumptions.
- Board selection treats `wifi-variant` as wireless, so Uno R4 WiFi and Pico W
  are no longer dropped.
- Generated environmental and robot pin maps no longer collide; ESP32 robot pins
  avoid flash pins; upload speeds are per board.
- Generated code no longer emits `delay()` in the I2C scanner, robot scan
  states, IoT loop, or OTA flow; UNO I2C uses `Wire.begin()`.
- OTA scaffold validates after WiFi starts, checks the pending-verify state,
  syncs time before HTTPS, selects a `.bin` asset, verifies its SHA-256 digest,
  and refuses a missing digest.
- Enclosure generator always defines its modules, so disabled features no
  longer produce invalid OpenSCAD.
- Loop fixture now reverts a candidate with an open hardware gate, ships real
  evidence files, and the validator rejects `keep` with an open gate.
- Each helper skill has a local wrapper; shared tooling lives in the router
  skill, not only in the repository root.
- Stale arduino-cli flags, `datasheet-parser` reference, brownout-disable advice,
  and 1S LiPo direct-connect guidance were corrected.

## Round 3 updates

- Added ESP32-C6, Pico 2, Raspberry Pi 5, and UNO Q profiles, plus a 16-part
  curated catalog and a hardware-selection path covering MCU, board, SBC,
  module, and part.
- Added variant-aware scaffold boards (`esp32c6`, `esp32c3`, `esp32s3`,
  `nano_esp32`) and per-variant environmental/SD pins.
- Added a reverse level-shift warning, CR2032/ESP32 guardrail, and a
  `POWERON_RESET`/`SW_RESET` soak exception so a clean cold boot passes.
- README is now pain-point-first and install commands point at this repository.
- Parts provenance for TP4056 and AMS1117 was corrected.

## Jev decision after round 2

Jev ranked `power_safety` 0.60, `board_pins` 0.38, and the remaining options
at or below 0.01. Implemented: C-rate, converter-topology, LDO-headroom, and
peak-current failures in the power calculator; variant pin rules and generated
C6/C3/S3/Nano pin tests; cold-boot reset exception and `boot_id` emission.

## Remaining gaps

- Behavioral results depend on the model and per-case timeout; a full
  authenticated run is still pending on slower models.
- Compile coverage includes UNO, classic ESP32, and ESP32-C6; no R4, Pico, or
  C3 target yet.
- No ESP32-C5, ESP32-H2, or ESP32-P4 board profiles.
- Mermaid state transitions are deterministic now, but still not correlated to
  the enclosing `switch` state.
- README generator still has generic board pinouts and does not use scanned
  pins.
- Mermaid state transitions are deterministic now, but still not correlated to
  the enclosing `switch` state.
- OTA digest is integrity only; no signature or secure boot.

## Verification

```
76 host tests                         pass
31 skills, 8/8 contract themes        pass
13 board profiles                     pass
20/20 forward-contract cases          pass
Wokwi T3 fixture                      present; run locally
Generated UNO robot project           compiles (5,618 B flash, 331 B RAM)
Generated ESP32 IoT project           compiles (938,083 B flash)
Generated ESP32 I2C sketch            compiles (4,764 B flash)
Generated ESP32 OTA scaffold          compiles (1,031,892 B flash)
```
