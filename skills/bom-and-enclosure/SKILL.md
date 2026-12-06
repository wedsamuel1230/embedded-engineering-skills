---
name: bom-and-enclosure
description: Own sourced BOMs, mechanical envelopes, cutout placement, and enclosure generation for embedded projects. Use when a request needs a parts list, sourcing or cost view, an OpenSCAD case, board-fit dimensions, print settings, or connector cutouts.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - parts list or bill of materials
    - what do I need to buy for this project
    - enclosure, case, box, or housing
    - OpenSCAD case generation
    - board dimensions and mounting holes
    - connector cutouts and print settings
---

# BOM and Enclosure

The mechanical envelope and the parts list are the same decision seen twice: a
connector that is not cut out is not a connector, and a board without its
standoff height is not a fit.

Read `../../docs/arduino-skill-contract.md` first.

## BOM

```bash
uv run --no-project scripts/generate_bom.py --json assets/example-project.json --output bom.xlsx
uv run --no-project scripts/generate_bom.py --list
```

Formats: xlsx (default, needs `openpyxl`), csv, md, json. Every line carries
quantity, reference, exact part or module, voltage/current/interface, package,
sourcing hint, and the gap that must be verified. Separate the sourced catalog
data from the project's own line items, and never present a curated `recommended`
entry as a distributor-exact substitute — breakout boards add regulators, level
shifters, and connectors. Detail: `references/bom-generation.md`,
`references/example-bom.md`; catalog facts: `../../references/parts/index.json`.

Check before publishing a BOM:

1. Every powered load names its voltage and peak current.
2. Every bus line names its voltage domain and whether level shifting is present.
3. Every connector in the enclosure has a matching cutout.
4. Every `to_verify` item from the catalog entry survives into the list.

## Enclosure

```bash
python3 scripts/generate_enclosure.py --board uno --output build/case.scad
python3 scripts/enclosure_from_project.py project.json --output build/case
```

```bash
openscad -o build/case.stl build/case.scad
```

Workflow: measure or look up the board envelope (`references/dimensions.md`), add
clearance for connectors and cables, decide wall thickness and print settings,
place standoffs and cutouts, then generate. The project-based path derives the
base case and a connector-cutout wrapper from the project JSON. Detail:
`references/design-workflow.md`, `references/print-and-protection.md`;
starting template: `assets/basic-template.scad`.

## Rules

- Cutout position is a measurement, not a guess: derive it from the board
  envelope plus the connector datasheet, and mark the print as a fit test.
- A generated STL is design evidence. Fit is hardware evidence and needs a print
  plus a measurement.
- Ventilation, IP rating, and material choice are requirements, not decoration:
  a sealed case around a linear regulator is a thermal design.
- Never overwrite an existing project BOM or case silently.

## Ownership

`hardware-selection-and-layout` owns board identity and pin facts;
`power-rail-design` owns regulator topology and its dissipation;
`board-bringup-and-production-test` owns test-point access on the assembled unit;
`documentation-and-diagrams` owns the README that lists the assembly steps.

## Verification

State which dimensions came from a datasheet and which from a measurement. Mark a
print as `unverified` until it is printed and checked. Record the OpenSCAD version
and the exported file identity with the artifact.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
