# Contributing

Corrections are welcome, most of all a wrong number or a wrong word in the replication. Please open a
[GitHub issue](https://github.com/MadalinST/ff-axi/issues) first and say which cell, file or sentence.

## Setup

```
git clone https://github.com/MadalinST/ff-axi.git
cd ff-axi
uv sync
uv run pytest            # 3 to 6 minutes with the pinned files cached, a few more without
uv run ruff check
uv run ruff format --check
```

## Rules

- Never commit a market data file. The Fama-French files are copyright Fama and French, who do not
  allow redistribution. Tests use small synthetic fixtures. `.gitignore` already keeps `*.zip`, `*.xls`,
  `*.xlsx` and `*.csv` out, apart from a few named exceptions.
- A reproduced value is compared at the printed decimals with no tolerance. Do not add one.
- Do not change a computed number without saying why. `replication/moreira-muir/update_golden.py` and
  `update_claims.py` rewrite the recorded values; the diff shows what moved.
- `REPORT.md` and `REPORT.html` are generated: change the code and run
  `uv run ff-axi replicate moreira-muir --report`, not the files.
- Keep the wording about the paper factual: what is printed, what is reproduced, how sure the cause is.
