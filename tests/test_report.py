"""The replication report: offline on synthetic files, and the committed copies on real ones."""

import csv
import hashlib
import re
from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser

import pytest
from conftest import run_cli as run
from test_integrity import flip_one_byte, needs_real_files

from ff_axi import ballast, data, pinned, replicate, report, shiller
from ff_axi.report import EXTENSION_HEADING

LATER_PINS = [p for pair in replicate.table_one_pins(ballast.LATER).values() for p in pair]
needs_later_files = pytest.mark.skipif(
    not all(pinned.pinned_path(p).exists() for p in LATER_PINS),
    reason="202406 files not cached; run `ff-axi replicate moreira-muir --report`",
)
ARGS = ("replicate", "moreira-muir", "--report", "--report-dir")


def write(capsys, directory):
    code, out = run(capsys, *ARGS, str(directory))
    return code, out, *((directory / n).read_text("utf-8") for n in ("REPORT.md", "REPORT.html"))


class Tables(HTMLParser):
    """Every table as rows of cell texts, under the last heading, with rowspans filled in."""

    def __init__(self, text):
        super().__init__()
        self.tables, self.heading, self.tags = [], "", []
        self.cell = self.level = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if re.fullmatch("h[1-6]", tag):
            self.level, self.heading = tag, ""
        elif tag == "table":
            self.tables.append((self.heading, []))
            self.span = [0, ""]
        elif tag == "tr":
            self.tables[-1][1].append([self.span[1]] if self.span[0] else [])
            self.span[0] -= self.span[0] > 0
        elif tag in ("td", "th"):
            self.cell, self.rows = "", int(dict(attrs).get("rowspan", 1))
        elif tag == "small" and self.cell is not None:
            self.cell += " "

    def handle_endtag(self, tag):
        if tag == self.level:
            self.level = None
        elif tag in ("td", "th"):
            if self.rows > 1:
                self.span = [self.rows - 1, self.cell]
            self.tables[-1][1][-1].append(self.cell)
            self.cell = None

    def handle_data(self, data):
        if self.level:
            self.heading += data
        elif self.cell is not None:
            self.cell += data


def markdown_tables(text):
    out, heading, inside = [], "", False
    for line in text.splitlines():
        if line.startswith("#"):
            heading = line.lstrip("# ")
        if line.startswith("| "):
            if not inside:
                out.append((heading, []))
            row = [c.replace("\\|", "|").replace("`", "") for c in re.split(r" (?<!\\)\| ", line)]
            out[-1][1].append([row[0].removeprefix("| "), *row[1:-1], row[-1].removesuffix(" |")])
        inside = line.startswith("|")
    return out


def report_cells(tables):
    """(table, heading, column, statistic) -> the five printed lines of a cell."""
    out = {}
    for heading, rows in tables:
        if rows[0][:2] != ["statistic", "value"]:
            continue
        for row in rows[1:]:
            for column, text in zip(rows[0][2:], row[2:], strict=True):
                key = (heading, column, row[0].split()[0])
                assert row[1] not in out.setdefault(key, {})
                out[key][row[1]] = text
    return {k: v for k, v in out.items() if v["published"] != "-"}


def cli_cells(capsys):
    _, out = run(capsys, "replicate", "moreira-muir", "--full")
    start = out.index("\ncells[404]")
    return list(csv.reader(ln.strip() for ln in out[start:].splitlines()[2:406]))


def assert_equal_to_cli(tables, rows):
    cells = report_cells(tables)
    assert len(cells) == len(rows) == 404
    seen = Counter()
    for (heading, column, statistic), got in cells.items():
        name = re.match(r"Table ([IV]+)", heading)[1]
        panel = "B" if "Panel B" in heading else "A" if "Panel A" in heading else ""
        years = re.search(r"\d{4}-\d{4}", heading)
        panel += f" {years[0]}" if years else ""
        (row,) = [r for r in rows if [*r[:2], *r[3:5]] == [name, panel, column, statistic]]
        assert f"(p. {row[2]})" in heading
        assert float(got["published"]) == float(row[5])
        if row[6] == "null":
            assert (got["reproduced"], got["diff"]) == ("not computed", "-")
            assert got["cause"] == row[9] != "null"
        else:
            assert float(got["reproduced"]) == float(row[6])
            assert float(got["diff"]) == pytest.approx(float(row[7]), abs=1e-9)
            assert got["cause"] == row[9].replace("null", "-")
        assert got["status"] == row[8]
        seen[got["status"]] += 1
    assert seen == Counter(r[8] for r in rows)
    failing = [r for _, t in tables if "diff" in t[0] and "column" in t[0] for r in t[1:]]
    assert Counter((r[0], r[1].replace("-", ""), r[3], r[4]) for r in failing) == Counter(
        (r[0], r[1].replace("-", ""), r[3], r[4]) for r in rows if r[8] == "FAIL"
    )


