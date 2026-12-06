# Simulation fixtures

These fixtures are Tier 3 (board-level simulation) evidence, not hardware
proof. See `docs/research/simulation-evidence-pipeline-2026-12-06.md`.

## Layout

Each fixture is a directory with:

- `manifest.json` — board, FQBN, sketch path, scenario, timeout, claims, and
  serial expectations
- `wokwi.toml` — firmware paths relative to the fixture
- `diagram.json` — Wokwi circuit
- one `*.test.yaml` automation scenario
- one Arduino sketch directory

`scripts/run_simulation_evals.py` validates the contract, compiles with
`arduino-cli`, and optionally runs `wokwi-cli`.

## Commands

```bash
python3 scripts/run_simulation_evals.py --check
python3 scripts/run_simulation_evals.py --compile
WOKWI_CLI_TOKEN=wok_... python3 scripts/run_simulation_evals.py --simulate
```

Without `wokwi-cli` or `WOKWI_CLI_TOKEN`, the simulation stage reports
`blocked` with a reason. It never reports a pass it did not observe.

## Adding a fixture

1. Build the circuit in the Wokwi editor or copy a public example.
2. Keep the sketch small and deterministic; print stable serial markers such as
   `event=boot` and `READY`.
3. Use `wait-serial`, not fixed delays, for assertions.
4. Record what the model does **not** prove in `manifest.json`.
5. Run `--check` and `--compile` before opening a pull request.
