---
name: hardware-selection-and-layout
description: Own exact-board resolution, source-backed pin maps, GPIO planning, wiring safety, level shifting, and datasheet extraction for embedded hardware. Use when a request names a board, asks which board to choose, needs a pin map or declaration, checks wiring/voltage/pull-ups, or must extract a fact from a datasheet.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - which board or MCU should I use
    - pin map or GPIO declarations
    - is this wiring safe
    - level shifting, pull-ups, or 5 V into a 3.3 V input
    - what does the datasheet say
    - exact board revision and module suffix
---

# Hardware Selection and Layout

Five hardware questions share one intake and one source discipline: which exact
target is this, which pins may I use, is the wiring safe, what does the primary
source actually say, and should this board be replaced.

Read `../../docs/arduino-skill-contract.md` first; it fixes the pin declaration
convention, the identity envelope, and the physical gate.

## Exact-board resolution

```bash
python3 ../../scripts/resolve_board_profile.py --query "<board name>" --purpose lookup
python3 ../../scripts/resolve_board_profile.py --query "ESP32-C6" --purpose pin --identity module_variant=WROOM-1
```

Resolve `id`, `name`, or `aliases` to exactly one profile in
`../../references/boards/index.json`, then read the linked Markdown profile and
its fact-to-source map. A non-zero resolver status is a stop condition, not
permission to guess. For a `bounded-variant-family` profile, confirm the variant
and every field in `required_for_pin_advice` / `required_for_electrical_advice`
in the profile's `identity_contract` before advice that depends on that boundary;
never silently choose a variant.
Emit the machine-readable resolution envelope before the shared prose sections:

```yaml
resolution_status: resolved | needs-disambiguation | unsupported | profile-gap
board_id: <index id or null>
profile: <references/boards/*.md or null>
identity:
  profile_type: <exact-board | bounded-variant-family | null>
  variant: <confirmed value or unknown>
required_disambiguators: []
evidence:
  physical_status: unverified
```

The envelope is a routing record, not a build, upload, or hardware proof.

Keep MCU electrical limits separate from regulator, connector, total-GPIO, radio
peak, and external-load limits. Preserve every `unknown`, `gap`, and `verify`
statement. Detail: `references/board-profile-lookup.md`,
`../../references/boards/ai-reference-schema.md`.

## Board choice

Requirements → constraints → candidates → decision, with the rejected candidates
and the reason. Score against the requirements that actually bind: logic level,
peripheral count, memory with headroom, sleep current, package/handling,
toolchain maturity, lifecycle, and cost class. A recommendation without the
runner-up and the tradeoff is not a decision. Detail:
`references/board-selection.md`; tool:

```bash
python3 ../../scripts/select_hardware.py --requirements assets/example-hardware-requirements.json
python3 ../../scripts/select_board.py --input assets/example-requirements.json
```

## Pin plan and wiring

1. Start from the resolved profile: reserved, strapping, flash, USB, ADC2, and
   input-only pins are constraints, not suggestions.
2. One owner per pin; list logical ID, physical GPIO, direction, bus, voltage
   domain, and pull state.
3. Check level compatibility in both directions. 5 V into a 3.3 V input needs a
   level shifter or divider, and a shared ground does not solve a level mismatch;
   3.3 V driving a 5 V input is a separate question (some 5 V inputs are
   TTL-thresholded, many are not).
4. Check total current per pin, per port group, and per regulator — then check
   the board's aggregate limit, which is smaller.
5. Export the netlist and open questions before wiring physically. Detail:
   `references/pin-planning.md`, `references/wiring-safety.md`.

```bash
python3 ../../scripts/plan_wiring.py --project project.json
```

For requested C++ declarations, keep the repository convention: raw
`constexpr int` lines, fixed numeric order from the user's logical ID, no extra
syntax. Emit only the declarations as plain text — no code fence, no trailing
comment, and no explanation. Logical IDs are never physical GPIO numbers.

Pin handoff from a resolution to the pin plan:

```text
board_id: <index id>
profile: <references/boards/*.md>
resolution_status: <resolved | needs-disambiguation | unsupported | profile-gap>
exact_identity: <board revision and module, or unknown>
framework_core: <framework/core/version or unknown>
reserved_or_risky_pins: <list from the profile>
unresolved: <open gaps>
```

If several profiles match, stop and ask. A marketing family, a clone, or a
carrier board is not an exact match, so do not map pins from a similar board.
Zero matches means the target is unsupported by the indexed board set: only add
a profile built from the minimum primary sources. The framework list in the index
(say Arduino CLI, ESP-IDF, or PlatformIO) is compatibility scope, not proof that a
build ran; report build, upload, and system separately and keep them unverified
until evidenced.

Check level compatibility before any pin advice: a shared ground does not solve
a level mismatch, and a 5 V driver into a 3.3 V input needs a level shifter or
divider.

## Datasheet facts

Extract only what the source states, with page/section and revision:

```bash
python3 ../../scripts/extract_specs.py --pdf datasheet.pdf --query "absolute maximum"
```

Record the exact document revision and date. A fact from an application note is
not a guaranteed operating condition; a typical value is not a limit; an
absolute maximum is not an operating point. Detail and the parameter list:
`references/datasheet-extraction.md`, `references/common-parameters.md`.

## Ownership

- `analog-front-end-design` owns sensor-chain gain, excitation, and offset budget.
- `power-and-battery-systems` owns source sizing; `power-rail-design` owns
  regulator topology.
- `signal-integrity-review` owns edge rate, termination, and return paths;
  `emc-precompliance` owns filter and clamp choices.
- `board-bringup-and-production-test` owns first-article and EOL test points.
- `interface-and-bus-debugging` owns a bus that does not answer.

## Verification

State the exact board revision, module suffix, core/framework, and toolchain
version. Mark `physical_status: unverified` until a measurement, photo, or log
exists. A wiring plan is design evidence; only a measurement is hardware
evidence.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
