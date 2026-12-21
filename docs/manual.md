# Manual: data and analysis commands

The replication commands, `replicate` and `verify`, are in [replication.md](replication.md).

## Examples

```
uv sync
uv run ff-axi                      # no arguments: every command, its arguments, defaults and conventions; no download
uv run ff-axi summary ff5 --start 2020-01 --end 2025-12
uv run ff-axi summary ff3 --start 2008-10 --end 2008-10            # the values of one month
uv run ff-axi summary ff3 --start 1990-01 --end 2024-12 --by-year   # calendar-year returns
uv run ff-axi summary ff3-daily --start 2000-01 --end 2020-12
uv run ff-axi volmanage ff5 --factor Mkt-RF
uv run ff-axi volmanage ff3 --factor Mkt-RF --method moreira-muir
uv run ff-axi regress ff5 --y HML --x Mkt-RF,SMB,RMW,CMA --nw-lags 6
uv run ff-axi regress ff3 --y Mom --x Mkt-RF,SMB,HML              # Mom is in `mom`: merged by month
uv run ff-axi grs ff5 --test HML,RMW,CMA --factors Mkt-RF,SMB
uv run ff-axi voltarget ff3 --factor Mkt-RF --c expanding
uv run ff-axi oos ff3 --factor Mkt-RF
uv run ff-axi replicate moreira-muir --table I     # also II to VII
uv run ff-axi replicate moreira-muir --figure 4 --svg figure-4.svg   # also 1, 2, 3, 5 and 6
uv run ff-axi replicate moreira-muir --report      # REPORT.md and REPORT.html
uv run ff-axi replicate moreira-muir --extend      # extension, not a replication: whole period to today
uv run ff-axi replicate moreira-muir --vintage current   # next to today's French files
uv run ff-axi replicate moreira-muir --table I --vintages 201509,201406,201601,202406,current
uv run ff-axi verify mm2017-I-A-Mkt-alpha           # check one published number
uv run ff-axi verify --list                         # all 404 claims, no data needed
```

## Data

ff-axi downloads the zipped CSVs from Kenneth French's data library on demand
into a user cache (`$FF_AXI_CACHE_DIR`, else `$XDG_CACHE_HOME/ff-axi`, else
`~/.cache/ff-axi`). The data is copyright Eugene F. Fama and Kenneth R. French.
It is never committed to or shipped with this repository; the tests use small
synthetic fixtures in the same layout. `--refresh` re-downloads.

| id        | source file                       | factors                          |
|-----------|-----------------------------------|----------------------------------|
| `ff3`     | `F-F_Research_Data_Factors`       | Mkt-RF SMB HML RF                |
| `ff5`     | `F-F_Research_Data_5_Factors_2x3` | Mkt-RF SMB HML RMW CMA RF        |
| `mom`     | `F-F_Momentum_Factor`             | Mom                              |
| `europe5` | `Europe_5_Factors`                | Mkt-RF SMB HML RMW CMA RF        |
| `ff3-daily` | `F-F_Research_Data_Factors_daily`       | Mkt-RF SMB HML RF          |
| `ff5-daily` | `F-F_Research_Data_5_Factors_2x3_daily` | Mkt-RF SMB HML RMW CMA RF  |
| `mom-daily` | `F-F_Momentum_Factor_daily`             | Mom                        |

Only the monthly block of a monthly file is read (parsing stops before the annual block).
Every file has its own vintage; a monthly and a daily file can differ until `--refresh`.
`-99.99` and `-999` are missing. The vintage (for example `202609`) is the release of the file; it comes
from the file header and is printed on every output with the `source` of the data (CRSP for the US
files, Bloomberg for Europe). Returns are in percent.

Figure 5 of the replicated paper also needs the CAPE series of Robert J. Shiller (Yale), a pinned
archive copy of his `ie_data.xls`, downloaded on first use like the other pinned files.

## Commands

- `ff-axi list` - datasets with factors, date range, vintage, source and frequency.
  Daily datasets show full dates and the number of days.
