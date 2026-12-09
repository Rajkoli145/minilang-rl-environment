The MiniLang interpreter in `/app/data/interpreter/` has one deliberately
introduced semantic regression. The required language behavior is specified in
`/app/data/SPEC.md`.

Repair the regression so the interpreter behaves according to the specification,
while preserving behavior that already works. The result is the repaired source
code. Harbor collects these files for evaluation:

- `/app/data/interpreter/environment.py`
- `/app/data/interpreter/evaluator.py`
- `/app/data/interpreter/parser.py`
- `/app/data/interpreter/run.py`

You have 1800 seconds to complete this task.
