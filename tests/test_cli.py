import shlex
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import make_csv, make_zip

from ff_axi import __version__, cli
from ff_axi.data import cache_dir, resolve_dataset


def run(capsys, *argv):
    code = cli.main(list(argv))
    return code, capsys.readouterr().out


def test_no_arguments_shows_the_guide_without_downloading(capsys, site):
    code, out = run(capsys)
    assert code == 0
    assert out.startswith("bin: ")
    assert "\ndescription: Analyze Fama-French factors" in out
    assert "\ndatasets[4]{id,region,factors,daily}:\n" in out
    assert "\ncommands:\n" in out and "usage:" in out  # one call is enough to use the tool
    assert not list(
        cache_dir().glob("*.zip")
    )  # no download: `list` is the command that reads files


def test_list_shows_vintage_and_range(capsys, site):
    code, out = run(capsys, "list")
    assert code == 0
    assert "ff5,Mkt-RF/SMB/HML/RMW/CMA/RF,2000-01..2009-12,202609\n" in out
    assert "europe5,Mkt-RF/SMB/HML/RMW/CMA/RF,2010-01..2013-12,202610\n" in out
    code, out = run(capsys, "list", "--full")
    assert code == 0
    assert "ff5,US,Mkt-RF/SMB/HML/RMW/CMA/RF,2000-01,2009-12,120,202609,ok" in out
    assert "europe5,Europe,Mkt-RF/SMB/HML/RMW/CMA/RF,2010-01,2013-12,48,202610,ok" in out
    code, out = run(capsys, "list", "--fields", "months,status")
    assert "datasets[7]{id,factors,range,vintage,months,status}:" in out
    code, out = run(capsys, "list", "--fields", "nope")
    assert code == 2 and "unknown field 'nope'" in out and "valid[12]" in out


def test_download_is_cached_and_never_in_the_worktree(capsys, site):
    run(capsys, "list")
    cached = sorted(p.name for p in cache_dir().iterdir())
    assert "F-F_Research_Data_5_Factors_2x3_CSV.zip" in cached
    for p in site.iterdir():  # remove the source: the cache must serve the next call
        p.unlink()
    code, out = run(capsys, "list")
    assert code == 0 and "ff5" in out


def test_refresh_redownloads(capsys, site):
    run(capsys, "list")
    (site / "F-F_Momentum_Factor_CSV.zip").write_bytes(
        make_zip("m", make_csv(["Mom"], [(202001, [1.0]), (202002, [2.0])], vintage="202701"))
    )
    _, out = run(capsys, "list")
    assert "202701" not in out
    _, out = run(capsys, "list", "--refresh")
    assert "202701" in out


def test_list_reports_unavailable_dataset_with_exit_4(capsys, site):
    (site / "Europe_5_Factors_CSV.zip").unlink()
    code, out = run(capsys, "list")
    assert code == 4
    assert "europe5" in out and "unavailable" in out
    assert "errors[1]" in out and "download_failed" in out


def test_summary_carries_vintage_and_no_rf_sharpe(capsys, site):
    code, out = run(capsys, "summary", "ff5", "--start", "2005-01", "--end", "2009-12")
    assert code == 0
    assert out.startswith("vintage: 202609\n")
    assert "window: 2005-01..2009-12" in out
    assert "months: 60" in out
    rf = next(line for line in out.splitlines() if line.strip().startswith("RF,"))
    assert rf.split(",")[4] == "null"  # RF has no Sharpe
    corr_header = next(line for line in out.splitlines() if line.startswith("corr["))
    assert ",RF" not in corr_header


def test_summary_accepts_remote_name(capsys, site):
    code, out = run(capsys, "summary", "F-F_Momentum_Factor")
    assert code == 0 and "dataset: mom" in out


def test_summary_empty_window_is_explicit(capsys, site):
    code, out = run(capsys, "summary", "ff5", "--start", "2030-01", "--end", "2031-12")
    assert code == 0
    assert "status: empty" in out
    assert "stats[0]" in out
    assert "dataset covers 2000-01..2009-12" in out
    assert out.startswith("vintage: 202609")


def test_unknown_dataset_is_structured(capsys, site):
    code, out = run(capsys, "summary", "ff9")
    assert code == 3
    assert "code: unknown_dataset" in out and "valid[7]" in out and "help[" in out


def test_unknown_flag_fails(capsys, site):
    code, out = run(capsys, "summary", "ff5", "--bogus")
    assert code == 2 and "code: usage" in out
    assert "unrecognized arguments: --bogus" in out
    assert (
        "valid flags for `ff-axi summary`: --help, --start, --end, --series, --by-year, --full, --refresh"
        in out
    )
    code, out = run(capsys, "list", "--nope")
    assert code == 2 and "valid flags for `ff-axi list`: --help, --full, --fields, --refresh" in out
    code, out = run(capsys, "regress", "ff5", "--yy", "HML")
    assert code == 2 and "--y, --x, --nw-lags" in out
    code, out = run(capsys, "--bogus")
    assert code == 2 and "--version" in out


@pytest.mark.parametrize("flag", ["-v", "-V", "--version"])
def test_version_is_bare_and_answered_before_numpy(flag):
    probe = (
        "import sys; from ff_axi.entry import main; code = main(); "
        "assert 'numpy' not in sys.modules; sys.exit(code)"
    )
    done = subprocess.run(
        [sys.executable, "-c", probe, flag], capture_output=True, text=True, check=False
    )
    assert (done.returncode, done.stdout, done.stderr) == (0, f"{__version__}\n", "")


