"""One rule for --series, --full and --fields on every command, and the error where one does not apply.

--series prints the value of every period; more than 100 rows are cut to the first 10 with their
count. --full prints every row (and implies --series) and, on a listing, every field. --fields adds
fields to a listing. The same flag does the same thing on every command that has it, and a command
that has no use for it says so and names the commands that do.
"""

import re

import pytest
from conftest import run_cli as run
from test_paper_volmanage import scalars, table

from ff_axi import cli

PAPER = ("--method", "moreira-muir")

# Commands whose --series has more than 100 rows on the fixture data, and the table it prints.
LONG = {
    "summary": (("summary", "ff5"), "series"),
    "summary-daily": (("summary", "ff3-daily"), "series"),
    "volmanage-rolling": (
        ("volmanage", "ff5", "--factor", "HML", "--window", "2", "--min-months", "2"),
        "series",
    ),
    "volmanage-paper": (("volmanage", "ff5", "--factor", "HML", *PAPER), "series"),
    "rolling-beta": (
        ("rolling-beta", "ff5", "--y", "HML", "--x", "Mkt-RF", "--window", "12"),
        "series",
    ),
}


def _count(out: str) -> int:
    return int(
        re.search(r"^series_shown: 10 of (\d+); --full prints all$", out, re.MULTILINE).group(1)
    )


@pytest.mark.parametrize("name", LONG)
def test_a_long_series_is_cut_to_ten_rows_and_full_prints_all(capsys, site, name):
    argv, key = LONG[name]
    code, short = run(capsys, *argv)
    assert code == 0 and f"\n{key}[" not in short and "series_shown" not in short
    code, cut = run(capsys, *argv, "--series")
    assert code == 0 and len(table(cut, key)) == 10
    total = _count(cut)
    assert total > 100
    for flags in (("--series", "--full"), ("--full",)):
        code, every = run(capsys, *argv, *flags)
        assert code == 0 and "series_shown" not in every, flags
        rows = table(every, key)
        assert len(rows) == total and rows[:10] == table(cut, key), flags


@pytest.mark.parametrize(
    "argv",
    [
        ("summary", "ff3"),
        ("volmanage", "ff3", "--factor", "HML"),
        ("volmanage", "ff3", "--factor", "HML", *PAPER),
        ("rolling-beta", "ff5", "--y", "HML", "--x", "Mkt-RF", "--window", "36"),
    ],
)
def test_a_short_series_is_printed_whole_without_a_count_line(capsys, site, argv):
    code, out = run(capsys, *argv, "--series")
    rows = table(out, "series")
    assert code == 0 and 0 < len(rows) <= 100 and "series_shown" not in out
    assert run(capsys, *argv, "--full") == (code, out)  # --full is --series here


def test_full_with_by_year_and_a_one_month_window_still_work(capsys, site):
    code, out = run(capsys, "summary", "ff3", "--by-year", "--full")
    assert code == 0 and len(table(out, "series")) == 60 and len(table(out, "years")) == 5
    code, out = run(capsys, "summary", "ff3", "--start", "2000-03", "--end", "2000-03", "--full")
    assert code == 0 and [r[0] for r in table(out, "series")] == ["2000-03"]


def test_the_figure_series_follows_the_same_rule(capsys, pinned_site):
    argv = ("replicate", "moreira-muir", "--figure", "2")
    _, short = run(capsys, *argv)
    assert "\nseries[" not in short
    _, cut = run(capsys, *argv, "--series")
    assert len(table(cut, "series")) == 10
    total = _count(cut)
    assert total > 100
    for flags in (("--series", "--full"), ("--full",)):
        _, every = run(capsys, *argv, *flags)
        assert len(table(every, "series")) == total and "series_shown" not in every
    _, plain = run(capsys, "replicate", "moreira-muir", "--figure", "4", "--full")
    assert "code: usage" in plain and "--full needs --figure 2 or --figure 3" in plain
    _, plain = run(capsys, *argv, "--fields", "reason")
    assert "code: usage" in plain and "cannot be combined with --figure" in plain


def test_the_help_lines_say_when_full_is_needed(capsys, site):
    for argv in (
        ("rolling-beta", "ff5", "--y", "HML", "--x", "Mkt-RF", "--window", "12"),
        ("volmanage", "ff5", "--factor", "HML"),
        ("summary", "ff5"),
    ):
        _, out = run(capsys, *argv)
        assert "--series" in out and "--full when there are more than 100" in out, argv


# --------------------------------------------------------- where a flag does not apply

# One call of every command, with nothing that prints a table or a series left to the flag.
CALLS = {
    "list": ("list",),
    "summary": ("summary", "ff3"),
    "volmanage": ("volmanage", "ff3", "--factor", "HML"),
    "regress": ("regress", "ff5", "--y", "HML", "--x", "SMB"),
    "rolling-beta": ("rolling-beta", "ff5", "--y", "HML", "--x", "SMB"),
    "grs": ("grs", "ff5", "--test", "HML", "--factors", "Mkt-RF,SMB"),
    "spanning": ("spanning", "ff5", "--test", "HML", "--factors", "Mkt-RF,SMB"),
    "voltarget": ("voltarget", "ff3", "--factor", "HML"),
    "oos": ("oos", "ff3", "--factor", "HML"),
    "replicate": ("replicate", "moreira-muir"),
    "verify": ("verify", "--list"),
}
OUTPUT_FLAGS = {"--series": (), "--full": (), "--fields": ("x",)}


