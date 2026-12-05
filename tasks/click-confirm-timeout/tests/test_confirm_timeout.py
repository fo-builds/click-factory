import time

import click
from click.testing import CliRunner
import pytest


@pytest.fixture()
def slow_input(monkeypatch):
    monkeypatch.setattr(
        click.termui, "visible_prompt_func", lambda prompt: time.sleep(0.5) or "y"
    )


def test_timeout_returns_timeout_default(monkeypatch):
    # the answer arrives only after the wait has already expired
    monkeypatch.setattr(
        click.termui, "visible_prompt_func", lambda prompt: time.sleep(0.5) or "y"
    )
    start = time.monotonic()
    rv = click.confirm("ok?", timeout=0.05, timeout_default=False)
    assert rv is False
    assert time.monotonic() - start < 0.4


def test_answer_inside_timeout_wins(monkeypatch):
    monkeypatch.setattr(click.termui, "visible_prompt_func", lambda prompt: "y")
    assert click.confirm("ok?", timeout=1.0, timeout_default=False) is True


def test_timeout_falls_back_to_default(monkeypatch):
    monkeypatch.setattr(
        click.termui, "visible_prompt_func", lambda prompt: time.sleep(0.4) or "y"
    )
    assert click.confirm("ok?", timeout=0.05, default=True) is True


def test_timeout_without_defaults_keeps_asking(monkeypatch):
    # first answer is blank (asks again), second is "y"; the wait must be
    # longer than the answer delay or no answer can ever land in time
    answers = iter(["", "y"])

    def flaky(prompt):
        time.sleep(0.05)
        return next(answers)

    monkeypatch.setattr(click.termui, "visible_prompt_func", flaky)
    assert click.confirm("ok?", timeout=0.3, default=None) is True


def test_abort_still_works(monkeypatch):
    def boom(prompt):
        raise KeyboardInterrupt

    monkeypatch.setattr(click.termui, "visible_prompt_func", boom)
    with pytest.raises(click.Abort):
        click.confirm("ok?", timeout=1.0)


def test_no_timeout_unchanged(monkeypatch):
    monkeypatch.setattr(click.termui, "visible_prompt_func", lambda prompt: "n")
    assert click.confirm("ok?") is False
