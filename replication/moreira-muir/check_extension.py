"""Independent recomputation of `ff-axi replicate moreira-muir --extend`.

Standard library only: nothing from the ff_axi package is imported. It reads the cached French
zip files itself, rebuilds every row of the results table from the README definition of the
construction, and compares with the table the command printed. The extension, not a replication,
is what is checked; the paper's published numbers are not an input.

    uv run ff-axi replicate moreira-muir --extend > extend.txt      # or add --after-paper
    python3 -I replication/moreira-muir/check_extension.py CACHE_DIR extend.txt

It checks the results table (the paper's months and the full period, and with --after-paper the
months after the paper), the paper-period table, and every number in the plain language findings.

Exit 0 when every printed value equals the recomputed one at its printed decimals.
"""

import csv
import io
import math
import re
import statistics
import sys
import zipfile
from pathlib import Path

PAPER_END = 2015 * 12 + 3  # 2015-04, month index = year * 12 + month - 1
AFTER = PAPER_END + 1
MIN_HISTORY = 36
FILES = {
    "Mkt": ("F-F_Research_Data_Factors", "Mkt-RF"),
    "SMB": ("F-F_Research_Data_Factors", "SMB"),
    "HML": ("F-F_Research_Data_Factors", "HML"),
    "Mom": ("F-F_Momentum_Factor", "Mom"),
    "RMW": ("F-F_Research_Data_5_Factors_2x3", "RMW"),
    "CMA": ("F-F_Research_Data_5_Factors_2x3", "CMA"),
}


def rows_of(path):
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        text = z.read(name).decode("latin-1")
    lines = text.splitlines()
    head = next(i for i, ln in enumerate(lines) if ln.startswith(","))
    cols = [c.strip() for c in lines[head].split(",")[1:]]
    out = []
    for ln in lines[head + 1 :]:
        cells = [c.strip() for c in ln.split(",")]
        if not re.fullmatch(r"\d{6}|\d{8}", cells[0]):
            if out:
                break
            continue
        out.append((int(cells[0]), [float(c) for c in cells[1:]]))
    return cols, out


def series(base, column, cache, daily):
    suffix = "_daily_CSV.zip" if daily else "_CSV.zip"
    cols, rows = rows_of(Path(cache) / (base + suffix))
    j = cols.index(column)
    out = {}
    for key, vals in rows:
        v = vals[j]
        if v in (-99.99, -999.0):
            continue
        out[key] = v
    return out


def load(name, cache):
    base, column = FILES[name]
    monthly = {month_of(k): v for k, v in series(base, column, cache, False).items()}
    return monthly, series(base, column, cache, True)


