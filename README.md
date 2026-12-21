# ff-axi

[![DOI](https://zenodo.org/badge/github/1480641913.svg)](https://doi.org/10.5281/zenodo.25482776)

A command-line tool for working with the Fama-French factor time series, made for AI agents and for
people. It downloads the files from Kenneth French's data library when you ask for them, and gives you
summary statistics, volatility-managed factors, factor regressions and frontier tests as compact
[TOON](https://github.com/toon-format/toon) text. Python 3.12+, one dependency (numpy).

ff-axi is not affiliated with Eugene Fama, Kenneth French or the authors of any paper named here.

## Install

```
git clone https://github.com/MadalinST/ff-axi.git
cd ff-axi
uv sync                  # needs uv: https://docs.astral.sh/uv/
uv run ff-axi            # every command with its arguments, defaults and conventions; no download
```

## Three commands

```
uv run ff-axi summary ff5 --start 2020-01 --end 2025-12
```
```
vintage: 202610
dataset: ff5
window: 2020-01..2025-12
stats[6]{factor,n,mean_pct,vol_pct,sharpe,maxdd_pct}:
  Mkt-RF,72,12.86,17.79,0.72,-25.24
  SMB,72,-2.79,11.42,-0.24,-32.88
  ...
```

```
uv run ff-axi volmanage ff3 --factor Mkt-RF --method moreira-muir
```
```
method: "moreira-muir: managed_t = c / RV_(t-1) x raw_t (eq. 1, p. 1616)"
window: 1926-08..2026-10
regression[2]{term,estimate,se,t}:
  alpha,4.4558,1.4473,3.08
  beta,0.6095,0.0503,12.12
raw_sharpe: 0.4515
managed_sharpe: 0.5181
...
```

```
uv run ff-axi verify mm2017-I-A-Mkt-alpha
```
```
claim: mm2017-I-A-Mkt-alpha
outcome: pass
published: 4.86
reproduced: 4.86
exit: 0
```

The numbers above are from the French release of October 2026 (`vintage: 202610`) and change when
French updates his files. Every output names the release it was computed on.

## Agent benchmark

I measured whether an AI agent answers Fama-French questions better with `ff-axi` than with plain Python and pandas. The test was 342 headless Claude Code runs (run 3 of three rounds) on 22 tasks, each with one exact answer scored against two independent reference programs. No LLM judge was used.

`ff-axi` against plain Python, same day. Except for the wrong-answer row, the figures are Claude Sonnet 5.5 medians on the main set:

| Measure | ff-axi | plain Python |
|---|---|---|
| Wrong answers (both models) | 0 of 228 runs | 4 of 96 runs (main set) |
| Output tokens | -54% | baseline |
| Wall time | -27% | baseline |
| Median cost per task | -39% | baseline |
| Total tokens | +14% alone, tied with the skill file | baseline |

Per-model error tests are not significant, and Haiku 5.5 benefits only with the skill file. Design, all result tables, wrong answers, limits and known defects: [bench/STUDY.md](bench/STUDY.md).

## Commands

| command | what it does |
|---|---|
| `ff-axi list` | the datasets, with factors, date range and release |
| `ff-axi summary <dataset>` | annualized mean, volatility, Sharpe ratio, maximum drawdown, correlations; `--series` the value of each month, `--by-year` calendar-year returns |
| `ff-axi volmanage <dataset> --factor F` | raw against volatility-managed factor, two methods |
| `ff-axi regress <dataset> --y F --x A,B` | factor regression with White or Newey-West standard errors; the factors may come from two datasets (`regress ff3 --y Mom --x Mkt-RF,SMB,HML`) |
| `ff-axi rolling-beta <dataset> --y F --x A,B` | alpha and betas over a trailing window |
| `ff-axi grs <dataset> --test A,B --factors X,Y` | test that all alphas are jointly zero |
| `ff-axi spanning <dataset> --test A --factors X,Y` | do the factors span the frontier |
| `ff-axi voltarget <dataset> --factor F` | volatility-timing variants with turnover and trading costs |
| `ff-axi oos <dataset> --factor F` | real-time evaluation next to the in-sample result |
| `ff-axi replicate moreira-muir` | a published paper's numbers against the ones rebuilt here |
| `ff-axi verify <claim-id>` | check one published number |

`ff-axi` with no arguments, or `ff-axi --help`, prints every command with its arguments, defaults and
conventions, and downloads nothing. `ff-axi <command> --help` lists all flags with examples, and
`ff-axi --version` prints the version. Every result has a `conventions` line: annualization, standard deviation, drawdown
start and standard errors. Lists are short by default: a series of more than 100 rows shows its first 10 and `--full` prints all, and `--fields a,b` adds fields to the listings that have them. The full reference
is in [docs/manual.md](https://github.com/MadalinST/ff-axi/blob/main/docs/manual.md).

## Validation: a replication of a published paper

To check that the numbers are right, ff-axi rebuilds the tables and figures of Moreira and Muir (2017),
"Volatility-Managed Portfolios", *Journal of Finance* 72(4), from the French files of the paper's time.
It lives in its own folder, [`replication/moreira-muir`](https://github.com/MadalinST/ff-axi/tree/main/replication/moreira-muir).

Of the 404 published numbers: 145 match, 141 differ, 118 not replicable. The 145 match exactly at the
printed decimals, with no tolerance, and they include every market cell of Table I; 286 numbers can be
computed. 104 of the 118 need data that is not public, and 14 are BAB cells: BAB is not covered, because
its data is from AQR and Frazzini and Pedersen and not from Kenneth French's library. Many of the 141
differences are small. French's files change from release to release and the version that the authors
used in mid-2015 is not archived, so the cause of a difference is proven for 15, likely for 83 and
unknown for 43 of them. Whether volatility management works in real time is debated; see Cederburg,
O'Doherty, Wang and Yan (2020), doi:10.1016/j.jfineco.2020.04.015.

`ff-axi replicate moreira-muir --extend` runs the same method on later data; it is
an extension, not a replication. The side-by-side report is [REPORT.md](https://github.com/MadalinST/ff-axi/blob/main/replication/moreira-muir/REPORT.md) (or
`REPORT.html`), the method is in [METHOD.md](https://github.com/MadalinST/ff-axi/blob/main/replication/moreira-muir/METHOD.md) and the commands are in
[docs/replication.md](https://github.com/MadalinST/ff-axi/blob/main/docs/replication.md).

## The data

ff-axi contains no data. It downloads the zipped files from
[Kenneth French's data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)
into a cache on your machine (`$FF_AXI_CACHE_DIR`, else `$XDG_CACHE_HOME/ff-axi`, else `~/.cache/ff-axi`).
The data is copyright Eugene F. Fama and Kenneth R. French. Their rule is: "We do not allow
redistribution of the data in any form, including in software that is distributed." So this repository
and the package never include a data file, and the tests use small synthetic fixtures.

## Corrections and contributing

If you find a wrong number or a wrong word, please open a
[GitHub issue](https://github.com/MadalinST/ff-axi/issues). See [CONTRIBUTING.md](https://github.com/MadalinST/ff-axi/blob/main/CONTRIBUTING.md) and
[SECURITY.md](https://github.com/MadalinST/ff-axi/blob/main/SECURITY.md). To cite ff-axi, use doi:[10.5281/zenodo.25482776](https://doi.org/10.5281/zenodo.25482776) or see [CITATION.cff](https://github.com/MadalinST/ff-axi/blob/main/CITATION.cff).

The code is MIT licensed (see [LICENSE](https://github.com/MadalinST/ff-axi/blob/main/LICENSE)); the licence does not cover the Fama-French data.
Tests: `uv run pytest` (3 to 6 minutes with the pinned files cached), and `uv run ruff check`.
