# Raspberry Pi Compute Module 5

This profile targets the **Raspberry Pi Compute Module 5 (CM5)** or **CM5 Lite**
on the official **Compute Module 5 IO Board (CM5IO)**, running Raspberry Pi OS
or another Linux distribution. It is a system-on-module product path, not a
microcontroller: real-time behavior needs a co-processor or an explicit latency
budget.

## Profile

- Logic: 3.3 V GPIO on the 40-pin HAT header, with no 5 V tolerance and no
  analog input. The CM5IO offers a selectable R4/R5 Vref to suit different
  carrier requirements; confirm which option the board is built with.
- CPU and memory: Broadcom BCM2712 quad-core Arm Cortex-A76 (ARMv8) at 2.4 GHz
  with a hardware 4kp60 HEVC decoder, OpenGL ES 3.1 and Vulkan 1.2. Memory
  options are 2, 4, 8, or 16 GB LPDDR4X-4267 with ECC support. Storage options
  are 16, 32, or 64 GB eMMC (CM5) or no eMMC (CM5 Lite), where Lite instead
  exposes an SDIO 2.0 interface for external storage. Every ordering option
  must be read from the part number before any memory or storage claim.
- Module form factor: 55 mm x 40 mm x 4.7 mm with four M2.5 mounting holes and
  two 100-pin high-density connectors (200 pins total) carrying power, data,
  and control signals to the carrier.
- PWM: the 40-pin header exposes hardware PWM channels whose assignment is a
  device-tree and pin-function fact, not a fixed Arduino-style map. Fan control
  uses dedicated Fan_PWM and Fan_Tacho signals on the module connector.
- ADC: none. The CM5 has no analog input; an external ADC (I2C or SPI) is
  required for any analog measurement, and its reference and noise budget is a
  separate design decision.
- Default buses: two MIPI I2C buses are documented for camera/display use
  (SDA0/SCL0 and the HAT EEPROM ID bus ID_SD/ID_SC), plus the general I2C, SPI,
  and UART functions on the header. A debug UART is available on the module
  connector. Which bus is enabled depends on `config.txt`/device-tree overlays
  and must be recorded with the image.
- Current and power: the CM5IO requires an external 5 V supply. The main input
  (J11) is USB Type-C and negotiates 5 V at 5 A over USB Power Delivery; a
  weaker supply raises a warning that can only be silenced with
  `PSU_MAX_CURRENT`. An external 5 V supply can instead be fed through J8. The
  two USB 3.0 Type-A ports share an internal current limit of roughly 1.2 A;
  HDMI 5 V is current-limited per connector; PoE+ power arrives through the
  RJ45 magjack. Consumption depends on load, peripherals, and thermal design.

## Pins, jumpers, and interfaces to reserve or verify

- Confirm RAM, eMMC (or Lite), and whether a certified wireless module is
  fitted; the Wi-Fi/Bluetooth-disable jumpers (J3) and the boot/EEPROM override
  jumpers (J2) change behavior and must be recorded.
- Reserve the MIPI DSI/CSI connectors (J6 selects the CSI/DSI configuration)
  and the M.2 M-key PCIe socket when NVMe storage is part of the design.
- Reserve the RTC battery socket if timekeeping across power loss matters.
- Treat "Linux, therefore real-time" as false: verify scheduler latency,
  interrupt latency, and watchdog behavior on the exact image and kernel.
- A CM5 Lite design must document the microSD/SDIO path; a CM5 design must
  document the eMMC provisioning and recovery path, including bootloader
  EEPROM updates.
- Do not power 5 V peripherals from a 3.3 V header pin, and do not assume a
  HAT's EEPROM is present on a custom carrier.

## Sources

1. [Compute Module 5 datasheet](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf)
2. [Compute Module 5 IO Board datasheet](https://datasheets.raspberrypi.com/cm5/cm5io-datasheet.pdf)
3. [Raspberry Pi Compute Module 5 product page](https://www.raspberrypi.com/products/compute-module-5/)
4. [Raspberry Pi Compute Module documentation](https://www.raspberrypi.com/documentation/computers/compute-module.html)

## Fact-to-source map

| Fact group | Primary source(s) | Status |
|---|---|---|
| BCM2712 quad Cortex-A76 at 2.4 GHz, 2/4/8/16 GB LPDDR4X-4267 with ECC, 16/32/64 GB eMMC or Lite with SDIO 2.0, 55 x 40 x 4.7 mm module, two 100-pin connectors, optional certified wireless module, MIPI I2C and HAT ID buses, debug UART, Fan_PWM/Fan_Tacho, PMIC and EEPROM control signals, power sequencing | 1 | verified against the official module datasheet |
| CM5IO 160 x 90 mm carrier: USB Type-C PD 5 V at 5 A main input, J8 external 5 V input, RTC battery, 2x HDMI 2.0, 2x MIPI DSI/CSI FPC, Gigabit Ethernet with PoE+ support, 2x USB 3.0 Type-A (~1.2 A combined limit), 1x USB 2.0 Type-C, M.2 M-key PCIe, microSD for CM5 Lite, 40-pin HAT header, 4-pin fan, J2/J3/J6 jumpers, R4/R5 Vref selection | 2 | verified against the official IO board datasheet (release 3) |
| Product positioning, ordering options, availability | 3 | date-checked product page; no immutable revision is published |
| Compute Module ecosystem, bootloader and image procedure | 4 | date-checked documentation; procedure must be re-read for the installed bootloader version |
| Real-time latency, thermal limits under sustained load, PD negotiation with a non-Raspberry Pi supply, custom-carrier pin exposure | 1, 2, and 4 | gap until the exact image, carrier, and power supply are measured |

Source status: the CM5 and CM5IO datasheets were checked on 2026-12-07. The
Raspberry Pi product and documentation pages reject automated clients; they are
date-checked and a human must confirm the current revision. `physical_status:
unverified` — no boot, latency, thermal, or power measurement is claimed here.
