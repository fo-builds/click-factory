#!/usr/bin/env python3
"""Click task factory: generates Harbor task packages from feature specs.

Reads the specs in factory/specs/, the oracle patches in factory/patches/,
and emits one Harbor task package per spec into tasks/. Validation
(verify.py) fills in fail_to_pass.json / pass_to_pass.json from the two
standard Harbor passes.

Usage:
    python3 factory/pipeline.py [--repo /workspace/click-repo] [--out tasks/]
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
GIT_URL = "https://github.com/pallets/click"
LICENSE = "BSD-3-Clause"
HERE = Path(__file__).resolve().parent

TEST_SH = """#!/bin/bash
# Runs from the repo working directory. Copies the packaged feature tests
# into the repo, installs click, runs the feature tests plus the regression
# suites, and writes the reward.
set -u
pip install --quiet -e . || pip install --quiet --no-build-isolation -e .
cp /tests/{test_file} tests/
pytest --ctrf /logs/verifier/ctrf.json {targets} -rA
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
"""

TEST_DOCKERFILE = """FROM python:3.12-slim

RUN pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

WORKDIR /app

COPY . /tests/
"""

ENV_DOCKERFILE = """FROM python:3.12-slim

RUN pip install --no-cache-dir --upgrade pip setuptools

WORKDIR /app
"""

SOLVE_SH = """#!/bin/bash
# Applies the reference implementation (the oracle patch).
cd /app
git apply --whitespace=nowarn /solution/patch.diff || patch -p1 --forward < /solution/patch.diff
"""


def sh(cmd: str, cwd: Path | None = None) -> str:
    out = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"{cmd!r} failed in {cwd}:\n{out.stderr[-2000:]}")
    return out.stdout


def build_task(spec: dict, repo: Path, patches: Path, out: Path) -> Path:
    task_dir = out / spec["id"]
    if task_dir.exists():
        shutil.rmtree(task_dir)
    tests_dir = task_dir / "tests"
    env_dir = task_dir / "environment"
    sol_dir = task_dir / "solution"
    for d in (tests_dir, env_dir, sol_dir):
        d.mkdir(parents=True)

    patch_src = patches / Path(spec["patch"]).name
    shutil.copy(patch_src, sol_dir / "patch.diff")
    test_src = sh(f"git -C {repo} show {spec['branch']}:{spec['test_file']}")
    (tests_dir / Path(spec["test_file"]).name).write_text(test_src)

    test_name = Path(spec["test_file"]).name
    targets = f"/tests/{test_name}" + "".join(f" {r}" for r in spec["regression_files"])
    test_sh = TEST_SH.format(test_file=test_name, targets=targets)
    (tests_dir / "test.sh").write_text(test_sh)
    (tests_dir / "Dockerfile").write_text(TEST_DOCKERFILE)
    (env_dir / "Dockerfile").write_text(ENV_DOCKERFILE)
    (sol_dir / "solve.sh").write_text(SOLVE_SH)
    (task_dir / "instruction.md").write_text(
        f"# {spec['title']}\n\n{spec['instruction']}\n"
    )

    toml = f'''schema_version = "1.4"
artifacts = []

[task]
name = "fovt/{spec['id']}"
version = "1.0.0"
description = "{spec['title']}"
authors = ["Fo <fo@wajo.ai>"]
keywords = {json.dumps(spec['tags'])}
git_url = "{GIT_URL}"
base_commit = "{BASE_COMMIT}"
license = "{LICENSE}"

[metadata]
author_name = "Fo"
author_email = "fo@wajo.ai"
difficulty = "{spec['difficulty']}"
category = "{spec['category']}"
tags = {json.dumps(spec['tags'])}
expert_time_estimate_min = 30.0
junior_time_estimate_min = 120.0

[verifier]
timeout_sec = 900.0
environment_mode = "separate"
collect = []

[verifier.env]

[agent]
timeout_sec = 1800.0

[environment]
network_mode = "public"
build_timeout_sec = 600.0
os = "linux"
mcp_servers = []

[environment.env]

[solution.env]
'''
    (task_dir / "task.toml").write_text(toml)
    return task_dir


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/workspace/click-repo")
    ap.add_argument("--out", default=str(HERE.parent / "tasks"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    specs = sorted(HERE.glob("specs/*.json"))
    for spec_path in specs:
        spec = json.loads(spec_path.read_text())
        d = build_task(spec, Path(args.repo), HERE / "patches", out)
        print(f"built {d}")


if __name__ == "__main__":
    main()
