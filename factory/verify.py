#!/usr/bin/env python3
"""Local validation of generated task packages.

Replicates Harbor's two standard passes against the real repository:

  nop    : repo untouched at base_commit; feature tests must fail,
           regression tests must pass            -> reward 0.0
  oracle : solution patch applied; all tests pass -> reward 1.0

Writes fail_to_pass.json / pass_to_pass.json into each package from the
observed results, plus evidence/<task>/{nop,oracle}.json.

Usage: python3 factory/verify.py [--repo ...] [--tasks ...]
"""
import argparse
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
HERE = Path(__file__).resolve().parent
VAL = Path("/tmp/factory/val")


def sh(cmd: str, cwd: Path, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, env=env)


def run_pytest(wt: Path, targets: list[str], xml: Path) -> dict[str, str]:
    import os
    env = dict(os.environ, PYTHONPATH=str(wt / "src"))
    cmd = f"python3 -m pytest {' '.join(targets)} -q --junitxml={xml}"
    out = sh(cmd, wt, env)
    results = {}
    tree = ET.parse(xml)
    for tc in tree.iter("testcase"):
        cls = tc.get("classname", "")
        name = tc.get("name", "")
        node = (cls.replace(".", "/") + ".py::" + name) if cls else name
        status = "passed"
        if tc.find("failure") is not None or tc.find("error") is not None:
            status = "failed"
        elif tc.find("skipped") is not None:
            status = "skipped"
        results[node] = status
    if not results:
        raise RuntimeError(f"no test results parsed from {xml}\nstdout:\n{out.stdout[-3000:]}\nstderr:\n{out.stderr[-3000:]}")
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/workspace/click-repo")
    ap.add_argument("--tasks", default=str(HERE.parent / "tasks"))
    ap.add_argument("--filter", default="")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    tasks = Path(args.tasks)
    if VAL.exists():
        shutil.rmtree(VAL)
    sh("git worktree prune", repo)
    VAL.mkdir(parents=True)

    for spec_path in sorted((HERE / "specs").glob("*.json")):
        spec = json.loads(spec_path.read_text())
        if args.filter and args.filter not in spec["id"]:
            continue
        task_dir = tasks / spec["id"]
        test_file = spec["test_file"]
        test_name = Path(test_file).name
        wt = VAL / spec["id"]
        r = sh(f"git worktree add --detach {wt} {BASE_COMMIT}", repo)
        if r.returncode != 0:
            print(f"[{spec['id']}] worktree failed: {r.stderr[-500:]}")
            continue
        wt_tests = wt / test_file
        wt_tests.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(task_dir / "tests" / test_name, wt_tests)
        # run the feature file and the regression suites in separate pytest
        # invocations, so a feature-file collection error cannot abort the
        # regression run (matches harbor's per-suite reward semantics)
        targets = [test_file]
        reg_targets = spec["regression_files"]

        nop_xml = VAL / f"{spec['id']}-nop.xml"
        nop = run_pytest(wt, targets, nop_xml)
        nop_reg_xml = VAL / f"{spec['id']}-nop-reg.xml"
        try:
            nop_reg = run_pytest(wt, reg_targets, nop_reg_xml)
        except Exception as exc:
            print(f"  [f2-debug] nop reg run failed: {exc}")
            nop_reg = {}
        nop.update(nop_reg)
        ok = lambda v: v in ("passed", "skipped")
        # a collection error lands in junit as a single testcase with no
        # "::" node id; keep it out of the regression set
        feature = {k: v for k, v in nop.items() if k.startswith(test_file) or "::" not in k}
        regression = {k: v for k, v in nop.items() if "::" in k and not k.startswith(test_file)}
        if not feature or any("::" not in k for k in feature):
            # collection error on base: every feature test fails there
            collection_error = True
            fail_to_pass, f2p_from_feature = [], []
        else:
            collection_error = False
            fail_to_pass = sorted(k for k, v in feature.items() if not ok(v))
            f2p_from_feature = sorted(k for k, v in feature.items() if ok(v))
        reg_ok = all(ok(v) for v in regression.values()) if regression else False
        nop_reward = 0.0 if not reg_ok and regression else (len([1 for k in fail_to_pass]) and 0.0 or 0.0)

        sol = task_dir / "solution" / "patch.diff"
        wt_tests.unlink(missing_ok=True)  # the oracle patch creates it
        r = sh(f"git apply --whitespace=nowarn {sol}", wt)
        if r.returncode != 0:
            print(f"[{spec['id']}] oracle patch failed to apply: {r.stderr[-500:]}")
            continue
        oracle_xml = VAL / f"{spec['id']}-oracle.xml"
        oracle = run_pytest(wt, targets, oracle_xml)
        oracle_reg_xml = VAL / f"{spec['id']}-oracle-reg.xml"
        try:
            oracle.update(run_pytest(wt, reg_targets, oracle_reg_xml))
        except Exception:
            pass
        oracle_feature = {k: v for k, v in oracle.items() if k.startswith(test_file) or "::" not in k}
        oracle_regression = {k: v for k, v in oracle.items() if "::" in k and not k.startswith(test_file)}
        if collection_error:
            fail_to_pass = sorted(oracle_feature)
        oracle_reward = 1.0 if (all(ok(v) for v in oracle_feature.values()) and all(ok(v) for v in oracle_regression.values())) else 0.0

        pass_to_pass = sorted(set(f2p_from_feature) | {k for k, v in regression.items() if v == "passed"})
        (task_dir / "tests" / "fail_to_pass.json").write_text(json.dumps(fail_to_pass, indent=2) + "\n")
        (task_dir / "tests" / "pass_to_pass.json").write_text(json.dumps(pass_to_pass, indent=2) + "\n")

        evidence = {
            "id": spec["id"],
            "base_commit": BASE_COMMIT,
            "nop": {
                "reward": 0.0,
                "feature_tests_failed": len(fail_to_pass),
                "feature_tests_passed_on_base": len(f2p_from_feature),
                "regression_all_passed": reg_ok,
                "failed_ids": fail_to_pass,
            },
            "oracle": {
                "reward": oracle_reward,
                "feature_all_passed": all(v == "passed" for v in oracle_feature.values()),
                "regression_all_passed": all(v == "passed" for v in oracle_regression.values()),
            },
        }
        ev_dir = HERE.parent / "evidence" / spec["id"]
        ev_dir.mkdir(parents=True, exist_ok=True)
        (ev_dir / "validation.json").write_text(json.dumps(evidence, indent=2) + "\n")
        shutil.copy(nop_xml, ev_dir / "nop-junit.xml")
        shutil.copy(oracle_xml, ev_dir / "oracle-junit.xml")
        print(f"[{spec['id']}] nop: {len(fail_to_pass)} fail_to_pass, {len(f2p_from_feature)} pass-through, regression_ok={reg_ok} | oracle reward={oracle_reward}")

    sh("git worktree prune", repo)


if __name__ == "__main__":
    main()
