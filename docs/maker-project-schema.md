# Maker project schema and tools

One project JSON feeds feasibility, wiring, battery, enclosure, OTA, and claim
checks. The shared implementation is `skills/embedded-project-router/scripts/maker_tools.py`;
the other skills carry thin wrappers. They use only the Python standard library.

## Project JSON

```json
{
  "project": "desk-weather",
  "board": "esp32-devkit",
  "identity": {
    "devkit_revision": "DevKitC V4",
    "wroom_suffix": "WROOM-32E",
    "flash_population": "4MB"
  },
  "supply": {
    "source": "usb-5v",
    "voltage": 5.0,
    "current_limit_ma": 500,
    "battery_mah": 3000,
    "target_hours": 720
  },
  "peripherals": [
    {
      "name": "BME280",
      "interface": "i2c",
      "voltage": 3.3,
      "current_ma": 0.7,
      "duty_cycle_percent": 10,
      "qty": 1,
      "pins": {"SDA": 21, "SCL": 22}
    }
  ],
  "pins": [
    {"pin": 21, "signal": "I2C_SDA", "direction": "bidirectional"}
  ],
  "connectivity": {"wifi": true, "ble": false, "ota": true, "dashboard": true},
  "firmware": {"toolchain": "Arduino CLI", "framework": "Arduino", "ota": true},
  "mechanical": {
    "enclosure": true,
    "board_width_mm": 54,
    "board_depth_mm": 32,
    "board_height_mm": 15,
    "max_width_mm": 80,
    "max_depth_mm": 60,
    "battery": "18650",
    "connectors": [
      {"name": "USB-C", "wall": "left", "width_mm": 9, "height_mm": 3, "offset_mm": 12}
    ]
  }
}
```

Rules:

- `board` is an id, name, or alias from `references/boards/index.json`.
- `identity` fills the profile's `required_for_pin_advice` fields. Missing
  fields become an open question, and a generic name such as `esp32` is
  ambiguous across profiles.
- `peripherals[].pins` is either a `signal -> pin` object or a pin list.
- Omit a value rather than guessing. The tools turn missing current, voltage,
  battery capacity, or mechanical dimensions into an open question.
- `supply.current_limit_ma` is the rail budget, not the regulator's marketing
  current.

## Commands

```bash
# Planning packet: risks, questions, buy list, next three experiments
python3 skills/embedded-project-router/scripts/feasibility_check.py project.json

# Pin map, Mermaid netlist, and BOM
python3 skills/hardware-selection-and-layout/scripts/plan_wiring.py project.json --format mermaid
python3 skills/hardware-selection-and-layout/scripts/plan_wiring.py project.json --output wiring.md

# Reliability: reset reasons, heap floor, brownout, watchdog, boot identity
python3 skills/fault-and-boot-recovery/scripts/soak_report.py serial.log --min-heap 60000

# Self-hosted OTA scaffold (GitHub Releases, validation callback, rollback)
python3 skills/connectivity-and-deployment/scripts/scaffold_ota.py \
  --output build/ota --owner OWNER --repo REPO --version 0.1.0

# Enclosure base plus connector cutouts (OpenSCAD)
python3 skills/bom-and-enclosure/scripts/enclosure_from_project.py project.json --output build/case

# Evidence ledger
python3 skills/quality-and-testing/scripts/claim_audit.py claims.json

# Source-backed board candidates
python3 skills/hardware-selection-and-layout/scripts/select_board.py requirements.json
```

Exit codes: `0` when the check passes, `1` when it finds a blocker or invalid
claim, `2` for a command error. A missing tool or a missing input is never a
silent pass.

## Claims JSON

```json
{
  "project": "desk-weather",
  "claims": [
    {
      "id": "build",
      "claim": "firmware compiles for esp32:esp32:esp32",
      "stage": "build",
      "status": "verified",
      "evidence": "artifacts/compile.log"
    },
    {
      "id": "sim",
      "claim": "button toggles the LED",
      "stage": "simulation",
      "status": "verified",
      "evidence": "evals/simulation-results.json"
    },
    {
      "id": "rail",
      "claim": "3V3 rail stays above 3.2 V at boot",
      "stage": "hardware",
      "status": "blocked",
      "blocked_reason": "no meter"
    }
  ]
}
```

A `simulation` claim is valid only when the evidence JSON has `passed: true`
and at least one fixture with `simulation_status: "passed"`. A `hardware`,
`system`, or `deployment` claim needs a real artifact kind
(`measurement`, `scope`, `meter`, `serial`, `photo`, `log`); an electrical claim
cannot be verified by a photo alone. A ledger with no verified claim is
incomplete, not passed.

## Board requirements JSON

```json
{
  "logic_level": "3.3 V",
  "wireless": true,
  "buses": ["i2c", "spi"],
  "adc": true,
  "toolchain": "Arduino CLI",
  "framework": "Arduino"
}
```

The selector filters the source-backed index and returns candidates plus fields
that still need verification: GPIO count, price, availability, and the exact
module revision.

## Relationship to OTA

Arduino IDE already provides an in-app OTA upload path on supported boards.
This tool does not replace it. The scaffold is for a self-hosted GitHub
Releases flow with a validation callback, rollback, and no hardcoded token.
