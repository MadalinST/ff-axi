"""Every result states the conventions behind its numbers in one short line, key `conventions`."""

import pytest
from conftest import run_cli as run
from test_paper_volmanage import scalars

DAILY = ("--start", "2000-06", "--end", "2004-10")

# command line, facts that the line has to state
CASES = {
    "summary": (
        ("summary", "ff3"),
        ["x12", "sqrt12", "sample sd (n-1)", "wealth that starts at 1", "RF is not subtracted"],
    ),
    "volmanage-rolling": (
        ("volmanage", "ff3", "--factor", "SMB"),
        ["x12", "sample sd (n-1)", "wealth that starts at 1", "variance of the trailing"],
    ),
    "volmanage-paper": (
        ("volmanage", "ff3", "--factor", "SMB", "--method", "moreira-muir"),
        ["x12", "HC1", "N - 2", "sample variance (days - 1)"],
    ),
    "regress": (
        ("regress", "ff3", "--y", "HML", "--x", "SMB"),
        ["x12", "N - K - 1", "HC1", "Newey-West", "Bartlett"],
    ),
    "rolling-beta": (
        ("rolling-beta", "ff3", "--y", "HML", "--x", "SMB", "--window", "24"),
        ["x12", "OLS with an intercept", "trailing window"],
    ),
    "grs": (
        ("grs", "ff3", "--test", "HML", "--factors", "SMB"),
        ["x12", "HC1", "divided by T"],
    ),
    "spanning": (
        ("spanning", "ff3", "--test", "HML", "--factors", "SMB"),
        ["x12", "RF", "normal"],
    ),
    "voltarget": (
        ("voltarget", "ff3", "--factor", "SMB", *DAILY),
        ["x12", "HC1", "sample variance"],
    ),
    "oos": (
        ("oos", "ff3", "--factor", "SMB", "--initial-months", "30"),
        ["x12", "HC1", "sample sd (n-1)", "risk_aversion"],
    ),
}


@pytest.mark.parametrize("name", CASES)
def test_the_result_has_one_conventions_line_with_its_facts(capsys, site, name):
    argv, facts = CASES[name]
    code, out = run(capsys, *argv)
    assert code == 0
    assert out.count("\nconventions: ") + out.startswith("conventions: ") == 1, out
    line = scalars(out)["conventions"]
    for fact in facts:
        assert fact in line, (name, fact, line)
    assert len(line) < 520
    assert "\nunits: " not in out  # one line, not two


def test_daily_data_says_252(capsys, site):
    _, out = run(capsys, "regress", "ff3-daily", "--y", "HML", "--x", "SMB")
    assert "x252" in scalars(out)["conventions"] and "sqrt252" in scalars(out)["conventions"]
    _, out = run(capsys, "rolling-beta", "ff3-daily", "--y", "HML", "--x", "SMB")
    assert "x252" in scalars(out)["conventions"]
