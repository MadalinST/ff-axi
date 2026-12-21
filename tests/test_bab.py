"""BAB is not covered: its cells stay listed with a reason, and nothing is read for them."""

import csv
import io
import re

import numpy as np
from conftest import run_cli as run

from ff_axi import pinned, replicate


def test_committed_targets_for_bab():
    published = {
        (t.table, t.panel, t.statistic): str(t.published)
        for t in replicate.read_targets()
        if t.column == "BAB"
    }
    assert len(published) == 14
    assert published["I", "A", "N"] == published["VI", "", "N"] == "996"


def test_bab_cells_are_listed_and_not_computed(capsys, pinned_site):
    _, out = run(capsys, "replicate", "moreira-muir", "--full")
    rows = csv.reader(ln.strip() for ln in out.splitlines() if re.match("  (I|VI),", ln))
    bab = [r for r in rows if len(r) == 10 and r[3] == "BAB"]
    assert [r[0] for r in bab] == ["I"] * 9 + ["VI"] * 5
    assert all(r[6:] == ["null", "null", "NOT_REPLICABLE", replicate.BAB_REASON] for r in bab)
    assert "not from Kenneth French's library" in out and "AQR" in out


def test_nothing_is_downloaded_for_bab():
    assert not [p for p in pinned.PINNED.values() if "aqr.com" in p.url or "BAB" in p.url]


def test_revision_lists_follow_the_direction_in_method_md():
    """Every revision_sized cell moves toward the printed value, every other listed one away."""
    method = replicate.targets_path().with_name("METHOD.md").read_text("utf-8")
    rows = {}
    for line in method.splitlines():
        r = [c.strip() for c in line.strip("| ").split("|")]
        if r[0] in ("IV", "V") and len(r) == 10 and r[-1] in ("toward", "away", "smaller"):
            rows[tuple(r[:3])] = (float(r[6]), float(r[7]), r[-1])
    common = method.split("<!-- common:begin -->")[1].split("<!-- common:end -->")[0]
    for r in csv.reader(io.StringIO(common), delimiter="|"):
        r = [c.strip() for c in r[1:-1]]
        if len(r) == 9 and r[-1] in ("toward", "away", "smaller"):
            rows["VII", r[1], r[2]] = (float(r[6]), float(r[7]), r[-1])
    for listed, kind in ((replicate.REVISION_SIZED, 1), (replicate.REVISION_OPPOSITE, -1)):
        for key in listed:
            needed, back, label = rows[key]
            assert abs(back) >= abs(needed), key
            assert np.sign(back * needed) == kind, key
            assert label == ("toward" if kind == 1 else "away")
    found = {k for k, v in rows.items() if v[2] != "smaller"}
    assert found == replicate.REVISION_SIZED | replicate.REVISION_OPPOSITE
