# prompt(): cap invalid retries with max_attempts

`click.prompt` re-prompts forever while the answer keeps failing validation, which can loop a script indefinitely.

Add a `max_attempts` parameter to `click.prompt`:

- after this many failed validation attempts (type conversion failures or mismatched confirmation prompts), print `Error: Maximum of N attempts reached.` and raise `Abort`
- a valid answer given before the cap is reached succeeds normally
- `max_attempts=None` (the default) keeps the existing unlimited retry behavior

Acceptance: `tests/test_prompt_max_attempts.py` passes without breaking the existing prompt behavior.
