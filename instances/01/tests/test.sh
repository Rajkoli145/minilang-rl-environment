#!/bin/bash
# Deps (pytest, pytest-json-ctrf) are already baked into environment/Dockerfile.
# This script installs nothing at verify time.
set -o pipefail

pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA
exit_code=$?

test_count=$(python3 -c "import json; d=json.load(open('/logs/verifier/ctrf.json')); print(d.get('results',{}).get('summary',{}).get('tests',0))")

if [ $exit_code -eq 0 ] && [ "$test_count" -gt 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
