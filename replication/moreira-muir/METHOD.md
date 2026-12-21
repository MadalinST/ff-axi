# Method: Tables I to VII of Moreira and Muir (2017)

Reference: Moreira and Muir (2017), "Volatility-Managed Portfolios", Journal of Finance 72(4)
1611-1644, doi:10.1111/jofi.12513. The published values are in `targets.csv`. Nothing else is used
as a target. This file covers Table I for Mkt, SMB, HML, Mom, RMW and CMA (54 of 90 cells), Table II
for the five portfolios of French factors (66 of 90), Table III for Mkt, HML, Mom, RMW and CMA (30 of
48), Table IV (all 35), Table V without its option columns (46 of 56), Table VI for the five portfolios
of French factors (25 of 40) and Table VII for the six French factors (30 of 45). BAB is not covered:
its data comes from AQR and from Frazzini and Pedersen, not from Kenneth French's library, and ff-axi
is a tool for the French datasets.

Rerun:

```
uv run ff-axi replicate moreira-muir --table I      # or II to VII
uv run python replication/moreira-muir/search_conventions.py --check   # about 3 minutes; pytest runs it too
uv run ff-axi replicate moreira-muir --report       # writes REPORT.md and REPORT.html
uv run ff-axi replicate moreira-muir --vintage current   # also on today's French files
uv run ff-axi replicate moreira-muir --table I --vintages 201509,201406,201601,202406,current
uv run ff-axi replicate moreira-muir --figure 4 --svg figure-4.svg   # figures 1 to 6
```

## Result

| table | computed | PASS | FAIL | not computed |
|---|---|---|---|---|
| I | 54 | 31 | 23 | 36 |
| II | 66 | 23 | 43 | 24 |
| III | 30 | 24 | 6 | 18 |
| IV | 35 | 7 | 28 | 0 |
| V | 46 | 35 | 11 | 10 |
| VI | 25 | 9 | 16 | 15 |
| VII | 30 | 16 | 14 | 15 |

This is not a full replication of any of the seven tables.

## Today's French files next to the pinned ones

`--vintage current` computes the same cells a second time from the current French daily and monthly
files. It is a comparison, not a second acceptance gate: the pinned values alone decide PASS, FAIL and
the exit code.

- The convention is the one chosen on the pinned files. Nothing is tuned to the current files.
- The samples are the paper's. Each current file is cut to the months from the first month of its pinned
  counterpart to 2015-04 before anything is estimated, so later months cannot enter `c`, the
  portfolio weights, the autoregression or the component. A current file that starts later or
  has a gap is an error.
- The output lists URL, vintage and SHA-256 of every file of both vintages. Current files are not
  pinned, so these numbers change when French updates the library. They are not recorded
  here, except the dated counts in "Table I on several French releases".
- A current file that cannot be downloaded or read is an error (exit 4). Pinned values never stand in
  for it.

## Extension to the latest data: an extension, not a replication

`uv run ff-axi replicate moreira-muir --extend` runs the Table I construction on today's French files,
for Mkt, SMB, HML, Mom, RMW and CMA. It is not a replication and has no pass or fail: the replication
it builds on matches the paper in 145 of 286 computable cells, with 141 that differ, 104 that need
non-public data and 14 (BAB) that are not covered, and the command prints those counts from the real run.

- The convention is the chosen one, unchanged. Nothing is tuned to the later months.
- The paper's first months are those of the pinned files (`clip_to`), so N is 1,065 for Mkt, SMB and
  HML, 1,060 for Mom and 621 for RMW and CMA on the current release as well. The `paper` rows end in
  2015-04 and cannot see later months: a test changes every later return and finds them equal.
- `full` is one continuous period from the start of the paper's sample (1926-08 for Mkt, SMB and HML,
  1927-01 for Mom, 1963-08 for RMW and CMA) to the latest month. It contains every month of the
  paper, so it is not an independent test of it, and it is before trading costs. The `paper` rows are
  the paper's months alone, so the change from them to `full` is the effect of adding the later
  months to the same months.
- Two constants. `full_sample_c` is the paper's, from the period's own months (for `paper` the paper's
  months, for `full` the whole period), and looks ahead. `expanding_c` is the c of
  `volmanage --method moreira-muir --c expanding`: months before t only, 36 needed, so its rows start
  36 months after the others. It uses nothing from month t or later, and a test proves it by
  replacing every return from month t on.
- With `full_sample_c` the managed and the original factor have the same volatility in a period, so
  the alphas of `paper` and `full` are on one scale and their difference is the change. It is a
  difference of point estimates, not a test: the two periods share the paper's months.
- Words: |t| >= 1.96 is "distinguishable from zero"; anything else is "not distinguishable", which is
  not "zero". Under 240 months is "short". There is no word for a Sharpe difference, since the tool
  does not test it.
- `--after-paper` (a separate option, not in the default output) also computes `after_paper`, 2015-05
  to the latest month on its own (the prior month's variance of 2015-05 is April's, so no month is
  lost), with `fixed_c_paper_end` (the `paper` row's c held for every later month, which uses
  nothing later) and `alpha_vs_paper_t`, the test of the after-paper alpha against the paper's with
  the two samples treated as independent, on the `full_sample_c` rows. The default rows do not change.
- BAB stays out, because it is not covered. FX, ROE and IA have no source here.
- `replication/moreira-muir/check_extension.py` recomputes every printed value from the cached zip
  files with the standard library only, and a test runs it on the real files. It checks the results
  table, the paper-period table and every number in the plain language findings.

On release 202610 (months to 2026-10), over the full period the market alpha is 4.46 a year (s.e.
1.45, N 1203), against 4.84 (s.e. 1.55, N 1065) in the paper's months; the Sharpe ratio of the
managed market is 0.52 against 0.45 for the original. The alpha is distinguishable from zero for Mkt,
Mom and RMW and not for SMB, HML and CMA, as in the paper's months. Dated: French revises its files.

`--extend` also has Tables IV and V Panel A and Figure 4 for the same three rows (paper's months and
full period with the paper's constant, full period with constants from earlier months). In the last one
c and the AR(3) of every strategy are estimated again each month from at least 36 earlier months; a test
replaces the return of month t and everything after it and finds the same weights. Alpha after costs is
the arithmetic of Table IV; its t-statistic comes from the regression of the returns after costs.
`check_figures.py` recomputes the Figure 4 numbers of both periods from the zip files with the standard
library only, and a test runs it.

On release 202610, the baseline strategy with c from earlier months (1929-08 to 2026-10) has an alpha of
4.49 a year (t 2.28), 4.40 (t 2.23) after 1 bps, 3.52 (t 1.79) after 10 bps and 3.13 (t 1.59) after 14 bps. So
it stays positive at the paper's three costs, but is distinguishable from zero at 1 bps only. With
the paper's constant, which looks ahead, it is so at all three (t 2.25 at 14 bps). The realized-vol
strategy and the two capped ones keep |t| above 1.96 at 14 bps in both versions.

# The authors' earlier versions

Read on 2026-12-12 to explain misses, never as a target. No value and no status changed because of them.
`src/ff_axi/evidence.py` holds the citations with the SHA-256 of each file; the files are not in the
repository.

| version | found at |
|---|---|
| draft 2015-11-23 | Wayback 20160509145933, `faculty.som.yale.edu/tylermuir/documents/VolatilityPaper237.pdf` |
| slides 2016-02-04 | Wayback 20160607070241, `faculty.som.yale.edu/alanmoreira/Papers/SlidesVol.pdf` |
| draft 2016-04-06 | Wayback 20160607070246, `faculty.som.yale.edu/alanmoreira/Papers/Vol.pdf` |
| NBER w22208, April 2016 | nber.org |

What they settle:

- **Three lags.** Both drafts scale by an expected variance from "3 lags of realized log variance"
  (2015, p. 9; 2016, p. 55). The market column of that table (2015, Table 8, p. 56; 2016, Table 10, p. 68) is
  the expected-variance row of Table V, and the AR(3) gives all seven of its numbers:

  | statistic | draft | AR(3) | AR(1) |
  |---|---|---|---|
  | beta (s.e.) | 0.73 (0.06) | 0.73 (0.06) | 0.74 (0.06) |
  | alpha (s.e.) | 3.85 (1.36) | 3.85 (1.36) | 4.21 (1.30) |
  | N | 1,063 | 1,063 | 1,065 |
  | R2 | 0.53 | 0.53 | 0.55 |
  | RMSE | 44.33 | 44.33 | 43.54 |

- **Tables IV and V print these two alphas in opposite order.** The authors' 2015 draft agrees with
  Table V: the same table gives expected variance 3.85. The order in Table IV is in print since that
  draft (Table 4, p. 41).
- **Realized variance.** The authors call it the variance of the past daily returns in the month (2015,
  p. 8; 2016, p. 6), which supports the divisor used here against the sum of eq. 2.
- **Age of the data.** Table I Panel A (without BAB), Table III and the first three rows of Table IV are
  the same in the draft of 2015-11-23, so the authors' files are older than that day. Table II (without the
  Original Sharpe row) is the same in the slides of 2016-02-04. The capped rows of Table IV, Table V Panel A
  and Table VII appear first in the NBER version.

What they leave open:

- **FF3 and FF3 Mom weights.** Every version describes full-sample weights, and none names other
  months. c makes the managed and the unmanaged portfolio equally volatile, so a printed RMSE and R2 fix
  that volatility: `RMSE / sqrt(12 (1 - R2))`. For FF3 it is 11.24 to 11.31 percent a year, and the full-sample
  weights give 10.36; for FF3 Mom 6.73 to 6.78 against 6.55. So the printed columns do not come from these
  weights on these files. Weights from 1986 give 11.23 for FF3, just outside the range, and 7.60 for FF3 Mom.
  The 2015 draft has an MVE portfolio of the four FF3 Mom factors with RMSE 25.34 and R2 0.33 (p. 38), so
  the authors changed its weights before the slides, without saying how.

Printed numbers that do not agree with each other, over their whole rounding ranges:

- Table IV prints a mean return of 9.47 for the baseline. With alpha 4.86 and beta 0.61 the market mean is
  then 7.48 to 7.64, and over the volatility from RMSE and R2 the market Sharpe ratio 0.40 to 0.41. Table II
  prints 0.42.
- Table V prints a Sharpe ratio of 0.52 and an appraisal ratio of 0.34 for the baseline, Table II 0.51 and
  0.33 for the same strategy.
- Table I, currency carry (not computed): R2 0.33 and RMSE 25.34 are those of the MVE column that stood
  before it in the 2015 draft, where carry has 0.51 and 21.78. Table III still prints 0.51.

# Figures

`--figure N` gives the numbers behind Figures 1 to 6. The paper prints plots without data, so a plotted line
is compared by eye only. The eleven numbers that the text prints about the figures are in `figure_targets.csv`
with their pages and compared like table cells, without tolerance. Most are round numbers ("about",
"around"); `same_round_number` says whether the value rounds to the printed number at that coarseness
and decides nothing.