- `ff-axi summary <dataset> [--start YYYY-MM] [--end YYYY-MM] [--series] [--by-year] [--full]` -
  annualized arithmetic mean (monthly mean x 12), volatility (sample standard deviation, n - 1,
  x sqrt 12), Sharpe (mean / vol), max drawdown of the compounded series (wealth starts at 1, so a
  loss from the first month counts), and pairwise correlations. Factors are already excess or
  long-short returns, so RF is never subtracted again; RF is listed but has no Sharpe and is left
  out of the correlations. Daily datasets use 252 trading days a year (mean x 252, vol x sqrt 252);
  `--start` and `--end` are months there too. The `conventions` line says all of this.
  - A window of one month prints that month's values, as in the file and not annualized, in place
    of statistics that one return cannot give.
  - `--series` adds the value of every month (day) of the window. More than 100 rows are cut to the
    first 10 with their count; `--full` prints all and implies `--series`.
  - `--by-year` adds the return of every calendar year in the window, compounded from its months
    (days), `prod(1 + r / 100) - 1`, with the number `n` of returns used. A year with fewer than 12
    months (the first or last of the window) is partial. `extremes` gives the best and worst
    complete year of each factor. It can differ from the annual line in French's file, which is not
    read.
- `ff-axi volmanage <dataset> --factor <F> [--method rolling|moreira-muir] [--series] [--full]` -
  raw versus volatility-managed factor, by one of two methods (see below).
- `ff-axi regress <dataset> --y F --x A,B,... [--nw-lags L]` - factor regression.
- `ff-axi rolling-beta <dataset> --y F --x A,B,... [--window N] [--series] [--full]` - alpha and betas
  over a trailing window.
- `ff-axi grs <dataset> --test A,B,... --factors X,Y,...` - are all alphas jointly zero.
- `ff-axi spanning <dataset> --test A,... --factors X,...` - do the factors span the frontier.
- `ff-axi voltarget <dataset> --factor F [--c full|expanding] [--max-leverage L]` -
  volatility-timing variants with turnover and trading costs.
- `ff-axi oos <dataset> --factor F [--initial-months N]` - real-time evaluation next to the
  in-sample result.
- `ff-axi replicate moreira-muir [--table T] [--refresh]` - published versus
  reproduced values, cell by cell (see [replication.md](replication.md)).
- `ff-axi replicate moreira-muir --vintage current [--table T] [--refresh]` - the same
  cells also on today's French files, side by side (see [replication.md](replication.md)).
- `ff-axi replicate moreira-muir --table I --vintages LIST [--refresh]` - Table I Panel A on
  three or more releases of the French files, side by side (see [replication.md](replication.md)).
- `ff-axi replicate moreira-muir --figure N [--svg FILE] [--series] [--full] [--refresh]` - one figure
  of the paper as numbers and as a drawing (see [replication.md](replication.md)).
- `ff-axi replicate moreira-muir --report [--report-dir DIR] [--refresh]` - the
  same cells as a side-by-side report (see [replication.md](replication.md)).
- `ff-axi replicate moreira-muir --extend [--after-paper] [--refresh]` - **extension, not a
  replication**: the same method on today's French files, from the start of the paper's sample to
  the latest month, with no pass or fail (see [replication.md](replication.md)).
- `ff-axi verify <claim-id> [--vintage pinned|current] [--refresh]` - check one published
  number of the paper (see [replication.md](replication.md)).
- `ff-axi verify --list [--table T] [--full]` - every claim with its id, value and required files.

`--start`, `--end` and `--refresh` work with all commands except `list`, `replicate` and `verify`,
which have only `--refresh`. `ff-axi <command> --help` shows every flag and 2 or 3 examples.
`ff-axi` with no arguments and `ff-axi --help` print the same text: every command with its
arguments, defaults and conventions, the datasets and their factors, and examples (about 3,400
characters). They read no file and download nothing; `ff-axi list` is the command that shows date
ranges and releases. `ff-axi --version` (also `-v`, `-V`) prints the version alone.

`replicate` and `verify` also take `--cache-dir DIR`: that call reads and stores its data files in DIR, in
place of `$FF_AXI_CACHE_DIR` or the default cache. The layout (pinned files under `DIR/pinned/`) and the
checksum checks are the same. A path that is not a directory is exit 2.
`tests/fixtures/corrupt-cache` is such a directory with a line of dummy text under every pinned file
name, to see the check at work: a command that computes cells stops with `checksum_mismatch`, exit 4. Do not
add `--refresh` there, which would download the real files into it.

    uv run ff-axi verify mm2017-I-A-Mkt-alpha --cache-dir tests/fixtures/corrupt-cache

