# confirm(): wait for an answer with timeout and timeout_default

`click.confirm` waits indefinitely for an answer, which hangs scripts and background jobs.

Add `timeout` and `timeout_default` parameters to `click.confirm`:

- `timeout`: wait at most this many seconds for an answer. When the wait runs out, treat it as empty input: `timeout_default` wins if given, otherwise `default` applies, otherwise the prompt repeats.
- `timeout=None` (the default) waits indefinitely, exactly as today.
- An interrupt arriving while the timed wait is in progress must convert to `Abort` exactly like the untimed path.
- An answer that arrives within the wait must win over the timeout.

Acceptance: `tests/test_confirm_timeout.py` passes without breaking the existing confirm behavior.
