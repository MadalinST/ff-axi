# The replication

`replication/moreira-muir/` checks this tool against a published paper, cell by cell. The report is
[REPORT.md](../replication/moreira-muir/REPORT.md) and
[METHOD.md](../replication/moreira-muir/METHOD.md) has every choice and its evidence. The authors of
the paper are not connected with this project. Corrections are welcome as
[GitHub issues](https://github.com/MadalinST/ff-axi/issues).

## replicate moreira-muir

Compares Moreira and Muir (2017), "Volatility-Managed Portfolios", J. Finance
72(4), doi:10.1111/jofi.12513, with values rebuilt from the French files of the
paper's time. PASS means the reproduced value, rounded to the printed decimals,
equals the published one. There is no tolerance.

What is reproduced today:

| part of the paper | state |
|---|---|
| Table I: Mkt, SMB, HML, Mom, RMW, CMA (54 cells) | computed: 31 PASS, 23 FAIL. All Mkt cells and every N match |
| Table I: FX, ROE, IA (27 cells) | not replicable: the authors' data is not public |
| Table I: BAB (9 cells) | not covered: its data is not from the French library |
| Table II: Mkt, FF3, FF3 Mom, FF5, FF5 Mom portfolios (66 cells) | computed: 23 PASS, 43 FAIL. All Mkt cells and every N match |
| Table II: HXZ, HXZ Mom (24 cells) | not replicable: no public 2015 copy of the data |
| Table III: Mkt, HML, Mom, RMW, CMA (30 cells) | computed: 24 PASS, 6 FAIL. All Mkt, HML and Mom cells match |
| Table III: FX, ROE, IA (18 cells) | not replicable: the authors' data is not public |
| Table IV: trading costs of five market strategies (35 cells) | computed: 7 PASS, 28 FAIL |
| Table V Panel A: performance and weights (40 cells) | computed: 30 PASS, 10 FAIL |
| Table V Panel B: buy-and-hold and volatility timing (6 cells) | computed: 5 PASS, 1 FAIL |
| Table V Panel B: option strategies (10 cells) | not replicable: proprietary option data |
| Table VI: Mkt, FF3, FF3 Mom, FF5, FF5 Mom portfolios (25 cells) | computed: 9 PASS, 16 FAIL. All Mkt cells and every N match |
| Table VI: HXZ, HXZ Mom (10 cells) | not replicable: no public 2015 copy of the data |
| Table VI: BAB (5 cells) | not covered, for the same reason |
| Table VII: Mkt, SMB, HML, Mom, RMW, CMA (30 cells) | computed: 16 PASS, 14 FAIL. Every N and almost every standard error and R2 match |
| Table VII: FX, ROE, IA (15 cells) | not replicable: the authors' data is not public |
| the extension to the latest data, `--extend` | built, labelled extension, not a replication; no pass or fail |
| all 404 cells | 286 computed: 145 PASS, 141 FAIL; 118 not replicable (104 data not public, 14 BAB) |

BAB is not covered: its data comes from AQR and from Frazzini and Pedersen, not from Kenneth French's
library, and ff-axi is a tool for the French datasets.

By default the command prints the summary, the counts per table, the first 10 cells that do not pass
and the number of cells per reason. With `--full`, all 404 published cells are printed, one row each.
A cell that is not computed has a null reproduced value and a reason.

To compare the paper with the results by eye, open
`replication/moreira-muir/REPORT.html` (or `REPORT.md`). It starts with one row per table and figure: how
many numbers match, how far the rest are, and for how many the cause is proven, likely or unknown. Then come
the figures, the extension, and what the authors' archived drafts show. Both are written by
`--report` from the cells the command prints: each paper table with published,
reproduced, diff and status, the input checksums, and the list "Open differences"
with a cause for every cell. That list starts with an overview:
one row per cause with its evidence, tables, number of cells, cells off by one unit of
the last printed digit, largest miss and what would settle it. The size of a miss is
information only: a miss of one unit is still FAIL. `--report-dir DIR` writes them
elsewhere (default `replication/moreira-muir` under the current directory). Stdout
has the summary, the paths and the SHA-256 of both files, and the exit code is the
same as without `--report`. The report always covers the whole paper, so it cannot
be combined with `--table` (exit 2). An unwritable directory is
`report_not_writable`, exit 4. Nothing is written when an input fails its checksum.

The report also has a section that compares the 42 French-factor cells of Table I Panel A with
[ballast](https://github.com/mal0ware/ballast), another public replication (MIT license). ballast is a
comparison and never a target, and the section changes no PASS or FAIL. ballast differs from the paper in
28 cells. Its conventions (a sum and not a per-day variance, HC0, and regression months only for `c`) are
run on the pinned 201509 files, which splits each gap into a convention part and a remaining part. By
one fixed rule the cause is the conventions in 3 cells, the conventions and the data release in 9, the
data release in 1, and unknown in 15. ballast's values are in
`replication/moreira-muir/ballast_table1.json` with its notice, so no clone is needed.
Its original result files are copied unchanged to `replication/moreira-muir/ballast/`, and a test checks the
one against the other. The report also reads the pinned 202406 files, for a cross-check.

### --figure N

Figures 1 to 6 on the pinned files, over the paper's months. The paper prints its figures as plots without
their data, so a plotted line is compared by eye only: `compare_by_eye` says what to look at on which
page. The numbers that the text prints about a figure (`figure_targets.csv`, 11 of them) are PASS or FAIL
without tolerance, like the table cells, and are counted apart from the 404 cells. The exit code is 5
when one of them fails.

| figure | content | state |
|---|---|---|
| 1 | sorts on the previous month's volatility | by eye the same |
| 2 | volatility by factor | by eye the same, without the currency carry series |
| 3 | cumulative returns, one-year returns, drawdowns | by eye the same; $4,344 and $21,497 against "about $4,000" and "around $20,000" |
| 4 | utility gain and leverage limits | same shape, lower level: 46, 31 and 36 percent against about 60, 45 and 50 |
| 5 | response to a variance shock | weight 44 percent down on impact against 50; needs Shiller's CAPE file (pinned) |
| 6 | results by rebalancing period | Fama-French + Momentum by eye the same; the others depend on the first month |
| 7 | simulated equilibrium models | not built; the command says what it would take |

`METHOD.md`, "Figures", has the choices the paper leaves open, and the proof that no scale of the timed weight
gives the 60 percent of Figure 4. `--series` prints the months of Figures 2 and 3 (the first 10 of more than 100, `--full` for all).
`replication/moreira-muir/check_figures.py` recomputes the Figure 4 numbers without this package.

### --vintage current

French rewrites the history of his files with every release. `--vintage current` shows what that
does to the paper's cells: every row has the published value, the pinned value with its
difference and status, the value from today's French files with its difference, and
`change`, the current less the pinned value. Convention and sample months are the same for both.

- It is a comparison. The pinned status alone decides PASS, FAIL and the exit code; the
  number of current values that equal the published ones is summarized separately.
- The current files are the ones `list` and `volmanage` use, from the same cache, so a cached copy may
  be older than the one online. `--refresh` downloads every input again, current and pinned.
- Every file of both vintages is listed with URL, vintage and SHA-256. A current file that cannot be
  downloaded or parsed is an error, exit 4; pinned values never replace it.
- It works with `--table`, not with `--report` (exit 2): the report is tied to the pinned files.

### --table I --vintages

`--vintages LIST` shows how far the Table I Panel A cells depend on the release of the French files.
The list is comma separated, with at least three different names:

| name | files | months | not available |
|---|---|---|---|
| `201509` | Wayback captures of November 2015 | full sample | |
| `201406` | captures of August and September 2014 | ends 2014-06, labelled `short` | five-factor files: no RMW, CMA |
| `201601` | captures of March 2016 | full sample | daily five-factor file: no RMW, CMA |
| `202406` | captures of August 2024, before French moved from CRSP's FIZ to its CIZ format in January 2025 | full sample | |
| `current` | today's files in the user cache | full sample | |

- `201509` is the pinned baseline. It comes first, is added when the list leaves it out, and alone decides
  `status` and the exit code: 5 while one of its cells fails or is not replicable, 0 otherwise.
- Every vintage has a value column and a `_vs_paper` column: `equal`, `differs`, or the reason why there
  is no value. `vintage_summary` counts them, and `samples` has the N and months of every factor.
- Method and sample months are those of `--table I`. Files of two releases are never mixed: when one is
  missing, the cells are null.
- BAB, FX, ROE and IA are not computed on any release.
- The URL, release and SHA-256 of every file is listed. A pinned file that fails its checksum is exit 4
  without rows.
- An unknown or repeated name, fewer than three names, a table other than I, or a combination
  with `--vintage`, `--report` or `--extend` is a usage error, exit 2, that lists the valid names.

What it shows today: no release gives all cells. `201509` gives 26 of the 42 French cells, `202406` 20 and
the current files 16. `201601` gives 20 of its 28, the same ones as `201509`. Of the 16 failing French cells, 5 equal the paper on
`202406` or on the current files (release 202610), and 11 on neither. So revisions are large enough to
matter, but this does not prove that they caused the misses. `METHOD.md` has the details.

### Notes on the tables

Table VI adds a risk parity factor (Asness, Frazzini and Pedersen 2012: weights
from the inverse volatility of the previous 36 monthly returns) to the Table II
regressions. Table VII divides every factor by the first principal component of the
realized variances. The component is built from Mkt, SMB, HML and Mom; the authors'
version also covers factors whose data is not public. An equal-weighted average of
the four variances, which the paper's footnote 15 mentions, would match 20 cells
instead of 16. It is reported but not used, because the table's note names the
component.

Three other choices depart from the paper's words or labels, because the printed
numbers fit them and not the text: the expected-variance forecast is an AR(3) on
log variance (the paper says AR(1)), the Table II subsamples break one year
before their labels, and the variance divides by the number of days less one.
`METHOD.md` has the scores.

Tables IV and V print the alphas of the realized-vol and expected-variance
strategies the other way round (3.85 and 3.30 against 3.30 and 3.85). Each
strategy is computed once and compared with both tables, so some of these cells
must fail. The output names this and gives a reason code for every failing cell,
which is `unexplained` where no cause is known. The largest open misses are the
Table II portfolios: the FF3 weights look as if the authors estimated them on
1986-2015 only, and the five-factor Sharpe ratios cannot be reached with the
archived files.

The Table I failures are small for most cells, but CMA is off by up to 0.45 (RMSE). A
possible cause is that the authors' mid-2015 French files are not archived. For five
cells (the HML alphas and RMSE, the Mom alphas) the measured French revision goes the
wrong way, so their cause is unknown.
`replication/moreira-muir/METHOD.md` has the evidence, its limits, and the ranked
search over 2,592 conventions (variance scale, calendar month or trailing 22 days,
monthly return source, robust standard error, sample end and so on). One convention
applies to all factors and tables.

Inputs are exact Wayback Machine captures (CRSP 201509) cached under `pinned/` in
the cache directory, apart from the current-vintage files. Their SHA-256 is
checked on every run; a mismatch is `checksum_mismatch`, exit 4, with no
fallback. `--refresh` downloads them again.

The scaling constant `c` is a full-sample constant, as in the paper, so it looks
ahead, and so do the portfolio weights of Tables II and VI, the autoregression
coefficients of Tables IV and V and the component loadings of Table VII; the output
labels all of them. Recession months in
Table III are the [NBER monthly chronology](https://www.nber.org/research/data/us-business-cycle-expansions-and-contractions). The command exits 0 only if every requested cell
passes, so it exits 5 today.

Maintainers: `replication/moreira-muir/search_conventions.py --check` reruns the
search, and `update_golden.py` there records the reproduced values that the tests
compare against. `update_claims.py` there writes `claims.json` after a change of
`targets.csv` or of the pinned files; a test fails when it is out of date.
`check_extension.py` there recomputes every number of `--extend` from the cached zip files with the
standard library only (no `ff_axi` import) and compares it with the printed table:
`python3 -I replication/moreira-muir/check_extension.py ~/.cache/ff-axi extend.txt`.

## replicate moreira-muir --extend

**Extension, not a replication.** The replication matches the paper in 145 of its 286 computable
cells: 145 match, 141 differ, 118 not replicable (104 because their data is not public, 14 because
they are BAB, which is not covered). So this is the same
method run on newer data, not a confirmation of the paper, and it has no pass or fail: it exits 0
unless data cannot be read. The command prints these three counts from the real replication run it
makes first, and a test checks the README against that run.

```
uv run ff-axi replicate moreira-muir --extend [--refresh]
```

It uses the construction of the Table I replication (`managed_t = c / RV_(t-1) * f_t`, HC1 standard
errors, alpha, its standard error and RMSE monthly x 12) on today's French files in the user cache
(`list` shows their release), for Mkt, SMB, HML, Mom, RMW and CMA, over two periods:

| period | months |
|---|---|
| `paper` | the paper's own months, from the first month to 2015-04, on the latest release, next to the published Table I Panel A value, the replication's value on the archived files and its status |
| `full` | one continuous period from the start of the paper's sample to the latest month: 1926-08 for Mkt, SMB and HML, 1927-01 for Mom, 1963-08 for RMW and CMA |

and two ways to set `c`:

| scaling | `c` | looks ahead |
|---|---|---|
| `full_sample_c` | every month of the period itself, as the paper does (`paper` and `full`) | yes |
| `expanding_c` | the months before month t, 36 needed (as `volmanage --method moreira-muir --c expanding`); `full` only | no |

`expanding_c` is a version a real investor could have run. Each row has the exact first and last
month, N, `c`, alpha with its standard error and t-statistic, beta and its standard error, R2, and the
Sharpe ratios of the original and the managed factor on the same months. The plain language findings
give, per factor, alpha, standard error, t, N and the Sharpe ratio of the original against the managed
factor over the full period, the same for the paper's months, and the change between the two. **The
full period contains all the months of the paper, so it is not an independent test of the paper, and
all results are before trading costs, except where a cost is named.** The output ends with the release and SHA-256 of every file:
the current ones that carry the numbers, and the pinned ones that set the paper's first months and
the replication counts.

The output also has Tables IV and V Panel A and Figure 4 for the market, over the same rows: the five
strategies with their trading costs, the t-statistic of alpha before and after 1, 10 and 14 bps, the
weights, and the utility gain by target weight. In the `expanding_c` rows c and the AR(3) of the expected
variance are estimated again each month from earlier months. `timing_findings` says in words whether the
alpha survives the three costs, and `timing_look_ahead` which numbers look ahead.

`--after-paper` adds the months after 2015-04 on their own (`after_paper`, with the extra scaling
`fixed_c_paper_end`, the paper's c held fixed, and the column `alpha_vs_paper_t`) and their findings;
the other rows do not change.

Wording follows the standard errors. An alpha is called positive or negative only when |t| >= 1.96;
otherwise it is "not distinguishable from zero", which is not the same as zero. A sample under 240
months is called short. With `full_sample_c` the managed and the original factor have the same
volatility in a period, so the alphas of the paper's months and of the full period are on one scale;
their difference is the change, a difference of point estimates and not a test, because the periods
share the paper's months. Sharpe ratios are point estimates and are not tested.

Left out, with a reason in the output: FX (the paper's daily exchange-rate series is not public),
ROE and IA (no source here), and BAB, which is not covered because its data is not from the
French library.

`--report` adds a section "Extension to the latest data (not a replication)" to REPORT.md and
REPORT.html, with the findings in plain language (written from the numbers, never typed in), a chart
of the growth of 1 in the original and the managed market factor over the full period with the end
of the paper's sample marked (HTML only; the numbers are in both), and all results. `--extend` does not combine with
`--table`, `--vintage`, `--report` or `--report-dir` (exit 2), and `--after-paper` needs `--extend`. The current files are not pinned, so a
later French release gives other numbers; the replication, `targets.csv`, the claims and their exit
codes are not affected.

## verify

Each of the 404 published cells is a claim in `replication/moreira-muir/claims.json`: value, decimals,
table, panel, page, definition, the paper's sample, the tolerance rule (exact at the printed decimals)
and the required vintage, which is the id, release and SHA-256 of every file that enters the cell.
What the paper does not print is null or said to be missing. The file is generated from `targets.csv`,
which stays the single source of truth; a claims file that disagrees with it is `claims_stale`, exit 4.

An id is `mm2017-<table>[-<panel>]-<column>-<statistic>`. Tables III, IV, VI and VII have no panel
part, a space becomes `_`, and a dot stays:

    mm2017-I-A-Mkt-alpha    mm2017-III-Mkt-beta0    mm2017-II-B_1926-1955-FF3_Mom-alpha_se
    mm2017-V-A-leverage_1.5-w_p50

`verify` runs the replication of the claim's table and reports its cell, so its result is the one of
`replicate`. The outcome sets the exit code:

| outcome | exit | meaning |
|---|---|---|
| `pass` | 0 | computed on the required files, equal at the printed decimals |
| `fail` | 5 | computed on the required files, not equal; `reason` and `detail` say what is known |
| `vintage differs` | 6 | computed on other files than the claim requires; neither confirms nor refutes it |
| `not replicable` | 5 | the data is not public, or for BAB not from the French library: null values, nothing is read, with either `--vintage` |

`vintage differs` is decided only by comparing the SHA-256 of the files used with the required ones, even
when the value happens to match. A claim that misses on the pinned files is always `fail`. An unknown id is `unknown_claim`, exit 3; no id, or an id together with `--list`, is exit 2; a
file that fails its checksum is exit 4, without an outcome. All files of the claim's table are checked,
also those that do not enter the cell.
