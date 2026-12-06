---
name: connectivity-and-deployment
description: Own wireless telemetry freshness, radio coexistence, and OTA transport with rollback for connected embedded devices. Use when a request involves UDP/ESP-NOW telemetry, packet age or loss, OTA uploads, disappearing network ports, remote updates, or field recovery.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - wireless telemetry or ESP-NOW link
    - packet freshness, duplicates, or stale data
    - OTA upload or network port disappears
    - remote update rollback and recovery
    - Wi-Fi coexistence with BLE or 802.15.4
    - fleet release from a self-hosted source
---

# Connectivity and Deployment

One owner for the two halves of "the device talks and can be updated": what the
link delivers, and what happens when an update goes wrong. Both halves fail in
the same way — a device that reports success it never achieved.

Read `../../docs/arduino-skill-contract.md` first.

## Telemetry contract

Define before measuring: exact MCU/framework, endpoints, topology, payload size,
cadence, channel, power-save policy, and security/provisioning needs. Then:

1. Choose transport from constraints, not slogans. UDP fits freshest-state
   telemetry; reliable streams carry different backlog semantics. ESP-NOW needs
   per-version payload, channel, peer, and security checks.
2. Keep callback work bounded and defer heavy processing. Specify queue depth,
   overflow/drop behavior, and data age.
3. Define protocol version, stream identity, boot/session identity, sequence
   width and wrap, clock basis, and replay/authentication behavior. A checksum is
   not authentication, and a send callback is not application receipt.
4. Networking never owns an actuator output. When driving is in scope, use the
   bench-control contract: expired, stale, or replayed commands never renew
   authority, and STOP plus fresh re-arm is separate from reconnecting a
   dashboard.
5. Record endpoints, units, duration, workload, sample count, and completeness.

```bash
uv run scripts/analyze_trace.py TRACE.csv
```

It reports observed forward gaps, duplicates, late/stale sequence events, receive
intervals, and same-clock RTT. It never reports a loss rate or an unsynchronized
one-way latency. Detail: `references/wireless-telemetry.md`, plus
`references/coexistence-and-measurement.md` and `references/trace-schema.md`.

## OTA and rollback

```bash
python3 scripts/scaffold_ota.py --output build/ota --owner OWNER --repo REPO --version 0.1.0
```

The generated sketch reads Wi-Fi credentials and a token from NVS, checks the
latest release, compares versions, downloads the first `.bin` asset, flashes it,
and validates on the next boot; a failed `validateRuntime()` marks the image
invalid and rolls back. It refuses the TLS check below 60 KB free heap, requires
an OTA-capable partition scheme, and never hardcodes a token. SHA-256 proves
integrity, not authorship: the scaffold is not a signed-update or secure-boot
implementation. Signing and key custody belong to `secure-update-and-keys`.

Triage order:

1. Confirm the board family — native ESP-IDF slots and boot acceptance
   (`references/native-espidf-rollback.md`), ESP32/Nano ESP32
   (`references/ota-safe-sketch.md`), Uno R4 WiFi
   (`../../docs/board-support/uno-r4-family.md`).
2. Separate discovery from sketch failure: ping works but the network port
   vanishes → `references/discovery-and-network-ports.md`; OTA worked once then
   disappeared → the new sketch dropped the OTA path.
3. Check `references/recovery-and-rollback.md` before recommending a rollout:
   recovery path, rollback strategy, and what must stay reachable over USB.

## Core rules

- Never assume OTA survives a new sketch unless that sketch keeps the OTA path
  alive.
- Reachability is not OTA discovery. Ping is not upload.
- Keep one recovery path in reserve for any device that is expensive to reach.
- Capture exact core and board versions before blaming user code.
- Host traces prove protocol and analysis logic only; RF loss, device deadlines,
  and actuator-stop behavior stay unverified until measured.

## Ownership

`runtime-and-error-diagnostics` owns serial capture and desktop-console
integration; this skill owns wireless interpretation. `runtime-and-control` owns
the control budget and actuator ownership. `power-and-battery-systems` owns the
supply path when OTA fails only off USB. `secure-update-and-keys` owns signing,
key storage, and anti-rollback.

## Verification

Confirm the sketch still serves the OTA path after boot; classify the failure as
discovery-only, upload-only, or full reachability loss; record the rollback or
physical recovery plan before an update; label every RF and deadline claim by its
actual evidence stage.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
