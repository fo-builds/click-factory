import click
import pytest
from click.testing import CliRunner


@pytest.fixture()
def color_cmd():
    @click.command()
    @click.option("--color", type=click.Choice(["red", "green", "blue"]))
    def cmd(color):
        click.echo(color)

    return cmd


def test_near_miss_gets_suggestion(color_cmd):
    result = CliRunner().invoke(color_cmd, ["--color", "rede"])
    assert result.exit_code != 0
    assert "Did you mean 'red'?" in result.output


def test_far_miss_gets_no_suggestion(color_cmd):
    result = CliRunner().invoke(color_cmd, ["--color", "zzzz"])
    assert result.exit_code != 0
    assert "Did you mean" not in result.output
    assert "is not one of" in result.output


def test_valid_choice_still_wins(color_cmd):
    result = CliRunner().invoke(color_cmd, ["--color", "green"])
    assert result.exit_code == 0
    assert result.output.strip() == "green"


def test_case_insensitive_near_miss():
    @click.command()
    @click.option(
        "--color", type=click.Choice(["red", "green"], case_sensitive=False)
    )
    def cmd(color):
        click.echo(color)

    result = CliRunner().invoke(cmd, ["--color", "REDE"])
    assert "Did you mean 'red'?" in result.output


def test_exact_match_bypasses_suggestion(color_cmd):
    result = CliRunner().invoke(color_cmd, ["--color", "blue"])
    assert result.exit_code == 0
    assert "Did you mean" not in result.output


def test_token_normalization_respected():
    @click.command(context_settings={"token_normalize_func": str.lower})
    @click.option("--color", type=click.Choice(["RED", "GREEN"]))
    def cmd(color):
        click.echo(color)

    result = CliRunner().invoke(cmd, ["--color", "GREN"])
    assert "Did you mean 'GREEN'?" in result.output