| figure | method | what the paper leaves open, and the choice |
|---|---|---|
| 1 | months in fifths by RV_(t-1) | months 1 to N sorted once over the whole sample |
| 2 | sqrt(252 x variance of daily returns) | the annualization is not printed. Carry is missing: no public data |
| 3 | growth of 1 in the Table I series | nominal returns (p. 1618), so the bill rate is added; the one-year returns are taken as excess returns |
| 4 | U = E[w R] - gamma / 2 var(w R) | the scale of sigma_t^2, see below |
| 5 | VAR with two lags, Cholesky with variance first, 1,000 residual draws | the text says one lag (p. 1631), the note two (p. 1632): the note is used, one lag is shown beside it |
| 6 | eq. 6 with non-overlapping blocks | the first month of the first block: the sample start of Tables I and II, with 1927-01 beside it |
| 7 | not built | four simulated equilibrium models, see `--figure 7` |

CAPE for Figure 5 is Robert Shiller's `ie_data.xls`, Wayback capture 20150531062120, pinned by SHA-256.

## Figure 4

Buy and hold has w = mu / (gamma sigma^2), timing w_t = mu / (gamma sigma_t^2). Two readings of sigma_t^2:

- `equal_volatility` (compared with the text): w_t = w c / RV_(t-1), with the c of eq. 1. Footnote 13 (p. 1627)
  says that the investor holds only the volatility-managed portfolio.
- `raw_variance`: sigma_t^2 is 22 times the daily variance, the note's formula taken literally.

| quantity | paper | equal_volatility | raw_variance |
|---|---|---|---|
| gain without a limit | about 60 | 46.3 | -259.2 |
| limit 1.5, target 100 percent | about 45 | 31.0 | 37.4 |
| limit 1, target 60 percent | about 50 | 35.6 | 40.0 |
| risk aversion at a target of 100 percent | 2.2 | 2.23 | 2.23 |
| (SR_new^2 - SR_old^2) / SR_old^2, p. 1621 | 65 | 61.5 | 61.5 |

The choice between the readings gains and loses no match. Proven: no scale of the timed weight gives 60. The
best one gives the squared ratio of the two Sharpe ratios less one, 51.7 percent here, and at most 54.0
from the 0.42 and 0.51 that Table II prints. The 65 percent is (0.34 / 0.42)^2, from rounded ratios. The lines
have the shape of the paper's. What the authors computed for the level is unknown.

# Table I

31 of the 54 French-factor cells equal the published value at the printed decimals; 23 do not and are
printed as FAIL. All six sample sizes match. All nine Mkt cells match.

## What the paper states

- Managed factor: `c / RV_(t-1) * f_t` (eq. 1, p. 1616).
- Variance proxy: the previous month's realized variance of daily returns around their mean
  (eq. 2, p. 1616).
- `c` gives the managed factor the buy-and-hold factor's unconditional standard deviation
  (p. 1616), and is computed on the full sample (footnote 6, p. 1616). It therefore looks ahead in
  the level of exposure, and the CLI says so.
- Regression of the managed factor on the original factor (eq. 3, p. 1617), standard errors that
  adjust for heteroskedasticity, and returns multiplied by 12 (Table I note, p. 1619). So alpha, its
  standard error and the RMSE are monthly numbers times 12. RMSE is not scaled by sqrt(12)
  (footnote 11, p. 1620, is consistent with this).
- Panel B adds the Fama-French three factors as controls (Table I note, p. 1619). For Mkt, SMB and
  HML this adds the two others. Controls always come from the three-factor file.
- Monthly and daily data are both from Kenneth French's website (p. 1615).

## What the paper leaves open, and the choice

One convention is chosen on the six French factors. No cell or factor has its own setting.

| Question | Choice | Evidence |
|---|---|---|
| Scale of RV | sample variance of the month's daily returns (divide by days - 1) | Eq. 2 is written as a sum over 22 days. Read as a sum of squared deviations it scores at best 14 or 15 of 54. The number of trading days varies by month, so a sum and a per-day variance differ. The per-day variance scores 31. This departs from the literal equation and is inferred from the numbers. |
| Monthly return | French monthly file | Sums or compounded daily returns match at most 14 cells. P. 1615 says both monthly and daily files are used. |
| End month | 2015-04 | The printed N (1,065, 1,060 and 621; p. 1619) match only this end month, given that the first month needs a prior month of daily data: 1926-08, 1927-01 (first month of the monthly Mom file) and 1963-08. |
| Standard errors | HC1, variance times n / (n - k) | 31 against 28 for HC0. |
| RMSE degrees of freedom | n - k | 31 against 30 for n. |
| Months behind the standard deviation of `f` in `c` | every month up to 2015-04, including the first month, which has no prior RV | 31 against 30 for the regression months only. It moves all levels by under 0.1 percent. |
| Vintage | Wayback captures of November 2015, CRSP 201509 | 31 with a smaller total miss than the March 2016 captures (CRSP 201601). For the five-factor daily file only the 201509 capture exists, so the 201601 set is mixed. |

The last four choices rest on one to three cells and on a small total miss. They are the best
joint fit, not proof of what the authors ran.

## Trailing 22-trading-day window: tested and rejected

Eq. 2 (p. 1616) is written over 22 days, so RV could mean the last 22 daily returns ending on the last
trading day of month t-1 instead of the calendar month. The search scores this with divisor 21,
divisor 22 and the literal sum of eq. 2. The three give the same result, as they must: with a fixed 22
days they differ only by a constant factor, which `c` absorbs. The best score is 25 of 54 with a total
miss of 260, against 31 and 124 for the calendar month. The window does not explain the failures. The
convention and every Table I value are unchanged, and the search on Table I stops here.

## Open differences

These 23 cells fail under the chosen convention, and none of the 2,592 conventions matches all cells.
Differences are reproduced minus published, at the printed decimals.

| factor | panel | statistic | published | reproduced | diff | cause |
|---|---|---|---|---|---|---|
| SMB | A | beta | 0.62 | 0.61 | -0.01 | French revisions: possible |
| SMB | A | alpha | -0.58 | -0.50 | +0.08 | French revisions: possible |
| SMB | A | R2 | 0.38 | 0.37 | -0.01 | French revisions: possible |
| SMB | A | RMSE | 30.44 | 30.64 | +0.20 | French revisions: possible, but the measured one is too small |
| SMB | B | alpha | -0.33 | -0.27 | +0.06 | French revisions: possible |
| SMB | B | alpha_se | 0.89 | 0.90 | +0.01 | French revisions: possible, but the measured one is too small |
| HML | A | alpha | 1.97 | 1.92 | -0.05 | unknown: the measured revision goes the other way |
| HML | A | RMSE | 34.92 | 34.91 | -0.01 | unknown: the measured revision goes the other way |
| HML | B | alpha | 2.66 | 2.60 | -0.06 | unknown: the measured revision goes the other way |
| Mom | A | alpha | 12.51 | 12.54 | +0.03 | unknown: the measured revision goes the other way |
| Mom | A | RMSE | 50.37 | 50.36 | -0.01 | French revisions: possible |
| Mom | B | alpha | 10.52 | 10.55 | +0.03 | unknown: the measured revision goes the other way |
| RMW | A | alpha | 2.44 | 2.40 | -0.04 | French revisions: inferred |
| RMW | A | alpha_se | 0.83 | 0.82 | -0.01 | French revisions: inferred |
| RMW | A | RMSE | 20.16 | 20.12 | -0.04 | French revisions: inferred |
| RMW | B | alpha | 3.18 | 3.15 | -0.03 | French revisions: inferred |
| CMA | A | beta | 0.68 | 0.67 | -0.01 | French revisions: inferred |
| CMA | A | alpha | 0.38 | 0.40 | +0.02 | French revisions: inferred |
| CMA | A | alpha_se | 0.67 | 0.69 | +0.02 | French revisions: inferred |
| CMA | A | R2 | 0.46 | 0.45 | -0.01 | French revisions: inferred |
| CMA | A | RMSE | 17.55 | 18.00 | +0.45 | French revisions: inferred |
| CMA | B | alpha | -0.01 | 0.02 | +0.03 | French revisions: inferred |
| CMA | B | alpha_se | 0.68 | 0.70 | +0.02 | French revisions: inferred |

These are documented differences. The French files that the authors used in mid-2015 would settle
them, and they are not archived.

## Why these cells still fail

All 54 cells would need the files the authors downloaded, probably in mid-2015 since the sample ends
in 2015-04. The Wayback Machine has no working capture of the needed files between September 2014
and November 2015 (index queried 2026-12-12). French recomputes history at every release.

- SMB, HML, Mom: the search results below hold the method and sample fixed and swap only the vintage,
  from CRSP 201509 back to CRSP 201406. A second table there sets the signed change that each cell
  needs against that measured change. The CLI takes its reason codes from this comparison:
  - `revision_sized`, 5 cells (SMB beta, alpha and R2 in Panel A, SMB alpha in Panel B, Mom RMSE): the older
    files move the cell toward the printed value and by at least the gap. This supports French
    revisions as the cause; it does not prove it.
  - `vintage_drift`, 2 cells (SMB RMSE, SMB alpha s.e. in Panel B): the sign is right, but the measured change
    is smaller than the gap.
  - `revision_opposite`, 5 cells (HML alpha in both panels, HML RMSE, Mom alpha in both panels): the older files
    move the cell away from the printed value. The size of a revision fits and the direction does not, so
    the cause of these five cells is unknown.
- RMW, CMA: the same cause is inferred, not measured, because no earlier daily five-factor file
  is archived. CMA has the largest miss in the table (RMSE 18.00 against 17.55).
- Mkt needs no explanation: all nine cells match. It depends least on accounting data and
  breakpoints, though its values also move between vintages.

## Table I on several French releases

`--table I --vintages` computes Panel A on several releases of the French files. The convention is the one
chosen above on 201509 and stays fixed, and newer files are cut to the paper's months, as for `--vintage
current`. The baseline 201509 alone decides PASS, FAIL and the exit code. This is a diagnosis of the FAIL
cells, not a second search: no release is selected by its score.

Files of the added release, CRSP 202406 in all six headers. French writes on his data page (read
2026-12-12) that the legacy FIZ files ended with the December 2024 release and that he uses the CIZ format
from the January 2025 release on, so these files are from before the change. SHA-256 values are in
`src/ff_axi/pinned.py` and in the output.

| file (`https://web.archive.org/web/<timestamp>id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/`) | timestamp |
|---|---|
| `F-F_Research_Data_Factors_daily_CSV.zip` | 20240810214423 |
| `F-F_Research_Data_Factors_CSV.zip` | 20240810214237 |
| `F-F_Momentum_Factor_daily_CSV.zip` | 20240810214407 |
| `F-F_Momentum_Factor_CSV.zip` | 20240810214437 |
| `F-F_Research_Data_5_Factors_2x3_daily_CSV.zip` | 20240810214241 |
| `F-F_Research_Data_5_Factors_2x3_CSV.zip` | 20240810214405 |

Missing files give null cells, never files of another release: the Wayback index (queried 2026-12-12) has no
five-factor capture at all before November 2015 and no daily one for 201601, so RMW and CMA have no value on
201406 and 201601. The 201406 files end in 2014-06. That column is labelled short: N is 1,055 (Mom 1,050),
and it mixes revisions with ten missing months. The comparison on equal months is in the search results.

