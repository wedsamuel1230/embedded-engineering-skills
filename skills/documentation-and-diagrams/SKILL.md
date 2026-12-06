---
name: documentation-and-diagrams
description: Own project README generation and Mermaid diagrams for embedded repositories. Use when a request needs project documentation, a wiring or state-machine diagram, a task architecture figure, or a handoff document that states evidence and limitations.
license: MIT
metadata:
  version: 3.0.0
  triggers:
    - write a README for this project
    - diagram this state machine
    - flowchart or sequence diagram for firmware
    - document the wiring or task architecture
    - handoff document for this board
---

# Documentation and Diagrams

Documentation is a claim surface. A README that says "works" without naming the
evidence stage is worse than no README, and a diagram that invents a transition
is a bug report waiting to happen.

Read `../../docs/arduino-skill-contract.md` first.

## README

```bash
python3 scripts/generate_readme.py --help
```

Gather, do not invent: project purpose and non-goals, exact board and revision,
framework and toolchain versions, wiring summary, dependency list with versions,
how to build, how to flash, how to test, known limitations, and the evidence that
exists. Mark every unverified item as unverified. Detail and the full template:
`references/readme-generation.md`.

Every generated README keeps these sections, even when short:

1. Overview and what problem it solves.
2. Hardware table: component, quantity, role, revision or address.
3. Wiring or pin map, with logical IDs distinct from physical GPIO numbers.
4. Build and flash commands with exact versions.
5. Tests and evidence, labelled by stage.
6. Known limitations and unsupported targets.
7. Recovery and security notes.

## Diagrams

```bash
python3 scripts/generate_diagram.py --help
```

Choose the simplest diagram that explains the behavior:

- state flow → `references/code-patterns.md`;
- timing or protocol sequence → `references/diagram-templates.md`;
- task architecture → both, plus `runtime-and-control` for the actual ownership.

Run `references/validation-checklist.md` before presenting output. Diagram
rules: names and transitions must match the source exactly; one abstraction level
per diagram; no decorative nodes; if the code has no explicit state machine, do
not draw one — show the actual control flow.

## Rules

- Never document a feature as done from a build log.
- Never copy a pin number from a similar board; take it from the resolved profile.
- Keep secrets, tokens, and private network details out of generated documents.
- Prefer a short accurate README over a long aspirational one.

## Ownership

`build-and-project-workflow` supplies build and dependency facts;
`hardware-selection-and-layout` supplies pins and identity;
`quality-and-testing` supplies the evidence labels; `runtime-and-control` supplies
task and timing structure.

## Verification

State which facts came from which artifact. A README or diagram is maintenance
evidence only; it proves nothing about behavior on the target.

## Output

Use `../../docs/arduino-skill-contract.md`: assumptions, required tools and
versions, implementation steps, tests and evidence by stage, known limitations,
recovery and security notes.
