---
name: linux-sbc-runtime
description: Own embedded Linux runtime design on single-board computers - systemd units, libgpiod, hardware watchdog, read-only rootfs, SD/eMMC wear, and image update. Use when a Raspberry Pi, CM5, or similar SBC must run unattended, survive power loss, or expose GPIO to an application.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - systemd service for a sensor daemon
    - GPIO access on Raspberry Pi or CM5
    - read-only root filesystem
    - SD card wear or corruption
    - SBC watchdog and power loss
    - embedded Linux image update
---

# Linux SBC Runtime

An SBC is a computer that must behave like an appliance. That means a service
that restarts, a filesystem that survives unannounced power loss, GPIO access
that is not deprecated, and an update path that can be rolled back.

Read `../../docs/arduino-skill-contract.md` first. Real-time behavior: Linux is
not a hard real-time OS, so a deadline claim needs measured latency or a
co-processor (`runtime-and-control`).

## Lint the runtime

```bash
python3 scripts/unit_lint.py --unit app.service --profile profile.json
python3 scripts/unit_lint.py --example --strict
```

Findings that matter most:

- `Restart=` missing or `no`: the daemon does not survive a crash.
- `User=root`: run as a dedicated user.
- `NoNewPrivileges`, `ProtectSystem`/`ReadOnlyPaths`: cheap hardening and wear
  protection.
- `WatchdogSec` armed but no `RuntimeMaxSec`: a hung-but-responsive process is
  never restarted.
- No `MemoryMax`/`CPUQuota`/`TasksMax`: one daemon can starve the system.
- Read-write rootfs: SD/eMMC wear and corruption risk on power loss.
- GPIO through sysfs: deprecated; use libgpiod character devices.
- No power-loss test: an appliance must survive unannounced power removal.

Reference: systemd `systemd.exec` and `systemd.resource-control`
(`https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html`),
kernel GPIO via libgpiod (`https://www.kernel.org/doc/html/latest/driver-api/gpio/index.html`),
and the watchdog API (`https://www.kernel.org/doc/html/latest/watchdog/watchdog-api.html`).

## Runtime design

1. **Read-only rootfs plus a data partition.** The OS image is replaceable; the
   data partition holds calibration, identity, and logs. Mount data with `noatime`
   and consider `commit=` for ext4 to bound write-back.
2. **One service per function**, with `Restart=always`, `RestartSec`, a start
   timeout, and a resource cap.
3. **Two watchdogs.** systemd `WatchdogSec` catches a hung process; the kernel
   hardware watchdog (`/dev/watchdog`, `RuntimeWatchdogSec`) catches a hung
   system. Configure both and test both by injecting the fault.
4. **GPIO ownership.** Use libgpiod character devices, claim lines explicitly,
   release them on shutdown, and do not fight another process for the same line.
5. **Time and identity.** Enable NTP/RTC, and persist a stable machine identity;
   a reboot must not look like a new device to the backend.
6. **Update as an image.** A/B partition or signed image with a rollback path;
   `secure-update-and-keys` owns the trust, `connectivity-and-deployment` owns the
   transport.

## Power loss

Test it, do not assume it: pull power during a write to the data partition, during
boot, and during an update. Record what survived. A journaling filesystem reduces
the damage; it does not make an application's multi-file write atomic. Design the
data format so a partial write is detectable (write-temp-then-rename, or a
checksummed record).

## Not this skill

- Not `runtime-and-error-diagnostics`: that skill owns logs and memory on an MCU.
- Not `connectivity-and-deployment`: that skill owns the OTA transport.
- Not `secure-update-and-keys`: that skill owns signing and key custody.
- Not a real-time claim: POSIX priorities and `SCHED_FIFO` do not make a control
  loop deterministic.

## Verification

Boot survival, watchdog behavior, power-loss recovery, and GPIO ownership are
hardware evidence: record the device, image version, injected fault, and observed
result. A unit file that passes lint proves nothing about the running system.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
