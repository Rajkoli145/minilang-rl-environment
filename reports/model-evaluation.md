# Open-model evaluation: 15 MiniLang instances

The 15 MiniLang repair instances were run sequentially with Harbor 0.28.0 and
Terminus 2 using `deepseek/deepseek-v4.1-flash:free` through Numes. Each task
allowed 1,800 seconds of agent time. The run started on 2026-12-09 and lasted
4 hours 19 minutes. The raw Harbor job summary is in `model-result.json`.

```bash
harbor run -p instances --agent terminus-2 \
  --model 'deepseek/deepseek-v4.1-flash:free' \
  --base-url https://api.numes.ai/api/v1 \
  --api-key-name NUMES_API_KEY \
  --api-format openai_chat_completions --sm \
  --n-concurrent 1
```

| Instance | Original run | Clean rerun job | Final valid reward |
| --- | --- | --- | ---: |
| 01 | 1.0, no exception | — | 1.0 |
| 02 | Invalid: Numes provider capacity exhausted | `2026-12-09__16-14-06` (118/118 passed, no exception) | 1.0 |
| 03 | 1.0, agent timeout after repaired code passed | — | 1.0 |
| 04 | 1.0, no exception | — | 1.0 |
| 05 | 1.0, no exception | — | 1.0 |
| 06 | 1.0, no exception | — | 1.0 |
| 07 | Invalid: Numes provider capacity exhausted | `2026-12-09__16-24-05` (118/118 passed, no exception) | 1.0 |
| 08 | 1.0, no exception | — | 1.0 |
| 09 | Invalid: Harbor could not start tmux; verifier did not run | `2026-12-09__16-31-20` (118/118 passed, no exception) | 1.0 |
| 10 | 1.0, no exception | — | 1.0 |
| 11 | 1.0, no exception | — | 1.0 |
| 12 | 1.0, no exception | — | 1.0 |
| 13 | 1.0, no exception | — | 1.0 |
| 14 | 1.0, agent timeout after repaired code passed | — | 1.0 |
| 15 | 1.0, no exception | — | 1.0 |

Harbor's mean reward was **1.0 across the 12 valid rewards**. Ten of those
trials ended without an exception. Instances 03 and 14 reached the time limit,
but their final code passed all 118 verifier tests and Harbor marked their
rewards valid. Instances 02 and 07 also passed all 118 tests, but Harbor marked
their rewards invalid because the model endpoint returned a rate-limit error.
Instance 09 has no verifier result because its tmux session did not start.
The invalid instances were rerun individually with the same model, agent,
endpoint, and 1,800-second task limit. Their results appear in the table.
The raw Harbor summaries are `rerun-02-result.json`, `rerun-07-result.json`,
and `rerun-09-result.json`.

The local oracle and nop checks completed across all 15 instances before this
model run: oracle scored 1.0 on every instance; nop scored 0.0 on every
instance, with no exceptions in either check. Their raw Harbor summaries are
`oracle-result.json` and `nop-result.json`.

Taking each instance's original valid score where available and its clean
rerun otherwise gives **15 valid scores out of 15 instances, all 1.0**. The
combined mean reward is **1.0**. This result shows that the family is solvable
for this model under the tested settings; it does not establish that the family
discriminates between models of different ability. The provider and tmux
errors are infrastructure outcomes, not model failures.