def _has(command: str, flag: str) -> bool:
    parser = cli.build_parser().commands[command]
    return any(flag in a.option_strings for a in parser._actions)


def _pairs(accepted: bool) -> list[tuple[str, str]]:
    return [(c, f) for c in CALLS for f in OUTPUT_FLAGS if _has(c, f) == accepted]


def test_every_command_is_covered():
    assert set(CALLS) == set(cli._COMMANDS)


@pytest.mark.parametrize(("command", "flag"), _pairs(accepted=False))
def test_a_flag_that_does_not_apply_is_a_usage_error_naming_where_it_does(
    capsys, site, command, flag
):
    code, out = run(capsys, *CALLS[command], flag, *OUTPUT_FLAGS[flag])
    assert code == 2 and "code: usage" in out and "exit: 2" in out
    assert f'error: "{flag} does not apply to `ff-axi {command}`' in out
    parser = cli.build_parser().commands[command]
    valid = ", ".join(s for a in parser._actions for s in a.option_strings if s.startswith("--"))
    assert f"valid flags for `ff-axi {command}`: {valid}" in out
    named = re.search(rf"\n\s+- \"{re.escape(flag)} works on: ([^\"]*)\"", out)
    where = [c for c in cli._COMMANDS if _has(c, flag)]
    assert named is not None and where
    for c in where:
        assert c in named.group(1), (flag, c)
    for c in cli._COMMANDS:
        if c not in where:
            assert not re.search(rf"\b{re.escape(c)}\b", named.group(1)), (flag, c)


@pytest.mark.parametrize(("command", "flag"), _pairs(accepted=True))
def test_a_flag_that_applies_is_accepted(command, flag):
    argv = CALLS[command]
    if command == "replicate":
        argv = (*argv, "--table", "I") if flag != "--series" else (*argv, "--figure", "2")
    args, unknown = cli.build_parser().parse_known_args([*argv, flag, *OUTPUT_FLAGS[flag]])
    assert unknown == [] and args.command == command


def test_the_usual_mistakes_get_the_answer_that_saves_the_next_call(capsys, site):
    """What the agents typed: --fields on summary and --full on regress, rolling-beta, volmanage."""
    code, out = run(capsys, "summary", "ff3", "--fields", "vol,sharpe")
    assert code == 2 and "--fields does not apply to `ff-axi summary`" in out
    assert "already has n, mean_pct, vol_pct, sharpe and maxdd_pct" in out
    code, out = run(capsys, "regress", "ff3", "--y", "HML", "--x", "SMB", "--full")
    assert code == 2 and "--full does not apply to `ff-axi regress`" in out
    for command in ("rolling-beta", "volmanage", "summary"):
        assert command in out.split("works on:")[1].split('"')[0]
    code, out = run(capsys, "rolling-beta", "ff5", "--y", "HML", "--x", "SMB", "--series", "--full")
    assert code == 0 and "series[" in out
    code, out = run(capsys, "volmanage", "ff5", "--factor", "HML", "--series", "--full")
    assert code == 0 and "series[" in out


def test_other_unknown_flags_keep_the_plain_error(capsys, site):
    code, out = run(capsys, "regress", "ff5", "--y", "HML", "--x", "SMB", "--bogus")
    assert code == 2 and "unrecognized arguments: --bogus" in out
    assert "does not apply" not in out


def test_the_help_of_each_flag_says_the_same_thing(capsys):
    commands = cli.build_parser().commands
    for name in ("summary", "volmanage", "rolling-beta"):
        text = " ".join(commands[name].format_help().split())
        assert "--full" in text and "first 10 of more than 100" in text, name
        assert "implies --series" in text, name


# ------------------------------------------------- volmanage: t of alpha and beta


def test_the_paper_regression_has_a_t_beside_each_standard_error(capsys, site):
    code, out = run(capsys, "volmanage", "ff3", "--factor", "SMB", *PAPER)
    assert code == 0 and "regression[2]{term,estimate,se,t}:" in out
    for term, estimate, se, t in table(out, "regression"):
        assert float(t) == pytest.approx(float(estimate) / float(se), abs=0.02), term
    assert "t is estimate / se" in scalars(out)["conventions"]
    code, out = run(capsys, "volmanage", "ff3", "--factor", "SMB", *PAPER, "--end", "2000-01")
    assert code == 0 and "status: empty" in out and "regression[0]{term,estimate,se,t}:" in out


# ------------------------------------- rolling-beta: the month of the minimum and maximum


def test_the_extremes_of_a_rolling_beta_name_the_window_end(capsys, site):
    argv = ("rolling-beta", "ff5", "--y", "HML", "--x", "Mkt-RF,SMB", "--window", "36")
    code, out = run(capsys, *argv, "--full")
    assert code == 0
    series = table(out, "series")
    paths = table(out, "paths")
    assert "paths[3]{term,first,last,mean,min,min_end,max,max_end}:" in out
    for j, row in enumerate(paths):
        values = [float(r[1 + j]) for r in series]
        assert row[0] == ["alpha", "Mkt-RF", "SMB"][j]
        low, high = values.index(min(values)), values.index(max(values))
        assert row[5] == series[low][0] and row[7] == series[high][0]
        assert float(row[4]) == pytest.approx(min(values), abs=1.1e-4)
        assert float(row[6]) == pytest.approx(max(values), abs=1.1e-4)
    line = scalars(out)["conventions"]
    assert "min_end and max_end are the window_end of the minimum and maximum" in line
