# ESP32-P4X-Function-EV-Board

This profile targets the Espressif **ESP32-P4X-Function-EV-Board**, a
multimedia evaluation board built on the ESP32-P4 SoC with an ESP32-C6-MINI-1
module providing Wi-Fi 6 and Bluetooth 5 (LE). Read the board's Hardware
Revision Details section before reusing any statement here: the shipping
revision changes the power path, the accessory set, and the SoC errata that
apply.

## Profile

- Logic: 3.3 V GPIO on the ESP32-P4 header block. The board takes 5 V from its
  USB Type-C ports and generates 3.3 V with both a 5 V to 3.3 V LDO and a buck
  converter. GPIO is not 5 V tolerant.
- CPU and memory: ESP32-P4 dual-core RISC-V with USB 2.0, MIPI-CSI/DSI, and an
  H.264 encoder; Espressif states support for up to 32 MB PSRAM. The actual
  PSRAM and flash population is a per-SKU fact and stays `to_verify`.
- Networking: the ESP32-P4 has no integrated radio. Wi-Fi 6 and Bluetooth 5
  (LE) come from the onboard ESP32-C6-MINI-1, which is flashed through its own
  programming connector. The P4 talks to the C6 over a host/peripheral link;
  that link's pins and protocol are part of the design, not implicit.
- Exposed GPIO: all available GPIO pins are broken out to header block J1. Use
  the user guide's Header Block table rather than assuming a P4 package order.
- PWM: the P4 family documents LEDC and MCPWM; channel counts and GPIO-matrix
  routing must be checked against the installed ESP-IDF or Arduino core.
- ADC: the ESP32-P4 integrates a 12-bit SAR ADC. Channel mapping, attenuation,
  and calibration are datasheet facts; read them before claiming a range.
- Default buses and ports: USB Serial/JTAG Type-C (flash and JTAG), USB
  full-speed Type-C, USB 2.0 Type-C OTG high-speed, USB 2.0 Type-A (not usable
  simultaneously with the OTG Type-C port), two MIPI connectors, RJ45 Ethernet
  through an IP101GR PHY on the EMAC RMII interface, I2S and I2C to an ES8311
  audio codec, and an NS4150B class-D amplifier.
- Current: the SoC datasheet gives per-pin drive limits; the board adds a
  display, a camera, an amplifier, and an Ethernet PHY. The 5 V input budget
  must be derived from those loads and measured — it is never inferred from the
  SoC figures.

## Pins to reserve or verify

- Reserve the header pins used by the host/peripheral link to the ESP32-C6
  module; reusing them breaks Wi-Fi and Bluetooth.
- Reserve USB D-/D+ pairs for each populated USB port and confirm which ports
  can be used simultaneously (the OTG Type-C and Type-A ports share a
  constraint).
- Confirm the MIPI lane and connector assignment for the exact display and
  camera accessory revision.
- ESP32-P4 chip revision v3.1 does not support Secure Download. Secure Download
  Mode must not be enabled on a v3.1 board; verify the embedded chip revision
  per the ESP32-P4 errata before any provisioning claim.
- Do not treat the audio amplifier, display backlight, or camera rail as
  available GPIO current.

## Sources

1. [ESP32-P4X-Function-EV-Board user guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32p4/esp32-p4x-function-ev-board/user_guide.html)
2. [ESP32-P4 series datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-p4_datasheet_en.pdf)
3. [ESP-IDF GPIO API (ESP32-P4)](https://docs.espressif.com/projects/esp-idf/en/latest/esp32p4/api-reference/peripherals/gpio.html)
4. [ESP32-P4 board index](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32p4/index.html)

## Fact-to-source map

| Fact group | Primary source(s) | Status |
|---|---|---|
| Board composition: ESP32-P4 SoC, ESP32-C6-MINI-1 radio module and its programming connector, 5 V to 3.3 V LDO plus buck, USB Type-C/A ports, MIPI connectors, IP101GR Ethernet PHY, RJ45, ES8311 codec, NS4150B amplifier, microphone, speaker port, Boot/Reset buttons, header J1 | 1 | verified against the official user guide |
| Secure Download unsupported on ESP32-P4 chip revision v3.1 (erratum ROM-770) | 1 | verified against the official user guide note; chip revision must be read from the board |
| Dual-core RISC-V, USB 2.0, MIPI-CSI/DSI, H.264 encoder, up to 32 MB PSRAM, per-pin drive limits | 2 | verified against the official SoC datasheet |
| GPIO matrix, LEDC/MCPWM routing, USB and JTAG pin functions | 3 | verified against the ESP-IDF GPIO API |
| Which P4 board documents exist for this family (P4X, P4X-C5, P4X-EYE) | 4 | verified against the official board index |
| Exact PSRAM/flash population, display and camera accessory revision, aggregate 5 V budget, thermal limits with display and amplifier active | 1 and 2 | gap until the shipping revision and populated accessories are confirmed |

Source status: the board user guide, SoC datasheet, ESP-IDF GPIO API, and board
index were checked on 2026-12-07. `physical_status: unverified` — no upload,
display, camera, or power measurement is claimed here.