@pytest.mark.parametrize(
    ("published", "reproduced", "decimals", "units"),
    [
        ("0.62", "0.61", 2, 1),
        ("17.55", "18.00", 2, 45),
        ("0.029", "0.031", 3, 2),
        ("996", "974", 0, 22),
        ("56", "55", 0, 1),
        ("-0.58", "-0.50", 2, 8),
        ("-0.01", "0.02", 2, 3),  # across zero
        ("0.30", "0.10", 2, 20),  # 0.3 - 0.1 is not exact in binary floats
        ("4.86", "4.86", 2, 0),
    ],
)
def test_miss_in_units_of_the_last_printed_digit(published, reproduced, decimals, units):
    assert report.miss_units(Decimal(published), Decimal(reproduced), decimals) == units


def test_miss_needs_rounded_values():
    with pytest.raises(ValueError, match="not rounded"):
        report.miss_units(Decimal("0.62"), Decimal("0.615"), 2)


def check_overview(tables, rows):
    """The overview against the cells of the CLI, with the misses worked out from the text."""
    overview = [(h, t) for h, t in tables if h.startswith("Overview")]
    ((_, grid),) = overview
    header, *body, total = grid
    assert header[:4] == ["cause", "evidence", "tables", "cells"]
    open_rows = [r for r in rows if r[8] in ("FAIL", "NOT_REPLICABLE")]
    published = {
        (t.table, t.panel, t.column, t.statistic): t.published for t in replicate.read_targets()
    }

    def expected(group):
        tables = ", ".join(n for n in replicate.TABLES if any(r[0] == n for r in group))
        out = [tables, str(len(group))]
        misses = []
        for r in group:
            if r[6] != "null":
                paper = published[r[0], r[1], r[3], r[4]]
                digits = -paper.as_tuple().exponent
                value = abs(Decimal(r[6]) - paper) * 10**digits
                misses.append((value, " ".join(x for x in (r[0], r[1], r[3], r[4]) if x)))
        if not misses:
            return [*out, "-", "-", "-"]
        top = max(m for m, _ in misses)
        one = sum(m == 1 for m, _ in misses)
        return [*out, str(one), f"{top:.0f}", next(c for m, c in misses if m == top)]

    causes = list(dict.fromkeys(r[9] for r in open_rows))
    assert Counter(r[0] for r in body) == Counter(causes)  # each cause once
    for row in body:
        group = [r for r in open_rows if r[9] == row[0]]
        assert row[2:7] == expected(group), row[0]
        if row[0] in report.FAIL_GROUPS:
            assert {r[8] for r in group} == {"FAIL"}
            assert (row[1], row[7]) == (
                report.FAIL_GROUPS[row[0]][0],
                report.FAIL_GROUPS[row[0]][2],
            )
        else:
            assert {r[8] for r in group} == {"NOT_REPLICABLE"}
            label = "not covered" if row[0] == replicate.BAB_REASON else "data not available"
            assert (row[1], row[7]) == (label, report.OPEN_GROUPS[row[0]])
    assert total == ["total", "-", *expected(open_rows), "-"]
    assert sum(int(r[3]) for r in body) == len(open_rows)
    return body


def test_overview_covers_every_open_cell_once(capsys, report_site, tmp_path):
    _, _, md, page = write(capsys, tmp_path)
    rows = cli_cells(capsys)
    assert check_overview(markdown_tables(md), rows) == check_overview(Tables(page).tables, rows)
    for text in (md, page):
        section = text[text.rindex(report.OPEN_HEADING) :]
        section = section[: section.index("Grouped by cause.")]
        for phrase in ("still a FAIL", "no tolerance", "--extend"):
            assert phrase in section


