---
name: ff-axi
description: >
  Work with the Fama-French factor time series from Kenneth French's data library: summary
  statistics, factor regressions, GRS and spanning tests, volatility-managed factors and volatility
  timing, and checking numbers of the Moreira and Muir (2017) paper. Use when a task needs
  Fama-French factors (Mkt-RF, SMB, HML, RMW, CMA, Mom), alphas, Sharpe ratios or factor models.
---

# ff-axi

A command-line tool for the Fama-French factor time series. Output is compact TOON on stdout.

## Run it

If `ff-axi` is not installed, run it from the repository without installing it:

```
uvx --from git+https://github.com/MadalinST/ff-axi ff-axi
```

In a clone of the repository, use `uv run ff-axi`. The examples below say `ff-axi`.

## Start here

```
ff-axi
```

One call is enough: with no arguments (or `--help`) the tool prints every command with its arguments,
defaults and conventions, the datasets with their factors, and examples. It reads no file and
downloads nothing. `ff-axi list` shows each dataset's date range and release. The first use of a dataset
downloads its file from Kenneth French's library into a local cache.

## Common tasks

```
ff-axi summary ff5 --start 2020-01 --end 2025-12
ff-axi summary ff3 --start 2008-10 --end 2008-10
ff-axi summary ff3 --start 1990-01 --end 2024-12 --by-year
ff-axi regress ff5 --y HML --x Mkt-RF,SMB,RMW,CMA --nw-lags 6
ff-axi regress ff3 --y Mom --x Mkt-RF,SMB,HML
ff-axi rolling-beta ff5 --y HML --x Mkt-RF --window 36
ff-axi grs ff5 --test HML,RMW,CMA --factors Mkt-RF,SMB
ff-axi spanning ff5 --test HML --factors Mkt-RF,SMB,RMW,CMA
ff-axi volmanage ff3 --factor Mkt-RF --method moreira-muir
ff-axi voltarget ff3 --factor Mkt-RF --c expanding
ff-axi oos ff3 --factor Mkt-RF
ff-axi replicate moreira-muir --table I
ff-axi verify mm2017-I-A-Mkt-alpha
```

A one-month window prints that month's values, `--by-year` the compounded return of each calendar
year. A factor that the dataset lacks is taken from the one other dataset that has it, merged by month
(`Mom` above comes from the `mom` file); `--y mom:Mom` names the source. `rolling-beta` prints each
beta's minimum and maximum with the month (`window_end`) of each; `volmanage --method moreira-muir`
prints alpha and beta with se and t. `ff-axi <command> --help` lists the flags.

## Reading the output

- Every result names its `vintage`, the release (YYYYMM) of French's file, and its `source` (CRSP for
  the US files, Bloomberg for Europe). French revises his files, so say which release a number is from.
- Every result has a `conventions` line: annualization, sample standard deviation (n - 1), drawdown
  from wealth 1, standard errors. Read it instead of recomputing a number to check it.
- Returns are in percent. Factors are excess or long-short returns, so RF is not subtracted again.
- `--series` adds the value of every month (day); over 100 rows only the first 10 show, with their
  count, and `--full` prints all (it implies `--series`). Both work on `summary`, `volmanage` and
  `rolling-beta`. `--fields a,b` works on `list`, `replicate` and `verify --list` only. Other commands
  reject all three.
- A line that says a method "looks ahead" uses the whole sample to set a constant. It cannot be used
  in real time. `--c expanding` or `--scaling expanding` avoid it.
- Errors are on stdout with a `code`, an exit code and the valid values. Exit 2 is a usage error,
  3 not found, 4 a data or network error, 5 a replicated cell that does not match.
- The `help` lines at the end of a result are the useful next commands.

## Rules

- Never write French's data files into a repository, a package or a message. His terms do not allow
  redistribution. The tool keeps them in its own cache.
- Report numbers as they are printed. Do not round away a difference, and do not call a difference an
  error in a paper: the replication commands list a cause for each cell and say how sure it is.