Observed on 2026-12-12, French factors only (42 cells; `current` was release 202610 and will change):

| release | computed | equal to the paper | changed from 201509 | gained | lost | sample |
|---|---|---|---|---|---|---|
| 201509 | 42 | 26 | - | - | - | full |
| 201406 | 28 | 13 | 17 | 2 | 9 | short, to 2014-06 |
| 201601 | 28 | 20 | 2 | 0 | 0 | full |
| 202406 | 42 | 20 | 25 | 4 | 10 | full |
| current | 42 | 16 | 27 | 3 | 13 | full |

Gained cells equal the paper on that release and not on 201509; lost cells the other way round.

What this shows:

- Revisions alone, with method and sample held fixed, change more than half of the cells at the printed decimals
  between 2015 and 2024 or today. The current files also carry the change to the CIZ format. A replication on today's files cannot be expected to match.
- The releases near the paper's time fit best, and the later ones lose more cells than they gain.
- Some misses are no larger than a later revision of the same cell. The CMA RMSE is 0.45 too high
  and falls by 0.52 on 202406; the RMW RMSE is 0.04 too low and rises by 1.68.
- Five of the 16 failing cells equal the paper on 202406 or current: SMB beta, R2 and RMSE, CMA beta and
  alpha s.e.

What it does not show:

- That revisions caused the 16 misses. The other 11 equal the paper on no full-sample release, among them every
  failing alpha and both failing HML cells, which move further away on the later releases.
- That the five are explained. With many cells and several releases, some agree by chance, and no single release
  gives all five.
- What the authors' files held. Their mid-2015 release is not archived, and its neighbours bound nothing:
  a value may change and change back. The reason codes of the FAIL cells are therefore unchanged.

## Comparison with ballast

`--report` compares the 42 French-factor cells of Table I Panel A with ballast
(https://github.com/mal0ware/ballast, commit 96fa404758460215405888c1b7bd2ff59ec4c7fd, MIT license). ballast is
a comparison and never a target. It was not used to choose anything here, and no PASS or FAIL depends on it.

- Values: `ballast_table1.json` holds ballast's numbers (six decimals, as in its `results/` files), its flags
  of differing cells, the SHA-256 of the source files, its data vintage and its copyright notice. The paper
  values in the report come from `targets.csv`; the report says whether ballast copied the same ones.
  `ballast/` holds unchanged copies of the three source files, and `tests/test_ballast.py` compares every value and flag.
- Conventions, read from its `src/ballast/managed.py`, `src/ballast/regress.py` and `PAPER.md`: RV is the calendar-month sum of
  squared deviations, the standard errors are HC0, and the standard deviation of `f` in `c` uses the
  regression months only. Months, N, monthly returns and the RMSE divisor are the same as here.
- Measurement: these conventions (`rv=sum_demeaned, c_sample=regression, se=HC0`, all options of the search
  above) are run on the pinned 201509 files. Convention part: that value less ours. Remaining part: ballast less that value.
- Cause, on the values at the printed decimals, for a cell where ballast differs from the paper:

| that value on 201509 | ours on 201509 | cause | cells |
|---|---|---|---|
| equals the paper | any | data release | 1 |
| differs | equals the paper | conventions | 3 |
| differs, and ballast prints another value again | equals the paper | conventions and data release | 9 |
| differs | differs | unknown | 15 |

What it shows: ours equals the paper and ballast does not in 13 cells, and the other way round in one (CMA
alpha s.e.). The remaining part is not the same thing as a data revision: it also holds any code
difference that was missed. Two checks speak against such a difference. ballast's own `build_managed`
and `spanning_regression`, run once on the pinned 201509 and 202406 files (2026-12-12), gave all 84 values of our
rerun to within 1e-13. And on 202406 the same conventions come much closer to ballast than on 201509: the
summed gap falls from 444 to 126 units of the last printed digit. ballast's 202609 files are not pinned, so that
release was not rerun and the data release is inferred as the cause, not proven.

`golden_table_I_ballast.json` records the rerun on both releases with the input SHA-256.

## Not computed in Table I

- FX: the authors' volatility uses daily exchange-rate changes of the carry portfolios, with data
  from Adrien Verdelhan (p. 1616). No public daily series is known.
- ROE, IA: no public 2015 copy of the Hou-Xue-Zhang factors was found.

# BAB: not covered (Tables I and VI)

BAB is not covered: its data comes from AQR and from Frazzini and Pedersen, not from Kenneth French's
library, and ff-axi is a tool for the French datasets. Its 14 published cells (9 in Table I, 5 in Table
VI) stay listed with status NOT_REPLICABLE and reason `bab_not_from_french_library`, and nothing is
computed for them.

# Table II: MVE portfolios (p. 1622)

Computed for Mkt, FF3, FF3 Mom, FF5 and FF5 Mom with the Table I convention unchanged. All 14 Mkt cells
and all five N match. 43 of the other cells fail.

## Construction

- `b = Sigma^-1 mu` of the monthly factor returns gives "the static weights that produce the maximum
  in-sample Sharpe ratio" (p. 1621). They are scaled to sum to one and applied to the monthly and the
  daily factor returns.
- The portfolio is managed with its own previous-month variance of daily returns (eq. 5, p. 1621) and
  regressed on the unmanaged portfolio. Sharpe and appraisal ratios are as in Table V.
- The five-factor portfolios take all five factors, SMB included, from the five-factor file.
- `b` and `c` are full-sample estimates and look ahead; the output says so.

## What the paper leaves open in Table II, and the choice

One set of choices serves all five portfolios. The `Table II` search block below has the scores.

| Question | Choice | Evidence |
|---|---|---|
| Months for mu and Sigma | every month of the factors to 2015-04 | Same 23 matches as the regression months only, smaller total miss (829 against 884). Weak. |
| Covariance divisor | n - 1 | No effect: the scaling to one removes it. |
| Scale of the weights | sum to one | 23 against 21 matches, and a total miss of 829 against about 20,800 when scaled to market volatility. Clear. |
| `b` in Panel B | the full-sample weights | 23 against 22. Weak. |
| `c` in Panel B | the full-sample constant | 23 against 17. Clear. So Panel B splits the Panel A series and re-estimates nothing but the regression. |
| Panel B breaks | after 1954-12 and 1984-12 | 23 against 18 for the years printed in the labels (1955-12 and 1985-12). All six Mkt cells match with the earlier breaks and one with the labelled ones. This departs from the labels, and is inferred from the numbers. |

## Table II open differences

Every failing cell with its difference is in the `Table II` search block below. The causes:

| cells | cause | status |
|---|---|---|
| FF3 (12) | the authors' FF3 weights look as if they came from the last subsample only | Likely; proven only that they are not these full-sample weights (see "The authors' earlier versions"). Weights estimated on 1986-01 to 2015-04 (0.42 Mkt, 0.10 SMB, 0.47 HML, against 0.34, 0.18, 0.49) give 8 matches instead of 2 and close misses for the rest. |
| FF5 and FF5 Mom, original Sharpe (2) | the inputs differ from the authors' | Evidenced. Over the regression months (1963-08 to 2015-04, N 621), no static weights can exceed 1.1598 (FF5) and 1.3048 (FF5 Mom) on the pinned files; the CLI's weights reach both to four decimals, and the paper prints 1.19 and 1.34. That the difference is a French revision is inferred: no earlier five-factor file is archived. |
| FF5 and FF5 Mom, other cells (18) | the same inputs | Inferred, size not measured. |
| FF3 Mom (11) | unknown; proven only that the weights differ from these | Misses are small, but larger than the 2014 to 2015 revisions in all cells but one (alpha 1956-1985), where the revision runs the other way. |

The FF3 finding is not used. It does not fit the paper's description, it holds for FF3 only (the same
window lowers the matches of FF3 Mom and FF5 and raises the total miss from 829 to 1,027), and a setting
for one column is not allowed here. It has more matches in total (26
against 23), all of them from FF3.

## Not computed in Table II

HXZ and HXZ Mom (24 cells): no public 2015 copy of the Hou-Xue-Zhang factors was found.

# Table III: recession betas (p. 1624)

`f_managed = a0 + a1 rec + beta0 f + beta1 rec f + e` (Table III note), on the Table I series, with the
same robust standard errors. 24 of 30 computed cells match, including every Mkt, HML and Mom cell.

- The recession months are the NBER monthly chronology, held as a constant in `src/ff_axi/recession.py`:
  https://www.nber.org/research/data/us-business-cycle-expansions-and-contractions (read 2026-12-12).
- The paper does not say whether the peak month counts. The NBER page says that recessions start in the
  month after the peak and end in the month of the trough. That dating scores 24 of 30; starting in the
  peak month scores 16. It is used for all factors.

Open differences: RMW R2 (0.3852, which rounds to 0.39 and not 0.38) and the five CMA cells
other than N. The cause is inferred, as in Table I: the authors' five-factor file is not archived, and CMA has
the largest misses there too.

Not computed: FX, ROE and IA (18 cells), for the reasons given under Table I.

# Tables IV and V

Market factor only, on the Table I sample (1926-08 to 2015-04, N 1,065) and with the Table I
convention unchanged. Table IV is on p. 1625, Table V on p. 1626, the text on pp. 1623-1627.

## Construction

| strategy | weight for month t |
|---|---|
| realized_variance | c / RV_(t-1), the Table I series |
| realized_vol | c / sqrt(RV_(t-1)) |
| expected_variance | c / E_(t-1)[RV_t], forecast from an AR(3) on log variance. The Table IV and V notes say AR(1); see below |
| no_leverage | min(c / RV_(t-1), 1) |
| leverage_1.5 | min(c / RV_(t-1), 1.5) |

- The caps apply to the baseline weight with its own `c`, which is not re-estimated. The printed median
  of 0.93 in all three rows (p. 1626) supports this.
- The first three strategies each have their own full-sample `c`. The `c` values and the AR
  coefficients look ahead, and the output says so. Given them, the weight of month t uses data to month
  t-1 only (tested).
- Alpha, robust s.e. and RMSE are as in Table I. Sharpe ratio and appraisal ratio (alpha / RMSE) are
  monthly numbers times sqrt(12) (p. 1620 and footnote 11).
- Alpha after costs is alpha - 12 x cost x abs_dw; break-even is alpha / (12 x abs_dw). The printed
  numbers fit this: 19 of the 20 cost and break-even cells follow even from the printed, rounded alpha
  and abs_dw. The exception is the first break-even: 4.86 / (12 x 0.73) is 55 bps, not the printed 56.
  Unrounded values can give all four printed cost figures of that row, for example alpha 4.857 and
  abs_dw 0.7285. So the paper used unrounded values, and so does the CLI, although rounding first would
  gain one cell.

## What the paper leaves open in Tables IV and V, and the choice

One set of choices serves all strategies and both tables. The last search block below has the
scores.