def test_report_equals_the_cli_cells(capsys, report_site, tmp_path):
    code, out, md, page = write(capsys, tmp_path / "new" / "dir")
    assert code == 5 and out.startswith("vintage: 201509\nsource: ") and "  cells: 404\n" in out
    for name, text in (("REPORT.md", md), ("REPORT.html", page)):
        sha = hashlib.sha256(text.encode()).hexdigest()
        assert f"{tmp_path / 'new' / 'dir' / name},{sha}" in out
    rows = cli_cells(capsys)
    assert_equal_to_cli(markdown_tables(md), rows)
    assert_equal_to_cli(Tables(page).tables, rows)
    for text in (md, page):
        assert text.isascii() and str(tmp_path / "new") not in text
        assert report.COMMAND in text and report.NBER in text and report.JF in text
        assert report.OPEN_HEADING in text and "3.85" in text and "3.30" in text
        assert all(p.sha256 in text and p.url in text for p in replicate.PINNED.values())
        for c in {r[9] for r in rows if r[9] != "null"}:
            assert re.search(rf"(#### |<h4>){c} \(\d+ cell", text)
        assert text.count("What would settle it: ") == len({r[9] for r in rows if r[9] != "null"})


def test_html_is_self_contained(capsys, report_site, tmp_path):
    *_, page = write(capsys, tmp_path)
    tags = Tables(page).tags
    assert not {"script", "link", "img", "iframe", "object", "base"} & {t for t, _ in tags}
    assert not any("src" in a or "style" in a for _, a in tags)
    assert "@import" not in page and "url(" not in page
    allowed = {
        report.NBER,
        report.JF,
        report.ISSUES,
        replicate.NBER_URL,
        ballast.read_ballast()["url"],
    }
    allowed |= {p.url for p in replicate.PINNED.values()} | {shiller.CAPE_FILE.url}
    allowed |= {data.remote_url(i) for i in data.DATASETS.values()}
    links = {a["href"] for t, a in tags if t == "a"}
    assert {h for h in links if not h.startswith("#")} <= allowed
    assert all(f'id="{h[1:]}"' in page for h in links if h.startswith("#"))
    assert set(re.findall(r"https?://[^\s<\"]+", page)) <= allowed


def test_report_is_deterministic(capsys, report_site, tmp_path):
    first, second = write(capsys, tmp_path / "a"), write(capsys, tmp_path / "b")
    assert first[2:] == second[2:]
    assert write(capsys, tmp_path / "a") == first  # overwriting is fine
    assert sorted(p.name for p in (tmp_path / "a").iterdir()) == ["REPORT.html", "REPORT.md"]


