# Result files of ballast, copied for checking

ballast is another public replication of Moreira and Muir (2017), Table I. It is a comparison here and
never a target: the published paper, in `../targets.csv`, is the only target.

- Source: https://github.com/mal0ware/ballast, commit `96fa404758460215405888c1b7bd2ff59ec4c7fd`
- License: MIT, Copyright (c) 2026 Mal0ss; see `LICENSE` in this directory.

The files below are byte-for-byte copies from that commit. Do not edit them. They hold ballast's
regression results and the checksums of its inputs, and no Fama-French returns.

| file here | file in ballast | SHA-256 |
|---|---|---|
| `table1_paper_sample.csv` | `results/table1_paper_sample.csv` | `742ccdabcb74db27744038a240aa88ac84359c7ac17284b6e6065a1c34b7b494` |
| `table1_differences.csv` | `results/table1_differences.csv` | `fea2c618963fc18faff6504bdffec1e324b5baff8a619365bd3918f97282685b` |
| `data_vintage.json` | `results/data_vintage.json` | `48ed9c80e0ed295327a4f9782ee0aba4281208f58f85507b8d588f17e3368923` |

ff-axi does not read these files. It reads `../ballast_table1.json`, which holds the 42 French-factor cells
of Panel A. `tests/test_ballast.py` checks that file against these copies: the checksums, the 42
values and the 42 `differs` flags, 28 of them true. Names differ as follows: MKT is Mkt, MOM is Mom,
nobs is N, r2 is R2 and rmse is RMSE. To check the copies by hand, run `sha256sum *.csv *.json`.