`replicate moreira-muir --extend` runs the same method on the latest data. It is an extension, not a
replication, and has no pass or fail (see [replication.md](replication.md)).

## Short output, `--series`, `--full` and `--fields`

Lists are short by default, so that an agent does not pay for what it does not need. One rule holds
for every command:

- `--series` prints the value of every month (day, window) of a command that has one: `summary`,
  `volmanage`, `rolling-beta` and `replicate --figure 2` or `3`. A series of more than 100 rows is cut
  to its first 10, and a `series_shown` line gives the count.
- `--full` prints everything: every row of the series (it implies `--series`) and, on a listing, every
  field. It works on `list`, `summary`, `volmanage`, `rolling-beta`, `replicate` and `verify --list`.
- `--fields a,b` adds named fields to the default ones of a listing: `list`, `replicate` and
  `verify --list`. It cannot be combined with `--full`.
- A command that has no use for a flag (`regress`, `grs`, `spanning`, `voltarget`, `oos`) rejects it
  with exit 2, a message that says where the flag does work, and its valid flags.

| command | default | `--full` |
|---|---|---|
| `list` | id, factors, range, vintage | every field, with source, months and status |
| `summary`, `volmanage`, `rolling-beta`, `replicate --figure 2` or `3`, with `--series` | the first 10 rows of a series of more than 100 | every row |
| `replicate` | the summary, counts per table, the first 10 cells that do not pass, and how many cells have each reason | every cell with every field, the method and the input checksums |
| `replicate --vintage current` | the summary and the first 10 rows | every row |
| `verify --list` | counts per table and the first 10 claims | every claim with its id, value and required files |

## volmanage

| | `--method rolling` (default) | `--method moreira-muir` |
|---|---|---|
| variance | trailing months of monthly returns, not the paper's | daily returns of the previous calendar month, as in the paper |
| constant | `--scaling expanding` or `full` | `--c full` (default) or `expanding` |
| own options | `--window --scaling --max-leverage --min-months` | `--c` |
| datasets | all monthly ones | `ff3`, `ff5`, `mom`, or their daily ids |

`--factor`, `--start`, `--end`, `--series`, `--full` and `--refresh` work with both. An option of the
other method is a usage error (exit 2).

### --method moreira-muir

```
managed_t = c / RV_(t-1) * f_t      managed_t = alpha + beta * f_t + e_t
```

This is the construction of Moreira and Muir (2017), eqs. 1 to 3, on the current French files, with
the conventions of the Table I replication: `RV` is the sample variance of the daily returns of month
t-1, and the standard errors are heteroskedasticity-robust (HC1). It prints alpha, beta, both standard
errors, R2, RMSE, the appraisal ratio, both Sharpe ratios, N, the window, `c`, the c mode, and the
vintage and source of both files. Alpha, its standard error and the RMSE are monthly x 12.

- `--c full` is the paper's constant, from every return of the sample. It looks ahead and is
  labelled so. `--start` and `--end` set the sample, so they change `c`.
- `--c expanding` has no look-ahead. `c` of month t gives `f_s` and `f_s / RV_(s-1)` the same
  standard deviation over all months s before t, and needs 36 of them. Months before `--start` count as
  history; the window only chooses the months that are reported and regressed. The last `c` is printed,
  and `--series` prints it for every month.
- `--start 1926-07 --end 2015-04` gives the paper's market sample, but on today's revised data. Only
  `replicate` uses the archived files.

A test changes the monthly and daily returns of month t and shows that the expanding-c weight of month
t stays the same (`tests/test_paper_volmanage.py`).

### --method rolling

```
managed_t = w_t * raw_t        w_t = c_t / var_t
```

- `var_t` is the sample variance of the factor over the `--window` months
  (default 12) ending at month t-1, so month t never enters its own weight.
  A window with a missing month gives no weight.
- `c_t` makes the managed series match the raw series volatility.
  `--scaling expanding` (default) estimates it from months before t only, so
  there is no look-ahead anywhere. `--scaling full` uses every month (the
  common published convention); it looks ahead in `c` and is printed as such.
  `--min-months` (default 36) months of calibration are needed before the first
  managed month; raw and managed are compared on exactly the same months, in
  both modes.
- `--max-leverage L` caps `w_t` at L (default no cap). The output reports how
  many months the cap bound.
