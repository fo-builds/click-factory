# Choice: suggest the closest valid value on invalid input

When a user mistypes a `click.Choice` value, the error only lists the valid options and gives no hint at what was meant.

Improve `Choice` error messages: when the invalid value is close to exactly one valid choice (similarity threshold 0.6), append `Did you mean <choice>?` to the existing message. Requirements:

- the near-miss match runs on the normalized forms, so case handling (`case_sensitive=False`) and the context's `token_normalize_func` apply to the search
- the suggestion shows the original (pre-normalization) choice
- a distant value gets the unchanged message with no suggestion
- a valid value never gets a suggestion

Acceptance: `tests/test_choice_suggestions.py` passes without breaking the existing type tests.
