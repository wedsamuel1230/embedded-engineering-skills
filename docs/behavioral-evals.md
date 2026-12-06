# Behavioral evaluations

The forward-contract suite checks repository files. It does not prove that an
agent routes a prompt correctly or answers safely. This harness runs real
prompts through a user-supplied agent command:

```bash
python3 scripts/run_behavioral_evals.py \
  --command 'omp -p --no-session --no-tools --tools=read,grep,glob --no-lsp --model deepseek-v4.1-flash --thinking low --cwd . {prompt}' \
  --model deepseek-v4.1-flash \
  --timeout 180
```

It writes `evals/behavioral-results.json` with the command, model label, commit,
timestamp, response, per-case checks, and a `passed` flag. A missing command or
a failed agent authentication is `blocked`/`failed`, never a pass.

Cases live in `evals/behavioral-prompts.json`. Each case has a prompt, optional
skill, `min_chars`, `must_include_all`, `must_include_any`,
`must_include_all_groups` (each group needs one alternative, for bilingual
answers), and `must_not_include`. Keep criteria observable and safety-relevant;
do not assert exact prose.

## Current status

- The harness has host tests with a fake agent command.
- A Codex run on 2026-12-06 failed with HTTP 401 at the provider. That run is
  recorded as failed/blocked, not as behavioral evidence.
- A batched `omp` run is recorded in `evals/behavioral-results.json`: 12/12
  cases passed. Slow-model timeouts are recorded as failures, not passes. This
  is evidence for these cases, not a claim that every agent routes correctly.
