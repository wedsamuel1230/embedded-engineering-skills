# Board-Support Trigger Evaluation

`evals/board-support-trigger-queries.json` is a held-out corpus for model-level
activation testing. It follows the Agent Skills guidance to mix positive,
negative, casual, exact, and near-miss prompts rather than treating keyword
presence as trigger proof.

## Run contract

Run each query three times in a clean agent context with the repository plugin
available. Record whether `skills/hardware-selection-and-layout/SKILL.md` was loaded, then
calculate the trigger rate per query. A positive query passes when the rate is
at least 0.5; a negative query passes when it is below 0.5. Keep the validation
split untouched while revising the description.

The repository's deterministic eval runner validates the board contract and the
trigger corpus shape, but it cannot observe a host agent's skill activation. A
model run must therefore be reported separately from `18/18`-style static
contract results. No model activation run is claimed in this checkout because
the delegated evaluation service was unavailable during this loop.

## Review boundaries

- Keep the essential trigger boundary in frontmatter `description`; metadata
  trigger hints are supplemental and nonstandard.
- Treat board choice, the pin plan, and wiring safety as one owned surface in
  near-miss owners when the user does not need a named-board reference.
- If a pin request names a board, the exact-board resolution is still a
  prerequisite even when the declaration format is the requested artifact.
- Do not claim a trigger pass from a static string search or from a successful
  board-profile lookup.