- Turnover is the mean absolute month-to-month change in `w_t`, annualized
  (x 12), in multiples of the factor's notional. It ignores weight drift from
  returns within the month.
- History before `--start` is still used for weights and `c_t`; `--start` and
  `--end` only choose the months that are reported.
- `--series` adds the monthly raw return, `c`, weight and managed return.
- The regression of the managed on the raw factor prints alpha (x 12) and beta with the
  heteroskedasticity-robust (HC1) standard error and `t`, which is the estimate over that error.

A test proves that changing month t's return cannot change the weight or the
scaling constant used in month t (`tests/test_volmanage.py`).

## Factor regressions and frontier tests

These four work on every dataset, monthly or daily. Alphas are annualized, x 12 or x 252. The factors
are excess or long-short returns, so RF is not subtracted and cannot be named as a factor. A missing
return inside the sample, dependent regressors and a sample that is too short are errors (exit 4).

The factors may come from different datasets, as in `regress ff3 --y Mom --x Mkt-RF,SMB,HML`, where
Mom is in the `mom` file. A factor that the dataset of the command lacks is taken from the one other
dataset of the same region and frequency that has it. If several have it (`regress mom --y Mom --x
Mkt-RF`: `ff3` and `ff5`) the command stops with `ambiguous_factor` (exit 2) and the valid forms.
`dataset:factor` always names the source, as in `--y mom:Mom --x ff3:Mkt-RF`, and it is the only way
to take a factor from another region (`europe5`) or to leave the dataset argument out. One command
needs one frequency (`mixed_frequency`, exit 2). The sample is the months (days) that every file has,
inside `--start` and `--end`; the output has an `inputs` table with the factors, release and range
of each file, and the `coverage` of the overlap. Files with no month in common are `no_overlap` (exit
4). The same name cannot come from two datasets in one command.

`regress` is OLS with an intercept. It prints each coefficient with two standard errors and
t-statistics, and R2, N, the residual volatility (annualized with sqrt 12 or sqrt 252) and the
appraisal ratio, alpha / residual volatility.

- White (1980): the HC1 form, as in the replication.
- Newey and West (1987): `S = G_0 + sum_l (1 - l / (L + 1)) (G_l + G_l')`. `--nw-lags` sets L. The
  default is the rule of thumb `floor(4 (N / 100)^(2/9))`, and the lag used is printed.
- Both variances are multiplied by N / (N - K - 1), so lag 0 gives the White numbers.

`rolling-beta` repeats the regression on each window of `--window` months or days (default 60 or
252) that ends at the month or day of its label. It prints the first, last, mean, lowest and highest
value of each coefficient, with the window end (`min_end`, `max_end`) of the lowest and of the
highest, the first one if two are equal; `--series` adds all windows (the first 10 of more than 100,
`--full` for all). The first window starts at `--start`.

`grs` is the test of Gibbons, Ross and Shanken (1989) that the alphas of N test assets on K factors are
all zero: `F = (T-N-K)/N x a'S^-1 a / (1 + m'W^-1 m)`, with S and W divided by T, against
F(N, T-N-K). It also prints every alpha with its White t-statistic.

`spanning` asks if the test assets improve the frontier of the benchmark factors when there is no
riskless asset:

- the joint test of Huberman and Kandel (1987): every alpha is zero and the betas of every test asset
  sum to one. One test asset has the exact form with df (2, T-K-1), two or more the Wilks form with df
  (2N, 2(T-K-N));
- the step-down tests of Kan and Zhou (2012): F1 for alpha = 0, and F2 for betas that sum to one given
  alpha = 0. F1 is about the tangency portfolio, F2 about the minimum-variance portfolio.

The test needs fully invested returns. RF is therefore added to every factor, and comes from the first
dataset in use that has it; if none has it (`mom` alone) the error is `no_risk_free`, exit 3. A rejection by F2 alone is usual for long-short factors: their
betas do not sum to one. The GRS and spanning p-values assume normal, independent residuals.

Sources: White (1980), Econometrica 48(4) 817-838; Newey and West (1987), Econometrica 55(3)
703-708; Gibbons, Ross and Shanken (1989), Econometrica 57(5) 1121-1152; Huberman and Kandel (1987),
J. Finance 42(4) 873-888; Kan and Zhou (2012), Review of Asset Pricing Studies 2(1) 139-176.

## Volatility timing beyond the paper

