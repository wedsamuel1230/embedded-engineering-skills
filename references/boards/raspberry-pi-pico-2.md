# Raspberry Pi Pico 2

This profile targets the Raspberry Pi Pico 2 and Pico 2 W with the RP2350
microcontroller. Check the wireless variant and the exact board revision before
pin or power advice.

## Profile

- Logic: 3.3 V GPIO. The board accepts 1.8-5.5 V input on VSYS and regulates
  3.3 V; GPIO is not 5 V tolerant.
- CPU and memory: RP2350 with dual Arm Cortex-M33 or dual Hazard3 RISC-V cores
  at up to 150 MHz, 520 KB on-chip SRAM, and 4 MB on-board QSPI flash. Pico 2 W
  adds 2.4 GHz Wi-Fi and Bluetooth 5.2.
- Exposed GPIO: 26 multifunction GPIOs on the castellated edges, with 3 ADC
  channels, 2 UARTs, 2 SPI controllers, 2 I2C controllers, 16 PWM channels, and
  12 PIO state machines.
- PWM: 16 PWM channels via the RP2350 PWM peripheral; the Pico SDK and
  Arduino-Pico expose different helper APIs, so record the framework.
- ADC: 3 ADC channels, 12-bit, with an internal temperature sensor. The ADC
  reference is the 3.3 V rail; measure it before claiming absolute accuracy.
- Default buses: the Arduino-Pico variant and Pico SDK pin maps differ. Check
  the selected core's variant for default I2C/SPI/UART pins.
- Per-pin current: the RP2350 datasheet gives GPIO drive and absolute maximum
  ratings; these are not a board-level load budget.

## Pins to reserve or verify

- GPIO23/GPIO24/GPIO25 are used by the on-board wireless interface (SPI and power control) and
  cannot be treated as general GPIO on Pico 2 W.
- GPIO29 is ADC3/VSYS monitor on some variants; verify the exact board.
- The boot select and RUN pins are reset/programming controls, not general I/O.
- Pico 2 W adds radio current peaks; measure the 3.3 V rail during association.
- Verify whether the project uses the Arm or RISC-V core image.

## Sources

1. [Raspberry Pi Pico 2 product page](https://www.raspberrypi.com/products/raspberry-pi-pico-2/)
2. [Pico 2 datasheet](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf)
3. [Pico 2 C/C++ SDK](https://datasheets.raspberrypi.com/pico/raspberry-pi-pico-c-sdk.pdf)
4. [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf)

## Fact-to-source map

| Fact group | Primary source(s) | Status |
|---|---|---|
| Board variants, RP2350 cores, 520 KB SRAM, 4 MB flash, wireless variant | 1 | verified against the official product page |
| Pinout, ADC, PWM, PIO, and power-tree behavior | 2 and 4 | verified against the Pico 2 and RP2350 datasheets |
| SDK APIs and default pin maps | 3 | verified against the Pico SDK documentation |
| Radio peak current, regulator thermal, and carrier behavior | 1 and exact board measurements | gap until the finished load is measured |

Source status: the product page, Pico 2 datasheet, RP2350 datasheet, and SDK were
checked on 2026-12-06. The wireless variant and core architecture must be named.