| Question | Choice | Evidence |
|---|---|---|
| Forecast model | AR(3) on log variance | 37 against 28 for AR(1). See the next section. |
| Months in the AR fit | the previous-month variances of the sample, to 2015-03 | 37 against 36 for every month to 2015-04. |
| Log-normal correction exp(s2/2) | none | No effect on any cell: a constant factor is absorbed by `c`. |
| `c` of expected variance | its own, matching the buy-and-hold volatility | 37 against 30 for the baseline `c`. |
| First month in abs_dw | changes only, no trade into the first position | 37 against 36. |
| Percentile rule | the observed value at or above the percentile (`inverted_cdf` in numpy) | 37, against 33 to 36 for the four others. It moves the realized-variance P99 (6.94) slightly further from the paper. With the former AR(1) the midpoint rule ranked first, so this choice rests on few cells. |
| Rounding before the cost arithmetic | none | See above. Decided by the printed numbers, not by the score. |

## Forecast model: five readings tested, search closed

The notes to Tables IV and V (pp. 1625-1626) say "an AR(1) for log variance". That model matches none of
the 15 expected-variance cells. Five readings were scored on all 75 cells of both tables, everything else
as in the CLI (none gave a non-positive forecast):

<!-- forecast:begin -->
Score on all 75 cells of Tables IV and V Panel A; `IV` and `V` count the matching
expected-variance cells only, out of 7 and 8.

| forecast model | match | miss | IV | V | alpha | alpha s.e. | non-positive forecasts | chosen |
|---|---|---|---|---|---|---|---|---|
| ar1_log_variance | 28 | 948 | 0 | 0 | 4.2061 | 1.3048 | 0 |  |
| ar1_log_vol | 28 | 948 | 0 | 0 | 4.2061 | 1.3048 | 0 |  |
| ar1_variance | 28 | 1003 | 0 | 0 | 3.2025 | 1.0189 | 0 |  |
| ar2_log_variance | 28 | 859 | 0 | 0 | 4.0556 | 1.3366 | 0 |  |
| ar3_log_variance | 37 | 713 | 1 | 8 | 3.8471 | 1.3600 | 0 | yes |
<!-- forecast:end -->

Conclusion: the AR(3) on log variance replaces the AR(1). It is the only model that gains matches. All eight
expected-variance cells of Table V, and the abs_dw of 0.37 in Table IV, then equal the printed values. This
departs from the published notes; the authors' drafts state the three lags, see "The authors' earlier
versions". An AR(1) on log
volatility is the same model as the AR(1) on log variance, so those two rows must agree. The AR(3) needs
three past months, so this strategy starts in 1926-10 (N 1,063) and not in 1926-08. Adding the model
changed the first-ranked set in two other choices as well (months in the fit, percentile rule). The search
on this strategy ends here.

## Tables IV and V print two alphas in opposite order

Table IV prints alphas of 3.85 for realized vol and 3.30 for expected variance. Table V prints 3.30
and 3.85 for the same strategies. Each strategy is computed once here and compared with both, so at
least one of each pair must fail.

Measured: the reproduced alphas are 3.32 (realized vol) and 3.85 (expected variance), with s.e. of 1.02 and
1.36. Table V prints 3.30 and 3.85, with 1.02 and 1.36. Proven: the two tables do not agree, and the
authors' own draft table gives expected variance 3.85. Inferred: the 3.30 belongs to realized vol, and the
two alphas of Table IV were exchanged. The printed costs support this: 3.85 with the 0.38 turnover of the
realized-vol row gives its printed 3.39, 3.21 and 84 bps, and 3.30 with 0.37 gives the printed 2.86, 2.68
and 74 bps of the other row. No label was swapped to gain a pass.

## Tables IV and V open differences

Every failing cell with its difference is in the last table of this file. The causes:

| cells | cause | status |
|---|---|---|
| IV realized_vol and expected_variance: alpha, after costs, break-even (10) | the swap above | Proven: the printed values do not agree. It leaves 0.02 for the realized-vol alpha and nothing for the expected-variance alpha. |
| IV leverage_1.5: abs_dw, after costs, break-even (5) | the printed abs_dw 0.16 repeats the no-leverage row; reproduced 0.29 | Inferred. min(w, 1) is min(w, 1.5) capped again, so it can never move more, and it moves less whenever the weight changes between 1 and 1.5. The printed 161 bps follows from 0.16. |
| V realized_variance appraisal ratio (1) | the paper's Table II (p. 1622) prints 0.33 for the same ratio, and Table I (p. 1619) implies it: alpha 4.86 and RMSE 51.39 give 4.86 / 51.39 x sqrt(12) = 0.33. Table V prints 0.34 | Evidenced by the paper's own numbers. |
| cells marked "toward" in the last table (2) | going back to the older French files moves the cell toward the printed value, by at least the gap | Possible, not proven. |
| cells marked "away" in the last table (4) | unknown | The revision is larger than the gap but runs the other way, so it does not explain it. |
| IV realized_variance mean return (1) | the paper's own alpha, beta, RMSE, R2 and Sharpe ratio rule out 9.47 | Proven from the page, see "The authors' earlier versions". |
| V realized_variance Sharpe ratio (1) | the paper's Table II prints 0.51 for the same strategy, as reproduced here | Evidenced by the paper's own numbers. |
| IV no_leverage break-even (1) | 110 is 2.12 / (12 x 0.16), from rounded inputs | Likely. |
| capped strategies, other cells (10) | unknown | First printed in the NBER version, later than the rest. |
| all other cells (3) | unknown | See the notes below. |

Notes on the unknown ones:

- Realized vol, E[R]: 9.94 against 9.84, unchanged in print since the draft of 2015-11-23.
- Realized variance, P99: 6.94 against 6.39, while P75 and P90 match. No percentile rule tried gives
  6.39.
- Expected variance, E[R]: 9.53 against 9.47, the figure also printed for realized variance.
- No leverage and 50 percent leverage: alphas are 0.02 and 0.03 low, with Sharpe ratios and s.e.
  matching.

## Table V Panel B: the two columns without options

Buy-and-hold (Sharpe ratio) and volatility timing (five statistics) need only the market factor. They are
computed on April 1986 to January 2012 (Table V note, p. 1626), N 310, with the Table I convention. The
paper does not say whether `c` is the full-sample constant or comes from the 310 months. The full-sample
constant matches five of the six cells, the subsample constant three, so the first is used.

The remaining cell is the s.e. of alpha: 1.79 against 1.81. The cause is unknown. An open possibility, not a
fact: the authors may have used the index return of the option data set instead of the French market
factor.

## Not computed in Table V

The calls and calls_puts columns (10 cells) need the option portfolio returns of Constantinides, Jackwerth
and Savov (2013), which rest on proprietary option data.

# Table VI: risk parity control (pp. 1629-1630)

Computed for Mkt, FF3, FF3 Mom, FF5 and FF5 Mom. 9 of 25 cells match: the whole Mkt column and all five N.

## Construction

- The managed Table II portfolio is regressed on the static portfolio and on a risk parity factor built from
  the same factors: `RP_t = sum_i b_i f_(i,t)`, `b_i = (1/sigma_i) / sum_j (1/sigma_j)` (p. 1629 and the Table VI
  note). Standard errors, N, R2 and RMSE are as in Table I, with three estimated coefficients.
- `sigma_i` is the standard deviation over months t-36 to t-1. Month t never enters its own weight (tested).
- With Mkt alone the only weight is 1, so the risk parity factor is the market and the two regressors are
  the same series. The control is left out, and the column is the Table II regression. The paper prints the
  same five numbers in both tables, which supports this.
- `b` and `c` of the MVE portfolios are the full-sample Table II estimates and look ahead.

## What the paper leaves open in Table VI, and the choice

| Question | Choice | Evidence |
|---|---|---|
| Monthly or daily volatility | monthly | The paper builds the factor "exactly as in" Asness, Frazzini and Pedersen (2012), who use "three-year monthly excess returns up to month t - 1" (Financial Analysts Journal 68(1), p. 48). Daily returns also match 9 cells and have a smaller total miss (574 against 644), so this choice follows the cited source and not the tie-break of the ranking. |
| First three years | the past months that exist; equal weights while fewer than two exist | The printed N of 1,065, 1,060 and 621 leaves no room for a 36-month start-up, and no earlier data exists in the files. 9 matches with a total miss of 644, against 649 for equal weights in all of the first 36 months and 7 matches when those months are dropped. |

A window filled with later months was not a candidate: the paper's weights are known at t.

## Table VI open differences

| cells | cause | status |
|---|---|---|
| FF3 (4) | the FF3 weights of Table II | Inferred. With weights from 1986-01 to 2015-04, which Table II does not use either, alpha is 5.02, s.e. 1.00, R2 0.22 and RMSE 34.46, against the printed 5.00, 1.00, 0.23 and 34.30. |
| FF5 and FF5 Mom (8) | the five-factor inputs, as in Table II | Inferred, size not measured. |
| FF3 Mom (4) | unknown | The misses come with the portfolio: they have the sign of the Table II misses and about their size. |

Not computed: HXZ and HXZ Mom (10 cells), for the reason given under Table II. BAB (5 cells) is not covered, see above.

# Table VII: common volatility (pp. 1630-1631)

Computed for Mkt, SMB, HML, Mom, RMW and CMA. 16 of 30 cells match, including all six N.

## Construction

- Every factor is divided by the same variable, the previous month's first principal component of the
  factors' realized variances, with `c` set as in Table I, and regressed on the unmanaged factor (p. 1630 and the Table VII
  note).
- The component uses the Table I realized variances of 1926-11 to 2015-03, the months that enter a
  regression. Its loadings are full-sample estimates and look ahead, and so does `c`.
- The scale of the component is free, because `c` absorbs it.

## What the paper leaves open in Table VII, and the choice

| Question | Choice | Evidence |
|---|---|---|
| Matrix behind the loadings | correlation | 16 matches against 7 for the covariance matrix, whose loadings lean on the market (0.89). |
| How the score is levelled | loadings times the variances themselves, not centred | 16 against 13 when each variance is first divided by its standard deviation. A centred score is zero or negative in over 800 months and cannot be a variance. |
| Factors with shorter histories | only the four factors with data from 1926 enter | 16 against at most 12 with RMW and CMA in. The printed N fits too: a series from 1926-11 gives 1,061 months from 1926-12, 1,060 for Mom and 622 for RMW and CMA from 1963-07. |

Departures that remain: the authors' component covers "all factors" (p. 1630), so it probably holds FX, ROE
and IA, which are not available here. Their effect is not measured.

## The average of footnote 15 fits better, and is not used

Footnote 15 (p. 1630) says that an equal-weighted average across factors, or the variance of the market alone,
gives similar results. Both were scored in the same first run as the component. The plain average of the
same four variances matches 20 cells with a total miss of 72, against 16 and 99, and all five Mkt cells match.
The loadings of the component are almost equal, so the two differ little. The note to Table VII names the
component, so the CLI uses the component. That the authors' weights were closer to equal is an inference.
One more variant was tried by hand: loadings from 1963-07 on only, for the same four factors, match 17 cells
with a total miss of 88. It was not planned as a candidate and is not used.

## Table VII open differences

