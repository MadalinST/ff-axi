"""The text of the home view and of `ff-axi --help`: each command with its arguments, defaults and
conventions, in one call. It reads no data file, so it never downloads.

tests/test_guide.py keeps it true: every command is here, every flag it names exists, every required
option is named, and the defaults are the ones in the code.
"""

from __future__ import annotations

from .data import DATASETS, DatasetInfo
from .frontier_commands import DEFAULT_WINDOW
from .timing_commands import INITIAL_MONTHS
from .toon import Table, encode

USAGE = (
    "ff-axi COMMAND [DS] [options]; DS is a dataset id. Output is TOON on stdout, returns are "
    "percent, every result names its vintage (French release) and has one `conventions` line. "
    "Errors give a code, an exit code (2 usage, 3 not found, 4 data) and the valid values."
)

COMMANDS = f"""\
commands:
  list
      datasets with date range and release; downloads each file once (this view does not)
  summary DS [--series] [--by-year] [--full]
      annualized mean, vol, Sharpe, max drawdown, correlations; a one-month window prints that
      month's values; --by-year compounded calendar-year returns with the best and worst year
  volmanage DS --factor F [--method rolling|moreira-muir] [--c full|expanding] [--series] [--full]
      raw against volatility-managed factor. rolling (default): --window N=12, --scaling
      expanding|full, --max-leverage L, --min-months N=36. moreira-muir: the 2017 paper's method on
      daily data (ff3, ff5, mom), alpha and beta with se and t; c from the whole sample unless
      --c expanding
  regress DS --y F --x A,B,... [--nw-lags L]
      OLS of F on A,B: alpha x12, betas, White and Newey-West se and t, R2; default lags
      floor(4 (N / 100)^(2/9)), 0 gives White
  rolling-beta DS --y F --x A,B,... [--window N] [--series] [--full]
      the regression on each trailing window (default {DEFAULT_WINDOW["months"]} months or \
{DEFAULT_WINDOW["days"]} days)
      the min and max of each beta come with the window_end month
  grs DS --test A,B,... --factors X,Y,...
      Gibbons-Ross-Shanken F test that the alphas of A,B on X,Y are jointly zero
  spanning DS --test A,B,... --factors X,Y,...
      Huberman-Kandel and Kan-Zhou tests that X,Y span A,B; needs a dataset with RF
  voltarget DS --factor F [--c full|expanding] [--max-leverage L]
      the paper's weight variants, turnover, alpha after trading costs; ff3, ff5, mom
  oos DS --factor F [--initial-months N]
      real-time managed-factor investor; default {INITIAL_MONTHS} months of history
  replicate moreira-muir [--table I..VII] [--figure 1..7] [--report] [--extend] [--full]
      the 2017 paper cell by cell: pass, differ or not replicable
  verify CLAIM_ID | --list [--table T] [--full]
      check one published number, e.g. mm2017-I-A-Mkt-alpha"""

OUTPUT = (
    "output: --series adds the value of every month or day (summary, volmanage, rolling-beta, "
    "replicate --figure 2|3); over 100 rows only the first 10 show, with their count; --full shows "
    "all and implies --series; on list, replicate and verify --list it shows every field, and "
    "--fields A,B adds fields."
)

COMMON = (
    "--start YYYY-MM --end YYYY-MM (inclusive, also for daily data) work on every command but "
    "list, replicate and verify; --refresh re-downloads; `ff-axi COMMAND --help` lists all flags."
)

FACTORS = (
    "two datasets in one regression: a factor that DS lacks comes from the one other dataset of "
    "its region and frequency that has it, merged by month or day (regress ff3 --y Mom --x "
    "Mkt-RF,SMB,HML); else write dataset:factor (--y mom:Mom). RF is not a factor."
)

CONVENTIONS = (
    "conventions: mean x12 and vol x sqrt12 (x252, sqrt252 for -daily); vol is the sample sd "
    "(n-1); Sharpe is mean / vol, RF is not subtracted (factors are excess returns); max drawdown "
    "is on compounded wealth that starts at 1; alpha is the intercept x12; se are White (HC1) or "
    "Newey-West."
)

EXAMPLES = """\
examples:
  ff-axi summary ff3 --start 2008-10 --end 2008-10
  ff-axi summary ff3 --start 1990-01 --end 2024-12 --by-year
  ff-axi regress ff3 --y Mom --x Mkt-RF,SMB,HML --nw-lags 6
  ff-axi grs ff5 --test HML,RMW,CMA --factors Mkt-RF,SMB
  ff-axi volmanage ff3 --factor Mkt-RF --method moreira-muir"""


def _row(info: DatasetInfo) -> list[str]:
    daily = DATASETS.get(f"{info.id}-daily")
    return [info.id, info.region, "/".join(info.factors), daily.id if daily else "no"]


def datasets() -> str:
    rows = [_row(i) for i in DATASETS.values() if not i.is_daily]
    return encode([("datasets", Table(["id", "region", "factors", "daily"], rows))])


def guide() -> str:
    """Everything after the identity lines."""
    return f"{datasets()}\n{COMMANDS}\n{OUTPUT}\n{COMMON}\n{FACTORS}\n{CONVENTIONS}\n{EXAMPLES}"
