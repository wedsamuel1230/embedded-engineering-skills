# Arduino UNO Q

This profile targets the Arduino UNO Q (ABX00162), a hybrid board with a
Qualcomm QRB2210 MPU running Debian Linux and an STM32U585 MCU running Zephyr
or Arduino sketches.

## Profile

- Logic: the STM32U585 MCU domain is 3.3 V. The UNO header is intended for
  shields, but shield voltage compatibility and the exact level shifting must be
  verified for the shield and board revision; do not assume 5 V tolerance.
- CPU and memory: Qualcomm QRB2210 quad-core Arm Cortex-A53 at 2.0 GHz with
  Adreno GPU, plus STM32U585 Cortex-M33 at up to 160 MHz with 2 MB flash and
  786 KB SRAM. The Linux RAM variant must be confirmed (the 4 GB variant is
  recommended for standalone desktop use).
- Wireless: WCBN3536A module with Wi-Fi 5 dual-band (2.4/5 GHz) and Bluetooth
  5.1.
- Exposed interfaces: UNO headers, Qwiic connector, USB-C, and bottom
  high-speed connectors for MIPI-CSI/DSI, analog audio, and carriers.
- PWM: the STM32U585 timers provide PWM on the MCU domain; the Linux domain
  does not directly drive the UNO header. Confirm the Arduino core's pin map.
- ADC: the STM32U585 ADC is available on the MCU domain; the exact header
  channels and reference must be checked in the pinout.
- Default buses: the Arduino Bridge/RPC connects Linux and the MCU. The MCU
  sketch owns the UNO header; the Linux side uses RPC rather than direct GPIO.
- Current: the board is powered through USB-C; a standalone Linux setup needs a
  USB-C dongle with power delivery and the recommended 4 GB variant. Measure
  the rail with the display, camera, and USB peripherals attached.

## Pins to reserve or verify

- Treat the UNO header as a shield interface: verify 5 V vs 3.3 V shield
  compatibility and the board revision before connecting a shield.
- The Linux and MCU domains have separate reset/update paths; document both.
- The RPC bridge adds latency; do not use it for hard real-time control.
- Verify the exact RAM variant, Linux image, and App Lab/Arduino CLI support.
- The Qwiic connector is 3.3 V I2C; check pull-ups and cable pinout.

## Sources

1. [Arduino UNO Q hardware page](https://docs.arduino.cc/hardware/uno-q/)
2. [Arduino UNO Q user manual](https://docs.arduino.cc/tutorials/uno-q/user-manual)
3. [Arduino UNO Q pinout](https://docs.arduino.cc/resources/pinouts/ABX00162-full-pinout.pdf)
4. [Arduino UNO Q schematics](https://docs.arduino.cc/resources/schematics/ABX00162-schematics.pdf)

## Fact-to-source map

| Fact group | Primary source(s) | Status |
|---|---|---|
| QRB2210 + STM32U585 architecture, Debian/Zephyr split, Wi-Fi/BLE, Qwiic, UNO headers | 1 | verified against the official Arduino hardware page |
| User setup, Linux/MCU workflow, App Lab and IDE support | 2 | verified against the official user manual |
| Header pinout and shield mapping | 3 | verified against the official pinout PDF |
| Power tree, level shifting, and shield voltage compatibility | 4 | verified against the schematic; exact shield behavior remains a gap |

Source status: the Arduino hardware page, user manual, pinout, and schematic
were checked on 2026-12-06. Shield voltage compatibility and the exact RAM
variant remain verification fields.
