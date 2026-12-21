"""Independent recomputation of the Figure 4 numbers, for the paper and for the latest data.

Standard library only: nothing from the ff_axi package is imported. It reads the French zip files
itself, rebuilds the numbers from the formulas in the note to Figure 4 (p. 1628) and footnote 13
(p. 1627), and compares them with what the commands printed.

    uv run ff-axi replicate moreira-muir --figure 4 > figure4.txt
    uv run ff-axi replicate moreira-muir --extend > extend.txt
    python3 -I replication/moreira-muir/check_figures.py CACHE_DIR figure4.txt extend.txt

Exit 0 when every printed value equals the recomputed one at its printed decimals.
"""

import csv
import io
import re
import sys
import zipfile
from pathlib import Path

PAPER_END = 201504
MIN_HISTORY = 36
CAPS = {"unrestricted": float("inf"), "leverage_1.5": 1.5, "no_leverage": 1.0}


def read(path):
    """date -> Mkt-RF, from the first data block of a French zip file."""
    with zipfile.ZipFile(path) as z:
        lines = z.read(z.namelist()[0]).decode("latin-1").splitlines()
    out, column = {}, None
    for cells in csv.reader(lines):
        cells = [c.strip() for c in cells]
        if len(cells) > 1 and not cells[0]:
            if out:
                break
            column = cells.index("Mkt-RF")
        elif cells and re.fullmatch(r"\d{6}|\d{8}", cells[0]):
            out[int(cells[0])] = float(cells[column])
    return out


def mean(x):
    return sum(x) / len(x)


def var(x):
    m = mean(x)
    return sum((v - m) ** 2 for v in x) / (len(x) - 1)


def before(month):
    return month - 1 if month % 100 > 1 else month - 89


