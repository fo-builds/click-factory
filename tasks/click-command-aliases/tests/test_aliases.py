import click
from click.testing import CliRunner


@click.group()
def cli():
    pass


@cli.command(aliases=["ls", "l"])
def list_items():
    click.echo("listing")


@cli.command()
def other():
    click.echo("other")


def test_alias_invokes_command():
    result = CliRunner().invoke(cli, ["ls"])
    assert result.exit_code == 0
    assert result.output == "listing\n"


def test_short_alias_invokes_command():
    result = CliRunner().invoke(cli, ["l"])
    assert result.exit_code == 0
    assert result.output == "listing\n"


def test_real_name_still_works():
    result = CliRunner().invoke(cli, ["list-items"])
    assert result.exit_code == 0
    assert result.output == "listing\n"


def test_aliases_shown_in_command_help():
    result = CliRunner().invoke(cli, ["list-items", "--help"])
    assert result.exit_code == 0
    assert "Aliases: ls, l" in result.output


def test_aliases_not_listed_as_commands():
    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "ls" not in result.output.split("Commands")[1]


def test_real_name_wins_over_alias():
    @click.group()
    def grp():
        pass

    @grp.command(name="dup")
    def dup_real():
        click.echo("real")

    @grp.command(name="gen", aliases=["dup"])
    def gen():
        click.echo("alias")

    result = CliRunner().invoke(grp, ["dup"])
    assert result.output == "real\n"


def test_command_without_aliases_works():
    result = CliRunner().invoke(cli, ["other"])
    assert result.exit_code == 0
    assert result.output == "other\n"


def test_no_alias_invocation_fails_cleanly():
    result = CliRunner().invoke(cli, ["missing"])
    assert result.exit_code != 0
