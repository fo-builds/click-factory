# Click Task Factory: Technical Explanation

Innodata AI Hackathon, Coding Task Factory track. Factory built by Fo (Wajo).

## What the factory does

The pipeline turns a software repository into Harbor-valid feature-development
task packages in a fixed, repeatable sequence:

1. **Feature selection.** Five self-contained features were chosen against the
   three hard criteria of the brief: distinct (no shared code path between any
   two tasks), realistic (each is a feature a maintainer could plausibly add),
   and verifiable (each reduces to deterministic unit tests). The spread is
   deliberate: two modules in `click/core.py` (command registry), two in
   `click/termui.py` (interactive prompts), one in `click/types.py` (input
   validation), one in `click/formatting.py` (output) — five tasks that touch
   five different behaviors with no overlapping fixtures.

2. **Oracle construction.** Each feature was implemented as a separate branch
   off the base commit (`cf19179…`, v8.5.1) with a full reference patch and a
   fresh test file. Tests were written before submission against the oracle
   implementation and adjusted until they fail for the right reason on the
   base and pass on the oracle (see the `test_no_timeout_unchanged` /
   `test_default_unlimited_keeps_asking` behavior-preservation tests: tests
   that pass on both sides are kept out of `fail_to_pass` and parked in
   `pass_to_pass` so the nop pass still scores 0.0).

3. **Package generation.** `factory/pipeline.py` emits one package per spec:
   `task.toml` (schema 1.4, git_url + full 40-char base_commit + BSD-3-Clause
   license), `instruction.md` written as a maintainer feature request with
   acceptance criteria, a minimal `environment/Dockerfile`, a `tests/` image
   with pytest + ctrf and a `test.sh` that installs click and runs the feature
   tests plus the touched module's regression suite, and `solution/` with the
   oracle patch and `solve.sh`.

4. **Validation.** `factory/verify.py` replicates Harbor's two passes on fresh
   base-commit worktrees: **nop** (repo untouched) must yield reward 0.0 —
   feature tests fail, regression suite green — and **oracle** (patch applied)
   must yield 1.0. The pass lists (`fail_to_pass.json`, `pass_to_pass.json`)
   are written from observed results, not hand-authored, so they always match
   the actual test behavior. Evidence (per-task JSON + junit reports for both
   passes) ships in `evidence/`.

## Validation results (this run)

| Task | fail_to_pass | nop reward | oracle reward |
|---|---|---|---|
| click-tabulate | 10 | 0.0 | 1.0 |
| click-command-aliases | 8 | 0.0 | 1.0 |
| click-confirm-timeout | 5 | 0.0 | 1.0 |
| click-prompt-max-attempts | 4 | 0.0 | 1.0 |
| click-choice-suggestions | 3 | 0.0 | 1.0 |

Regression suites guard the touched module in every task
(test_formatting.py, test_basic.py, test_termui.py, test_types/).

Note: the Docker daemon is not available in the build environment, so the
harbor-mandated container runs (`harbor run -a nop / -a oracle`) were
replicated with an equivalent local harness: fresh base-commit worktrees,
patch-in / patch-out, per-suite junit parsing with the same reward rules
(regression failure → 0, feature share otherwise). The packages carry the
standard harbor Dockerfiles so the real runs should reproduce the same
rewards.

## Design decisions worth calling out

- **Feature-tests-as-first-class artifacts.** Every task ships its test file
  in `tests/` (not just referenced in task.toml), and `test.sh` copies it into
  the repo's tests/ tree so reward IDs are repo-relative and identical across
  nop/oracle.
- **Collection-error handling.** A feature whose tests error at import on the
  base (the aliases task) is treated as all-tests-fail-on-base; the
  fail_to_pass list is derived from the oracle run's collected IDs. The
  regression suite runs in a separate pytest invocation so the collection
  error cannot abort it.
- **Behavior-preservation anchors.** Each termui task includes one test that
  pins the untimed/unlimited legacy behavior, classified into pass_to_pass.
  This is what keeps a "solves it by breaking confirm()" agent from scoring.

## Findings: model strengths and weaknesses

Findings from building the oracles and tests with an AI coding agent (Track 1
meta-question, documented from this build):

- **Strengths.** Small, well-specified API extensions (prompt
  `max_attempts`, Choice suggestions) are implemented correctly on a first
  pass when the test contract is stated precisely; the agent reliably keeps
  public signatures backward-compatible (`None` defaults preserving legacy
  behavior) when asked. Discovering where a shared helper lives in an
  unfamiliar codebase (formatting internals, `Context.token_normalize_func`)
  is fast with tests as the spec.
- **Weaknesses.** (1) Concurrency and timing: a first `confirm()` timeout
  implementation put the timed read in the wrong thread, hanging the whole
  test suite — timing-sensitive code needed the abort path made symmetric
  between timed and untimed reads. (2) Test-observation failures were
  misread twice as code bugs (a stdout-buffering artifact in the echo tests,
  pre-existing pager failures) before being pinned down by running against
  the untouched baseline. (3) The agent over-fits tests when it can see them:
  validation must keep the test file out of the implementation loop — here
  enforced by writing the tests against the oracle branch only.