def test_default_directory(capsys, report_site, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, out = run(capsys, "replicate", "moreira-muir", "--report")
    assert code == 5 and "  replication/moreira-muir/REPORT.md," in out
    assert (tmp_path / "replication/moreira-muir/REPORT.html").is_file()


def test_usage_errors_write_nothing(capsys, report_site, tmp_path):
    for argv in (
        (*ARGS, str(tmp_path / "x"), "--table", "I"),
        ("replicate", "moreira-muir", "--report-dir", str(tmp_path / "x")),
        (*ARGS, ""),
    ):
        code, out = run(capsys, *argv)
        assert code == 2 and "\nexit: 2" in out
    assert not (tmp_path / "x").exists()


def test_unwritable_directory_is_a_structured_error(capsys, report_site, tmp_path):
    (tmp_path / "file").write_text("not a directory")
    code, out = run(capsys, *ARGS, str(tmp_path / "file"))
    assert code == 4 and "code: report_not_writable" in out and "files[" not in out
    (tmp_path / "d" / "REPORT.html").mkdir(parents=True)
    code, out = run(capsys, *ARGS, str(tmp_path / "d"))
    assert code == 4 and "code: report_not_writable" in out
    assert [p.name for p in (tmp_path / "d").iterdir()] == ["REPORT.html"]  # no half report


@pytest.mark.parametrize("victim", ["ff5_daily_201509", "ff5_daily_202406"])
def test_checksum_failure_writes_no_files(capsys, report_site, tmp_path, victim):
    write(capsys, tmp_path / "old")
    before = (tmp_path / "old" / "REPORT.md").read_bytes()
    flip_one_byte(pinned.pinned_path(replicate.PINNED[victim]))
    for name in ("new", "old"):
        code, out = run(capsys, *ARGS, str(tmp_path / name))
        assert code == 4 and "code: checksum_mismatch" in out
        assert "files[" not in out and "summary:" not in out
    assert not (tmp_path / "new").exists()
    assert (tmp_path / "old" / "REPORT.md").read_bytes() == before


def test_every_reason_says_what_would_settle_it():
    assert not report.FAIL_GROUPS.keys() & report.OPEN_GROUPS.keys()
    assert report.FAIL_GROUPS.keys() | report.OPEN_GROUPS.keys() == replicate.REASONS.keys()
    assert {g[0] for g in report.FAIL_GROUPS.values()} == {"proven", "likely", "unknown"}


def test_text_is_escaped_in_both_formats():
    blocks = [
        report.Heading(1, "a < b & c"),
        report.Grid(["|x|"], [["<i> `a|b` https://e.org/a."]]),
    ]
    assert "| &lt;i> `a\\|b` <https://e.org/a>. |" in report.to_markdown(blocks)
    assert "| \\|x\\| |" in report.to_markdown(blocks)
    page = report.to_html(blocks)
    assert "<h1>a &lt; b &amp; c</h1>" in page
    assert '&lt;i&gt; <code>a|b</code> <a href="https://e.org/a">https://e.org/a</a>.' in page


def test_departure_figures_are_those_of_method_md():
    method = replicate.targets_path().with_name("METHOD.md").read_text("utf-8")
    for row in (
        "| ar1_log_variance | 28 | 948 | 0 | 0 |",
        "| ar3_log_variance | 37 | 713 | 1 | 8 |",
        "| subsample_edges | year_earlier | 23 | 829 | 23 | 829 | yes |",
        "| subsample_edges | as_labelled | 19 | 1306 | 18 | 1261 |",
        "| rv | var_ddof1 | 31 |",
        "| rv | var_ddof0 | 29 |",
        "| rv | literal_22 | 15 |",
        "| rv | sum_demeaned | 14 |",
    ):
        assert row in method
    text = " ".join(d[3] for d in report.DEPARTURES)
    for figures in (
        "37 of 75",
        "AR(1) 28",
        "23 of 66",
        "against 18",
        "31 of 54",
        "29 with",
        "15 for",
    ):
        assert figures in text


def without_extension(text):
    """The report minus its extension section, which rests on current files that are not pinned."""
    return re.sub(
        rf"(<h2 id=\"s\d+\">|## ){re.escape(report.EXTENSION_HEADING)}.*?(?=<h2 |\n## )",
        "",
        text,
        flags=re.DOTALL,
    )


@needs_real_files
@needs_later_files
@pytest.mark.skipif(
    not all(
        data.zip_path(i).exists()
        for i in data.DATASETS.values()
        if i.id[:3] in ("ff3", "ff5", "mom")
    ),
    reason="current French files not cached; run `ff-axi replicate moreira-muir --vintage current`",
)
def test_committed_reports_equal_a_fresh_generation(capsys, tmp_path):
    code, _, md, page = write(capsys, tmp_path)
    assert code == 5
    committed = replicate.targets_path().parent
    old_md, old_page = ((committed / n).read_text("utf-8") for n in ("REPORT.md", "REPORT.html"))
    assert without_extension(old_md) == without_extension(md)
    assert without_extension(old_page) == without_extension(page)
    assert EXTENSION_HEADING in old_md and EXTENSION_HEADING in old_page
    # the extension itself is compared when the cache holds the same current files as the report
    hashes = [m for m in re.findall(r"`([0-9a-f]{64})`", md[md.index(report.EXTENSION_HEADING) :])]
    if all(h in old_md for h in hashes[:6]):
        assert old_md == md and old_page == page
    rows = cli_cells(capsys)
    assert Counter(r[8] for r in rows)["PASS"] >= 145
    assert_equal_to_cli(markdown_tables(md), rows)
    assert_equal_to_cli(Tables(page).tables, rows)
    body = check_overview(markdown_tables(md), rows)
    assert check_overview(Tables(page).tables, rows) == body
    cells = {r[0]: r[3:7] for r in body}
    assert len(body) == 22
    failing = [int(r[3]) for r in body if r[0] in report.FAIL_GROUPS]
    assert (len(failing), sum(failing)) == (18, 141)
    assert cells["bab_not_from_french_library"][0] == "14"
    assert cells["paper_appraisal_inconsistent"][:3] == ["1", "1", "1"]