| cells | cause | status |
|---|---|---|
| Mkt alpha, HML alpha and RMSE (3) | going back to the older French files moves the cell toward the printed value, by at least the gap | Possible, not proven. |
| Mkt and Mom RMSE (2) | unknown | The revision is larger than the gap but runs the other way. |
| SMB alpha and RMSE, Mom alpha (3) | unproven | The gap is larger than the revisions. It depends on the loadings: the average of footnote 15 gives a Mom alpha of 11.00, as printed, and an SMB alpha of 0.27 against 0.24. |
| RMW alpha and RMSE, CMA all but N (6) | the five-factor files, as in Table I | Inferred, not measured. The CMA RMSE is 0.43 too high here and 0.45 too high in Table I. |

Not computed: FX, ROE and IA (15 cells), for the reasons given under Table I.

# Search results

Generated by `search_conventions.py --write`; do not edit by hand. The columns after `rmse_dof` count
matching cells per factor, out of nine.

RV options: `sum_demeaned` sum of squared deviations from the month's mean; `sum_raw` sum of
squares; `var_ddof0` and `var_ddof1` deviations divided by n or n - 1; `mean_square` sum of squares
divided by n; `literal_22` eq. 2 with the mean taken as the sum divided by a fixed 22. These six use the
calendar month. `trail22_*` use the last 22 trading days up to the month's end.

## Table I

<!-- search:begin -->
2592 conventions scored on 54 cells. Rank: most cells equal at the printed
decimals, then smallest total miss (in units of the last printed digit).

Top 15:

| rank | match | miss | vintage | end_month | monthly_return | rv | c_sample | se | rmse_dof | Mkt | SMB | HML | Mom | RMW | CMA |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 31 | 124 | 201509 | 2015-04 | monthly_file | var_ddof1 | all_months | HC1 | n-k | 9 | 3 | 6 | 6 | 5 | 2 |
| 2 | 31 | 126 | 201601 | 2015-04 | monthly_file | var_ddof1 | all_months | HC1 | n-k | 9 | 3 | 6 | 6 | 5 | 2 |
| 3 | 30 | 126 | 201509 | 2015-04 | monthly_file | var_ddof1 | regression | HC1 | n-k | 7 | 3 | 6 | 6 | 6 | 2 |
| 4 | 30 | 127 | 201601 | 2015-04 | monthly_file | var_ddof1 | regression | HC1 | n-k | 7 | 3 | 6 | 6 | 6 | 2 |
| 5 | 30 | 132 | 201509 | 2015-04 | monthly_file | var_ddof1 | regression | HC1 | n | 7 | 3 | 6 | 6 | 6 | 2 |
| 6 | 30 | 134 | 201601 | 2015-04 | monthly_file | var_ddof1 | regression | HC1 | n | 7 | 3 | 6 | 6 | 6 | 2 |
| 7 | 30 | 136 | 201509 | 2015-04 | monthly_file | var_ddof1 | all_months | HC1 | n | 8 | 3 | 6 | 6 | 5 | 2 |
| 8 | 30 | 138 | 201601 | 2015-04 | monthly_file | var_ddof1 | all_months | HC1 | n | 8 | 3 | 6 | 6 | 5 | 2 |
| 9 | 29 | 135 | 201509 | 2015-04 | monthly_file | var_ddof0 | regression | HC1 | n-k | 6 | 3 | 6 | 6 | 6 | 2 |
| 10 | 28 | 127 | 201509 | 2015-04 | monthly_file | var_ddof1 | all_months | HC0 | n-k | 7 | 3 | 6 | 5 | 5 | 2 |
| 11 | 28 | 129 | 201601 | 2015-04 | monthly_file | var_ddof1 | all_months | HC0 | n-k | 7 | 3 | 6 | 5 | 5 | 2 |
| 12 | 28 | 135 | 201601 | 2015-04 | monthly_file | var_ddof0 | regression | HC1 | n-k | 6 | 3 | 6 | 6 | 5 | 2 |
| 13 | 28 | 135 | 201601 | 2015-04 | monthly_file | var_ddof0 | all_months | HC1 | n-k | 6 | 3 | 6 | 6 | 5 | 2 |
| 14 | 28 | 136 | 201509 | 2015-04 | monthly_file | var_ddof0 | regression | HC1 | n | 6 | 3 | 6 | 5 | 6 | 2 |
| 15 | 28 | 136 | 201509 | 2015-04 | monthly_file | var_ddof0 | all_months | HC1 | n-k | 6 | 3 | 6 | 6 | 5 | 2 |

Best score reachable with each option held fixed (everything else free):

| dimension | option | match | miss | chosen |
|---|---|---|---|---|
| vintage | 201509 | 31 | 124 | yes |
| vintage | 201601 | 31 | 126 |  |
| end_month | 2014-12 | 24 | 163 |  |
| end_month | 2015-03 | 25 | 138 |  |
| end_month | 2015-04 | 31 | 124 | yes |
| end_month | 2015-05 | 23 | 129 |  |
| end_month | 2015-06 | 22 | 148 |  |
| end_month | 2015-09 | 21 | 298 |  |
| monthly_return | daily_compound | 14 | 1314 |  |
| monthly_return | daily_sum | 13 | 1329 |  |
| monthly_return | monthly_file | 31 | 124 | yes |
| rv | literal_22 | 15 | 394 |  |
| rv | mean_square | 23 | 408 |  |
| rv | sum_demeaned | 14 | 397 |  |
| rv | sum_raw | 21 | 401 |  |
| rv | trail22_eq2_sum | 25 | 260 |  |
| rv | trail22_var_ddof0 | 25 | 260 |  |
| rv | trail22_var_ddof1 | 25 | 260 |  |
| rv | var_ddof0 | 29 | 135 |  |
| rv | var_ddof1 | 31 | 124 | yes |
| c_sample | all_months | 31 | 124 | yes |
| c_sample | regression | 30 | 126 |  |
| se | HC0 | 28 | 127 |  |
| se | HC1 | 31 | 124 | yes |
| rmse_dof | n | 30 | 132 |  |
| rmse_dof | n-k | 31 | 124 | yes |

Rank 1 is the convention the CLI uses: yes.

Effect of French revisions alone (chosen convention, sample to 2014-06):

| factor | panel | statistic | CRSP 201406 | CRSP 201509 | change |
|---|---|---|---|---|---|
| Mkt | A | alpha | 4.96 | 5.00 | +0.04 |
| Mkt | A | RMSE | 51.34 | 51.58 | +0.24 |
| Mkt | B | alpha | 5.54 | 5.62 | +0.08 |
| SMB | A | alpha | -0.63 | -0.53 | +0.11 |
| SMB | A | RMSE | 30.60 | 30.71 | +0.10 |
| SMB | B | alpha | -0.37 | -0.30 | +0.07 |
| HML | A | alpha | 1.90 | 2.00 | +0.11 |
| HML | A | RMSE | 34.55 | 35.05 | +0.50 |
| HML | B | alpha | 2.56 | 2.68 | +0.12 |
| Mom | A | alpha | 12.68 | 12.64 | -0.05 |
| Mom | A | RMSE | 50.59 | 50.53 | -0.06 |
| Mom | B | alpha | 10.73 | 10.64 | -0.09 |

Every failing French-factor cell. `needed` is the smallest change in the unrounded value that
would give the printed one, with its sign. `201509 to 201406` is the change that going back to the
older French files makes on the sample to 2014-06. `revision` compares the two: at least as large as
needed and toward the printed value, at least as large and away from it, or smaller than needed.

| panel | column | statistic | published | unrounded | diff | needed | 201509 to 201406 | revision |
|---|---|---|---|---|---|---|---|---|
| A | SMB | beta | 0.62 | 0.6115 | -0.01 | +0.0035 | +0.0046 | toward |
| A | SMB | alpha | -0.58 | -0.4962 | +0.08 | -0.0788 | -0.1062 | toward |
| A | SMB | R2 | 0.38 | 0.3741 | -0.01 | +0.0009 | +0.0056 | toward |
| A | SMB | RMSE | 30.44 | 30.6442 | +0.20 | -0.1992 | -0.1025 | smaller |
| B | SMB | alpha | -0.33 | -0.2669 | +0.06 | -0.0581 | -0.0740 | toward |
| B | SMB | alpha_se | 0.89 | 0.8974 | +0.01 | -0.0024 | -0.0021 | smaller |
| A | HML | alpha | 1.97 | 1.9210 | -0.05 | +0.0440 | -0.1060 | away |
| A | HML | RMSE | 34.92 | 34.9097 | -0.01 | +0.0053 | -0.4978 | away |
| B | HML | alpha | 2.66 | 2.6033 | -0.06 | +0.0517 | -0.1204 | away |
| A | Mom | alpha | 12.51 | 12.5446 | +0.03 | -0.0296 | +0.0480 | away |
| A | Mom | RMSE | 50.37 | 50.3606 | -0.01 | +0.0044 | +0.0596 | toward |
| B | Mom | alpha | 10.52 | 10.5484 | +0.03 | -0.0234 | +0.0889 | away |
| A | RMW | alpha | 2.44 | 2.4003 | -0.04 | +0.0347 | no file | - |
| A | RMW | alpha_se | 0.83 | 0.8244 | -0.01 | +0.0006 | no file | - |
| A | RMW | RMSE | 20.16 | 20.1164 | -0.04 | +0.0386 | no file | - |
| B | RMW | alpha | 3.18 | 3.1491 | -0.03 | +0.0259 | no file | - |
| A | CMA | beta | 0.68 | 0.6691 | -0.01 | +0.0059 | no file | - |
| A | CMA | alpha | 0.38 | 0.4048 | +0.02 | -0.0198 | no file | - |
| A | CMA | alpha_se | 0.67 | 0.6919 | +0.02 | -0.0169 | no file | - |
| A | CMA | R2 | 0.46 | 0.4481 | -0.01 | +0.0069 | no file | - |
| A | CMA | RMSE | 17.55 | 17.9971 | +0.45 | -0.4421 | no file | - |
| B | CMA | alpha | -0.01 | 0.0182 | +0.03 | -0.0232 | no file | - |
| B | CMA | alpha_se | 0.68 | 0.7041 | +0.02 | -0.0191 | no file | - |

The CLI calls the cells marked toward `revision_sized`, away `revision_opposite`, and smaller
`vintage_drift`; the smaller ones all have the needed sign: yes.
<!-- search:end -->

## Table II

Same columns as for Table I. Portfolio columns count matching cells, out of 14 (Mkt, FF3, FF3 Mom) or 12
(FF5, FF5 Mom).

<!-- mve:begin -->
96 sets of choices scored on 66 cells, with the Table I convention fixed.
Same ranking rule; ties share their score and keep the grid order.

Top 8:

