# Add a tabulate helper for aligned text tables

The `click` CLI library needs a way to render aligned text tables, for commands that tabulate data in their output and help text.

Add a `tabulate` helper in `click/formatting.py` and expose it as `click.tabulate`. It must:

- measure column widths from the cell contents and cap total width to the terminal width
- right-align numeric cells by default, left-align everything else
- accept a per-column alignment mapping (left/right/center)
- render an optional headers row followed by a separator line
- pad ragged rows (short rows get empty trailing cells)
- render `None` cells as empty strings
- raise `ValueError` on an unknown alignment name or a negative padding

An agent should be able to implement this by reading the existing formatting utilities in `click/formatting.py`. Acceptance: `tests/test_tabulate.py` passes without breaking the existing formatting tests.
