import click
import pytest
from click.testing import CliRunner


def test_aborts_after_max_invalid_inputs():
    @click.command()
    def cmd():
        click.prompt("num", type=click.INT, max_attempts=3)

    result = CliRunner().invoke(cmd, input="a\nb\nc\n", standalone_mode=False)
    assert result.exception is not None
    assert isinstance(result.exception, click.Abort)
    assert "Maximum of 3 attempts reached" in result.output


def test_good_answer_before_cap_succeeds():
    @click.command()
    def cmd():
        click.prompt("num", type=click.INT, max_attempts=3)

    result = CliRunner().invoke(cmd, input="x\n5\n")
    assert result.exit_code == 0
    assert result.output.strip().endswith("5")


def test_default_unlimited_keeps_asking():
    @click.command()
    def cmd():
        click.prompt("num", type=click.INT)

    result = CliRunner().invoke(cmd, input="x\ny\n4\n")
    assert result.exit_code == 0
    assert result.output.strip().endswith("4")


def test_confirmation_mismatch_counts_toward_cap():
    @click.command()
    def cmd():
        click.prompt("pw", hide_input=True, confirmation_prompt=True, max_attempts=2)

    result = CliRunner().invoke(cmd, input="s3cret\nnope\ns3cret\nnope\n", standalone_mode=False)
    assert isinstance(result.exception, click.Abort)
    assert "Maximum of 2 attempts reached" in result.output


def test_one_attempt_allowed_success():
    @click.command()
    def cmd():
        click.prompt("num", type=click.INT, max_attempts=1)

    result = CliRunner().invoke(cmd, input="7\n")
    assert result.exit_code == 0
    assert result.output.strip().endswith("7")