| rank | match | miss | weight_months | covariance | normalization | subsample_weights | subsample_c | subsample_edges | Mkt | FF3 | FF3 Mom | FF5 | FF5 Mom |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 23 | 829 | all_months | n-1 | sum_to_one | full_sample | full_sample | year_earlier | 14 | 2 | 3 | 3 | 1 |
| 2 | 23 | 829 | all_months | n | sum_to_one | full_sample | full_sample | year_earlier | 14 | 2 | 3 | 3 | 1 |
| 3 | 23 | 884 | regression | n-1 | sum_to_one | full_sample | full_sample | year_earlier | 14 | 2 | 3 | 3 | 1 |
| 4 | 23 | 884 | regression | n | sum_to_one | full_sample | full_sample | year_earlier | 14 | 2 | 3 | 3 | 1 |
| 5 | 22 | 965 | regression | n-1 | sum_to_one | subsample | full_sample | year_earlier | 14 | 2 | 3 | 2 | 1 |
| 6 | 22 | 965 | regression | n | sum_to_one | subsample | full_sample | year_earlier | 14 | 2 | 3 | 2 | 1 |
| 7 | 22 | 991 | all_months | n-1 | sum_to_one | subsample | full_sample | year_earlier | 14 | 2 | 3 | 2 | 1 |
| 8 | 22 | 991 | all_months | n | sum_to_one | subsample | full_sample | year_earlier | 14 | 2 | 3 | 2 | 1 |

Best score reachable with each option held fixed, and the score when only that option
is changed from the set the CLI uses:

| dimension | option | match | miss | match alone | miss alone | chosen |
|---|---|---|---|---|---|---|
| weight_months | all_months | 23 | 829 | 23 | 829 | yes |
| weight_months | regression | 23 | 884 | 23 | 884 |  |
| covariance | n-1 | 23 | 829 | 23 | 829 | yes |
| covariance | n | 23 | 829 | 23 | 829 |  |
| normalization | sum_to_one | 23 | 829 | 23 | 829 | yes |
| normalization | market_vol | 21 | 20787 | 21 | 20838 |  |
| subsample_weights | full_sample | 23 | 829 | 23 | 829 | yes |
| subsample_weights | subsample | 22 | 965 | 22 | 991 |  |
| subsample_c | full_sample | 23 | 829 | 23 | 829 | yes |
| subsample_c | subsample | 17 | 2379 | 17 | 2379 |  |
| subsample_edges | year_earlier | 23 | 829 | 23 | 829 | yes |
| subsample_edges | as_labelled | 19 | 1306 | 18 | 1261 |  |
| subsample_edges | year_later | 18 | 1276 | 17 | 1396 |  |

Rank 1 is the set the CLI uses: yes.

Diagnostic, not a candidate: weights estimated on 1986-01 to 2015-04 only.

| weights from | match | miss | Mkt | FF3 | FF3 Mom | FF5 | FF5 Mom |
|---|---|---|---|---|---|---|---|
| whole sample (CLI) | 23 | 829 | 14 | 2 | 3 | 3 | 1 |
| 1986-01 to 2015-04 | 26 | 1027 | 14 | 8 | 1 | 2 | 1 |

Highest Sharpe ratio that any static weights reach on the pinned files, over the regression
months behind the published ratio, next to the ratio of the weights the CLI uses:

| portfolio | maximum | reproduced original Sharpe | published original Sharpe |
|---|---|---|---|
| Mkt | 0.4180 | 0.4180 | 0.42 |
| FF3 | 0.5227 | 0.5226 | 0.52 |
| FF3 Mom | 0.9812 | 0.9812 | 0.98 |
| FF5 | 1.1598 | 1.1598 | 1.19 |
| FF5 Mom | 1.3048 | 1.3048 | 1.34 |

Every failing cell. `needed` is the smallest change in the unrounded value that would
give the printed one, with its sign. `201509 to 201406` is the change that going back to the older
French files makes. `revision` compares the two: smaller than needed, or at least as large and
toward the printed value, or at least as large and away from it.

| panel | column | statistic | published | unrounded | diff | needed | 201509 to 201406 | revision |
|---|---|---|---|---|---|---|---|---|
| A | FF3 | alpha | 4.99 | 4.3913 | -0.60 | +0.5937 | +0.0118 | smaller |
| A | FF3 Mom | alpha | 4.04 | 3.9976 | -0.04 | +0.0374 | +0.0132 | smaller |
| A | FF5 | alpha | 1.34 | 1.2785 | -0.06 | +0.0565 | no file | - |
| A | FF5 Mom | alpha | 2.01 | 1.9774 | -0.03 | +0.0276 | no file | - |
| A | FF3 | alpha_se | 1.00 | 0.9510 | -0.05 | +0.0440 | -0.0045 | smaller |
| A | FF3 Mom | alpha_se | 0.57 | 0.5433 | -0.03 | +0.0217 | +0.0018 | smaller |
| A | FF5 Mom | alpha_se | 0.39 | 0.3833 | -0.01 | +0.0017 | no file | - |
| A | FF3 | R2 | 0.22 | 0.1777 | -0.04 | +0.0373 | +0.0019 | smaller |
| A | FF3 Mom | R2 | 0.25 | 0.2413 | -0.01 | +0.0037 | -0.0005 | smaller |
| A | FF5 | R2 | 0.42 | 0.4262 | +0.01 | -0.0012 | no file | - |
| A | FF5 Mom | R2 | 0.40 | 0.3723 | -0.03 | +0.0227 | no file | - |
| A | FF3 | RMSE | 34.50 | 32.5488 | -1.95 | +1.9462 | -0.1112 | smaller |
| A | FF3 Mom | RMSE | 20.27 | 19.7853 | -0.48 | +0.4797 | +0.0363 | smaller |
| A | FF5 | RMSE | 8.28 | 8.5764 | +0.30 | -0.2914 | no file | - |
| A | FF5 Mom | RMSE | 9.11 | 9.1554 | +0.05 | -0.0404 | no file | - |
| A | FF5 | original_sharpe | 1.19 | 1.1598 | -0.03 | +0.0252 | no file | - |
| A | FF5 Mom | original_sharpe | 1.34 | 1.3048 | -0.04 | +0.0302 | no file | - |
| A | FF3 | managed_sharpe | 0.69 | 0.6443 | -0.05 | +0.0407 | +0.0028 | smaller |
| A | FF5 | managed_sharpe | 1.20 | 1.1487 | -0.05 | +0.0463 | no file | - |
| A | FF5 Mom | managed_sharpe | 1.42 | 1.3894 | -0.03 | +0.0256 | no file | - |
| A | FF3 | appraisal_ratio | 0.50 | 0.4674 | -0.03 | +0.0276 | +0.0028 | smaller |
| A | FF3 Mom | appraisal_ratio | 0.69 | 0.6999 | +0.01 | -0.0049 | +0.0010 | smaller |
| A | FF5 | appraisal_ratio | 0.56 | 0.5164 | -0.04 | +0.0386 | no file | - |
| A | FF5 Mom | appraisal_ratio | 0.77 | 0.7482 | -0.02 | +0.0168 | no file | - |
| B 1926-1955 | FF3 | alpha | 1.94 | 1.1384 | -0.80 | +0.7966 | -0.0363 | smaller |
| B 1926-1955 | FF3 | alpha_se | 0.92 | 0.6809 | -0.24 | +0.2341 | -0.0080 | smaller |
| B 1926-1955 | FF3 Mom | alpha | 2.45 | 2.3348 | -0.12 | +0.1102 | +0.0274 | smaller |
| B 1926-1955 | FF3 Mom | alpha_se | 0.74 | 0.7001 | -0.04 | +0.0349 | -0.0038 | smaller |
| B 1956-1985 | FF3 | alpha | 0.99 | 1.7164 | +0.73 | -0.7214 | -0.1726 | smaller |
| B 1956-1985 | FF3 | alpha_se | 1.43 | 1.4004 | -0.03 | +0.0246 | +0.0071 | smaller |
| B 1956-1985 | FF3 Mom | alpha | 2.54 | 2.5230 | -0.02 | +0.0120 | -0.0331 | away |
| B 1956-1985 | FF3 Mom | alpha_se | 1.16 | 1.0809 | -0.08 | +0.0741 | +0.0183 | smaller |
| B 1956-1985 | FF5 | alpha | 0.13 | 0.1127 | -0.02 | +0.0123 | no file | - |
| B 1956-1985 | FF5 | alpha_se | 0.43 | 0.4754 | +0.05 | -0.0404 | no file | - |
| B 1956-1985 | FF5 Mom | alpha | 0.71 | 0.6372 | -0.07 | +0.0678 | no file | - |
| B 1956-1985 | FF5 Mom | alpha_se | 0.67 | 0.6614 | -0.01 | +0.0036 | no file | - |
| B 1986-2015 | FF3 | alpha | 5.66 | 3.8951 | -1.76 | +1.7599 | +0.3510 | smaller |
| B 1986-2015 | FF3 | alpha_se | 1.74 | 1.6851 | -0.05 | +0.0499 | -0.0080 | smaller |
| B 1986-2015 | FF3 Mom | alpha | 4.98 | 4.8965 | -0.08 | +0.0785 | +0.0259 | smaller |
| B 1986-2015 | FF3 Mom | alpha_se | 0.95 | 0.9082 | -0.04 | +0.0368 | +0.0011 | smaller |
| B 1986-2015 | FF5 | alpha | 1.88 | 1.9300 | +0.05 | -0.0450 | no file | - |
| B 1986-2015 | FF5 Mom | alpha | 2.65 | 2.5570 | -0.09 | +0.0880 | no file | - |
| B 1986-2015 | FF5 Mom | alpha_se | 0.47 | 0.4523 | -0.02 | +0.0127 | no file | - |
<!-- mve:end -->

## Table III

<!-- recession:begin -->
2 datings scored on 30 cells, with the Table I convention fixed.

| recession starts in | match | miss | Mkt | HML | Mom | RMW | CMA | chosen |
|---|---|---|---|---|---|---|---|---|
| month_after_peak | 24 | 6 | 6 | 6 | 6 | 5 | 1 | yes |
| peak_month | 16 | 28 | 2 | 5 | 3 | 5 | 1 |  |

The better dating is the one the CLI uses: yes.

Every failing cell:

| panel | column | statistic | published | unrounded | diff | needed | 201509 to 201406 | revision |
|---|---|---|---|---|---|---|---|---|
| - | RMW | R2 | 0.38 | 0.3852 | +0.01 | -0.0002 | no file | - |
| - | CMA | beta0 | 0.77 | 0.7590 | -0.01 | +0.0060 | no file | - |
| - | CMA | beta0_se | 0.06 | 0.0663 | +0.01 | -0.0013 | no file | - |
| - | CMA | beta1_rec | -0.41 | -0.3985 | +0.01 | -0.0065 | no file | - |
| - | CMA | beta1_rec_se | 0.07 | 0.0770 | +0.01 | -0.0020 | no file | - |
| - | CMA | R2 | 0.49 | 0.4763 | -0.01 | +0.0087 | no file | - |
<!-- recession:end -->

## Table V Panel B, columns without options

<!-- option_panel:begin -->
6 cells, sample 1986-04 to 2012-01, Table I convention fixed.

| c from | match | miss | buy_and_hold sharpe | vol_timing sharpe | vol_timing alpha | vol_timing alpha_se | vol_timing beta | vol_timing appraisal_ratio | chosen |
|---|---|---|---|---|---|---|---|---|---|
| published |  |  | 0.39 | 0.59 | 4.03 | 1.81 | 0.53 | 0.44 |  |
| full_sample | 5 | 2 | 0.3899 | 0.5894 | 4.0347 | 1.7886 | 0.5297 | 0.4417 | yes |
| subsample | 3 | 183 | 0.3899 | 0.5894 | 5.2089 | 2.3091 | 0.6838 | 0.4417 |  |

