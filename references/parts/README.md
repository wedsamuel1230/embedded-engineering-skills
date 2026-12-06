# Parts catalog

`index.json` is the source-backed selection catalog for sensors, power ICs,
interface ICs, motor drivers, wireless modules, SBCs, and dev boards that are
not in the board index.

## Rules

- Every entry names at least two manufacturer or primary datasheet sources.
- `recommendation` is `recommended`, `caution`, or `legacy`.
- A `recommended` part also needs `lifecycle`, `package`, and `to_verify`.
- `voltage`, `current`, and `interface` are datasheet-level facts. A breakout
  board may add a regulator, level shifter, pull-ups, or a connector; those
  stay in `to_verify`.
- No prices, stock counts, or distributor links. Availability changes.
- New designs should compare `alternatives`; `legacy` means "works, but not the
  first choice for a new battery or production design".

## Validate

```bash
python3 scripts/validate_parts.py
python3 -m unittest tests.test_parts_catalog -v
```

## Select

```bash
python3 skills/board-selection/scripts/select_board.py requirements.json
```

A `target_type` of `sensor`, `power`, `interface`, `motor`,
`wireless-module`, `sbc`, `mpu`, `part`, or `dev-board` routes to this catalog
or the board index as appropriate.
