"""Every command line in the skill, the README and the manual runs for real, offline.

The documents are what an agent or a reader trusts first, so a flag that the tool rejects, or a
command that fails on data, in any of them is a failing test. The data is synthetic.
"""

import re
import shlex
from pathlib import Path

import pytest
from conftest import make_csv, make_zip, synth_rows, write_release
from conftest import run_cli as run

from ff_axi import cli, replicate
from ff_axi.data import month_index

ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS = ("skills/ff-axi/SKILL.md", "README.md", "docs/manual.md")
CORRUPT = ROOT / "tests" / "fixtures" / "corrupt-cache"

# replicate and verify exit 5 when a cell of the synthetic data differs from the paper, and verify
# exits 6 when a claim is checked on other files; the line that shows a checksum error exits 4.
EXITS = {"replicate": {0, 5}, "verify": {0, 5, 6}}
SHOWS_AN_ERROR = {"--cache-dir tests/fixtures/corrupt-cache": {4}}
NOT_RUNNABLE = re.compile(r"[<>\[\]|]|\.\.\.|…")


def _clean(text: str) -> str:
    """The command of a line: no prompt, no `uv run`, no trailing comment."""
    text = re.sub(r"\s+#.*$", "", text.strip())
    return re.sub(r"^(uv run )", "", text).strip()


def command_lines(path: str) -> list[str]:
    """The `ff-axi ...` commands of a document: code block lines, and complete inline commands."""
    text = (ROOT / path).read_text(encoding="utf-8")
    lines: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
        elif fenced and re.match(r"\s*(uv run )?ff-axi(\s|$)", line):
            lines.append(_clean(line))
    prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    for span in re.findall(r"`([^`\n]+)`", prose):
        if re.match(r"ff-axi(\s|$)", span) and not NOT_RUNNABLE.search(span):
            lines.append(span.strip())
    return list(dict.fromkeys(lines))


def placeholder_lines(path: str) -> list[str]:
    """Inline commands with placeholders, such as `ff-axi summary <dataset> [--series]`."""
    text = re.sub(r"```.*?```", "", (ROOT / path).read_text(encoding="utf-8"), flags=re.DOTALL)
    spans = re.findall(r"`([^`\n]+)`", text)
    return [s for s in spans if re.match(r"ff-axi [a-z]", s) and NOT_RUNNABLE.search(s)]


def test_the_documents_show_commands():
    for path in DOCUMENTS:
        assert len(command_lines(path)) >= 3, path
    assert "ff-axi summary ff5 --start 2020-01 --end 2025-12" in command_lines(DOCUMENTS[0])


@pytest.mark.parametrize("path", DOCUMENTS)
def test_every_flag_a_document_shows_is_accepted_by_its_command(path):
    commands = cli.build_parser().commands
    shown = [*command_lines(path), *placeholder_lines(path)]
    for line in shown:
        words = line.split()
        if len(words) < 2 or words[1] not in commands:
            continue
        accepted = {s for a in commands[words[1]]._actions for s in a.option_strings}
        for flag in re.findall(r"(?<![\w-])--[a-z][a-z-]*", line):
            assert flag in accepted, f"{path}: `{line}` shows {flag}, which {words[1]} rejects"


@pytest.fixture
def everything(extension_site, pinned_site, tmp_path, monkeypatch):
    """Synthetic files for every command line: current and pinned releases, Europe, no network."""
    families = replicate.load_families(replicate.table_one_pins())
    (extension_site / "Europe_5_Factors_CSV.zip").write_bytes(
        make_zip(
            "e",
            make_csv(
                ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"],
                synth_rows(48, 6, start=(2010, 1), seed=9),
                vintage="202610",
                source="Bloomberg",
            ),
        )
    )
    old = {f: families[f] for f in ("ff3", "mom")}
    write_release(pinned_site, replicate.PINNED, "201406", old, month_index(2014, 6))
    last = month_index(2015, 6)
    write_release(
        pinned_site, replicate.PINNED, "201601", families, last, skip=("ff5_daily_201601",)
    )
    write_release(pinned_site, replicate.PINNED, "202406", families, last)
    monkeypatch.chdir(tmp_path)  # figure-4.svg, REPORT.md and REPORT.html are written here
    return extension_site


@pytest.mark.parametrize("path", DOCUMENTS)
def test_every_command_line_runs(capsys, everything, path):
    failures = []
    for line in command_lines(path):
        argv = shlex.split(line)
        assert argv[0] == "ff-axi", line
        if "--help" in argv or "--version" in argv:
            continue  # they print and exit before any command
        argv = [str(CORRUPT) if a == "tests/fixtures/corrupt-cache" else a for a in argv[1:]]
        wanted = next((e for k, e in SHOWS_AN_ERROR.items() if k in line), None)
        allowed = wanted or EXITS.get(argv[0] if argv else "", {0})
        code, out = run(capsys, *argv)
        usage = re.search(r"^code: (usage|bad_value|bad_window|internal)$", out, re.MULTILINE)
        if code not in allowed or usage:
            failures.append(f"`{line}` exited {code}: {out.strip().splitlines()[:3]}")
    assert not failures, "\n".join(failures)


def test_the_skill_names_every_command():
    skill = (ROOT / DOCUMENTS[0]).read_text(encoding="utf-8")
    missing = [name for name in cli._COMMANDS if f"ff-axi {name}" not in skill]
    assert not missing, f"SKILL.md never shows {missing}; an agent would conclude they do not exist"


def _accepting(flag: str) -> set[str]:
    return {
        name
        for name, command in cli.build_parser().commands.items()
        if any(flag in a.option_strings for a in command._actions)
    }


def test_every_flag_the_skill_names_exists_somewhere():
    skill = (ROOT / DOCUMENTS[0]).read_text(encoding="utf-8")
    known = {
        s
        for c in cli.build_parser().commands.values()
        for a in c._actions
        for s in a.option_strings
    }
    for flag in set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", skill)) - {"--from"}:
        assert flag in known, flag


def test_the_skill_says_where_the_output_flags_work():
    """The sentence of the skill on --series, --full and --fields is the parser's rule."""
    skill = " ".join((ROOT / DOCUMENTS[0]).read_text(encoding="utf-8").split())
    series = re.search(r"Both work on (`[a-z-]+`(?:, `[a-z-]+`)* and `[a-z-]+`)", skill)
    fields = re.search(
        r"`--fields a,b` works on (`[a-z-]+`(?:, `[a-z-]+`)* and `[a-z -]+`) only", skill
    )
    assert series and fields
    names = {n.strip("`").split()[0] for n in re.split(r", | and ", series.group(1))}
    assert (
        names
        == _accepting("--series") - {"replicate"}
        == _accepting("--full")
        - {
            "list",
            "replicate",
            "verify",
        }
    )
    listed = {n.strip("`").split()[0] for n in re.split(r", | and ", fields.group(1))}
    assert listed == _accepting("--fields")


def test_the_skill_does_not_call_the_vintage_a_crsp_release():
    skill = (ROOT / DOCUMENTS[0]).read_text(encoding="utf-8")
    assert "CRSP release" not in skill  # the European files come from another source
    assert "source" in skill


def test_the_skill_is_short():
    size = len((ROOT / DOCUMENTS[0]).read_bytes())
    assert size <= 4000, f"SKILL.md is {size} bytes and is read on every turn"


def test_no_em_dash_in_the_documents():
    for path in DOCUMENTS:
        assert "\u2014" not in (ROOT / path).read_text(encoding="utf-8"), path