The better c is the one the CLI uses: yes.
<!-- option_panel:end -->

## Table VI

<!-- parity:begin -->
6 sets of choices scored on 25 cells, Tables I and II conventions fixed.
Same ranking rule. The portfolio columns count matching cells, out of five.

| rank | match | miss | parity_volatility | parity_start | Mkt | FF3 | FF3 Mom | FF5 | FF5 Mom | chosen |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 9 | 574 | daily | expanding | 5 | 1 | 1 | 1 | 1 |  |
| 2 | 9 | 591 | daily | equal | 5 | 1 | 1 | 1 | 1 |  |
| 3 | 9 | 644 | monthly | expanding | 5 | 1 | 1 | 1 | 1 | yes |
| 4 | 9 | 649 | monthly | equal | 5 | 1 | 1 | 1 | 1 |  |
| 5 | 7 | 707 | monthly | drop | 5 | 0 | 1 | 1 | 0 |  |
| 6 | 6 | 636 | daily | drop | 5 | 0 | 1 | 0 | 0 |  |

The CLI uses the first-ranked set with monthly returns, and no set matches more cells: yes.

Reproduced minus published in Table VI, next to the same statistic of the same portfolio
in Table II Panel A. The last columns are Table VI with FF3 weights from 1986-01 to 2015-04
(not used) and the printed value.

| portfolio | statistic | VI miss | II miss | VI, 1986 weights | VI published |
|---|---|---|---|---|---|
| FF3 | alpha | -0.6101 | -0.5987 | 5.0152 | 5.00 |
| FF3 Mom | alpha | -0.0683 | -0.0424 |  | 4.09 |
| FF5 | alpha | -0.0378 | -0.0615 |  | 1.32 |
| FF5 Mom | alpha | +0.0260 | -0.0326 |  | 1.97 |
| FF3 | alpha_se | -0.0505 | -0.0490 | 1.0022 | 1.00 |
| FF3 Mom | alpha_se | -0.0207 | -0.0267 |  | 0.57 |
| FF5 | alpha_se | +0.0101 | +0.0032 |  | 0.31 |
| FF5 Mom | alpha_se | -0.0137 | -0.0067 |  | 0.40 |
| FF3 | R2 | -0.0516 | -0.0423 | 0.2172 | 0.23 |
| FF3 Mom | R2 | -0.0117 | -0.0087 |  | 0.26 |
| FF5 | R2 | +0.0106 | +0.0062 |  | 0.42 |
| FF5 Mom | R2 | -0.0268 | -0.0277 |  | 0.40 |
| FF3 | RMSE | -1.7493 | -1.9512 | 34.4553 | 34.30 |
| FF3 Mom | RMSE | -0.5478 | -0.4847 |  | 20.25 |
| FF5 | RMSE | +0.2718 | +0.2964 |  | 8.279 |
| FF5 Mom | RMSE | +0.0485 | +0.0454 |  | 9.108 |

Every failing cell:

| panel | column | statistic | published | unrounded | diff | needed | 201509 to 201406 | revision |
|---|---|---|---|---|---|---|---|---|
| - | FF3 | alpha | 5.00 | 4.3899 | -0.61 | +0.6051 | +0.0142 | smaller |
| - | FF3 Mom | alpha | 4.09 | 4.0217 | -0.07 | +0.0633 | +0.0128 | smaller |
| - | FF5 | alpha | 1.32 | 1.2822 | -0.04 | +0.0328 | no file | - |
| - | FF5 Mom | alpha | 1.97 | 1.9960 | +0.03 | -0.0210 | no file | - |
| - | FF3 | alpha_se | 1.00 | 0.9495 | -0.05 | +0.0455 | -0.0031 | smaller |
| - | FF3 Mom | alpha_se | 0.57 | 0.5493 | -0.02 | +0.0157 | +0.0017 | smaller |
| - | FF5 | alpha_se | 0.31 | 0.3201 | +0.01 | -0.0051 | no file | - |
| - | FF5 Mom | alpha_se | 0.40 | 0.3863 | -0.01 | +0.0087 | no file | - |
| - | FF3 | R2 | 0.23 | 0.1784 | -0.05 | +0.0466 | +0.0010 | smaller |
| - | FF3 Mom | R2 | 0.26 | 0.2483 | -0.01 | +0.0067 | -0.0008 | smaller |
| - | FF5 | R2 | 0.42 | 0.4306 | +0.01 | -0.0056 | no file | - |
| - | FF5 Mom | R2 | 0.40 | 0.3732 | -0.03 | +0.0218 | no file | - |
| - | FF3 | RMSE | 34.30 | 32.5507 | -1.75 | +1.7443 | -0.0939 | smaller |
| - | FF3 Mom | RMSE | 20.25 | 19.7022 | -0.55 | +0.5428 | +0.0409 | smaller |
| - | FF5 | RMSE | 8.279 | 8.5508 | +0.272 | -0.2713 | no file | - |
| - | FF5 Mom | RMSE | 9.108 | 9.1565 | +0.048 | -0.0480 | no file | - |
<!-- parity:end -->

## Table VII

<!-- common:begin -->
12 sets of choices scored on 30 cells, with the Table I convention fixed;
6 more are rejected because the score is zero or negative in some months.
Same ranking rule. The factor columns count matching cells, out of five.

| rank | match | miss | loadings | score | members | Mkt | SMB | HML | Mom | RMW | CMA | chosen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 16 | 99 | correlation | raw | longest | 3 | 3 | 3 | 3 | 3 | 1 | yes |
| 2 | 14 | 221 | covariance | standardized | longest | 3 | 2 | 2 | 3 | 3 | 1 |  |
| 3 | 13 | 260 | correlation | standardized | longest | 3 | 3 | 1 | 2 | 2 | 2 |  |
| 4 | 12 | 125 | covariance | standardized | renormalized | 1 | 3 | 3 | 2 | 1 | 2 |  |
| 5 | 12 | 129 | covariance | standardized | spliced | 1 | 3 | 3 | 2 | 1 | 2 |  |
| 6 | 12 | 405 | correlation | standardized | renormalized | 2 | 3 | 4 | 1 | 1 | 1 |  |
| 7 | 11 | 352 | correlation | standardized | spliced | 2 | 3 | 3 | 1 | 1 | 1 |  |
| 8 | 9 | 205 | correlation | raw | renormalized | 1 | 3 | 2 | 1 | 1 | 1 |  |
| 9 | 8 | 182 | correlation | raw | spliced | 1 | 3 | 1 | 1 | 1 | 1 |  |
| 10 | 7 | 812 | covariance | raw | spliced | 1 | 1 | 1 | 2 | 1 | 1 |  |
| 11 | 7 | 834 | covariance | raw | renormalized | 1 | 1 | 1 | 2 | 1 | 1 |  |
| 12 | 7 | 882 | covariance | raw | longest | 1 | 1 | 1 | 2 | 1 | 1 |  |

Rejected, with the number of non-positive months:

| loadings | score | members | months |
|---|---|---|---|
| covariance | centred | longest | 832 |
| covariance | centred | renormalized | 815 |
| covariance | centred | spliced | 816 |
| correlation | centred | longest | 827 |
| correlation | centred | renormalized | 820 |
| correlation | centred | spliced | 821 |

Rank 1 is the set the CLI uses: yes.

Loadings used (variance share 0.7339): Mkt 0.5221, SMB 0.5103, HML 0.5024, Mom 0.4633.

Diagnostic, not candidates: footnote 15 (p. 1630) names two alternatives to the component.

| scaled by | match | miss | Mkt | SMB | HML | Mom | RMW | CMA |
|---|---|---|---|---|---|---|---|---|
| first component (CLI) | 16 | 99 | 3 | 3 | 3 | 3 | 3 | 1 |
| average of the four variances | 20 | 72 | 5 | 3 | 4 | 4 | 3 | 1 |
| market variance | 4 | 2211 | 0 | 0 | 0 | 2 | 1 | 1 |

All cells, the component next to the average of the four variances:

| factor | statistic | published | component (CLI) | average |
|---|---|---|---|---|
| Mkt | alpha | 4.22 | 4.2374 | 4.2155 |
| SMB | alpha | 0.24 | 0.3089 | 0.2658 |
| HML | alpha | 3.09 | 3.1188 | 3.0906 |
| Mom | alpha | 11.00 | 10.9247 | 11.0007 |
| RMW | alpha | 1.16 | 1.1154 | 1.1445 |
| CMA | alpha | -0.22 | -0.1422 | -0.1530 |
| Mkt | alpha_se | 1.49 | 1.4909 | 1.4909 |
| SMB | alpha_se | 0.83 | 0.8291 | 0.8294 |
| HML | alpha_se | 0.96 | 0.9648 | 0.9649 |
| Mom | alpha_se | 1.70 | 1.7011 | 1.7010 |
| RMW | alpha_se | 0.81 | 0.8076 | 0.8059 |
| CMA | alpha_se | 0.66 | 0.6765 | 0.6759 |
| Mkt | R2 | 0.42 | 0.4214 | 0.4212 |
| SMB | R2 | 0.45 | 0.4457 | 0.4462 |
| HML | R2 | 0.36 | 0.3616 | 0.3619 |
| Mom | R2 | 0.33 | 0.3306 | 0.3303 |
| RMW | R2 | 0.44 | 0.4406 | 0.4408 |
| CMA | R2 | 0.51 | 0.5016 | 0.5042 |
| Mkt | RMSE | 49.31 | 49.2991 | 49.3073 |
| SMB | RMSE | 28.74 | 28.8395 | 28.8264 |
| HML | RMSE | 33.87 | 33.9199 | 33.9125 |
| Mom | RMSE | 46.57 | 46.5818 | 46.5901 |
| RMW | RMSE | 19.11 | 19.1467 | 19.1428 |
| CMA | RMSE | 16.67 | 17.1014 | 17.0578 |

Every failing cell:

| panel | column | statistic | published | unrounded | diff | needed | 201509 to 201406 | revision |
|---|---|---|---|---|---|---|---|---|
| - | Mkt | alpha | 4.22 | 4.2374 | +0.02 | -0.0124 | -0.0403 | toward |
| - | SMB | alpha | 0.24 | 0.3089 | +0.07 | -0.0639 | +0.0046 | smaller |
| - | HML | alpha | 3.09 | 3.1188 | +0.03 | -0.0238 | -0.0711 | toward |
| - | Mom | alpha | 11.00 | 10.9247 | -0.08 | +0.0703 | +0.0049 | smaller |
| - | RMW | alpha | 1.16 | 1.1154 | -0.04 | +0.0396 | no file | - |
| - | CMA | alpha | -0.22 | -0.1422 | +0.08 | -0.0728 | no file | - |
| - | CMA | alpha_se | 0.66 | 0.6765 | +0.02 | -0.0115 | no file | - |
| - | CMA | R2 | 0.51 | 0.5016 | -0.01 | +0.0034 | no file | - |
| - | Mkt | RMSE | 49.31 | 49.2991 | -0.01 | +0.0059 | -0.2361 | away |
| - | SMB | RMSE | 28.74 | 28.8395 | +0.10 | -0.0945 | +0.0432 | smaller |
| - | HML | RMSE | 33.87 | 33.9199 | +0.05 | -0.0449 | -0.5912 | toward |
| - | Mom | RMSE | 46.57 | 46.5818 | +0.01 | -0.0068 | +0.0352 | away |
| - | RMW | RMSE | 19.11 | 19.1467 | +0.04 | -0.0317 | no file | - |
| - | CMA | RMSE | 16.67 | 17.1014 | +0.43 | -0.4264 | no file | - |