def test_every_command_has_examples_that_parse(capsys):
    parser = cli.build_parser()
    for name, command in parser.commands.items():
        lines = command.epilog.splitlines()
        assert lines[0] == "examples:" and len(lines) >= 3, name
        for line in lines[1:]:
            argv = shlex.split(line)
            assert argv[:2] == ["ff-axi", name], line
            parser.parse_args(argv[1:])


def test_download_error_is_translated(capsys, site):
    (site / "Europe_5_Factors_CSV.zip").unlink()
    code, out = run(capsys, "summary", "europe5")
    assert code == 4 and "code: download_failed" in out
    assert "urlopen" not in out and "Errno" not in out and "the server could not be reached" in out


def test_abbreviated_flag_fails(capsys, site):
    code, _ = run(capsys, "summary", "ff5", "--sta", "2005-01")
    assert code == 2


def test_bad_month_and_inverted_window(capsys, site):
    code, out = run(capsys, "summary", "ff5", "--start", "2005-13")
    assert code == 2 and "bad_value" in out
    code, out = run(capsys, "summary", "ff5", "--start", "2006-01", "--end", "2005-01")
    assert code == 2 and "bad_window" in out


def test_unknown_command_and_missing_dataset(capsys, site):
    assert run(capsys, "regress", "ff5")[0] == 2
    assert run(capsys, "summary")[0] == 2


def test_volmanage_output(capsys, site):
    code, out = run(capsys, "volmanage", "ff5", "--factor", "Mkt-RF", "--min-months", "24")
    assert code == 0
    assert out.startswith("vintage: 202609\n")
    assert "scaling: expanding" in out and "only months before t" in out
    assert "compare[2]{series,n,mean_pct,vol_pct,sharpe,maxdd_pct}:" in out
    assert "turnover_annual" in out
    assert "series[" not in out
    code, out = run(
        capsys,
        "volmanage",
        "ff5",
        "--factor",
        "SMB",
        "--min-months",
        "24",
        "--max-leverage",
        "1.5",
        "--series",
    )
    assert code == 0 and "series[" in out and "leverage_cap: 1.5" in out
    assert "capped_months:" in out


def test_volmanage_full_scaling_is_labelled(capsys, site):
    _, out = run(
        capsys, "volmanage", "ff5", "--factor", "HML", "--scaling", "full", "--min-months", "24"
    )
    assert "scaling: full" in out and "looks ahead" in out


def test_volmanage_errors(capsys, site):
    code, out = run(capsys, "volmanage", "ff5", "--factor", "Nope")
    assert code == 3 and "unknown_factor" in out and "valid[5]" in out
    code, out = run(capsys, "volmanage", "ff5", "--factor", "RF")
    assert code == 3
    assert run(capsys, "volmanage", "ff5")[0] == 2  # --factor is required
    assert run(capsys, "volmanage", "ff5", "--factor", "SMB", "--window", "1")[0] == 2
    assert run(capsys, "volmanage", "ff5", "--factor", "SMB", "--max-leverage", "0")[0] == 2


def test_volmanage_empty_state(capsys, site):
    code, out = run(
        capsys, "volmanage", "ff5", "--factor", "SMB", "--start", "2000-01", "--end", "2000-06"
    )
    assert code == 0 and "status: empty" in out and "first managed month is" in out


def test_corrupt_cache_gives_structured_error(capsys, site):
    info = resolve_dataset("ff5")
    cache_dir().mkdir(parents=True, exist_ok=True)
    (cache_dir() / f"{info.remote_name}_CSV.zip").write_bytes(b"not a zip")
    code, out = run(capsys, "summary", "ff5")
    assert code == 4 and "bad_archive" in out
    code, out = run(capsys, "summary", "ff5", "--refresh")
    assert code == 0


def test_help_and_readme_name_every_command(capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(["--help"])
    text = capsys.readouterr().out
    readme = (Path(__file__).parents[1] / "README.md").read_text()
    assert e.value.code == 0 and len(cli._COMMANDS) == 11
    for name in cli._COMMANDS:
        assert f"\n  {name}" in text and f"`ff-axi {name}" in readme
    with pytest.raises(SystemExit):
        cli.main(["replicate", "--help"])
    assert "extension, not a replication" in " ".join(capsys.readouterr().out.split())


def _documented_commands(path: Path) -> list[list[str]]:
    """Every `ff-axi ...` or `uv run ff-axi ...` line in the code blocks of a Markdown file."""
    out, inside = [], False
    for line in path.read_text("utf-8").splitlines():
        if line.startswith("```"):
            inside = not inside
        elif inside:
            words = shlex.split(line.split("#")[0])
            if words[:3] == ["uv", "run", "ff-axi"]:
                words = words[2:]
            if words and words[0] == "ff-axi" and "[" not in line and "<" not in line:
                out.append(words[1:])
    return out


@pytest.mark.parametrize("name", ["README.md", "docs/manual.md", "skills/ff-axi/SKILL.md"])
def test_documented_commands_parse(name):
    """The commands in the documents are real: every one is accepted by the parser."""
    commands = _documented_commands(Path(__file__).parents[1] / name)
    assert commands
    parser = cli.build_parser()
    for argv in commands:
        if argv[:1] in (["--version"], ["--help"]):
            continue
        parser.parse_args(argv)


def test_skill_has_its_name_and_a_trigger_description():
    text = (Path(__file__).parents[1] / "skills/ff-axi/SKILL.md").read_text("utf-8")
    front = text.split("---")[1]
    assert "name: ff-axi" in front and "description:" in front and "Fama-French" in front
    assert "uvx --from git+https://github.com/MadalinST/ff-axi ff-axi" in text
    assert "session" not in text.lower() or "hook" not in text.lower()
