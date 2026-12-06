# ESP32 coredump path

Use this when a panic is gone after reboot and the serial log only shows a
backtrace with addresses. A flash coredump keeps the task state for offline
decoding.

## Enable it

In ESP-IDF menuconfig:

- `CONFIG_ESP_COREDUMP_ENABLE_TO_FLASH=y`
- `CONFIG_ESP_COREDUMP_DATA_FORMAT_ELF=y` (preferred) or binary
- `CONFIG_ESP_COREDUMP_CHECKSUM_CRC32=y`

The partition table needs a `coredump` partition with subtype `esp_coredump`.
A custom `partitions.csv` entry looks like:

```csv
coredump, data, esp_coredump, , 64K
```

The default Arduino-ESP32 partition schemes usually do not include one. A
custom scheme and a matching flash layout are required; do not assume the
default OTA or SPIFFS layout has room.

## Decode it

With ESP-IDF:

```bash
idf.py coredump-info
idf.py coredump-debug
```

`idf.py monitor` also offers to decode a coredump when it finds one. The
standalone `esp-coredump` tool can read a dump from a file or a partition.

Keep the exact ELF that produced the panic. A rebuild moves addresses and makes
the decode misleading.

## Arduino-ESP32

The Arduino core does not enable flash coredumps by default. You need a custom
partition table, the ESP-IDF coredump component, and the matching core version.
If the project is Arduino-only and a custom partition is not acceptable, use the
serial backtrace plus `addr2line` and a Wokwi reproduction instead.

## USB Serial/JTAG boards

ESP32-C3/C6/S3 boards can expose the console over USB Serial/JTAG. Panic output
still appears on that console, but the coredump lives in flash. Check
`CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG` and the exact board routing before assuming
the UART pins carry the panic.

## Evidence to keep

- exact board, core/IDF version, and ELF
- partition table and coredump partition offset/size
- reset reason and panic text
- decoded task/backtrace
- the change that fixed it and the regression scenario

A coredump is runtime evidence, not proof that the physical rail, wiring, or
sensor is healthy.
