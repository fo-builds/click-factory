# Click Task Factory (Innodata AI Hackathon, Coding Task Factory track)

A task factory that turns a supplied software repository into Harbor-valid
feature-development task packages. This instance builds 5 tasks from
`pallets/click` (CLI library) at base commit
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (v8.5.1).

## Layout

- `factory/specs/*.json` — one spec per feature: what it does, which branch
  carries the oracle, which test file gates it, which regression suites guard it
- `factory/patches/*.patch` — oracle patches, one per feature, produced as
  feature branches on the base commit
- `factory/pipeline.py` — generates task packages from the specs: task.toml,
  instruction.md, environment + tests Dockerfiles, test.sh, oracle solution
- `factory/verify.py` — runs Harbor's two standard passes locally on fresh
  base-commit worktrees and writes `fail_to_pass.json` / `pass_to_pass.json`
  from observed results
- `tasks/<task_id>/` — the 5 generated Harbor task packages
- `evidence/` — per-task validation records + junit reports for both passes
- `report/technical_explanation.md` — design decisions and findings

## The 5 tasks

| Task | Feature | Difficulty | fail_to_pass |
|---|---|---|---|
| click-tabulate | `click.tabulate()` aligned text tables | medium | 10 |
| click-command-aliases | `Command(aliases=[...])` alternate names | medium | 8 |
| click-confirm-timeout | `confirm(timeout=, timeout_default=)` | medium | 5 |
| click-prompt-max-attempts | `prompt(max_attempts=)` retry cap | easy | 4 |
| click-choice-suggestions | Choice "Did you mean ...?" suggestions | easy | 3 |

All tasks: new behavior only, no rewrites of existing code paths, each gated
by a fresh test file plus the untouched regression suite of the touched module.

## Reproduce

```
python3 factory/pipeline.py --repo /path/to/click-repo
python3 factory/verify.py   # fills pass lists, writes evidence/
harbor run -p tasks/click-confirm-timeout -a nop -k 1 -o out/ --no-delete -y
harbor run -p tasks/click-confirm-timeout -a oracle -k 1 -o out/ --no-delete -y
```
