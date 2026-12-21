"""The home view and `--help`: one call is enough to use the tool, and no download is made."""

import re
import shlex
import urllib.request

import pytest
from conftest import run_cli as run

from ff_axi import cli
from ff_axi.data import DATASETS, cache_dir

# The home view is read by an agent on every first call, so it has to stay short.
MAX_CHARS = 3900


def _home(capsys):
    code, out = run(capsys)
    assert code == 0
    return out


def _flags(parser) -> set[str]:
    return {s for a in parser._actions for s in a.option_strings if s.startswith("--")}


def _blocks(text: str) -> dict[str, str]:
    """The guide's text under each command: the lines from its own to the next command."""
    names, out, current = list(cli._COMMANDS), {}, None
    for line in text.splitlines():
        first = line.split()[0] if line.startswith("  ") and line.strip() else ""
        if first in names and not line.startswith("   "):
            current = first
            out[current] = ""
        elif not line.startswith("  "):
            current = None
        if current:
            out[current] += line + "\n"
    return out


def test_the_home_view_makes_no_download(capsys, site, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("the home view must not touch the network")

    monkeypatch.setattr(urllib.request, "urlopen", fail)
    out = _home(capsys)
    assert out.startswith("bin: ") and "\ndescription: Analyze Fama-French" in out
    assert not list(cache_dir().glob("*.zip"))  # nothing was written to the cache either


def test_help_is_the_same_text_as_the_home_view(capsys, site):
    home = _home(capsys)
    with pytest.raises(SystemExit) as e:
        cli.main(["--help"])
    assert e.value.code == 0 and capsys.readouterr().out == home
    with pytest.raises(SystemExit):
        cli.main(["-h"])
    assert capsys.readouterr().out == home


def test_the_home_view_is_short(capsys, site):
    assert len(_home(capsys)) <= MAX_CHARS


def test_every_dataset_and_command_is_named(capsys, site):
    out = _home(capsys)
    for info in DATASETS.values():
        assert info.id in out
        if not info.is_daily:
            assert "/".join(info.factors) in out
    blocks = _blocks(out)
    assert set(blocks) == set(cli._COMMANDS)


def test_every_required_option_is_in_the_block_of_its_command(capsys, site):
    blocks = _blocks(_home(capsys))
    for name, command in cli.build_parser().commands.items():
        for action in command._actions:
            if action.required and action.option_strings:
                assert action.option_strings[0] in blocks[name], (name, action.option_strings)


def test_every_flag_in_the_guide_exists(capsys, site):
    parser = cli.build_parser()
    for name, block in _blocks(_home(capsys)).items():
        known = _flags(parser.commands[name]) | {"--start", "--end", "--refresh"}
        for flag in set(re.findall(r"--[a-z][a-z-]*", block)):
            assert flag in known, (name, flag)


def _accepting(flag: str) -> set[str]:
    return {n for n, c in cli.build_parser().commands.items() if flag in _flags(c)}


def test_the_output_line_says_what_the_parser_accepts(capsys, site):
    """--series, --full and --fields work on the commands that the guide names, and on no other."""
    out = " ".join(_home(capsys).split())
    series = re.search(r"--series adds the value of every month or day \(([^)]*)\)", out)
    fields = re.search(r"on ([^;]*?) it shows every field, and --fields", out)
    assert series and fields
    named = {c.split()[0].strip(",") for c in re.split(r", ", series.group(1))}
    listing = {c.split()[0] for c in re.split(r", | and ", fields.group(1))}
    assert named == _accepting("--series")
    assert listing == _accepting("--fields") == {"list", "replicate", "verify"}
    assert _accepting("--full") == named | listing


def test_the_block_of_a_command_shows_its_output_flags(capsys, site):
    blocks = _blocks(_home(capsys))
    for flag in ("--series", "--full"):
        for name in _accepting(flag) - {"list", "replicate"}:  # the output line names those
            assert flag in blocks[name].splitlines()[0], (name, flag)


def test_the_examples_parse_and_run_offline_commands(capsys, site):
    out = _home(capsys)
    lines = [ln.strip() for ln in out.split("examples:")[1].splitlines() if "ff-axi " in ln]
    assert len(lines) >= 4
    parser = cli.build_parser()
    for line in lines:
        argv = shlex.split(line.split("#")[0])
        assert argv[0] == "ff-axi"
        parser.parse_args(argv[1:])


def test_the_defaults_in_the_guide_are_the_ones_in_the_code(capsys, site):
    from ff_axi.frontier_commands import DEFAULT_WINDOW
    from ff_axi.timing_commands import INITIAL_MONTHS

    out = _home(capsys)
    blocks = _blocks(out)
    assert f"{DEFAULT_WINDOW['months']} months" in blocks["rolling-beta"]
    assert f"{DEFAULT_WINDOW['days']} days" in blocks["rolling-beta"]
    assert f"default {INITIAL_MONTHS}" in blocks["oos"]
    assert "floor(4 (N / 100)^(2/9))" in blocks["regress"]


def test_the_conventions_are_stated_up_front(capsys, site):
    out = _home(capsys)
    for fact in (
        "x12",
        "sqrt12",
        "x252",
        "sample sd (n-1)",
        "wealth that starts at 1",
        "RF is not subtracted",
        "HC1",
        "percent",
    ):
        assert fact in out, fact
    assert "dataset:factor" in out  # factors from two datasets


def test_it_says_where_the_ranges_and_releases_are(capsys, site):
    assert "  list\n      datasets with date range and release; downloads" in _home(capsys)


def test_no_em_dash_anywhere(capsys, site):
    assert "\u2014" not in _home(capsys)
