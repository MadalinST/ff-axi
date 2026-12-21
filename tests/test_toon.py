from ff_axi.toon import Table, encode, scalar


def test_scalars():
    assert scalar(None) == "null"
    assert scalar(True) == "true"
    assert scalar(1.5) == "1.5"
    assert scalar(-0.0) == "0"
    assert scalar(float("nan")) == "null"
    assert scalar("2020-01") == "2020-01"
    assert scalar("a,b") == '"a,b"'
    assert scalar("12") == '"12"'
    assert scalar("") == '""'


def test_table_and_empty_table():
    out = encode([("t", Table(["a", "b"], [[1, "x"], [2, None]]))])
    assert out == "t[2]{a,b}:\n  1,x\n  2,null"
    assert encode([("t", Table(["a"], []))]) == "t[0]{a}:"


def test_lists_and_objects():
    out = encode([("help", ["one", "two"]), ("w", {"mean": 1.0, "max": 2})])
    assert out == "help[2]:\n  - one\n  - two\nw:\n  mean: 1\n  max: 2"
    assert encode([("help", [])]) == "help[0]:"