Both commands need daily data (`ff3`, `ff5`, `mom`), use today's French files and the conventions of
`volmanage --method moreira-muir`.

### voltarget

One row per way to set the weight, in the style of the paper's Tables IV and V:

| variant | weight of month t |
|---|---|
| `realized_variance` | `c / RV_(t-1)`, the same as `volmanage` |
| `realized_vol` | `c / sqrt(RV_(t-1))` |
| `expected_variance` | `c / exp(a + b log RV_(t-1))`, an AR(1) of log RV |
| `no_leverage`, `leverage_1.5` | the first one, capped at 1 and 1.5; `--max-leverage L` adds a cap |

Each row has alpha on the raw factor with its standard error, Sharpe and appraisal ratio, the mean
absolute weight change, alpha after costs of 1, 10 and 14 basis points, and the cost at which alpha
is zero. Drift of the position within the month is ignored.

- `--c full` (default) estimates c and the AR(1) on the whole sample, so it looks ahead.
- `--c expanding` estimates both again for every month from the months before it.
- A cap is applied after c is set. c does not change, so a capped strategy has less risk.
- The replication of Tables IV and V uses an AR(3), because it fits the printed numbers.

Scaling by volatility rather than variance follows Barroso and Santa-Clara (2015), J. Financial
Economics 116(1) 111-120, who manage momentum; their forecast uses six months of daily returns, not one.

### oos

Could an investor have earned the in-sample alpha? Cederburg, O'Doherty, Wang and Yan (2020) and Liu,
Tang and Zhou (2019) doubt it, because the paper's c and the weight of the managed factor in a portfolio
are known only in hindsight. `oos` is in the spirit of those papers and does not replicate them.

After `--initial-months` (default 120), for every month t, c and the means and covariance of the raw
and the managed factor are estimated on the months before t. The investor holds
`Sigma^-1 mu / 5` (risk aversion 5), and the total position in the factor is limited to -5..5.
`real_time` compares, over the same months, this combination, the same investor with the raw factor
only, the raw factor, and the managed factor with the expanding c. It shows the Sharpe ratio and the
certainty-equivalent return, `12 (mean - 5/2 variance)`. `in_sample` has the full-c alpha and Sharpe
ratios, labelled as looking ahead. Costs are not deducted. `--start` is the first month of the history.

Tests change the returns of month t and of all later months and show that the real-time weights up
to month t stay the same, for both commands (`tests/test_realtime.py`).

Sources: Cederburg, O'Doherty, Wang and Yan (2020), J. Financial Economics 138(1) 95-117,
doi:10.1016/j.jfineco.2020.04.015; Liu, Tang and Zhou (2019), J. Portfolio Management 46(1) 38-51.

## Output and errors

- Compact TOON on stdout: `key: value`, tables as `name[N]{cols}:` plus rows.
- `vintage` and `source` are on every result; `ff-axi list` has a vintage column. A result that uses
  files of different releases prints them joined by `/`, with a note.
- Every result has one `conventions` line: what the numbers are in and how they are computed. It
  names the annualization (x 12 and sqrt 12, or x 252 and sqrt 252 for daily files), the sample
  standard deviation (n - 1), where the drawdown starts (wealth 1), the standard errors (White HC1
  or Newey-West) and the degrees of freedom, so that a number need not be recomputed to be trusted.
- A list of more than 100 rows is cut to its first 10, with the total count and the flag that shows
  all of it.
- A failed download says whether the server answered with an HTTP status or could not be reached.
- Empty results are explicit (`status: empty` plus a message and an empty
  `name[0]` table), not a silent blank.
- Errors are structured on stdout (`error`, `code`, `exit`, optional `valid`
  and `help`) with exit codes: `1` internal, `2` usage (unknown or abbreviated
  flags, bad values, `ambiguous_factor`, `mixed_frequency`; the error for an unknown flag lists the valid
  ones), `3` not found (dataset, factor, claim id,
  `no_daily_data` for a dataset without a daily file, `no_risk_free` for one without RF), `4` data
  (`insufficient_data`, `missing_data`, `collinear`, `no_overlap`), network
  or checksum, or report files that cannot be written, `5` replication ran but a requested cell failed, is not replicable
  or is not implemented,
  `6` a claim was checked on other files than it requires (`vintage differs`).
- Results end with `help[N]` next-step commands.