The cells marked toward are the ones the CLI calls `revision_sized`: yes.
The cells marked away are the ones the CLI calls `revision_opposite`: yes.
<!-- common:end -->

## Tables IV and V Panel A

`match alone` changes one option from the set the CLI uses. `needed` is measured from the unrounded
value to the nearest edge of the printed rounding interval.

<!-- timing:begin -->
1200 sets of choices scored on 75 cells, with the Table I convention fixed.
0 further sets were rejected for non-positive variance forecasts.
Same ranking rule; ties share their score and keep the grid order.

Top 10, and the set the CLI uses:

| rank | match | miss | forecast_model | ar_fit | forecast | forecast_c | turnover | percentile | costs | IV | V |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 38 | 710 | ar3_log_variance | regression | exp | own | changes | inverted_cdf | printed | 8 | 30 |
| 2 | 38 | 710 | ar3_log_variance | regression | lognormal | own | changes | inverted_cdf | printed | 8 | 30 |
| 3 | 37 | 700 | ar3_log_variance | regression | exp | own | changes | nearest | printed | 8 | 29 |
| 4 | 37 | 700 | ar3_log_variance | regression | lognormal | own | changes | nearest | printed | 8 | 29 |
| 5 | 37 | 703 | ar3_log_variance | regression | exp | own | changes | linear | printed | 8 | 29 |
| 6 | 37 | 703 | ar3_log_variance | regression | lognormal | own | changes | linear | printed | 8 | 29 |
| 7 | 37 | 709 | ar3_log_variance | regression | exp | own | changes | hazen | printed | 8 | 29 |
| 8 | 37 | 709 | ar3_log_variance | regression | lognormal | own | changes | hazen | printed | 8 | 29 |
| 9 | 37 | 711 | ar3_log_variance | through_end | exp | own | changes | inverted_cdf | printed | 8 | 29 |
| 10 | 37 | 711 | ar3_log_variance | through_end | lognormal | own | changes | inverted_cdf | printed | 8 | 29 |
| 11 | 37 | 713 | ar3_log_variance | regression | exp | own | changes | inverted_cdf | unrounded | 7 | 30 |

Best score reachable with each option held fixed, and the score when only that option
is changed from the set the CLI uses:

| dimension | option | match | miss | match alone | miss alone | chosen |
|---|---|---|---|---|---|---|
| forecast_model | ar1_log_variance | 29 | 942 | 28 | 948 |  |
| forecast_model | ar1_log_vol | 29 | 942 | 28 | 948 |  |
| forecast_model | ar1_variance | 30 | 994 | 28 | 1003 |  |
| forecast_model | ar2_log_variance | 29 | 847 | 28 | 859 |  |
| forecast_model | ar3_log_variance | 38 | 710 | 37 | 713 | yes |
| ar_fit | regression | 38 | 710 | 37 | 713 | yes |
| ar_fit | through_end | 37 | 711 | 36 | 715 |  |
| ar_fit | whole_file | 37 | 714 | 36 | 718 |  |
| forecast | exp | 38 | 710 | 37 | 713 | yes |
| forecast | lognormal | 38 | 710 | 37 | 713 |  |
| forecast_c | own | 38 | 710 | 37 | 713 | yes |
| forecast_c | baseline | 31 | 1059 | 30 | 1068 |  |
| turnover | changes | 38 | 710 | 37 | 713 | yes |
| turnover | from_zero | 37 | 720 | 36 | 717 |  |
| percentile | linear | 37 | 703 | 36 | 706 |  |
| percentile | hazen | 37 | 709 | 36 | 712 |  |
| percentile | weibull | 34 | 730 | 33 | 733 |  |
| percentile | inverted_cdf | 38 | 710 | 37 | 713 | yes |
| percentile | nearest | 37 | 700 | 36 | 703 |  |
| costs | unrounded | 37 | 713 | 37 | 713 | yes |
| costs | printed | 38 | 710 | 38 | 710 |  |

The CLI uses the first-ranked set that computes costs from unrounded values: yes.

Every failing cell, and how far French revisions alone move it: CRSP 201509 back to 201406
on the sample to 2014-06, and 201509 to 201601 on the paper's sample. `needed` is the
smallest change in the unrounded value that would give the printed one, with its sign.
`revision` compares it with the change back to 201406: smaller, or at least as large and
toward the printed value, or at least as large and away from it.

| table | strategy | statistic | published | unrounded | diff | needed | 201509 to 201406 | 201509 to 201601 | revision |
|---|---|---|---|---|---|---|---|---|---|
| IV | realized_variance | mean_return_pct | 9.47 | 9.6272 | +0.16 | -0.1522 | -0.0271 | +0.0000 | smaller |
| IV | realized_variance | alpha_1bps | 4.77 | 4.7760 | +0.01 | -0.0010 | -0.0366 | +0.0000 | toward |
| IV | realized_variance | breakeven_bps | 56 | 55.3265 | -1 | +0.1735 | -0.2060 | +0.0000 | away |
| IV | realized_vol | mean_return_pct | 9.84 | 9.9445 | +0.10 | -0.0995 | -0.0254 | +0.0000 | smaller |
| IV | realized_vol | alpha_pct | 3.85 | 3.3202 | -0.53 | +0.5248 | -0.0293 | +0.0000 | smaller |
| IV | realized_vol | alpha_1bps | 3.80 | 3.2743 | -0.53 | +0.5207 | -0.0292 | +0.0000 | smaller |
| IV | realized_vol | alpha_10bps | 3.39 | 2.8619 | -0.53 | +0.5231 | -0.0278 | +0.0000 | smaller |
| IV | realized_vol | alpha_14bps | 3.21 | 2.6787 | -0.53 | +0.5263 | -0.0271 | +0.0000 | smaller |
| IV | realized_vol | breakeven_bps | 84 | 72.4591 | -12 | +11.0409 | -0.3911 | +0.0000 | smaller |
| IV | expected_variance | mean_return_pct | 9.47 | 9.5307 | +0.06 | -0.0557 | -0.0256 | +0.0000 | smaller |
| IV | expected_variance | alpha_pct | 3.30 | 3.8471 | +0.55 | -0.5421 | -0.0346 | +0.0000 | smaller |
| IV | expected_variance | alpha_1bps | 3.26 | 3.8030 | +0.54 | -0.5380 | -0.0344 | +0.0000 | smaller |
| IV | expected_variance | alpha_10bps | 2.86 | 3.4068 | +0.55 | -0.5418 | -0.0330 | +0.0000 | smaller |
| IV | expected_variance | alpha_14bps | 2.68 | 3.2307 | +0.55 | -0.5457 | -0.0324 | +0.0000 | smaller |
| IV | expected_variance | breakeven_bps | 74 | 87.3801 | +13 | -12.8801 | -0.4642 | +0.0000 | smaller |
| IV | no_leverage | mean_return_pct | 5.61 | 5.5782 | -0.03 | +0.0268 | +0.0013 | +0.0000 | smaller |
| IV | no_leverage | alpha_pct | 2.12 | 2.1006 | -0.02 | +0.0144 | -0.0090 | +0.0000 | smaller |
| IV | no_leverage | alpha_1bps | 2.10 | 2.0809 | -0.02 | +0.0141 | -0.0091 | +0.0000 | smaller |
| IV | no_leverage | alpha_10bps | 1.93 | 1.9034 | -0.03 | +0.0216 | -0.0095 | +0.0000 | smaller |
| IV | no_leverage | alpha_14bps | 1.85 | 1.8245 | -0.03 | +0.0205 | -0.0096 | +0.0000 | smaller |
| IV | no_leverage | breakeven_bps | 110 | 106.5002 | -3 | +2.9998 | -0.7004 | +0.0000 | smaller |
| IV | leverage_1.5 | abs_dw | 0.16 | 0.2908 | +0.13 | -0.1258 | +0.0002 | +0.0000 | smaller |
| IV | leverage_1.5 | mean_return_pct | 7.18 | 7.1369 | -0.04 | +0.0381 | -0.0080 | +0.0000 | smaller |
| IV | leverage_1.5 | alpha_pct | 3.10 | 3.0747 | -0.03 | +0.0203 | -0.0200 | +0.0000 | smaller |
| IV | leverage_1.5 | alpha_1bps | 3.08 | 3.0398 | -0.04 | +0.0352 | -0.0200 | +0.0000 | smaller |
| IV | leverage_1.5 | alpha_10bps | 2.91 | 2.7258 | -0.18 | +0.1792 | -0.0202 | +0.0000 | smaller |
| IV | leverage_1.5 | alpha_14bps | 2.83 | 2.5862 | -0.24 | +0.2388 | -0.0203 | +0.0000 | smaller |
| IV | leverage_1.5 | breakeven_bps | 161 | 88.1251 | -73 | +72.3749 | -0.6401 | +0.0000 | smaller |
| V | realized_variance | sharpe | 0.52 | 0.5148 | -0.01 | +0.0002 | +0.0001 | +0.0000 | smaller |
| V | realized_variance | appraisal_ratio | 0.34 | 0.3279 | -0.01 | +0.0071 | -0.0009 | +0.0000 | smaller |
| V | realized_variance | w_p50 | 0.93 | 0.9230 | -0.01 | +0.0020 | -0.0036 | +0.0000 | away |
| V | realized_variance | w_p99 | 6.39 | 6.9392 | +0.55 | -0.5442 | -0.0570 | +0.0000 | smaller |
| V | realized_vol | alpha | 3.30 | 3.3202 | +0.02 | -0.0152 | -0.0293 | +0.0000 | toward |
| V | no_leverage | alpha | 2.12 | 2.1006 | -0.02 | +0.0144 | -0.0090 | +0.0000 | smaller |
| V | no_leverage | appraisal_ratio | 0.30 | 0.3085 | +0.01 | -0.0035 | +0.0000 | +0.0000 | smaller |
| V | no_leverage | w_p50 | 0.93 | 0.9230 | -0.01 | +0.0020 | -0.0036 | +0.0000 | away |
| V | leverage_1.5 | alpha | 3.10 | 3.0747 | -0.03 | +0.0203 | -0.0200 | +0.0000 | smaller |
| V | leverage_1.5 | w_p50 | 0.93 | 0.9230 | -0.01 | +0.0020 | -0.0036 | +0.0000 | away |

The cells marked toward are the ones the CLI calls `revision_sized`: yes.
The cells marked away are the ones the CLI calls `revision_opposite`: yes.
<!-- timing:end -->
