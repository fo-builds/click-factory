# Command aliases: invoke a command under alternate names

CLI frameworks commonly let a command be reachable under more than one name (long form plus short form, renamed commands kept backward compatible).

Add an `aliases` parameter to `click.Command.__init__` (accepting an iterable of alternate names). Behavior required:

- invoking the command by any alias runs it exactly as if invoked by its real name
- the real name still works, and always wins if a group also has a child with that name
- aliases are shown in the command's `--help` output
- aliases are NOT listed as standalone subcommands of a group
- a group invocation with an unknown non-alias name still fails cleanly

Acceptance: `tests/test_aliases.py` passes without breaking the existing command/group tests.
