#!/bin/bash
# Runs from the repo working directory. Copies the packaged feature tests
# into the repo, installs click, runs the feature tests plus the regression
# suites, and writes the reward.
set -u
pip install --quiet -e . || pip install --quiet --no-build-isolation -e .
cp /tests/test_prompt_max_attempts.py tests/
pytest --ctrf /logs/verifier/ctrf.json /tests/test_prompt_max_attempts.py tests/test_termui.py -rA
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
