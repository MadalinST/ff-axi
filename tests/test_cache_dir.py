"""--cache-dir of verify and replicate, in real processes on the committed dummy cache."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import run_cli as run

from ff_axi import data, pinned, replicate

CORRUPT = Path(__file__).parent / "fixtures" / "corrupt-cache"
CLAIM = "mm2017-I-A-Mkt-alpha"
VINTAGES = ("replicate", "moreira-muir", "--table", "I", "--vintages", "201509,201406,202406")


def process(tmp_path, *argv):
    """The default cache is an empty directory, so only --cache-dir can find files."""
    done = subprocess.run(
        [sys.executable, "-m", "ff_axi", *argv],
        env={**os.environ, "FF_AXI_CACHE_DIR": str(tmp_path / "default")},
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert done.stderr == "" and not (tmp_path / "default").exists()
    return done.returncode, done.stdout


def test_fixture_has_the_pinned_names_and_no_data():
    files = {p.name: p.read_bytes() for p in (CORRUPT / "pinned").iterdir()}
    assert files.keys() == {p.filename for p in pinned.PINNED.values()}
    assert all(b.startswith(b"Dummy text") and len(b) < 100 for b in files.values())


@pytest.mark.parametrize(
    "argv", [("verify", CLAIM), VINTAGES, ("replicate", "moreira-muir", "--table", "I")]
)
def test_corrupt_cache_is_refused(tmp_path, argv):
    code, out = process(tmp_path, *argv, "--cache-dir", str(CORRUPT))
    assert code == 4 and "\ncode: checksum_mismatch\n" in out and str(CORRUPT) in out
    assert "outcome" not in out and "cells[" not in out and "summary:" not in out


def test_list_works_on_an_empty_cache(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    code, out = process(tmp_path, "verify", "--list", "--full", "--cache-dir", str(empty))
    assert code == 0 and "\nclaims[404]{" in out and not list(empty.iterdir())


def test_option_replaces_the_environment_for_one_call(capsys, pinned_site, tmp_path):
    other = tmp_path / "other"
    argv = ("replicate", "moreira-muir", "--table", "I", "--full")
    with_option = run(capsys, *argv, "--cache-dir", str(other))
    assert {p.name for p in (other / "pinned").iterdir()} == {
        p.filename for p in replicate.PINNED.values()
    }
    assert data.cache_dir() == tmp_path / "cache" and not data.cache_dir().exists()
    assert run(capsys, *argv) == with_option


def test_usage(capsys, tmp_path):
    (tmp_path / "file").write_text("x")
    for bad in ("", str(tmp_path / "file")):
        code, out = run(capsys, "verify", "--list", "--cache-dir", bad)
        assert code == 2 and "\ncode: bad_value\n" in out
    code, out = run(capsys, "list", "--cache-dir", str(tmp_path))
    assert code == 2 and "\ncode: usage\n" in out
