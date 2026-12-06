# ESP32-C6-DevKitC-1

This profile targets the Espressif ESP32-C6-DevKitC-1 v1.2 with an
ESP32-C6-WROOM-1 or WROOM-1U module and the Arduino-ESP32 or ESP-IDF framework.
Check the module variant, flash size, and DevKit revision before wiring.

## Profile

- Logic: 3.3 V GPIO. The DevKit has a 5 V to 3.3 V LDO and can be powered from
  either USB-C port, the 5 V header, or the 3V3 header. GPIO is not 5 V
  tolerant.
- CPU and memory: ESP32-C6 RISC-V single-core up to 160 MHz, with Wi-Fi 6 in
  the 2.4 GHz band, Bluetooth 5, and IEEE 802.15.4 (Zigbee/Thread). The
  DevKitC-1-N8 module has 8 MB SPI flash and no PSRAM.
- Exposed GPIO: the official headers expose GPIO0-GPIO23 with flash-only pins
  excluded. GPIO8 drives the addressable RGB LED. GPIO12/GPIO13 are USB D-/D+.
  GPIO16/GPIO17 are the default UART pins.
- PWM: Arduino-ESP32 LEDC provides PWM channels; the GPIO matrix can route them
  to output-capable exposed pins. Check the selected core version for the exact
  channel count.
- ADC: 12-bit SAR ADC on ADC1 channels. The DevKit guide maps the header pins to
  ADC1 channels; verify attenuation and calibration for the exact board
  revision.
- Default buses: UART0 TX/RX GPIO16/GPIO17; USB Serial/JTAG on GPIO12/GPIO13;
  the Arduino variant's default I2C/SPI map must be checked for the installed
  core before use.
- Per-pin current: the ESP32-C6 datasheet gives the SoC drive limits; these are
  not a safe LED, motor, regulator, or total-board load budget.

## Pins to reserve or verify

- MTMS (GPIO4), MTDI (GPIO5), GPIO8, GPIO9, and GPIO15 are strapping pins.
  External loads can change boot configuration.
- GPIO8 is the RGB LED. GPIO12/GPIO13 are USB D-/D+; reusing them can disable
  USB Serial/JTAG.
- GPIO16/GPIO17 are the default UART. GPIO18-GPIO23 carry SDIO/SPI-related
  functions on some configurations.
- Verify the module antenna variant (PCB vs external) and the flash size.
- Do not use the SoC current figures to drive a load directly.

## Sources

1. [ESP32-C6-DevKitC-1 user guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/esp32-c6-devkitc-1/user_guide.html)
2. [ESP32-C6-WROOM-1 datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-c6-wroom-1_wroom-1u_datasheet_en.pdf)
3. [ESP32-C6 datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-c6_datasheet_en.pdf)
4. [ESP32-C6 GPIO API](https://docs.espressif.com/projects/esp-idf/en/latest/esp32c6/api-reference/peripherals/gpio.html)

## Fact-to-source map

| Fact group | Primary source(s) | Status |
|---|---|---|
| DevKit module, 8 MB flash, LDO, USB-C ports, RGB LED, header map | 1 | verified against the official Espressif DevKit guide |
| ESP32-C6 strapping, USB, ADC, and electrical limits | 2 and 3 | verified against official Espressif sources; current figures are SoC test limits |
| GPIO and peripheral routing | 4 | verified against the ESP-IDF GPIO API |
| Aggregate DevKit current, clone/carrier behavior, and radio peak budget | 1 and exact schematic | gap until the board revision and finished load are confirmed |

Source status: the DevKit guide, module/SoC datasheets, and GPIO API were checked
on 2026-12-06. GPIO4/5/8/9/15 and USB 12/13 must remain explicit in every pin
assignment.
