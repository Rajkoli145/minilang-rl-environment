#!/usr/bin/env python3
"""Check that every family instance fails unchanged and passes when repaired."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
INSTANCES = ROOT / "instances"
CORRECTED = ROOT / "task" / "solution" / "corrected"


def pytest_result(task: Path, data: Path) -> tuple[int, str]:
    env = os.environ.copy()
    env["TARGET_DIR"] = str(data.resolve())
    result = subprocess.run(
        ["pytest", "-q", str(task / "tests" / "test_outputs.py")],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        timeout=120,
    )
    summary = result.stdout.splitlines()[-1] if result.stdout else result.stderr[-300:]
    return result.returncode, summary


def main() -> None:
    tasks = sorted(path for path in INSTANCES.iterdir() if (path / "task.toml").is_file())
    if len(tasks) != 15:
        raise SystemExit(f"Expected 15 tasks, found {len(tasks)}")

    for task in tasks:
        data = task / "environment" / "data"
        baseline_code, baseline_summary = pytest_result(task, data)
        if baseline_code != 1 or "failed" not in baseline_summary:
            raise SystemExit(f"{task.name}: unchanged task did not fail: {baseline_summary}")

        with tempfile.TemporaryDirectory(prefix=f"minilang-{task.name}-") as temp:
            repaired_data = Path(temp) / "data"
            shutil.copytree(data, repaired_data)
            for source in CORRECTED.glob("*.py"):
                shutil.copyfile(source, repaired_data / "interpreter" / source.name)
            oracle_code, oracle_summary = pytest_result(task, repaired_data)
            if oracle_code != 0:
                raise SystemExit(f"{task.name}: oracle failed: {oracle_summary}")

        print(f"{task.name}: nop={baseline_summary}; oracle={oracle_summary}", flush=True)


if __name__ == "__main__":
    main()
