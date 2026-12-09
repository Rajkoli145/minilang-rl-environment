#!/usr/bin/env python3
import os
import shutil

src_dir = os.path.join(os.path.dirname(__file__), "corrected")
target_dir = os.environ.get("TARGET_DIR", "/app/data/interpreter")
os.makedirs(target_dir, exist_ok=True)

for fname in ["evaluator.py", "parser.py", "environment.py", "run.py"]:
    src = os.path.join(src_dir, fname)
    dst = os.path.join(target_dir, fname)
    if os.path.isfile(src):
        shutil.copyfile(src, dst)

print(f"Applied fixes to {target_dir}")