def sample(monthly, daily, end=None):
    """Months, returns, variance of the month before, and every return up to the end."""
    days = {}
    for day, value in daily.items():
        days.setdefault(day // 100, []).append(value)
    months = [m for m in sorted(monthly) if end is None or m <= end]
    used = [m for m in months if before(m) in days]
    f = [monthly[m] for m in used]
    rv = [var(days[before(m)]) for m in used]
    return used, f, rv, [monthly[m] for m in months]


def constant(f, rv, reference):
    return (var(reference) / var([a / b for a, b in zip(f, rv)])) ** 0.5


def gain(f, relative, target, cap):
    """100 (U(min(w_t, cap)) / U(min(w, cap)) - 1) with U = E[r] - gamma / 2 var(r)."""
    f = [v / 100 for v in f]
    gamma = mean(f) / var(f) / target

    def utility(r):
        return mean(r) - gamma / 2 * var(r)

    held = utility([min(target, cap) * v for v in f])
    timed = utility([min(target * w, cap) * v for w, v in zip(relative, f)])
    return 100 * (timed / held - 1)


def sharpe(r):
    return 12**0.5 * mean(r) / var(r) ** 0.5


def appraisal(f, relative):
    """sqrt(12) alpha / RMSE of the timed returns on f, by the two-variable formulas."""
    y = [w * v for w, v in zip(relative, f)]
    mx, my = mean(f), mean(y)
    beta = sum((a - mx) * (b - my) for a, b in zip(f, y)) / sum((a - mx) ** 2 for a in f)
    alpha = my - beta * mx
    ssr = sum((b - alpha - beta * a) ** 2 for a, b in zip(f, y))
    return 12**0.5 * alpha / (ssr / (len(f) - 2)) ** 0.5


def quantities(f, relative):
    old = sharpe(f)
    return {
        "sharpe_original": old,
        "appraisal_ratio": appraisal(f, relative),
        "gain_unrestricted": gain(f, relative, 1.0, CAPS["unrestricted"]),
        "gamma_at_target_1.0": 100 * mean(f) / var(f),
        "gain_cap_1.5_target_1.0": gain(f, relative, 1.0, 1.5),
        "gain_cap_1_target_0.6": gain(f, relative, 0.6, 1.0),
        "gain_from_sharpe_ratios": 100 * (appraisal(f, relative) / old) ** 2,
        "highest_possible_unrestricted": 100
        * ((sharpe([w * v for w, v in zip(relative, f)]) / old) ** 2 - 1),
    }


def table(text, name):
    """Rows of one TOON table as dictionaries of text."""
    m = re.search(rf"^{re.escape(name)}\[(\d+)\]\{{(.*)\}}:$", text, re.MULTILINE)
    lines = text[m.end() + 1 :].splitlines()[: int(m[1])]
    rows = csv.reader(io.StringIO("\n".join(ln.strip() for ln in lines)))
    return [dict(zip(m[2].split(","), r)) for r in rows]


class Compare:
    def __init__(self):
        self.checked, self.bad = 0, []

    def __call__(self, what, shown, got):
        digits = len(shown.split(".")[1]) if "." in shown else 0
        self.checked += 1
        if abs(float(shown) - got) > 0.5 * 10**-digits + 1e-9:
            self.bad.append((what, shown, got))


def check_figure(cache, text, compare):
    pinned = Path(cache) / "pinned"
    name = "F-F_Research_Data_Factors"
    _, f, rv, every = sample(
        read(pinned / f"20151120083153_{name}_CSV.zip"),
        read(pinned / f"20151120080654_{name}_daily_CSV.zip"),
        PAPER_END,
    )
    c = constant(f, rv, every)
    readings = {
        "equal_volatility": [c / v for v in rv],
        "raw_variance": [var(f) / (22 * v) for v in rv],
    }
    mine = quantities(f, readings["equal_volatility"])
    for row in table(text, "text_numbers"):
        compare(("text", row["quantity"]), row["unrounded"], mine[row["quantity"]])
    for row in table(text, "readings"):
        for reading, relative in readings.items():
            got = quantities(f, relative)[row["quantity"]]
            compare((reading, row["quantity"]), row[reading], got)
    for row in table(text, "gain_pct"):
        target = float(row["target_weight"])
        compare(("gamma", target), row["risk_aversion"], 100 * mean(f) / var(f) / target)
        for reading, relative in readings.items():
            for cap, level in CAPS.items():
                got = gain(f, relative, target, level)
                compare((reading, cap, target), row[f"{reading}__{cap}"], got)
    bound = table(text, "highest_possible_unrestricted_gain")[0]["gain_pct"]
    compare("bound", bound, mine["highest_possible_unrestricted"])


def check_extension(cache, text, compare):
    name = "F-F_Research_Data_Factors"
    monthly = read(Path(cache) / f"{name}_CSV.zip")
    daily = read(Path(cache) / f"{name}_daily_CSV.zip")
    mine = {}
    for period, end in (("paper", PAPER_END), ("full", None)):
        months, f, rv, every = sample(monthly, daily, end)
        c = constant(f, rv, every)
        mine[period, "full_sample_c"] = (months, f, [c / v for v in rv])
    start = MIN_HISTORY
    weights = [constant(f[:t], rv[:t], f[:t]) / rv[t] for t in range(start, len(f))]
    mine["full", "expanding_c"] = (months[start:], f[start:], weights)
    for row in table(text, "figure_4_extended"):
        months, f, relative = mine[row["period"], row["scaling"]]
        key = (row["period"], row["scaling"])
        compare((key, "N"), row["N"], len(f))
        for end, month in (("first", months[0]), ("last", months[-1])):
            compare((key, end), row[end].replace("-", ""), month)
        for quantity, got in quantities(f, relative).items():
            compare((key, quantity), row[quantity], got)
    for row in table(text, "figure_4_gain_pct"):
        for (period, scaling), (_, f, relative) in mine.items():
            for cap, level in CAPS.items():
                got = gain(f, relative, float(row["target_weight"]), level)
                compare((period, scaling, cap), row[f"{period}_{scaling}__{cap}"], got)


def main(cache, figure, extend=None):
    compare = Compare()
    check_figure(cache, Path(figure).read_text(), compare)
    if extend:
        check_extension(cache, Path(extend).read_text(), compare)
    print("values compared:", compare.checked)
    print("mismatches:", len(compare.bad))
    for b in compare.bad:
        print("  ", b)
    return 1 if compare.bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
