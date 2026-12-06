# Raspberry Pi 5

This profile targets the Raspberry Pi 5 single-board computer. It is a Linux
MPU, not a bare-metal MCU; real-time control needs a separate MCU or a measured
latency budget.

## Profile

- Logic: 3.3 V GPIO on the 40-pin header. GPIO is not 5 V tolerant. The board
  input is 5 V/5 A via USB-C with Power Delivery; use the official 27 W supply
  for full load.
- CPU and memory: Broadcom BCM2712 quad-core Arm Cortex-A76 at 2.4 GHz, 1-16 GB
  LPDDR4X, VideoCore VII GPU, and a RP1 I/O controller. Memory is shared with
  Linux, so a bare-metal memory figure does not apply.
- Exposed interfaces: 40-pin GPIO header, 2x USB 3.0, 2x USB 2.0, Gigabit
  Ethernet with PoE+ support, dual 4K HDMI, 2x 4-lane MIPI, PCIe 2.0 x1,
  Wi-Fi 5, Bluetooth 5/BLE, and a microSD slot.
- PWM: the RP1 exposes PWM channels on selected header pins; Linux scheduling
  and audio/PWM sharing affect jitter. Verify the selected overlay.
- ADC: the Pi 5 has no general-purpose analog ADC on the 40-pin header. Add an
  external ADC (for example ADS1115) over I2C.
- Default buses: I2C, SPI, and UART are disabled until enabled in
  `/boot/firmware/config.txt` or via `raspi-config`; record the overlay and pin
  function.
- Current: the board and USB peripherals share the 5 V supply. Size the supply
  for the Pi, display, SSD, and USB load, not only the SoC.

## Pins to reserve or verify

- GPIO0/GPIO1 are reserved for HAT ID EEPROM; do not repurpose them.
- GPIO2/GPIO3 are the default I2C1 pins; GPIO14/GPIO15 are UART; GPIO7-GPIO11
  are SPI0. Verify the overlay before wiring.
- The 40-pin header is 3.3 V logic. A 5 V sensor needs a level shifter.
- Active cooling is required for sustained load; thermal throttling changes
  timing and throughput.
- Verify the RAM variant and the power supply's PD negotiation.

## Sources

1. [Raspberry Pi 5 product page](https://www.raspberrypi.com/products/raspberry-pi-5/)
2. [Raspberry Pi hardware documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html)
3. [RP1 peripherals documentation](https://datasheets.raspberrypi.com/rp1/rp1-peripherals.pdf)

## Fact-to-source map

| Fact group | Primary source(s) | Status |
|---|---|---|
| BCM2712, RAM variants, wireless, USB, Ethernet, PCIe, 5 V/5 A input | 1 | verified against the official product page |
| GPIO header, 3.3 V logic, power and thermal guidance | 2 | verified against official Raspberry Pi documents |
| RP1 PWM, I2C, SPI, UART, and GPIO routing | 3 | verified against the RP1 peripherals document |
| Real-time latency, aggregate USB load, and thermal throttling | 2 and exact measurements | gap until the finished workload is measured |

Source status: the product page, product brief, hardware documentation, and RP1
document were checked on 2026-12-06. This is a Linux SBC; do not claim
deterministic control without a measured latency test.
