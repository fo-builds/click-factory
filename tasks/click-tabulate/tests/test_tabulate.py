import pytest

import click


def test_tabulate_basic_alignment():
    out = click.tabulate([["name", "qty"], ["cake", "3"]])
    assert out.splitlines() == ["name  qty", "cake  3"]


def test_tabulate_numeric_right_align():
    out = click.tabulate(
        [["item", "qty"], ["cake", "3"], ["coffee beans", "42"]],
        align="lr",
    )
    assert out.splitlines() == [
        "item          qty",
        "cake            3",
        "coffee beans   42",
    ]


def test_tabulate_headers_and_separator():
    out = click.tabulate([["cake", "3"]], headers=["item", "qty"])
    assert out.splitlines() == ["item  qty", "----  ---", "cake  3"]


def test_tabulate_center_align_mapping():
    out = click.tabulate([["ab", "c"], ["d", "ef"]], align={1: "c"})
    assert out.splitlines() == ["ab  c", "d   ef"]


def test_tabulate_widths_follow_term_len():
    # term_len counts characters (minus control chars), matching the
    # convention click uses when laying out help output.
    out = click.tabulate([["\u4f60\u597d", "x"], ["abc", "y"]])
    assert out.splitlines() == ["\u4f60\u597d   x", "abc  y"]


def test_tabulate_ragged_rows_padded():
    out = click.tabulate([["a", "b", "c"], ["only-one"]])
    assert out.splitlines() == ["a         b  c", "only-one"]


def test_tabulate_empty_rows_returns_empty_string():
    assert click.tabulate([]) == ""


def test_tabulate_none_cells_render_empty():
    out = click.tabulate([["a", None]])
    assert out.splitlines() == ["a"]


def test_tabulate_rejects_bad_align():
    with pytest.raises(ValueError):
        click.tabulate([["a"]], align="x")


def test_tabulate_rejects_negative_pad():
    with pytest.raises(ValueError):
        click.tabulate([["a"]], pad=-1)