def month_of(key):
    year, month = (key // 100, key % 100) if key < 10**7 else (key // 10000, key // 100 % 100)
    return year * 12 + month - 1


def label(m):
    return f"{m // 12:04d}-{m % 12 + 1:02d}"


def sd(x):
    return statistics.stdev(x)


def realized_variance(daily):
    by = {}
    for day, v in sorted(daily.items()):
        by.setdefault(month_of(day), []).append(v)
    return {m: statistics.variance(v) for m, v in by.items() if len(v) > 1}


def ols_simple(y, x):
    """alpha, beta, HC1 s.e. of both, R2, RMSE (n - 2)."""
    n = len(y)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    beta = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx
    alpha = my - beta * mx
    e = [b - alpha - beta * a for a, b in zip(x, y)]
    ssr = sum(v * v for v in e)
    sst = sum((b - my) ** 2 for b in y)
    # (X'X)^-1 for X = [1, x]
    sx, sxx2 = sum(x), sum(a * a for a in x)
    det = n * sxx2 - sx * sx
    inv = [[sxx2 / det, -sx / det], [-sx / det, n / det]]
    meat = [[0.0, 0.0], [0.0, 0.0]]
    for a, v in zip(x, e):
        w = v * v
        meat[0][0] += w
        meat[0][1] += w * a
        meat[1][1] += w * a * a
    meat[1][0] = meat[0][1]
    mid = [[sum(inv[i][k] * meat[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
    cov = [[sum(mid[i][k] * inv[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
    scale = math.sqrt(n / (n - 2))
    return {
        "alpha": alpha,
        "alpha_se": math.sqrt(cov[0][0]) * scale,
        "beta": beta,
        "beta_se": math.sqrt(cov[1][1]) * scale,
        "R2": 1 - ssr / sst,
        "RMSE": math.sqrt(ssr / (n - 2)),
        "N": n,
    }


def sharpe(r):
    return math.sqrt(12) * statistics.mean(r) / sd(r)


def run(months, f, lagged, c_of):
    """months, raw f, previous-month variance, c per month -> managed; regression on x12 returns."""
    managed = [c / v * r for c, v, r in zip(c_of, lagged, f)]
    res = ols_simple([12 * m for m in managed], [12 * r for r in f])
    res.update(
        first=label(months[0]),
        last=label(months[-1]),
        c=c_of[-1],
        sharpe_original=sharpe(f),
        sharpe_managed=sharpe(managed),
    )
    return res


def factor_rows(monthly, daily):
    """monthly: month index -> return; daily: YYYYMMDD -> return. Rows by (period, scaling)."""
    rv = realized_variance(daily)
    last = max(monthly)
    # regression months: have a return and the previous month's variance
    reg = [m for m in sorted(monthly) if m - 1 in rv]

    def sample(lo, hi):
        ms = [m for m in reg if (lo is None or m >= lo) and (hi is None or m <= hi)]
        return ms, [monthly[m] for m in ms], [rv[m - 1] for m in ms]

    def full_c(lo, hi):
        ms, f, lag = sample(lo, hi)
        # every return of the period, also a first month without a previous variance
        every = [
            monthly[m] for m in sorted(monthly) if (lo is None or m >= lo) and m <= (hi or last)
        ]
        c = sd(every) / sd([a / b for a, b in zip(f, lag)])
        return ms, f, lag, c

    def expanding(lo):
        ms_all, f_all, lag_all = sample(None, None)
        un = [a / b for a, b in zip(f_all, lag_all)]
        keep = [i for i, m in enumerate(ms_all) if i >= MIN_HISTORY and (lo is None or m >= lo)]
        c = [sd(f_all[:i]) / sd(un[:i]) for i in keep]
        return [ms_all[i] for i in keep], [f_all[i] for i in keep], [lag_all[i] for i in keep], c

    out = {}
    ms, f, lag, c_paper = full_c(None, PAPER_END)
    out["paper", "full_sample_c"] = run(ms, f, lag, [c_paper] * len(ms))
    ms, f, lag, c = full_c(None, None)
    out["full", "full_sample_c"] = run(ms, f, lag, [c] * len(ms))
    out["full", "expanding_c"] = run(*expanding(None))
    # the months after the paper on their own, printed only with --after-paper
    ms, f, lag, c = full_c(AFTER, None)
    out["after_paper", "full_sample_c"] = run(ms, f, lag, [c] * len(ms))
    ms, f, lag = sample(AFTER, None)
    out["after_paper", "fixed_c_paper_end"] = run(ms, f, lag, [c_paper] * len(ms))
    out["after_paper", "expanding_c"] = run(*expanding(AFTER))
    return out


def printed_table(text):
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("results["))
    cols = lines[start].split("{")[1].split("}")[0].split(",")
    rows = []
    for ln in lines[start + 1 :]:
        if not ln.startswith("  "):
            break
        rows.append(dict(zip(cols, next(csv.reader(io.StringIO(ln.strip()))))))
    return rows


def published_table(text):
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("paper_period_vs_published["))
    cols = lines[start].split("{")[1].split("}")[0].split(",")
    rows = []
    for ln in lines[start + 1 :]:
        if not ln.startswith("  "):
            break
        rows.append(dict(zip(cols, next(csv.reader(io.StringIO(ln.strip()))))))
    return rows


def findings_of(text):
    lines = text.splitlines()
    start = lines.index(next(ln for ln in lines if ln.startswith("findings[")))
    out = []
    for ln in lines[start + 1 :]:
        if not ln.startswith("  - "):
            break
        out.append(ln[4:].strip('"'))
    return out


ALPHA = r"alpha (-?\d+\.\d+) percent a year \(s\.e\. (\d+\.\d+), t (-?\d+\.\d+)\)"


def check_findings(findings, mine):
    """Every factor sentence of the full-period findings against the recomputed rows.

    Returns (numbers compared, mismatches). A number is right when it equals the recomputed one
    rounded to the two decimals the text prints; the change is the difference of unrounded values.
    """
    checked, bad = 0, []

    def compare(label, shown, got, tol=0.0051):
        nonlocal checked
        checked += 1
        if abs(float(shown) - got) > tol:
            bad.append((label, shown, got))

    for text in findings:
        head = re.match(r"(\w+): over the full period", text)
        if not head:
            continue
        f = head.group(1)
        full, paper, exp = (
            mine[f]["full", "full_sample_c"],
            mine[f]["paper", "full_sample_c"],
            mine[f]["full", "expanding_c"],
        )
        parts = re.split(
            r"(?<=\.) (?=In the paper's own months|Change from|With c from earlier)", text
        )
        for part, row, name in zip(parts, (full, paper, None, exp), ("full", "paper", "", "exp")):
            if row is None:
                continue
            a, se, t = re.search(ALPHA, part).groups()
            for key, shown in (("alpha", a), ("alpha_se", se)):
                compare((f, name, key), shown, row[key])
            compare((f, name, "t"), t, row["alpha"] / row["alpha_se"])
            n = int(re.search(r"N (\d+)", part).group(1))
            checked += 1
            if n != row["N"]:
                bad.append((f, name, "N", n, row["N"]))
            sharpe = re.search(
                r"Sharpe ratio(?:, original against managed:)? (\d+\.\d+) against (\d+\.\d+)", part
            )
            compare((f, name, "sharpe_original"), sharpe.group(1), row["sharpe_original"])
            compare((f, name, "sharpe_managed"), sharpe.group(2), row["sharpe_managed"])
        change = re.search(
            r"alpha ([+-]\d+\.\d+) percent a year, Sharpe ratio of the original ([+-]\d+\.\d+), "
            r"of the managed ([+-]\d+\.\d+)",
            parts[2],
        ).groups()
        for key, shown in zip(("alpha", "sharpe_original", "sharpe_managed"), change):
            compare((f, "change", key), shown, full[key] - paper[key], 0.0101)
    return checked, bad


def decimals(text):
    return len(text.split(".")[1]) if "." in text else 0


def main(cache, output):
    mine = {name: factor_rows(*load(name, cache)) for name in FILES}
    rows = printed_table(Path(output).read_text())
    keys = [
        ("N", "N"), ("alpha", "alpha"), ("alpha_se", "alpha_se"), ("beta", "beta"),
        ("beta_se", "beta_se"), ("R2", "R2"), ("sharpe_original", "sharpe_original"),
        ("sharpe_managed", "sharpe_managed"), ("c", "c"), ("first", "first"), ("last", "last"),
    ]  # fmt: skip
    worst, checked, bad = 0.0, 0, []
    for row in rows:
        m = mine[row["factor"]][row["period"], row["scaling"]]
        for printed_key, my_key in keys:
            shown = row[printed_key]
            got = m[my_key]
            if isinstance(got, str):
                ok = got == shown
                gap = 0.0 if ok else 1.0
            else:
                unit = 10 ** -decimals(shown)
                gap = abs(got - float(shown)) / unit
                ok = gap <= 0.5 + 1e-6
            worst = max(worst, gap)
            checked += 1
            if not ok:
                bad.append((row["factor"], row["period"], row["scaling"], printed_key, shown, got))
        t = m["alpha"] / m["alpha_se"]
        checked += 1
        if abs(t - float(row["alpha_t"])) > 0.005 + 1e-6:
            bad.append((row["factor"], row["period"], row["scaling"], "alpha_t", row["alpha_t"], t))
    # alpha of the after-paper months against the paper's, both with c from their own sample
    for row in rows:
        if (row["period"], row["scaling"]) == ("after_paper", "full_sample_c"):
            a, p = (
                mine[row["factor"]]["after_paper", "full_sample_c"],
                mine[row["factor"]]["paper", "full_sample_c"],
            )
            t = (a["alpha"] - p["alpha"]) / math.hypot(a["alpha_se"], p["alpha_se"])
            checked += 1
            if abs(t - float(row["alpha_vs_paper_t"])) > 0.005 + 1e-6:
                bad.append((row["factor"], "alpha_vs_paper_t", row["alpha_vs_paper_t"], t))
    # the paper's months as printed next to the published values
    pub = published_table(Path(output).read_text())
    for r in pub:
        got = mine[r["factor"]]["paper", "full_sample_c"][r["statistic"]]
        unit = 10 ** -decimals(r["latest"])
        gap = abs(got - float(r["latest"])) / unit
        worst = max(worst, gap)
        checked += 1
        if gap > 0.5 + 1e-6:
            bad.append((r["factor"], r["statistic"], r["latest"], got))
    n_found, found_bad = check_findings(findings_of(Path(output).read_text()), mine)
    checked += n_found
    bad += found_bad
    print(
        f"rows compared: {len(rows)} results, {len(pub)} published-table rows, "
        f"{n_found} numbers of the findings, values compared: {checked}"
    )
    print(f"largest gap in units of the last printed digit: {worst:.3f} (must be <= 0.5)")
    print("mismatches:", len(bad))
    for b in bad:
        print("  ", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
