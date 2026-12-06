# ESP32-C5-DevKitC-1

This profile targets the Espressif **ESP32-C5-DevKitC-1 v1.2** with an
ESP32-C5-WROOM-1 or WROOM-1U module and the Arduino-ESP32 or ESP-IDF framework.
The DevKit revision differs from v1.1; confirm the revision marking before
using any pin or power claim.

## Profile

- Logic: 3.3 V GPIO. The board converts a 5 V input to 3.3 V with an onboard
  DC/DC converter and exposes a 3.3 V power-on LED. GPIO is not 5 V tolerant.
- CPU and memory: ESP32-C5 single-core 32-bit RISC-V with Wi-Fi 6 (802.11ax) in
  the 2.4 GHz and 5 GHz bands, Bluetooth 5 (LE), and IEEE 802.15.4 for Zigbee
  and Thread. Exact internal SRAM/ROM sizes, flash size, and PSRAM population
  come from the module datasheet and must be read for the ordered module.
- Exposed GPIO: all available GPIO pins except the SPI flash bus are broken out
  to the two headers. The exact header map is in the DevKit user guide's Header
  Block section; do not substitute a C3 or C6 header map.
- PWM: LEDC and MCPWM are the documented PWM peripherals for the C5 family.
  Channel counts, GPIO-matrix routing, and the Arduino-ESP32 core's default
  mappings must be checked for the installed core version.
- ADC: the C5 integrates a 12-bit SAR ADC. Channel-to-GPIO mapping, attenuation
  options, and any calibration scheme are datasheet facts, not header facts;
  read them before claiming a measurement range.
- Default buses: the DevKit has a USB-to-UART bridge for flashing and logging,
  plus a native ESP32-C5 USB Type-C port that is USB 2.0 full speed (12 Mbps,
  no high-speed mode) and supports flashing, USB-serial/JTAG debugging, and
  power. The Arduino variant's default I2C/SPI pin map is core-specific.
- Current: the SoC datasheet gives per-pin drive and consumption figures. They
  are not a board load budget; the DC/DC rating, USB source, and radio peaks
  stay `to_verify` until the exact revision is measured.

## Pins to reserve or verify

- Read the C5 datasheet strapping-pin table before wiring any GPIO that is also
  a strapping function; do not carry over C3 or C6 strapping sets.
- Reserve the native USB D-/D+ pair if USB-serial/JTAG or USB flashing is
  needed, and the UART bridge pins if the serial console is used.
- GPIOs routed to the SPI flash are not on the headers; verify against the
  Header Block table rather than assuming a contiguous range.
- Confirm the module antenna variant (PCB antenna vs external connector) and
  the module suffix before any RF or enclosure claim.
- Do not power 5 V peripherals from a GPIO or from the 3.3 V rail beyond the
  regulator rating.

## Sources

1. [ESP32-C5-DevKitC-1 user guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c5/esp32-c5-devkitc-1/user_guide.html)
2. [ESP32-C5-WROOM-1/WROOM-1U module datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf)
3. [ESP32-C5 series datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-c5_datasheet_en.pdf)
4. [ESP-IDF GPIO API (ESP32-C5)](https://docs.espressif.com/projects/esp-idf/en/latest/esp32c5/api-reference/peripherals/gpio.html)

## Fact-to-source map

| Fact group | Primary source(s) | Status |
|---|---|---|
| Board revision, module options, 5 V to 3.3 V DC/DC, USB-to-UART bridge, native USB Type-C (12 Mbps, no high-speed), Boot/Reset buttons, header break-out | 1 | verified against the official v1.2 user guide |
| Wi-Fi 6 dual-band, Bluetooth 5 (LE), 802.15.4, RISC-V core, electrical limits | 3 | verified against the official SoC datasheet; exact figures must be re-read per revision |
| Module flash/PSRAM population, antenna variant, module-level limits | 2 | verified against the official module datasheet |
| GPIO matrix, LEDC/MCPWM routing, USB-serial/JTAG pins | 4 | verified against the ESP-IDF GPIO API |
| Strapping-pin set, ADC channel map and calibration, aggregate board current, regulator headroom under radio peak | 1, 2, and 3 | gap until the exact revision and finished load are confirmed on hardware |

Source status: the DevKit user guide, module datasheet, SoC datasheet, and
ESP-IDF GPIO API were checked on 2026-12-07. The board revision, module suffix,
and strapping set must appear in every pin assignment produced from this
profile. `physical_status: unverified` — no upload, measurement, or RF result
is claimed here.
