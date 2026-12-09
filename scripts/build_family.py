#!/usr/bin/env python3
"""Build 15 independent MiniLang repair tasks from the verified interpreter.

The output is a local Harbor dataset: `harbor run -p instances ...` discovers
each immediate child task. Each variant changes one semantic behavior, while
the specification, verifier, and reference solution remain common.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "task"
DESTINATION = ROOT / "instances"

FAMILY_INSTRUCTION = """The MiniLang interpreter in `/app/data/interpreter/` has one deliberately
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
"""


@dataclass(frozen=True)
class Variant:
    label: str
    file: str
    old: str
    new: str


VARIANTS = (
    Variant(
        "immutable bindings",
        "environment.py",
        """            if name not in self.mutable_vars:
                raise RuntimeError(f"Cannot reassign immutable variable '{name}'")
            self.values[name] = value""",
        """            self.values[name] = value""",
    ),
    Variant(
        "nearest-scope assignment",
        "environment.py",
        """        if self.enclosing:
            self.enclosing.assign(name, value)
            return""",
        """        if self.enclosing:
            self.enclosing.values[name] = value
            return""",
    ),
    Variant(
        "undefined variable reads",
        "environment.py",
        """    def get(self, name):
        if name in self.values:
            return self.values[name]
        if self.enclosing:
            return self.enclosing.get(name)
        raise RuntimeError(f"Undefined variable '{name}'")""",
        """    def get(self, name):
        if name in self.values:
            return self.values[name]
        if self.enclosing:
            return self.enclosing.get(name)
        return None""",
    ),
    Variant(
        "right-associative exponentiation",
        "parser.py",
        """        if self.current.type == TokenType.STARSTAR:
            op = self.current.value
            self._advance()
            right = self._parse_pow()
            left = BinaryOp(op, left, right)""",
        """        while self.current.type == TokenType.STARSTAR:
            op = self.current.value
            self._advance()
            right = self._parse_unary()
            left = BinaryOp(op, left, right)""",
    ),
    Variant(
        "short-circuit and",
        "evaluator.py",
        """            if not self._is_truthy(left):
                return False
            return self._is_truthy(self._evaluate(expr.right, env))""",
        """            right = self._evaluate(expr.right, env)
            if not self._is_truthy(left):
                return False
            return self._is_truthy(right)""",
    ),
    Variant(
        "short-circuit or",
        "evaluator.py",
        """            if self._is_truthy(left):
                return True
            return self._is_truthy(self._evaluate(expr.right, env))""",
        """            right = self._evaluate(expr.right, env)
            if self._is_truthy(left):
                return True
            return self._is_truthy(right)""",
    ),
    Variant(
        "empty-string truthiness",
        "evaluator.py",
        """    def _is_truthy(self, value):
        if value is None:
            return False""",
        """    def _is_truthy(self, value):
        if value is None or value == "":
            return False""",
    ),
    Variant(
        "boolean printing",
        "evaluator.py",
        """        if isinstance(value, bool):
            return "true" if value else "false"
""",
        """        if isinstance(value, bool):
            return str(value)
""",
    ),
    Variant(
        "division toward zero",
        "evaluator.py",
        """        if expr.op == "/":
            self._check_number_operands(expr.op, left, right)
            if right == 0:
                raise RuntimeError("Division by zero")
            sign = -1 if (left < 0) ^ (right < 0) else 1
            return sign * (abs(left) // abs(right))""",
        """        if expr.op == "/":
            self._check_number_operands(expr.op, left, right)
            if right == 0:
                raise RuntimeError("Division by zero")
            return left // right""",
    ),
    Variant(
        "modulo dividend sign",
        "evaluator.py",
        """        if expr.op == "%":
            self._check_number_operands(expr.op, left, right)
            if right == 0:
                raise RuntimeError("Division by zero")
            sign = -1 if (left < 0) ^ (right < 0) else 1
            quotient = sign * (abs(left) // abs(right))
            return left - (quotient * right)""",
        """        if expr.op == "%":
            self._check_number_operands(expr.op, left, right)
            if right == 0:
                raise RuntimeError("Division by zero")
            return left % right""",
    ),
    Variant(
        "division-by-zero error type",
        "evaluator.py",
        """        if expr.op == "/":
            self._check_number_operands(expr.op, left, right)
            if right == 0:
                raise RuntimeError("Division by zero")""",
        """        if expr.op == "/":
            self._check_number_operands(expr.op, left, right)""",
    ),
    Variant(
        "negative exponent error",
        "evaluator.py",
        """        if expr.op == "**":
            self._check_number_operands(expr.op, left, right)
            if right < 0:
                raise RuntimeError("Negative exponent")
            return left ** right""",
        """        if expr.op == "**":
            self._check_number_operands(expr.op, left, right)
            return left ** right""",
    ),
    Variant(
        "boolean-integer equality",
        "evaluator.py",
        """        if expr.op == "==":
            if type(left) != type(right):
                return False
            return left == right
        if expr.op == "!=":
            if type(left) != type(right):
                return True
            return left != right""",
        """        if expr.op == "==":
            return left == right
        if expr.op == "!=":
            return left != right""",
    ),
    Variant(
        "function arity",
        "evaluator.py",
        """        if len(args) != len(callee.params):
            raise RuntimeError(
                f"Function expects {len(callee.params)} arguments, got {len(args)}"
            )

        self.recursion_depth += 1""",
        """        self.recursion_depth += 1""",
    ),
    Variant(
        "recursion boundary",
        "evaluator.py",
        """        if self.recursion_depth > MAX_RECURSION_DEPTH:
            raise RecursionError("Maximum recursion depth exceeded")""",
        """        if self.recursion_depth >= MAX_RECURSION_DEPTH:
            raise RecursionError("Maximum recursion depth exceeded")""",
    ),
)


def task_config(index: int) -> str:
    return f'''artifacts = ["/app/data/interpreter/evaluator.py", "/app/data/interpreter/parser.py", "/app/data/interpreter/environment.py", "/app/data/interpreter/run.py"]

[task]
name = "local/minilang-repair-{index:02d}"
description = "Repair the MiniLang interpreter so it conforms to the supplied language specification."

[metadata]
family = "minilang-repair"
instance_id = "{index:02d}"

[verifier]
timeout_sec = 120.0
environment_mode = "separate"

[agent]
timeout_sec = 1800.0

[environment]
build_timeout_sec = 600.0
cpus = 1
memory_mb = 2048
storage_mb = 10240
gpus = 0
allow_internet = true
mcp_servers = []
'''


def main() -> None:
    if DESTINATION.exists():
        raise SystemExit(f"Refusing to overwrite {DESTINATION}")

    for index, variant in enumerate(VARIANTS, 1):
        directory = DESTINATION / f"{index:02d}"
        shutil.copytree(
            SOURCE,
            directory,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
        )
        interpreter = directory / "environment" / "data" / "interpreter"
        for corrected in (SOURCE / "solution" / "corrected").glob("*.py"):
            shutil.copyfile(corrected, interpreter / corrected.name)

        target = interpreter / variant.file
        content = target.read_text()
        if content.count(variant.old) != 1:
            raise RuntimeError(f"Mutation {index:02d} does not match its source exactly")
        target.write_text(content.replace(variant.old, variant.new, 1))
        (directory / "task.toml").write_text(task_config(index))
        (directory / "instruction.md").write_text(FAMILY_INSTRUCTION)

    print(f"Built {len(VARIANTS)} independent tasks in {DESTINATION}")


if __name__ == "__main__":
    main()
