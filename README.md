# MiniLang repair environment family

This repository contains 15 independent coding tasks for evaluating an agent's
ability to debug a small interpreter. Each task starts with a different semantic
defect in the same MiniLang implementation. The agent sees the language
specification and source under `/app/data/` and repairs the interpreter in place.
Each agent instruction states that one regression was introduced, without naming it.

## Task family

The `instances/` directory is a local Harbor dataset. Each numbered child is a
self-contained task with its own Dockerfile, input code, instruction, verifier,
and reference solution. The numbers do not tell the agent which behavior is
broken. The defects are:

| Instance | Behavior to repair |
| --- | --- |
| 01 | Immutable `let` bindings |
| 02 | Assignment to the nearest enclosing scope |
| 03 | Undefined variable reads |
| 04 | Right-associative exponentiation |
| 05 | Short-circuit `and` |
| 06 | Short-circuit `or` |
| 07 | Empty-string truthiness |
| 08 | Boolean output formatting |
| 09 | Integer division toward zero |
| 10 | Modulo with the sign of the dividend |
| 11 | Division-by-zero error type |
| 12 | Negative exponent error |
| 13 | Boolean-versus-integer equality |
| 14 | Function argument count |
| 15 | Recursion depth boundary |

`task/` is the source template for the family generator and local oracle
validation. It is a harder multi-defect task and is not included in the
15-instance model score. `scripts/build_family.py` recreates the family from
its corrected reference interpreter and one targeted mutation per instance.
It refuses to overwrite an existing `instances/` directory.

## Reward and shortcut resistance

Each instance's verifier runs 118 behavioral assertions and awards reward
`1.0` only if all pass; otherwise it awards `0.0`. The grader checks runtime
outputs and errors, rather than looking for a particular source patch. It runs
in a separate verifier container. The Dockerfile copies only the specification
and buggy interpreter into the agent image; it does not copy tests or the
reference solution. Only the four permitted source artifacts are transferred
from the agent's container for verification. This keeps the test cases and
reward file out of the agent's workspace and prevents a simple edit to the
grader from earning reward.

## Reproduce locally

Requires Docker and Harbor. First check task packaging, then validate the
unchanged and corrected states. The local Python validation uses `pytest`.

```bash
harbor lint instances/*
python3 scripts/validate_family.py
harbor run -p instances/01 --agent oracle
harbor run -p instances/01 --agent nop
```

To evaluate all 15 tasks with an open model through Numes, set
`NUMES_API_KEY` in your shell and run:

```bash
harbor run -p instances --agent terminus-2 \
  --model 'deepseek/deepseek-v4.1-flash:free' \
  --base-url https://api.numes.ai/api/v1 \
  --api-key-name NUMES_API_KEY \
  --api-format openai_chat_completions --sm \
  --n-concurrent 1
```

Harbor writes the score summary and per-instance trajectories to `jobs/`.
Record the model, endpoint, time budget, per-instance rewards, timeouts, and
mean reward from a completed run. A timeout is reported separately from a
clean failure. Do not include API keys in the run log or repository.

The completed first evaluation and its three clean reruns are summarized in
[`reports/model-evaluation.md`](reports/model-evaluation.md). The original
errors remain documented alongside the final combined score. Raw Harbor
summaries for the model run, reruns, oracle, and nop checks are in `reports/`.
