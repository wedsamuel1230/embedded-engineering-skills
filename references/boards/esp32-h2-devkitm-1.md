# ESP32-H2-DevKitM-1

This profile targets the Espressif **ESP32-H2-DevKitM-1** with an
ESP32-H2-MINI-1 or ESP32-H2-MINI-1U module and the Arduino-ESP32 or ESP-IDF
framework. The H2 has no Wi-Fi radio; any task that needs IP connectivity must
add a second radio, and that coexistence question is out of scope here.

## Profile

- Logic: 3.3 V GPIO. The board converts a 5 V input to 3.3 V with an onboard
  LDO and exposes a 3.3 V power-on LED. GPIO is not 5 V tolerant.
- CPU and memory: ESP32-H2 single-core 32-bit RISC-V with Bluetooth 5 (LE),
  Bluetooth mesh, Thread, Matter, and Zigbee/802.15.4. Flash and SRAM sizes are
  module-datasheet facts and must be read for the ordered module variant.
- Exposed GPIO: all available GPIO pins except the SPI flash bus are broken out
  to the two headers. The exact header map is the DevKit user guide's Header
  Block table.
- PWM: LEDC and MCPWM are the documented PWM peripherals of the H2 family.
  Channel counts and GPIO-matrix routing must be checked against the installed
  core version; the Arduino-ESP32 default map is not a datasheet fact.
- ADC: the H2 integrates a 12-bit SAR ADC. Channel-to-GPIO mapping and
  attenuation options are datasheet facts; read them before claiming a range.
- Default buses: the board carries a USB-to-UART bridge (up to 3 Mbps) for
  flashing and logging, and a native ESP32-H2 USB Type-C port that is USB 2.0
  full speed (12 Mbps, no high-speed mode). The core's default I2C/SPI map must
  be verified before use.
- Current: the SoC datasheet gives per-pin drive and consumption figures, and
  the 802.15.4/BLE radio peaks are separate from average sleep current. Neither
  is an aggregate board budget; measure the exact board.

## Pins to reserve or verify

- Read the H2 datasheet strapping-pin table before wiring; do not reuse C3, C6,
  or C5 strapping sets.
- Reserve the native USB D-/D+ pair when USB-serial/JTAG or USB flashing is
  required, and the UART bridge pins for the serial console.
- Confirm the module antenna variant (PCB vs external connector) and the flash
  population; the MINI-1 and MINI-1U headers differ.
- GPIOs used by the SPI flash are not on the headers; verify against the Header
  Block table.
- Because there is no Wi-Fi, a "just add a Wi-Fi module" plan needs a second
  radio, a second antenna, and a coexistence review — it is not a pin change.

## Sources

1. [ESP32-H2-DevKitM-1 user guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32h2/esp32-h2-devkitm-1/user_guide.html)
2. [ESP32-H2-MINI-1/MINI-1U module datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-h2-mini-1_mini-1u_datasheet_en.pdf)
3. [ESP32-H2 series datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-h2_datasheet_en.pdf)
4. [ESP-IDF GPIO API (ESP32-H2)](https://docs.espressif.com/projects/esp-idf/en/latest/esp32h2/api-reference/peripherals/gpio.html)

## Fact-to-source map

| Fact group | Primary source(s) | Status |
|---|---|---|
| Module variants (MINI-1/MINI-1U), 5 V to 3.3 V LDO, USB-to-UART bridge, native USB Type-C (12 Mbps), headers, 3.3 V power LED | 1 | verified against the official user guide |
| BLE 5, Bluetooth mesh, Thread, Matter, Zigbee/802.15.4 support; RISC-V core; no Wi-Fi; electrical limits | 3 | verified against the official SoC datasheet |
| Module flash/PSRAM population, antenna variant, module limits | 2 | verified against the official module datasheet |
| GPIO matrix, LEDC/MCPWM routing, USB-serial/JTAG pins | 4 | verified against the ESP-IDF GPIO API |
| Strapping-pin set, ADC channel map, sleep and radio-peak current, aggregate board budget | 1, 2, and 3 | gap until the exact module variant is measured on hardware |

Source status: the DevKit user guide, module datasheet, SoC datasheet, and
ESP-IDF GPIO API were checked on 2026-12-07. `physical_status: unverified` — no
upload, measurement, or radio result is claimed here.
