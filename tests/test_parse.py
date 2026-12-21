import numpy as np
import pytest
from conftest import make_csv

from ff_axi.data import parse_csv
from ff_axi.errors import AxiError


def test_parses_monthly_block_and_stops_before_annual():
    rows = [(202001, [1.0, 2.0]), (202002, [-1.5, 0.5]), (202003, [3.0, 0.1])]
    t = parse_csv(make_csv(["A", "B"], rows))
    assert t.factors == ("A", "B")
    assert t.values.shape == (3, 2)  # annual rows (year 2020 with 999.00) are not read
    assert t.values[1, 0] == -1.5
    assert t.vintage == "202609"
    assert t.source == "CRSP"


def test_missing_sentinels_become_nan():
    rows = [(202001, [1.0, -99.99]), (202002, [-999.0, 0.5]), (202003, [3.0, 0.1])]
    t = parse_csv(make_csv(["A", "B"], rows))
    assert np.isnan(t.values[0, 1])
    assert np.isnan(t.values[1, 0])
    assert t.values[2, 0] == 3.0


def test_padded_europe_layout_and_bloomberg_vintage():
    rows = [(199007, [4.46, 0.2]), (199008, [-1.0, 2.0])]
    t = parse_csv(make_csv(["A", "B"], rows, vintage="202610", source="Bloomberg", padded=True))
    assert t.vintage == "202610"
    assert t.source == "Bloomberg"
    assert t.values[0, 0] == 4.46


def test_gap_months_are_filled_with_nan():
    rows = [(202001, [1.0]), (202004, [2.0])]
    t = parse_csv(make_csv(["A"], rows))
    assert t.n_months == 4
    assert np.isnan(t.values[1, 0]) and np.isnan(t.values[2, 0])


def test_no_annual_block_and_no_trailing_newline():
    text = make_csv(["A"], [(202001, [1.0]), (202002, [2.0])], annual=False).rstrip()
    assert parse_csv(text).n_months == 2


def test_missing_vintage_is_unknown():
    text = "\n,A\n202001, 1.0\n202002, 2.0\n"
    t = parse_csv(text)
    assert t.vintage == "unknown"


def test_wrong_column_count_is_a_parse_error():
    text = make_csv(["A", "B"], [(202001, [1.0, 2.0])]).replace(
        "202001,   1.00,   2.00", "202001,   1.00"
    )
    with pytest.raises(AxiError) as e:
        parse_csv(text)
    assert e.value.code == "parse_error"


def test_no_rows_is_a_parse_error():
    with pytest.raises(AxiError):
        parse_csv("preamble\n\n,A\n")
