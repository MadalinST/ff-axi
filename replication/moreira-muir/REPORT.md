# Moreira and Muir (2017), replication report

404 published cells: 286 computed, of which 145 PASS and 141 FAIL; 118 NOT_REPLICABLE and 0 NOT_IMPLEMENTED.

PASS means that the reproduced value, rounded to the printed decimals, equals the published value exactly. There is no tolerance. This is not a full replication.

145 of the 286 computed cells match exactly. Of the 118 cells that are not computed, 104 need data that is not public and 14 are BAB cells: BAB is not covered, because its data is from AQR and Frazzini and Pedersen and not from Kenneth French's library. Kenneth French's files change from release to release, and the version that the authors used in mid-2015 is not archived. Whether volatility management works in real time is debated; see Cederburg, O'Doherty, Wang and Yan (2020), doi:10.1016/j.jfineco.2020.04.015.

Corrections are welcome as GitHub issues: <https://github.com/MadalinST/ff-axi/issues>

| table | page | cells | PASS | FAIL | NOT_REPLICABLE | NOT_IMPLEMENTED |
|---|---|---|---|---|---|---|
| I | 1619 | 90 | 31 | 23 | 36 | 0 |
| II | 1622 | 90 | 23 | 43 | 24 | 0 |
| III | 1624 | 48 | 24 | 6 | 18 | 0 |
| IV | 1625 | 35 | 7 | 28 | 0 | 0 |
| V | 1626 | 56 | 35 | 11 | 10 | 0 |
| VI | 1630 | 40 | 9 | 16 | 15 | 0 |
| VII | 1631 | 45 | 16 | 14 | 15 | 0 |
| all | - | 404 | 145 | 141 | 118 | 0 |

## The paper and how to rerun this

- Paper: Moreira and Muir (2017), J. Finance 72(4) 1611-1644, doi:10.1111/jofi.12513
- The published Journal of Finance version is the only target: <https://doi.org/10.1111/jofi.12513>
- Free NBER working paper: <https://www.nber.org/papers/w22208> - it is an earlier version and some of its numbers differ, so a mismatch with it means nothing here.
- Published values: `replication/moreira-muir/targets.csv`, with the page of each.
- Method and evidence: `replication/moreira-muir/METHOD.md`.

This command rewrites both report files from the pinned inputs:

```
uv run ff-axi replicate moreira-muir --report
```

## Data vintage and checksums

CRSP vintage 201509. Source: CRSP via Kenneth R. French data library, Wayback Machine captures. Each file is checked on every run.

| id | SHA-256 | source URL |
|---|---|---|
| ff3_daily_201509 | `50c21aa85da2fadc46a5ea47be6df34545b3679e40dfd1a3054e61f1f6406e5e` | <https://web.archive.org/web/20151120080654id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip> |
| ff3_monthly_201509 | `095f419829ac513de3a6f2e4cdf00cd2b664e51769523600693750c0612c5f81` | <https://web.archive.org/web/20151120083153id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip> |
| mom_daily_201509 | `db3537b455b717a439e1fa9508f1a7fba16a2157bc6007c1db929130ead5cf37` | <https://web.archive.org/web/20151117165912id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_daily_CSV.zip> |
| mom_monthly_201509 | `53b1dfba3f3fccd47203002a51fc9fcc6c86aa5b3715ab5c6c2c921dc41ade5f` | <https://web.archive.org/web/20151117213821id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_CSV.zip> |
| ff5_daily_201509 | `ac06bfb424ceda48748c08eedcf4367500a1d6292b6a6db77f8554a5e734b08b` | <https://web.archive.org/web/20151120060155id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_daily_CSV.zip> |
| ff5_monthly_201509 | `970da258f5d9cbd840940f340533b1a2bbc7155d985e7973c551fc02f0c46a2c` | <https://web.archive.org/web/20151120080628id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip> |

## Where every table and figure stands

Tables: 145 of 286 computed cells match. Of the 141 that differ, the cause is proven for 15, likely for 83 and unknown for 43. Figures: the text prints 11 numbers for them, of which 2 match exactly; 4 give the printed number when rounded as coarsely as the text does.

Proven: shown by the data or by the paper's own printed numbers. Likely: it fits the evidence, but is not shown to be true. Unknown: no cause found. A miss is counted in units of the last printed digit and is a FAIL whatever its size. Cells without public data are not counted here. A figure that is compared by eye has no pass or fail.

| part | page | numbers compared | match | differ | off by one unit | largest miss, units | where | cause proven | cause likely | cause unknown | why |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Table I | 1619 | 54 | 31 | 23 | 8 | 45 | A CMA RMSE | 0 | 18 | 5 | The French files of mid-2015 are not archived, and the older and newer ones differ by about the size of the misses. All market cells match. |
| Table II | 1622 | 66 | 23 | 43 | 5 | 195 | A FF3 RMSE | 2 | 30 | 11 | The market column matches. The printed FF3 and FF3 Mom columns need other weights than the full-sample ones; the five-factor columns need other input files. |
| Table III | 1624 | 30 | 24 | 6 | 6 | 1 | RMW R2 | 0 | 6 | 0 | Only RMW and CMA differ, from the five-factor files as in Table I. |
| Table IV | 1625 | 35 | 7 | 28 | 2 | 73 | leverage_1.5 breakeven_bps | 11 | 7 | 10 | Printed values that do not agree with each other: two alphas in opposite order in Tables IV and V, a turnover that repeats another row and a mean return that the paper's other numbers rule out. The two capped rows are slightly low, cause open. |
| Table V | 1626 | 46 | 35 | 11 | 6 | 55 | A realized_variance w_p99 | 2 | 1 | 8 | Small misses. Two baseline ratios do not agree with the paper's own Tables I and II. The capped rows and the 99th percentile are open. |
| Table VI | 1630 | 25 | 9 | 16 | 4 | 272 | FF5 RMSE | 0 | 12 | 4 | The same portfolios as in Table II, with the same causes. |
| Table VII | 1631 | 30 | 16 | 14 | 3 | 43 | CMA RMSE | 0 | 9 | 5 | The authors' component also holds factors that are not public, and the five-factor files differ. |
| Figure 1 | 1613 | by eye | - | - | - | - | - | - | - | - | Plot only. By eye all bars look the same. |
| Figure 2 | 1617 | by eye | - | - | - | - | - | - | - | - | Plot only. By eye the same; the currency carry line is missing, its data is not public. |
| Figure 3 | 1620 | 2 | 0 | 2 | 0 | 1497 | managed_end_value | 0 | 2 | 0 | By eye the same. The text prints round numbers, and both end values round to them. |
| Figure 4 | 1628 | 5 | 1 | 4 | 0 | 14 | gain_unrestricted | 1 | 1 | 2 | Proven: the printed formula cannot give 60 percent without a limit on these returns. The 65 percent comes from rounded ratios (likely). The capped lines have the paper's shape at a lower level. What the authors computed instead is unknown. |
| Figure 5 | 1632 | 3 | 1 | 2 | 1 | 6 | weight_fall_on_impact | 0 | 2 | 0 | The shape of the weight is the same. The text says one lag and the note two; with one lag the fall rounds to the number of the text. The 12 months are printed as a rough number. |
| Figure 6 | 1634 | 1 | 0 | 1 | 0 | 16 | market_alpha_significant_up_to_months | 0 | 0 | 1 | Fama-French + Momentum looks the same, and the market does with blocks from 1927-01. The 18 months of the text do not agree with the paper's own plot either. |
| Figure 7 | 1639 | by eye | - | - | - | - | - | - | - | - | Not built: four simulated equilibrium models. |

## The paper's figures

The paper prints its figures as plots without their numbers, so the lines are compared by eye only and have no pass or fail. Open the page of the paper that is named with each figure next to the drawing here. The months are the paper's, to 2015-04, on the same archived files as the tables.

### Numbers that the text prints about the figures

PASS means that the value rounded to the printed decimals is the printed number, with no tolerance. The text prints most of these as round numbers (about, around). same_round_number says whether the value gives that number when it is rounded as coarsely; it decides nothing.

| figure | page | quantity | printed | published | reproduced | unrounded | diff | status | same_round_number |
|---|---|---|---|---|---|---|---|---|---|
| 3 | 1618 | buy_and_hold_end_value | about $4,000 | 4000 | 4344 | 4344.2255 | 344 | FAIL | yes |
| 3 | 1618 | managed_end_value | around $20,000 | 20000 | 21497 | 21497.0488 | 1497 | FAIL | yes |
| 4 | 1627 | gain_unrestricted | around 60% | 60 | 46 | 46.3028 | -14 | FAIL | no |
| 4 | 1627 | gamma_at_target_1.0 | risk-aversion about 2.2 | 2.2 | 2.2 | 2.2343 | 0 | PASS | yes |
| 4 | 1627 | gain_cap_1.5_target_1.0 | about 45% | 45 | 31 | 31.0253 | -14 | FAIL | no |
| 4 | 1627 | gain_cap_1_target_0.6 | about 50% | 50 | 36 | 35.5964 | -14 | FAIL | no |
| 4 | 1621 | gain_from_sharpe_ratios | 65% | 65 | 62 | 61.5291 | -3 | FAIL | no |
| 5 | 1632 | weight_fall_on_impact | by 50% on impact | 50 | 44 | 43.9127 | -6 | FAIL | no |
| 5 | 1633 | months_weight_below_average | roughly 12 months | 12 | 13 | 13 | 1 | FAIL | no |
| 5 | 1633 | sample_autocorrelation_12_months | larger than 0.2 | 0.2 | 0.5 | 0.4507 | - | PASS | yes |
| 6 | 1633 | market_alpha_significant_up_to_months | up to 18 months | 18 | 2 | 2 | -16 | FAIL | no |

### Figure 1 (p. 1613): Sorts on the previous month's volatility

*Chart (Figure 1 rebuilt; compare with p. 1613 of the paper): see REPORT.html. Its numbers are in the tables below.*

By eye, against p. 1613: All five bars of the average return, the standard deviation and the recession panel look the same as on the page. In the E[R]/Var(R) panel the paper's bars stand at whole numbers (7, 5, 3, 2, 1), which are the values here rounded to whole numbers.

- Market months of Table I in five equal groups by RV_(t-1), the variance of the month before.
- Mean and standard deviation are monthly x 12 and x sqrt(12); their ratio uses annual fractions; the recession dummy is that of Table III, for month t.

`buckets`:

| bucket | N | mean_pct | sd_pct | mean_over_variance | p_recession |
|---|---|---|---|---|---|
| Low Vol | 213 | 8.27 | 10.76 | 7.14 | 0.103 |
| 2 | 213 | 8.36 | 13.55 | 4.55 | 0.103 |
| 3 | 213 | 6.75 | 14.38 | 3.26 | 0.127 |
| 4 | 213 | 5.94 | 18.34 | 1.77 | 0.178 |
| High Vol | 213 | 9.78 | 30.22 | 1.07 | 0.423 |

### Figure 2 (p. 1617): Time series of volatility by factor

*Chart (Figure 2 rebuilt; compare with p. 1617 of the paper): see REPORT.html. Its numbers are in the tables below.*

By eye, against p. 1617: The market peaks of October 1987 and 2008 reach just under 80 in both, momentum stands out in 1939 in both, and every series rises in the shaded recessions.

- Square root of 252 times the variance of the month's daily returns, percent a year.
- Missing against the paper: the currency carry series, whose daily data is not public. The paper does not print how it annualizes; its highest values are just under 80.

`volatility`:

| factor | first | last | months | median | highest | highest_month |
|---|---|---|---|---|---|---|
| Mkt | 1926-07 | 2015-04 | 1066 | 11 | 79.2 | 1987-10 |
| SMB | 1926-07 | 2015-04 | 1066 | 6 | 49.8 | 1987-10 |
| HML | 1926-07 | 2015-04 | 1066 | 5.7 | 41.4 | 1933-03 |
| Mom | 1926-11 | 2015-04 | 1062 | 7 | 63.7 | 1939-09 |
| RMW | 1963-07 | 2015-04 | 622 | 3.8 | 30.1 | 2000-04 |
| CMA | 1963-07 | 2015-04 | 622 | 4.2 | 26.5 | 2001-01 |

### Figure 3 (p. 1620): Cumulative returns to the volatility-managed market return

*Chart (Figure 3 rebuilt; compare with p. 1620 of the paper): see REPORT.html. Its numbers are in the tables below.*

By eye, against p. 1620: Both lines of the top panel, the 1932 low of the market at about 0.16 of its peak and the 1942 low of the managed series near 0.44 look the same as on the page.

- The managed series of Table I. The text calls the cumulative returns nominal (p. 1618), so the Treasury bill return is added to both excess returns before compounding.
- One-year returns are the sum of 12 monthly excess returns, the mean times 12. That they are excess returns is a reading: only the cumulative returns are called nominal.

`end_values_and_extremes`:

| strategy | end_value | one_year_low | low_month | one_year_high | high_month | deepest_share_of_peak | deepest_month |
|---|---|---|---|---|---|---|---|
| buy_and_hold | 4344 | -0.964 | 1932-06 | 1.16 | 1933-06 | 0.163 | 1932-06 |
| managed | 21497 | -0.526 | 1969-11 | 0.885 | 1943-04 | 0.435 | 1942-04 |

`growth_of_1`:

| month | buy_and_hold | managed |
|---|---|---|
| 1926-08 | 1.03 | 1.06 |
| 1930-12 | 1.19 | 2.76 |
| 1940-12 | 1.52 | 2.59 |
| 1950-12 | 5.28 | 11.9 |
| 1960-12 | 22.12 | 61.36 |
| 1970-12 | 48.3 | 215.99 |
| 1980-12 | 115.96 | 453.44 |
| 1990-12 | 385.9 | 1598.47 |
| 2000-12 | 1891.91 | 9214.35 |
| 2010-12 | 2407.36 | 14374.27 |
| 2015-04 | 4344.23 | 21497.05 |

### Figure 4 (p. 1628): Utility benefits and leverage constraints

*Chart (Figure 4 rebuilt; compare with p. 1628 of the paper): see REPORT.html. Its numbers are in the tables below.*

By eye, against p. 1628: Shape: the same. The line without a limit is flat, the capped lines start on it, dip near 0.3 and 0.5, recover and then fall towards zero. Level: the paper's lines are higher, by about 15 points without a limit.

- equal_volatility: sigma_t^2 is RV_(t-1) times the constant that gives the uncapped timed portfolio the volatility of buy and hold: w_t = w c / RV_(t-1) with the c of eq. 1. Footnote 13 (p. 1627): the investor holds only the volatility-managed portfolio.
- raw_variance: sigma_t^2 is the realized variance itself, 22 times the variance of the month's daily returns, with no constant: the formula of the Figure 4 note taken literally.
- The paper does not say how sigma_t^2 is brought to the scale of sigma^2. The first reading is compared with the text. The second one is shown beside it: without a limit it loses utility, because months of very low variance get very large weights, so it cannot be what is plotted. No number of the text passes under one reading and fails under the other.
- Proven: the 60 percent without a limit cannot come from the printed formula on these returns. For any scale of the timed weight the gain is at most the squared ratio of the two Sharpe ratios less one, 51.7 percent here and at most 54.0 percent from the Sharpe ratios that Table II prints, over their whole rounding range. What the authors computed instead is unknown.
- The 65 percent of Section I.D follows from rounded numbers: (0.34 / 0.42)^2 is 65.5 percent, with the appraisal ratio of the text (p. 1620). Unrounded it is 61.5 percent.

`readings`:

| quantity | printed_page | equal_volatility | raw_variance |
|---|---|---|---|
| gain_unrestricted | 1627 | 46.3 | -259.16 |
| gain_cap_1.5_target_1.0 | 1627 | 31.03 | 37.43 |
| gain_cap_1_target_0.6 | 1627 | 35.6 | 39.97 |

`highest_possible_unrestricted_gain`:

| from | gain_pct |
|---|---|
| these data, any scale of the timed weight | 51.68 |
| the Sharpe ratios 0.42 and 0.51 of Table II | 54 |

`gain_pct`:

| target_weight | risk_aversion | equal_volatility__unrestricted | equal_volatility__leverage_1.5 | equal_volatility__no_leverage | raw_variance__unrestricted | raw_variance__leverage_1.5 | raw_variance__no_leverage |
|---|---|---|---|---|---|---|---|
| 0.05 | 44.69 | 46.3 | 46.3 | 46.3 | -259.16 | -251.7 | -244.46 |
| 0.1 | 22.34 | 46.3 | 46.3 | 44.5 | -259.16 | -238.13 | -202.24 |
| 0.15 | 14.9 | 46.3 | 44.5 | 41.56 | -259.16 | -202.24 | -92.72 |
| 0.2 | 11.17 | 46.3 | 42.57 | 38.87 | -259.16 | -123.02 | -29.99 |
| 0.25 | 8.94 | 46.3 | 40.3 | 36.35 | -259.16 | -65.51 | -1.93 |
| 0.3 | 7.45 | 46.3 | 38.87 | 35.88 | -259.16 | -29.99 | 21.65 |
| 0.35 | 6.38 | 46.3 | 37.47 | 37.66 | -259.16 | -11.11 | 33.86 |
| 0.4 | 5.59 | 46.3 | 35.3 | 39.94 | -259.16 | 7.71 | 39.93 |
| 0.45 | 4.97 | 46.3 | 35.88 | 39.96 | -259.16 | 21.65 | 42.51 |
| 0.5 | 4.47 | 46.3 | 37.15 | 39.96 | -259.16 | 31.06 | 43.58 |
| 0.55 | 4.06 | 46.3 | 38.57 | 38.17 | -259.16 | 35.85 | 42.46 |
| 0.6 | 3.72 | 46.3 | 39.94 | 35.6 | -259.16 | 39.93 | 39.97 |
| 0.65 | 3.44 | 46.3 | 39.99 | 32.28 | -259.16 | 41.99 | 38.23 |
| 0.7 | 3.19 | 46.3 | 40.03 | 28.3 | -259.16 | 43.1 | 36.17 |
| 0.75 | 2.98 | 46.3 | 39.96 | 24.75 | -259.16 | 43.58 | 33.64 |
| 0.8 | 2.79 | 46.3 | 38.97 | 21.71 | -259.16 | 42.99 | 30.58 |
| 0.85 | 2.63 | 46.3 | 37.25 | 18.51 | -259.16 | 41.64 | 27.7 |
| 0.9 | 2.48 | 46.3 | 35.6 | 15.44 | -259.16 | 39.97 | 25.32 |
| 0.95 | 2.35 | 46.3 | 33.55 | 12.55 | -259.16 | 38.88 | 22.76 |
| 1 | 2.23 | 46.3 | 31.03 | 9.66 | -259.16 | 37.43 | 20.01 |
| 1.05 | 2.13 | 46.3 | 28.3 | 6.92 | -259.16 | 36.17 | 17.31 |
| 1.1 | 2.03 | 46.3 | 25.87 | 4.66 | -259.16 | 34.58 | 14.93 |
| 1.15 | 1.94 | 46.3 | 23.71 | 2.9 | -259.16 | 32.67 | 12.94 |
| 1.2 | 1.86 | 46.3 | 21.71 | 1.65 | -259.16 | 30.58 | 11.63 |
| 1.25 | 1.79 | 46.3 | 19.54 | 0.5 | -259.16 | 28.5 | 10.52 |
| 1.3 | 1.72 | 46.3 | 17.48 | -0.52 | -259.16 | 26.92 | 9.64 |
| 1.35 | 1.66 | 46.3 | 15.44 | -1.29 | -259.16 | 25.32 | 8.88 |
| 1.4 | 1.6 | 46.3 | 13.48 | -1.8 | -259.16 | 23.57 | 8.19 |
| 1.45 | 1.54 | 46.3 | 11.66 | -2.17 | -259.16 | 21.91 | 7.63 |
| 1.5 | 1.49 | 46.3 | 9.66 | -2.59 | -259.16 | 20.01 | 7.08 |

### Figure 5 (p. 1632): Dynamics of the risk-return trade-off

*Chart (Figure 5 rebuilt; compare with p. 1632 of the paper): see REPORT.html. Its numbers are in the tables below.*

By eye, against p. 1632: The variance and the weight have the same shape, and the weight starts a little over 40 percent down on the page too. The paper's weight recovers more slowly in the first half year and its bands are wider. The expected return differs: the paper's line starts slightly above zero and the one here slightly below, both far inside the bands.

- Monthly VAR of log realized variance, the excess market return and log CAPE, 1926-07 to 2015-04, N 1066. One-standard-deviation shock to variance, ordered first so that it moves the two others in the same month (p. 1632). CAPE in logs follows the drafts of 2015 (p. 14) and 2016 (p. 13).
- The paper gives two lag counts: the text says one (p. 1631) and the figure note two (p. 1632). The note is used. With one lag the weight falls by 49.9 percent on impact.
- The weight is E[R] / Var relative to its average, with the sample mean return as average; the expected variance is the exponential of the expected log. Bands: 1000 draws of the residuals, seed 2017.

`responses`:

| month | variance | variance_low | variance_high | mean | mean_low | mean_high | weight | weight_low | weight_high | weight_one_lag |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | -0.0133 | -0.0505 | 0.026 | -0.4391 | -0.7611 | -0.0766 | -0.4988 |
| 2 | 0.9106 | 0.801 | 1.032 | 0.0104 | -0.0164 | 0.0363 | -0.2131 | -0.4605 | 0.0412 | -0.214 |
| 3 | 0.7118 | 0.6083 | 0.8025 | 0.0107 | -0.0063 | 0.0281 | -0.1536 | -0.3193 | 0.0395 | -0.1216 |
| 6 | 0.4096 | 0.3005 | 0.5103 | 0.0069 | -0.0025 | 0.0169 | -0.0917 | -0.21 | 0.0439 | -0.0145 |
| 9 | 0.2358 | 0.1438 | 0.3245 | 0.0053 | 0.0004 | 0.011 | -0.0411 | -0.1186 | 0.0416 | 0.0221 |
| 12 | 0.1353 | 0.0652 | 0.2079 | 0.0043 | 0.0016 | 0.0077 | -0.0095 | -0.057 | 0.0456 | 0.0341 |
| 18 | 0.0405 | 0.0013 | 0.0822 | 0.0032 | 0.002 | 0.0063 | 0.0214 | -0.0009 | 0.0668 | 0.0377 |
| 24 | 0.0063 | -0.0221 | 0.0315 | 0.0027 | 0.0013 | 0.0058 | 0.0317 | 0.0107 | 0.0738 | 0.0359 |
| 36 | -0.01 | -0.0331 | 0.0061 | 0.0023 | 0.0008 | 0.0046 | 0.0338 | 0.0108 | 0.0703 | 0.0313 |

`autocorrelation_of_log_variance_12_months`:

| source | value |
|---|---|
| implied by the VAR | 0.1216 |
| sample | 0.4507 |

Extra input: Robert J. Shiller, online data (ie_data.xls), Wayback Machine capture.

| id | SHA-256 | source URL |
|---|---|---|
| shiller_cape_201505 | `8d277dfe8796d83639c1e7c56ead89e0e3aa3b658df8bd7224452e28f30ef968` | <https://web.archive.org/web/20150531062120id_/http://www.econ.yale.edu/%7eshiller/data/ie_data.xls> |

### Figure 6 (p. 1634): Results by rebalancing period

*Chart (Figure 6 rebuilt; compare with p. 1634 of the paper): see REPORT.html. Its numbers are in the tables below.*

By eye, against p. 1634: Fama-French + Momentum looks the same. For the market the dotted line, with blocks from 1927-01, follows the paper's line and the solid one does not, so the authors' blocks probably started there (likely, not stated in the paper).

- Eq. 6 (p. 1633): the weight is c / RV of the month before the block, held for the whole block; blocks do not overlap, returns compound within a block, and alpha and the appraisal ratio are annualized. c gives the managed blocks the volatility of the unmanaged ones. Robust standard errors, 90 percent bands.
- The paper does not say in which month the first block starts. The blocks here start with the sample of each portfolio in Tables I and II. The dotted line starts all blocks in 1927-01, the first month of the momentum portfolio. With few blocks the start matters.
- The two lower right panels of the paper, Fama-French and Fama-French + Momentum, show the same line, and its first point near 0.7 is the 0.69 of the momentum portfolio in Table II, not the 0.50 of Fama-French. So the Fama-French panel looks like a copy (seen on the page).
- The text says that the market alpha differs from zero at 10 percent for up to 18 months. On the paper's own plot the lower band is below zero at 6 and at 18 months, as it is here with blocks from 1927-01.

`horizons`:

| portfolio | blocks_from | months_held | N | alpha | alpha_se | appraisal_ratio | different_from_zero_10pct |
|---|---|---|---|---|---|---|---|
| Mkt | first month | 1 | 1065 | 4.87 | 1.56 | 0.328 | yes |
| Mkt | first month | 2 | 532 | 4.46 | 1.76 | 0.277 | yes |
| Mkt | first month | 3 | 355 | 1.97 | 1.35 | 0.161 | no |
| Mkt | first month | 4 | 266 | 2.62 | 1.68 | 0.169 | no |
| Mkt | first month | 6 | 177 | 2.61 | 1.48 | 0.191 | yes |
| Mkt | first month | 9 | 118 | 1.54 | 1.6 | 0.108 | no |
| Mkt | first month | 12 | 88 | 4.01 | 1.35 | 0.251 | yes |
| Mkt | first month | 15 | 71 | 1.98 | 1.5 | 0.116 | no |
| Mkt | first month | 18 | 59 | 2.21 | 1.62 | 0.133 | no |
| Mkt | first month | 21 | 50 | -0.02 | 1.24 | -0.002 | no |
| Mkt | first month | 24 | 44 | 2.38 | 1.38 | 0.131 | yes |
| Mkt | first month | 27 | 39 | 1.24 | 1.17 | 0.089 | no |
| Mkt | first month | 30 | 35 | 1 | 0.85 | 0.07 | no |
| Mkt | 1927-01 | 1 | 1060 | 4.83 | 1.56 | 0.325 | yes |
| Mkt | 1927-01 | 2 | 530 | 4.42 | 1.76 | 0.262 | yes |
| Mkt | 1927-01 | 3 | 353 | 4.36 | 2.02 | 0.233 | yes |
| Mkt | 1927-01 | 4 | 265 | 3.06 | 1.57 | 0.205 | yes |
| Mkt | 1927-01 | 6 | 176 | 2.82 | 1.81 | 0.176 | no |
| Mkt | 1927-01 | 9 | 117 | 3.53 | 1.44 | 0.204 | yes |
| Mkt | 1927-01 | 12 | 88 | 2.75 | 1.41 | 0.192 | yes |
| Mkt | 1927-01 | 15 | 70 | 2.61 | 1.38 | 0.16 | yes |
| Mkt | 1927-01 | 18 | 58 | 2.44 | 1.75 | 0.143 | no |
| Mkt | 1927-01 | 21 | 50 | 1.22 | 1.51 | 0.079 | no |
| Mkt | 1927-01 | 24 | 44 | 1.4 | 1.4 | 0.072 | no |
| Mkt | 1927-01 | 27 | 39 | 1.28 | 1.03 | 0.092 | no |
| Mkt | 1927-01 | 30 | 35 | -0.06 | 1.14 | -0.003 | no |
| FF3 | first month | 1 | 1065 | 4.39 | 0.95 | 0.467 | yes |
| FF3 | first month | 2 | 532 | 3.31 | 1.1 | 0.329 | yes |
| FF3 | first month | 3 | 355 | 1.6 | 0.96 | 0.193 | yes |
| FF3 | first month | 4 | 266 | 1.69 | 1.14 | 0.171 | no |
| FF3 | first month | 6 | 177 | 1.95 | 1.12 | 0.212 | yes |
| FF3 | first month | 9 | 118 | 1.78 | 0.99 | 0.201 | yes |
| FF3 | first month | 12 | 88 | 2.93 | 1.12 | 0.314 | yes |
| FF3 | first month | 15 | 71 | 2.52 | 1.08 | 0.241 | yes |
| FF3 | first month | 18 | 59 | 1.63 | 1.38 | 0.143 | no |
| FF3 | first month | 21 | 50 | 1.82 | 1.25 | 0.154 | no |
| FF3 | first month | 24 | 44 | 2.91 | 0.95 | 0.325 | yes |
| FF3 | first month | 27 | 39 | 1.34 | 1.18 | 0.155 | no |
| FF3 | first month | 30 | 35 | 1.79 | 0.81 | 0.204 | yes |
| FF3 | 1927-01 | 1 | 1060 | 4.38 | 0.96 | 0.465 | yes |
| FF3 | 1927-01 | 2 | 530 | 4.1 | 1.27 | 0.353 | yes |
| FF3 | 1927-01 | 3 | 353 | 4.53 | 1.28 | 0.37 | yes |
| FF3 | 1927-01 | 4 | 265 | 3.39 | 1.17 | 0.307 | yes |
| FF3 | 1927-01 | 6 | 176 | 3.13 | 1.14 | 0.29 | yes |
| FF3 | 1927-01 | 9 | 117 | 2.5 | 1.05 | 0.236 | yes |
| FF3 | 1927-01 | 12 | 88 | 2.09 | 0.91 | 0.215 | yes |
| FF3 | 1927-01 | 15 | 70 | 2.17 | 1.21 | 0.196 | yes |
| FF3 | 1927-01 | 18 | 58 | 2.74 | 1.04 | 0.254 | yes |
| FF3 | 1927-01 | 21 | 50 | 3.52 | 1.01 | 0.314 | yes |
| FF3 | 1927-01 | 24 | 44 | 1.82 | 1.29 | 0.175 | no |
| FF3 | 1927-01 | 27 | 39 | 1.59 | 0.73 | 0.203 | yes |
| FF3 | 1927-01 | 30 | 35 | 2.29 | 1.28 | 0.178 | yes |
| FF3 Mom | first month | 1 | 1060 | 4 | 0.54 | 0.7 | yes |
| FF3 Mom | first month | 2 | 530 | 3.12 | 0.59 | 0.539 | yes |
| FF3 Mom | first month | 3 | 353 | 3.43 | 0.57 | 0.542 | yes |
| FF3 Mom | first month | 4 | 265 | 3.28 | 0.61 | 0.547 | yes |
| FF3 Mom | first month | 6 | 176 | 3.65 | 0.71 | 0.558 | yes |
| FF3 Mom | first month | 9 | 117 | 2.45 | 0.7 | 0.352 | yes |
| FF3 Mom | first month | 12 | 88 | 1.77 | 0.65 | 0.285 | yes |
| FF3 Mom | first month | 15 | 70 | 1.98 | 0.67 | 0.296 | yes |
| FF3 Mom | first month | 18 | 58 | 0.98 | 0.6 | 0.146 | no |
| FF3 Mom | first month | 21 | 50 | 0.83 | 0.66 | 0.126 | no |
| FF3 Mom | first month | 24 | 44 | 1.95 | 0.63 | 0.266 | yes |
| FF3 Mom | first month | 27 | 39 | -0.61 | 0.78 | -0.114 | no |
| FF3 Mom | first month | 30 | 35 | 1.08 | 0.74 | 0.144 | no |
| FF3 Mom | 1927-01 | 1 | 1060 | 4 | 0.54 | 0.7 | yes |
| FF3 Mom | 1927-01 | 2 | 530 | 3.12 | 0.59 | 0.539 | yes |
| FF3 Mom | 1927-01 | 3 | 353 | 3.43 | 0.57 | 0.542 | yes |
| FF3 Mom | 1927-01 | 4 | 265 | 3.28 | 0.61 | 0.547 | yes |
| FF3 Mom | 1927-01 | 6 | 176 | 3.65 | 0.71 | 0.558 | yes |
| FF3 Mom | 1927-01 | 9 | 117 | 2.45 | 0.7 | 0.352 | yes |
| FF3 Mom | 1927-01 | 12 | 88 | 1.77 | 0.65 | 0.285 | yes |
| FF3 Mom | 1927-01 | 15 | 70 | 1.98 | 0.67 | 0.296 | yes |
| FF3 Mom | 1927-01 | 18 | 58 | 0.98 | 0.6 | 0.146 | no |
| FF3 Mom | 1927-01 | 21 | 50 | 0.83 | 0.66 | 0.126 | no |
| FF3 Mom | 1927-01 | 24 | 44 | 1.95 | 0.63 | 0.266 | yes |
| FF3 Mom | 1927-01 | 27 | 39 | -0.61 | 0.78 | -0.114 | no |
| FF3 Mom | 1927-01 | 30 | 35 | 1.08 | 0.74 | 0.144 | no |

`significant_without_a_gap_up_to_months`:

| portfolio | blocks_from_first_month | blocks_from_1927-01 |
|---|---|---|
| Mkt | 2 | 4 |
| FF3 | 3 | 21 |
| FF3 Mom | 15 | 15 |

### Figure 7 (p. 1639): Equilibrium models and volatility timing

- Not built. The figure shows simulated equilibrium models, not data.

`what_it_would_take`:

| part | detail |
|---|---|
| simulated models | habits (Campbell and Cochrane 1999), rare disasters (Wachter 2013), long-run risk (Bansal and Yaron 2004) and intermediaries (He and Krishnamurthy 2013), each with the calibration of its own paper (p. 1639) |
| solution | a numerical solution of each model for prices and returns: a fixed point on a grid for the habits model, differential equations for rare disasters and intermediaries, and a log-linear solution for long-run risk |
| simulation | 1,000 samples of 100 years per model with returns inside each month, so that a realized variance exists. The paper does not print the time step or the seed |
| comparison | histograms of alpha, appraisal ratio and the slope of eq. 14. The text prints one number, 0.2 percent of the long-run risk samples match the data (p. 1639) |
| judgement | four separate model projects, each to be checked against its own paper first. The method of this tool for alpha and the appraisal ratio could then be used unchanged |

## Extension to the latest data (not a replication)

EXTENSION, NOT A REPLICATION. The method of Moreira and Muir (2017) on the latest data, from the start of the paper's sample to the latest month. It has no pass or fail.

The replication matches the paper in 145 of 286 computable cells; 141 differ and 118 are not replicable (104 need non-public data and 14 are BAB, which is not covered). Read the extension as the same method on new data, not as a confirmation of the paper.

Latest data release 202610, months up to 2026-10. The paper's sample ends in 2015-04. The full period contains all the months of the paper, so it is not an independent test of the paper. All results are before trading costs, except where a cost is named.

### What the data say, in plain language

- Full period, from the start of the paper's sample to 2026-10: the alpha of the managed factor is distinguishable from zero for Mkt, Mom, RMW; it is not distinguishable from zero for SMB, HML, CMA. The managed Sharpe ratio is above the original one for Mkt, Mom, RMW (point estimates, not tested). The alpha is lower than in the paper's months for Mkt, HML, Mom. The full period contains all the months of the paper, so it is not an independent test of the paper. All results are before trading costs.
- Mkt: over the full period (1926-08 to 2026-10, N 1203) with the paper's method, c from the whole period, alpha 4.46 percent a year (s.e. 1.45, t 3.08), positive, distinguishable from zero. Sharpe ratio, original against managed: 0.45 against 0.52. In the paper's own months (1926-08 to 2015-04, N 1065) on the latest data: alpha 4.84 percent a year (s.e. 1.55, t 3.11), positive, distinguishable from zero; Sharpe ratio 0.42 against 0.51. Change from the paper's period to the full period: alpha -0.38 percent a year, Sharpe ratio of the original +0.03, of the managed +0.00. With c from earlier months only, which a real investor could have run (1929-08 to 2026-10, N 1167): alpha 4.49 percent a year (s.e. 1.97, t 2.28), positive, distinguishable from zero; Sharpe ratio 0.42 against 0.45.
- SMB: over the full period (1926-08 to 2026-10, N 1203) with the paper's method, c from the whole period, alpha -0.42 percent a year (s.e. 0.83, t -0.51), not distinguishable from zero. Sharpe ratio, original against managed: 0.18 against 0.07. In the paper's own months (1926-08 to 2015-04, N 1065) on the latest data: alpha -0.48 percent a year (s.e. 0.90, t -0.53), not distinguishable from zero; Sharpe ratio 0.23 against 0.10. Change from the paper's period to the full period: alpha +0.05 percent a year, Sharpe ratio of the original -0.04, of the managed -0.02. With c from earlier months only, which a real investor could have run (1929-08 to 2026-10, N 1167): alpha 0.47 percent a year (s.e. 1.05, t 0.44), not distinguishable from zero; Sharpe ratio 0.21 against 0.16.
- HML: over the full period (1926-08 to 2026-10, N 1203) with the paper's method, c from the whole period, alpha 1.64 percent a year (s.e. 0.99, t 1.66), not distinguishable from zero. Sharpe ratio, original against managed: 0.35 against 0.32. In the paper's own months (1926-08 to 2015-04, N 1065) on the latest data: alpha 1.77 percent a year (s.e. 1.04, t 1.71), not distinguishable from zero; Sharpe ratio 0.39 against 0.36. Change from the paper's period to the full period: alpha -0.14 percent a year, Sharpe ratio of the original -0.05, of the managed -0.04. With c from earlier months only, which a real investor could have run (1929-08 to 2026-10, N 1167): alpha 2.50 percent a year (s.e. 1.37, t 1.83), not distinguishable from zero; Sharpe ratio 0.36 against 0.34.
- Mom: over the full period (1927-01 to 2026-10, N 1198) with the paper's method, c from the whole period, alpha 11.61 percent a year (s.e. 1.57, t 7.37), positive, distinguishable from zero. Sharpe ratio, original against managed: 0.45 against 0.92. In the paper's own months (1927-01 to 2015-04, N 1060) on the latest data: alpha 12.42 percent a year (s.e. 1.73, t 7.19), positive, distinguishable from zero; Sharpe ratio 0.48 against 0.97. Change from the paper's period to the full period: alpha -0.81 percent a year, Sharpe ratio of the original -0.03, of the managed -0.05. With c from earlier months only, which a real investor could have run (1930-01 to 2026-10, N 1162): alpha 11.39 percent a year (s.e. 2.42, t 4.70), positive, distinguishable from zero; Sharpe ratio 0.42 against 0.66.
- RMW: over the full period (1963-08 to 2026-10, N 759) with the paper's method, c from the whole period, alpha 2.91 percent a year (s.e. 0.83, t 3.50), positive, distinguishable from zero. Sharpe ratio, original against managed: 0.36 against 0.57. In the paper's own months (1963-08 to 2015-04, N 621) on the latest data: alpha 2.88 percent a year (s.e. 0.89, t 3.22), positive, distinguishable from zero; Sharpe ratio 0.41 against 0.61. Change from the paper's period to the full period: alpha +0.03 percent a year, Sharpe ratio of the original -0.04, of the managed -0.04. With c from earlier months only, which a real investor could have run (1966-08 to 2026-10, N 723): alpha 1.66 percent a year (s.e. 0.49, t 3.39), positive, distinguishable from zero; Sharpe ratio 0.38 against 0.58.
- CMA: over the full period (1963-08 to 2026-10, N 759) with the paper's method, c from the whole period, alpha 0.36 percent a year (s.e. 0.66, t 0.54), not distinguishable from zero. Sharpe ratio, original against managed: 0.42 against 0.33. In the paper's own months (1963-08 to 2015-04, N 621) on the latest data: alpha 0.33 percent a year (s.e. 0.67, t 0.49), not distinguishable from zero; Sharpe ratio 0.54 against 0.41. Change from the paper's period to the full period: alpha +0.02 percent a year, Sharpe ratio of the original -0.12, of the managed -0.08. With c from earlier months only, which a real investor could have run (1966-08 to 2026-10, N 723): alpha 0.23 percent a year (s.e. 0.59, t 0.39), not distinguishable from zero; Sharpe ratio 0.44 against 0.32.

### Original against managed market returns

Growth of 1 in the market factor and in its volatility-managed version over the full period, starting at the first month that has an expanding c (36 months after the first month of the sample). The dashed line marks the end of the paper's sample. The managed series with c from the full period uses the whole period to set its level and cannot be traded; the other one can.

*Chart (growth of 1, original and managed market factor): see REPORT.html. Its numbers are in the tables below.*

| month | original | managed_full_c | managed_expanding_c |
|---|---|---|---|
| 1929-08 | 1.08 | 1.1 | 1.07 |
| 1930-01 | 0.76 | 0.99 | 0.99 |
| 1940-01 | 0.65 | 1.05 | 1.34 |
| 1950-01 | 1.61 | 3.11 | 3.01 |
| 1960-01 | 6.59 | 14.46 | 18.35 |
| 1970-01 | 9.84 | 33.83 | 47.47 |
| 1980-01 | 11.01 | 35.42 | 50.12 |
| 1990-01 | 19.53 | 62.65 | 86.52 |
| 2000-01 | 65.53 | 233.91 | 302.2 |
| 2010-01 | 48.69 | 249.21 | 322.6 |
| 2015-04 | 106.65 | 416.11 | 536.41 |
| 2020-01 | 171.27 | 677.03 | 871.92 |
| 2026-10 | 361.13 | 940.59 | 1211.78 |

### All results

The paper's months and the full period, each with c from the period itself and, for the full period, c from earlier months. alpha, its standard error and the t-statistic are monthly percent x 12 with HC1 standard errors.

| factor | period | scaling | look ahead | months | N | alpha | s.e. | t | alpha reading | beta | R2 | Sharpe original | Sharpe managed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mkt | paper | full_sample_c | yes | 1926-08 to 2015-04 | 1065 | 4.84 | 1.55 | 3.11 | positive, distinguishable from zero | 0.61 | 0.372 | 0.419 | 0.514 |
| Mkt | full | full_sample_c | yes | 1926-08 to 2026-10 | 1203 | 4.46 | 1.45 | 3.08 | positive, distinguishable from zero | 0.61 | 0.372 | 0.452 | 0.518 |
| Mkt | full | expanding_c | no | 1929-08 to 2026-10 | 1167 | 4.49 | 1.97 | 2.28 | positive, distinguishable from zero | 0.747 | 0.356 | 0.421 | 0.446 |
| SMB | paper | full_sample_c | yes | 1926-08 to 2015-04 | 1065 | -0.48 | 0.9 | -0.53 | not distinguishable from zero | 0.617 | 0.381 | 0.227 | 0.097 |
| SMB | full | full_sample_c | yes | 1926-08 to 2026-10 | 1203 | -0.42 | 0.83 | -0.51 | not distinguishable from zero | 0.619 | 0.384 | 0.183 | 0.074 |
| SMB | full | expanding_c | no | 1929-08 to 2026-10 | 1167 | 0.47 | 1.05 | 0.44 | not distinguishable from zero | 0.742 | 0.358 | 0.209 | 0.159 |
| HML | paper | full_sample_c | yes | 1926-08 to 2015-04 | 1065 | 1.77 | 1.04 | 1.71 | not distinguishable from zero | 0.554 | 0.307 | 0.395 | 0.364 |
| HML | full | full_sample_c | yes | 1926-08 to 2026-10 | 1203 | 1.64 | 0.99 | 1.66 | not distinguishable from zero | 0.551 | 0.304 | 0.348 | 0.325 |
| HML | full | expanding_c | no | 1929-08 to 2026-10 | 1167 | 2.5 | 1.37 | 1.83 | not distinguishable from zero | 0.834 | 0.328 | 0.355 | 0.342 |
| Mom | paper | full_sample_c | yes | 1927-01 to 2015-04 | 1060 | 12.42 | 1.73 | 7.19 | positive, distinguishable from zero | 0.461 | 0.213 | 0.48 | 0.974 |
| Mom | full | full_sample_c | yes | 1927-01 to 2026-10 | 1198 | 11.61 | 1.57 | 7.37 | positive, distinguishable from zero | 0.463 | 0.214 | 0.45 | 0.921 |
| Mom | full | expanding_c | no | 1930-01 to 2026-10 | 1162 | 11.39 | 2.42 | 4.7 | positive, distinguishable from zero | 0.676 | 0.213 | 0.416 | 0.665 |
| RMW | paper | full_sample_c | yes | 1963-08 to 2015-04 | 621 | 2.88 | 0.89 | 3.22 | positive, distinguishable from zero | 0.58 | 0.337 | 0.407 | 0.608 |
| RMW | full | full_sample_c | yes | 1963-08 to 2026-10 | 759 | 2.91 | 0.83 | 3.5 | positive, distinguishable from zero | 0.556 | 0.309 | 0.364 | 0.567 |
| RMW | full | expanding_c | no | 1966-08 to 2026-10 | 723 | 1.66 | 0.49 | 3.39 | positive, distinguishable from zero | 0.343 | 0.357 | 0.376 | 0.579 |
| CMA | paper | full_sample_c | yes | 1963-08 to 2015-04 | 621 | 0.33 | 0.67 | 0.49 | not distinguishable from zero | 0.673 | 0.453 | 0.538 | 0.41 |
| CMA | full | full_sample_c | yes | 1963-08 to 2026-10 | 759 | 0.36 | 0.66 | 0.54 | not distinguishable from zero | 0.658 | 0.433 | 0.422 | 0.327 |
| CMA | full | expanding_c | no | 1966-08 to 2026-10 | 723 | 0.23 | 0.59 | 0.39 | not distinguishable from zero | 0.557 | 0.425 | 0.435 | 0.32 |

### Tables IV and V and Figure 4 up to the latest month

The five strategies of Tables IV and V Panel A and the utility gain of Figure 4, on the latest files. It is an extension without pass or fail, like the rest of this section.

- Costs, the paper's own strategy with c from earlier months only, 1929-08 to 2026-10: alpha 4.49 percent a year (t 2.28), 4.40 (t 2.23) after 1 bps, 3.52 (t 1.79) after 10 bps, 3.13 (t 1.59) after 14 bps; break-even 46 bps, so it stays positive at all three costs, and is distinguishable from zero at 1 bps only.
- The same with the paper's constant over the full period, which looks ahead: alpha 4.46 percent a year (t 3.08), 4.37 (t 3.02) after 1 bps, 3.59 (t 2.48) after 10 bps, 3.24 (t 2.25) after 14 bps; break-even 51 bps, so it survives all three costs: positive and distinguishable from zero each time.
- The same in the paper's own months on the latest files: alpha 4.84 percent a year (t 3.11), 4.75 (t 3.06) after 1 bps, 3.96 (t 2.55) after 10 bps, 3.61 (t 2.33) after 14 bps; break-even 55 bps, so it survives all three costs: positive and distinguishable from zero each time.
- At the highest cost of 14 bps and with constants from earlier months, the alpha is positive and distinguishable from zero for realized_vol, no_leverage, leverage_1.5 and not for realized_variance, expected_variance.
- Utility gain of Figure 4. Paper's months: 46 percent without a limit, 31 at a target of 100 percent with the 1.5 limit and 35 at a target of 60 percent without leverage. Full period: 29 percent without a limit, 20 at a target of 100 percent with the 1.5 limit and 24 at a target of 60 percent without leverage. Full period with c from earlier months only: 8 percent without a limit, 24 at a target of 100 percent with the 1.5 limit and 27 at a target of 60 percent without leverage.

- full_sample_c rows look ahead: c of every strategy, the three autoregression coefficients of the expected variance and the caps that rest on that c come from all months of the period
- expanding_c rows do not: c and the autoregression are estimated again for each month from earlier months, 36 needed, so a real investor could have traded them
- Figure 4: in every row the risk aversion that belongs to a target weight, gamma = mu / (w sigma^2), uses the mean and variance of the evaluated months. In the expanding_c row it only values the result; the traded weight is the target weight times c / RV_(t-1)
- alpha after costs is alpha - 12 x cost x |dw| as in Table IV; its t-statistic is from the regression of the returns after costs. The first position is not charged

Table IV, with the t-statistic of alpha before and after costs:

| strategy | period | scaling | look_ahead | first | last | N | abs_dw | mean_return_pct | alpha_pct | alpha_1bps | alpha_10bps | alpha_14bps | breakeven_bps | alpha_t | alpha_1bps_t | alpha_10bps_t | alpha_14bps_t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| realized_variance | paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 0.73 | 9.61 | 4.84 | 4.75 | 3.96 | 3.61 | 55.16 | 3.11 | 3.06 | 2.55 | 2.33 |
| realized_variance | full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 0.72 | 9.51 | 4.46 | 4.37 | 3.59 | 3.24 | 51.43 | 3.08 | 3.02 | 2.48 | 2.25 |
| realized_variance | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 0.81 | 10.3 | 4.49 | 4.4 | 3.52 | 3.13 | 46.29 | 2.28 | 2.23 | 1.79 | 1.59 |
| realized_vol | paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 0.38 | 9.94 | 3.31 | 3.26 | 2.85 | 2.67 | 72.33 | 3.26 | 3.21 | 2.81 | 2.63 |
| realized_vol | full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 0.38 | 10.08 | 3.05 | 3 | 2.59 | 2.4 | 66.26 | 3.23 | 3.18 | 2.74 | 2.55 |
| realized_vol | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 0.42 | 10.54 | 3.06 | 3.01 | 2.57 | 2.37 | 61.47 | 2.6 | 2.56 | 2.18 | 2.01 |
| expected_variance | paper | full_sample_c | yes | 1926-10 | 2015-04 | 1063 | 0.37 | 9.52 | 3.83 | 3.79 | 3.39 | 3.22 | 87.2 | 2.82 | 2.79 | 2.5 | 2.37 |
| expected_variance | full | full_sample_c | yes | 1926-10 | 2026-10 | 1201 | 0.37 | 9.56 | 3.46 | 3.41 | 3.01 | 2.83 | 77.07 | 2.78 | 2.74 | 2.42 | 2.28 |
| expected_variance | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 0.45 | 9.89 | 3.17 | 3.12 | 2.64 | 2.42 | 59.24 | 1.9 | 1.86 | 1.58 | 1.45 |
| no_leverage | paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 0.16 | 5.58 | 2.1 | 2.08 | 1.9 | 1.82 | 106.18 | 2.96 | 2.93 | 2.68 | 2.57 |
| no_leverage | full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 0.17 | 5.63 | 1.94 | 1.92 | 1.74 | 1.65 | 93.83 | 2.97 | 2.94 | 2.65 | 2.53 |
| no_leverage | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 0.16 | 5.61 | 1.83 | 1.81 | 1.64 | 1.56 | 94.27 | 2.8 | 2.77 | 2.51 | 2.39 |
| leverage_1.5 | paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 0.29 | 7.14 | 3.07 | 3.04 | 2.72 | 2.58 | 88.04 | 3.14 | 3.1 | 2.78 | 2.64 |
| leverage_1.5 | full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 0.3 | 7.11 | 2.81 | 2.78 | 2.45 | 2.31 | 78.19 | 3.1 | 3.06 | 2.71 | 2.55 |
| leverage_1.5 | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 0.29 | 7.06 | 2.62 | 2.59 | 2.28 | 2.14 | 76.09 | 2.79 | 2.75 | 2.42 | 2.27 |

Table V Panel A:

| strategy | period | scaling | look_ahead | first | last | N | alpha | alpha_se | sharpe | appraisal_ratio | w_p50 | w_p75 | w_p90 | w_p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| realized_variance | paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 4.84 | 1.55 | 0.51 | 0.33 | 0.92 | 1.58 | 2.64 | 6.9 |
| realized_variance | full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 4.46 | 1.45 | 0.52 | 0.31 | 0.89 | 1.57 | 2.63 | 6.91 |
| realized_variance | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 4.49 | 1.97 | 0.45 | 0.24 | 0.96 | 1.77 | 2.98 | 7.82 |
| realized_vol | paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 3.31 | 1.01 | 0.53 | 0.33 | 1.23 | 1.61 | 2.07 | 3.35 |
| realized_vol | full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 3.05 | 0.94 | 0.55 | 0.31 | 1.2 | 1.6 | 2.07 | 3.36 |
| realized_vol | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 3.06 | 1.18 | 0.5 | 0.27 | 1.28 | 1.76 | 2.29 | 3.69 |
| expected_variance | paper | full_sample_c | yes | 1926-10 | 2015-04 | 1063 | 3.83 | 1.36 | 0.51 | 0.3 | 1.11 | 1.71 | 2.38 | 4.58 |
| expected_variance | full | full_sample_c | yes | 1926-10 | 2026-10 | 1201 | 3.46 | 1.24 | 0.52 | 0.28 | 1.09 | 1.66 | 2.32 | 4.45 |
| expected_variance | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 3.17 | 1.67 | 0.45 | 0.21 | 1.14 | 1.85 | 2.74 | 5.51 |
| no_leverage | paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 2.1 | 0.71 | 0.52 | 0.31 | 0.92 | 1 | 1 | 1 |
| no_leverage | full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 1.94 | 0.65 | 0.54 | 0.29 | 0.89 | 1 | 1 | 1 |
| no_leverage | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 1.83 | 0.65 | 0.5 | 0.28 | 0.96 | 1 | 1 | 1 |
| leverage_1.5 | paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 3.07 | 0.98 | 0.53 | 0.33 | 0.92 | 1.5 | 1.5 | 1.5 |
| leverage_1.5 | full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 2.81 | 0.91 | 0.54 | 0.31 | 0.89 | 1.5 | 1.5 | 1.5 |
| leverage_1.5 | full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 2.62 | 0.94 | 0.5 | 0.29 | 0.96 | 1.5 | 1.5 | 1.5 |

Figure 4, the quantities that the text prints, in percent except gamma:

| period | scaling | look_ahead | first | last | N | sharpe_original | appraisal_ratio | gain_unrestricted | gamma_at_target_1.0 | gain_cap_1.5_target_1.0 | gain_cap_1_target_0.6 | gain_from_sharpe_ratios | highest_possible_unrestricted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| paper | full_sample_c | yes | 1926-08 | 2015-04 | 1065 | 0.419 | 0.326 | 45.61 | 2.24 | 30.84 | 35.34 | 60.82 | 50.84 |
| full | full_sample_c | yes | 1926-08 | 2026-10 | 1203 | 0.452 | 0.306 | 29.47 | 2.46 | 20.42 | 24.24 | 45.98 | 31.66 |
| full | expanding_c | no | 1929-08 | 2026-10 | 1167 | 0.421 | 0.242 | 8.2 | 2.28 | 24.25 | 26.57 | 33.04 | 11.97 |

*Chart (Figure 4 for the paper's months and for the full period): see REPORT.html. Its numbers are in the tables below.*

Percent gain by target weight:

| target_weight | paper_full_sample_c__unrestricted | paper_full_sample_c__leverage_1.5 | paper_full_sample_c__no_leverage | full_full_sample_c__unrestricted | full_full_sample_c__leverage_1.5 | full_full_sample_c__no_leverage | full_expanding_c__unrestricted | full_expanding_c__leverage_1.5 | full_expanding_c__no_leverage |
|---|---|---|---|---|---|---|---|---|---|
| 0.1 | 45.6 | 45.6 | 43.9 | 29.5 | 29.5 | 28.1 | 8.2 | 8.1 | 6.4 |
| 0.2 | 45.6 | 41.9 | 38.3 | 29.5 | 26.7 | 24 | 8.2 | 4.3 | 1.6 |
| 0.3 | 45.6 | 38.3 | 35.3 | 29.5 | 24 | 21.9 | 8.2 | 1.6 | 5.4 |
| 0.4 | 45.6 | 34.8 | 39.7 | 29.5 | 21.3 | 26.6 | 8.2 | 2.8 | 21.3 |
| 0.5 | 45.6 | 36.7 | 39.6 | 29.5 | 23.3 | 27.7 | 8.2 | 11.6 | 26.1 |
| 0.6 | 45.6 | 39.7 | 35.3 | 29.5 | 26.6 | 24.2 | 8.2 | 21.3 | 26.6 |
| 0.7 | 45.6 | 39.7 | 28.1 | 29.5 | 27.6 | 18.2 | 8.2 | 25 | 23 |
| 0.8 | 45.6 | 38.7 | 21.5 | 29.5 | 26.9 | 12.9 | 8.2 | 26.7 | 18.2 |
| 0.9 | 45.6 | 35.3 | 15.3 | 29.5 | 24.2 | 7.8 | 8.2 | 26.6 | 12.9 |
| 1 | 45.6 | 30.8 | 9.5 | 29.5 | 20.4 | 3 | 8.2 | 24.3 | 8.1 |
| 1.1 | 45.6 | 25.7 | 4.4 | 29.5 | 16.3 | -1.1 | 8.2 | 21.5 | 3.9 |
| 1.2 | 45.6 | 21.5 | 1.5 | 29.5 | 12.9 | -3.4 | 8.2 | 18.2 | 0.4 |
| 1.3 | 45.6 | 17.3 | -0.7 | 29.5 | 9.5 | -4.9 | 8.2 | 14.8 | -1.6 |
| 1.4 | 45.6 | 13.3 | -1.9 | 29.5 | 6.2 | -5.6 | 8.2 | 11.1 | -2.6 |
| 1.5 | 45.6 | 9.5 | -2.6 | 29.5 | 3 | -6 | 8.2 | 8.1 | -2.9 |

### The paper's months: published, replication and latest data

`replication_201509` is this tool's value on the archived files of the paper's time, and its status is the one of the replication; a FAIL there means this extension does not reproduce that published number either. `latest` is the same construction on the latest release. The paper does not print Sharpe ratios in Table I.

| factor | statistic | published | replication_201509 | replication_status | latest |
|---|---|---|---|---|---|
| Mkt | beta | 0.61 | 0.61 | PASS | 0.61 |
| Mkt | beta_se | 0.05 | 0.05 | PASS | 0.05 |
| Mkt | alpha | 4.86 | 4.86 | PASS | 4.84 |
| Mkt | alpha_se | 1.56 | 1.56 | PASS | 1.55 |
| Mkt | N | 1065 | 1065 | PASS | 1065 |
| Mkt | R2 | 0.37 | 0.37 | PASS | 0.37 |
| Mkt | RMSE | 51.39 | 51.39 | PASS | 51.34 |
| SMB | beta | 0.62 | 0.61 | FAIL | 0.62 |
| SMB | beta_se | 0.08 | 0.08 | PASS | 0.08 |
| SMB | alpha | -0.58 | -0.5 | FAIL | -0.48 |
| SMB | alpha_se | 0.91 | 0.91 | PASS | 0.9 |
| SMB | N | 1065 | 1065 | PASS | 1065 |
| SMB | R2 | 0.38 | 0.37 | FAIL | 0.38 |
| SMB | RMSE | 30.44 | 30.64 | FAIL | 30.18 |
| HML | beta | 0.57 | 0.57 | PASS | 0.55 |
| HML | beta_se | 0.07 | 0.07 | PASS | 0.08 |
| HML | alpha | 1.97 | 1.92 | FAIL | 1.77 |
| HML | alpha_se | 1.02 | 1.02 | PASS | 1.04 |
| HML | N | 1065 | 1065 | PASS | 1065 |
| HML | R2 | 0.32 | 0.32 | PASS | 0.31 |
| HML | RMSE | 34.92 | 34.91 | FAIL | 35.26 |
| Mom | beta | 0.47 | 0.47 | PASS | 0.46 |
| Mom | beta_se | 0.07 | 0.07 | PASS | 0.07 |
| Mom | alpha | 12.51 | 12.54 | FAIL | 12.42 |
| Mom | alpha_se | 1.71 | 1.71 | PASS | 1.73 |
| Mom | N | 1060 | 1060 | PASS | 1060 |
| Mom | R2 | 0.22 | 0.22 | PASS | 0.21 |
| Mom | RMSE | 50.37 | 50.36 | FAIL | 50.77 |
| RMW | beta | 0.62 | 0.62 | PASS | 0.58 |
| RMW | beta_se | 0.08 | 0.08 | PASS | 0.08 |
| RMW | alpha | 2.44 | 2.4 | FAIL | 2.88 |
| RMW | alpha_se | 0.83 | 0.82 | FAIL | 0.89 |
| RMW | N | 621 | 621 | PASS | 621 |
| RMW | R2 | 0.38 | 0.38 | PASS | 0.34 |
| RMW | RMSE | 20.16 | 20.12 | FAIL | 21.86 |
| CMA | beta | 0.68 | 0.67 | FAIL | 0.67 |
| CMA | beta_se | 0.05 | 0.05 | PASS | 0.05 |
| CMA | alpha | 0.38 | 0.4 | FAIL | 0.33 |
| CMA | alpha_se | 0.67 | 0.69 | FAIL | 0.67 |
| CMA | N | 621 | 621 | PASS | 621 |
| CMA | R2 | 0.46 | 0.45 | FAIL | 0.45 |
| CMA | RMSE | 17.55 | 18 | FAIL | 17.63 |

### How to read this

- `paper`: the paper's own months, first month to 2015-04, on the latest data release
- `full`: the first month of the paper to the latest month; it contains the paper's months
- `full_sample_c`: c from every month of the period itself, as in the paper; looks ahead
- `expanding_c`: c of month t from the months before t, 36 needed; no look ahead
- expanding_c is a version a real investor could have run: the weight of month t uses only returns and variances of earlier months. full_sample_c is the paper's own construction, whose c uses every month of the period, and so looks ahead in the level of exposure
- alpha is called present or absent only when |t| >= 1.96 (5 percent, heteroskedasticity-robust HC1); otherwise it is not distinguishable from zero, which is not the same as zero. A sample under 240 months (20 years) is called short: its standard errors are wide. With full_sample_c the managed and the original factor have the same volatility in a period, so the alphas of the paper's months and of the full period are on one scale and their difference is the change. It is a change in a point estimate, not a test, because the two periods share the paper's months. Sharpe ratios are point estimates and are not tested

### Not extended

| factor | reason |
|---|---|
| BAB | not covered: its data is not from the French library |
| FX | the daily exchange-rate series of the paper is not public |
| ROE | ff-axi has no source for it: the q-factors of the paper's time are not archived |
| IA | ff-axi has no source for it: the q-factors of the paper's time are not archived |

### Data release and files

CRSP via Kenneth R. French data library, current files in the user cache; the replication counts and the paper's first months come from the pinned Wayback Machine captures. The current files are not pinned, so a later release of the French library gives other numbers.

| id | release | SHA-256 | source URL |
|---|---|---|---|
| ff3-daily | 202610 | `22ddbe90cb8a14084074524f6c5c2b7d64f79ae31c7575143cefc0e68e0199fa` | <https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip> |
| ff3 | 202610 | `f1a8f8fbe751f733e5d4382744cbf0732160a288f10af8aba400867d8fa029ba` | <https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip> |
| mom-daily | 202610 | `f85df2c620ed02244006c06f6f69d04f745265a2dcc6464ff840faf30e017b41` | <https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_daily_CSV.zip> |
| mom | 202610 | `ea83a1f0152077a624330ebe273e38b7e2c817c51950acf5365fd299b25ac60b` | <https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_CSV.zip> |
| ff5-daily | 202610 | `29ab4cd571e8bf181e2ec4146223f086bd335a74c42890bfdef51b966fa7e69e` | <https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_daily_CSV.zip> |
| ff5 | 202610 | `d261c5ca313a95388bd06ccbd619ab2ea89e903460542ae7b3afe1ee8e4a9422` | <https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip> |

## What the authors' earlier versions show

Archived earlier versions of the paper were read for two things: what they say about the method, and which numbers they already print. The published paper stays the only target. No value and no status in this report changed because of them.

| version | document | SHA-256 of the file read | found at |
|---|---|---|---|
| draft 2015-11-23 | Volatility Managed Portfolios, dated November 23, 2015, 64 pages | `25b29995c3af1d7480d0621f2b32c8271e8a38704d6fc82e01eca704f28ec1d0` | Wayback capture 20160509145933 of faculty.som.yale.edu/tylermuir/documents/VolatilityPaper237.pdf |
| slides 2016-02-04 | Volatility Managed Portfolios, slides dated February 4, 2016, 35 pages | `b627eac266bb825de4d08bd6dcde2d788c8f61085480f3d15b65653cf8ac2200` | Wayback capture 20160607070241 of faculty.som.yale.edu/alanmoreira/Papers/SlidesVol.pdf |
| draft 2016-04-06 | Volatility Managed Portfolios, dated April 6, 2016, 76 pages | `6604a598c337fbbd87fa38c1fe8205251fc2ef4399c1740c3476b2baf206ef4f` | Wayback capture 20160607070246 of faculty.som.yale.edu/alanmoreira/Papers/Vol.pdf |
| NBER w22208 | NBER working paper 22208, April 2016 | - | nber.org |

### Variance forecast: three lags, in the authors' words and numbers

The published notes to Tables IV and V say AR(1). Both drafts say three lags for the appendix table on expected variance (2015-11-23, p. 9 and Table 8, p. 56; 2016-04-06, p. 55 and Table 10, p. 68). Its market column has the alpha and standard error of the expected-variance row of Table V. The AR(3) gives 7 of its 7 numbers and the AR(1) 1. The draft's numbers are evidence, not targets.

| statistic | draft | Table V | AR(3) | AR(1) |
|---|---|---|---|---|
| beta | 0.73 | - | 0.73 | 0.74 |
| beta_se | 0.06 | - | 0.06 | 0.06 |
| alpha | 3.85 | 3.85 | 3.85 | 4.21 |
| alpha_se | 1.36 | 1.36 | 1.36 | 1.30 |
| N | 1063 | - | 1063 | 1065 |
| R2 | 0.53 | - | 0.53 | 0.55 |
| RMSE | 44.33 | - | 44.33 | 43.54 |

### Where published numbers do not agree with each other

Each printed number stands for every value that rounds to it. If the numbers on the left, taken over that whole range, cannot give the printed one, the disagreement is proven from the page alone, as long as all of them are from the same months.

| printed numbers | they imply | printed | disagreement | how |
|---|---|---|---|---|
| Table IV mean return 9.47 of the baseline against the market Sharpe ratio of Table II | 0.399 to 0.410 | 0.42 | proven | 9.47 = 4.86 + 0.61 x market mean gives the market mean; over the volatility that RMSE 51.39 and R2 0.37 imply it is the Sharpe ratio of the market |
| Table IV mean return 9.47 of the baseline against the managed Sharpe ratio of Table V | 0.504 to 0.509 | 0.52 | proven | 9.47 over the same volatility is the Sharpe ratio of the managed market |
| Table V appraisal ratio of the baseline against Table I | 0.327 to 0.328 | 0.34 | proven | sqrt(12) x alpha / RMSE with 4.86 and 51.39 |

- Table IV against Table V: the alphas of realized vol and expected variance are exchanged. The draft's appendix settles expected variance at 3.85. That 3.30 belongs to realized vol is what remains, and is inferred.
- Table I, currency carry (not computed here): the R2 0.33 and RMSE 25.34 in print are those of the MVE portfolio that stood in the column before it in the draft of 2015-11-23 (p. 38), where the carry column has 0.51 and 21.78. Table III still prints 0.51 for carry. The two cells appear to be carried over from that column.

### Weights of the portfolios in Table II

The managed and the unmanaged portfolio have the same volatility, so a printed RMSE and R2 fix it, in percent a year. The full-sample weights cannot give the printed rows on these files. Weights from 1986 come close for FF3, just outside the range, and for no other portfolio. None of the versions gives another rule, so the weights stay as they are.

| portfolio | volatility implied by the printed RMSE and R2 | full-sample weights (used) | weights from 1986 (not used) | full-sample weights possible |
|---|---|---|---|---|
| FF3 | 11.24 to 11.31 | 10.36 | 11.23 | no |
| FF3 Mom | 6.73 to 6.78 | 6.55 | 7.60 | no |
| FF5 | 3.12 to 3.15 | 3.27 | 3.61 | no |
| FF5 Mom | 3.38 to 3.41 | 3.33 | 3.54 | no |

### What the authors write about the method

| topic | their words, in short | where | consequence here |
|---|---|---|---|
| Realized variance | the variance of the past daily returns in the month | draft 2015-11-23, p. 8; draft 2016-04-06, p. 6 | supports the variance used here against the sum of eq. 2. The choice was inferred from the numbers before; now it also has the authors' words. Nothing changes |
| Forecast of variance | 3 lags of realized log variance | draft 2015-11-23, p. 9 and p. 14; draft 2016-04-06, p. 55 | said of the appendix table on expected variance, whose market column is the expected-variance row of Table V. The AR(3) stays, now with a citation |
| MVE portfolios | the ex-post efficient combination with constant unconditional weights | draft 2015-11-23, p. 7; draft 2016-04-06, p. 8 | the full sample is what the authors describe in every version. No version names other months, a constraint or a scale, so the weights used here stay |
| Risk parity weights | 1 / RV in place of one over the three-year volatility | draft 2016-04-06, Table 6, p. 44 | replaced in the NBER version and in print by a rolling three-year volatility, so the published wording is followed |

### Which version prints a number first

A number that has not changed since an earlier version was computed on the data of that time.

| published part | first printed in | where | what follows |
|---|---|---|---|
| Table I Panel A, except BAB and two FX cells | draft 2015-11-23 | Table 1, p. 38 | computed on files downloaded before that day; N ends the sample in 2015-04 |
| Table I Panel B, except BAB | NBER w22208 | Table 1 | added between April 6 and the NBER version |
| Table II, all rows but the Original Sharpe | slides 2016-02-04 | p. 9 (Panel A); Panel B in the draft of 2016-04-06, p. 40 | the row that the slides and drafts call Sharpe is the published Vol-Managed row for every portfolio but the market; the Original Sharpe row appears in print only |
| Table III | draft 2015-11-23 | Table 3, p. 40 | as for Table I |
| Table IV, first three rows | draft 2015-11-23 | Table 4, p. 41 | the exchanged alphas of realized vol and expected variance are in print since then |
| Table IV capped rows, Table V Panel A, Table VII | NBER w22208 | Tables 4, 5 and 7 | the draft of 2016-04-06 (p. 46) has another strategy in place of the two capped rows |
| Table V Panel B | draft 2016-04-06 | Table 7, p. 45 | no cause for the one open cell |
| Table VI and BAB | draft 2016-04-06 | Table 6, p. 44 | no statement on the weights |

## What to know before reading the tables

### The paper's Tables IV and V disagree: 3.85 against 3.30

Tables IV and V print two alphas in opposite order. For the realized-vol strategy, Table IV (p. 1625) prints an alpha of 3.85 and Table V (p. 1626) prints 3.30. For the expected-variance strategy it is the other way round: 3.30 in Table IV and 3.85 in Table V. The authors' 2015 draft agrees with Table V on expected variance. At least one cell of each pair must fail. Each strategy is computed once here, the same value is compared with both tables, and no label is swapped.

### Where the method departs from the paper's text

These choices follow the printed numbers, or the data that exists, where they differ from the printed words. `METHOD.md` has the full scores. One setting serves every factor and strategy.

| topic | paper | used here | evidence |
|---|---|---|---|
| Variance forecast, Tables IV and V | An AR(1) for log variance (notes to both tables, pp. 1625-1626). | An AR(3) on log variance. | The authors' drafts say 3 lags of realized log variance for this strategy (2015-11-23, p. 9; 2016-04-06, p. 55), and the AR(3) gives all seven numbers of their market column there. It matches 37 of 75 cells and the AR(1) 28. With the AR(1), none of the 15 expected-variance cells match. |
| Subsamples, Table II Panel B | Labels 1926-1955, 1956-1985 and 1986-2015 (p. 1622). | Breaks after 1954-12 and 1984-12, one year earlier. | 23 of 66 cells match against 18 with the labelled years. All six market cells match with the earlier breaks and one with the labelled years. Inferred from the numbers. |
| Risk parity start, Table VI | Volatility on a rolling three-year basis (p. 1630). | The past months that exist, until 36 do; equal weights while fewer than two exist. | The printed N starts with the first months of the data, which leaves no room for a three-year start-up. |
| Common component, Table VII | First principal component of realized variance across all factors (p. 1630). | The component of Mkt, SMB, HML and Mom only. | FX, ROE and IA have no public data. Leaving RMW and CMA out of the component gives 16 matches of 30, and at most 12 with them in. Inferred from the numbers. |
| Realized variance, all tables | A sum of squared deviations over 22 days (eq. 2, p. 1616). | The sample variance of the month's daily returns: divisor n - 1. | 31 of 54 French-factor cells of Table I match, against 29 with divisor n and at most 15 for the sum of squared deviations. The drafts call it the variance of the past daily returns in the month (2015-11-23, p. 8; 2016-04-06, p. 6). |

### Estimates that look ahead

- All tables: c is a full-sample constant as in the paper (p. 1616, footnote 6); it looks ahead in the level of exposure only and cannot be used in real time.
- Table II: the MVE weights b and c are full-sample estimates and look ahead, in Panel B too: the subsample rows split the full-sample series and do not re-estimate b or c.
- Tables IV and V: c of each strategy and the autoregression (AR) coefficients are full-sample estimates and look ahead; given them, the weight of month t uses only data to month t-1.
- Table VI: the risk parity weights use past months only; the MVE weights b and c are the full-sample estimates of Table II and look ahead.
- Table VII: the loadings of the component and c are full-sample estimates and look ahead; given them, the weight of month t uses realized variances of month t-1 only.

## Paper tables, cell by cell

Factors, portfolios or strategies run across and statistics run down, with the published value directly above the reproduced one. Diff is reproduced minus published. A dash means that there is nothing to show; the cause codes are explained under "Open differences".

### Table I (p. 1619): Volatility-managed factors

90 cells: 31 PASS, 23 FAIL, 36 NOT_REPLICABLE.

#### Table I, Panel A: one regressor (p. 1619)

| statistic | value | Mkt | SMB | HML | Mom | RMW | CMA | FX | ROE | IA | BAB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `beta` slope on the unmanaged factor | published | 0.61 | 0.62 | 0.57 | 0.47 | 0.62 | 0.68 | 0.71 | 0.63 | 0.68 | 0.57 |
| `beta` slope on the unmanaged factor | reproduced | 0.61 | 0.61 | 0.57 | 0.47 | 0.62 | 0.67 | not computed | not computed | not computed | not computed |
| `beta` slope on the unmanaged factor | diff | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | -0.01 | - | - | - | - |
| `beta` slope on the unmanaged factor | status | PASS | FAIL | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `beta` slope on the unmanaged factor | cause | - | `revision_sized` | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `beta_se` standard error of beta | published | 0.05 | 0.08 | 0.07 | 0.07 | 0.08 | 0.05 | 0.08 | 0.07 | 0.05 | 0.05 |
| `beta_se` standard error of beta | reproduced | 0.05 | 0.08 | 0.07 | 0.07 | 0.08 | 0.05 | not computed | not computed | not computed | not computed |
| `beta_se` standard error of beta | diff | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | - | - | - |
| `beta_se` standard error of beta | status | PASS | PASS | PASS | PASS | PASS | PASS | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `beta_se` standard error of beta | cause | - | - | - | - | - | - | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `alpha` alpha, percent a year | published | 4.86 | -0.58 | 1.97 | 12.51 | 2.44 | 0.38 | 2.78 | 5.48 | 1.55 | 5.67 |
| `alpha` alpha, percent a year | reproduced | 4.86 | -0.50 | 1.92 | 12.54 | 2.40 | 0.40 | not computed | not computed | not computed | not computed |
| `alpha` alpha, percent a year | diff | 0.00 | +0.08 | -0.05 | +0.03 | -0.04 | +0.02 | - | - | - | - |
| `alpha` alpha, percent a year | status | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha` alpha, percent a year | cause | - | `revision_sized` | `revision_opposite` | `revision_opposite` | `vintage_drift_inferred` | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `alpha_se` standard error of alpha | published | 1.56 | 0.91 | 1.02 | 1.71 | 0.83 | 0.67 | 1.49 | 0.97 | 0.67 | 0.98 |
| `alpha_se` standard error of alpha | reproduced | 1.56 | 0.91 | 1.02 | 1.71 | 0.82 | 0.69 | not computed | not computed | not computed | not computed |
| `alpha_se` standard error of alpha | diff | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | +0.02 | - | - | - | - |
| `alpha_se` standard error of alpha | status | PASS | PASS | PASS | PASS | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha_se` standard error of alpha | cause | - | - | - | - | `vintage_drift_inferred` | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `N` months | published | 1065 | 1065 | 1065 | 1060 | 621 | 621 | 360 | 575 | 575 | 996 |
| `N` months | reproduced | 1065 | 1065 | 1065 | 1060 | 621 | 621 | not computed | not computed | not computed | not computed |
| `N` months | diff | 0 | 0 | 0 | 0 | 0 | 0 | - | - | - | - |
| `N` months | status | PASS | PASS | PASS | PASS | PASS | PASS | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `N` months | cause | - | - | - | - | - | - | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `R2` R squared | published | 0.37 | 0.38 | 0.32 | 0.22 | 0.38 | 0.46 | 0.33 | 0.40 | 0.47 | 0.33 |
| `R2` R squared | reproduced | 0.37 | 0.37 | 0.32 | 0.22 | 0.38 | 0.45 | not computed | not computed | not computed | not computed |
| `R2` R squared | diff | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | -0.01 | - | - | - | - |
| `R2` R squared | status | PASS | FAIL | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `R2` R squared | cause | - | `revision_sized` | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `RMSE` residual error, monthly x 12 | published | 51.39 | 30.44 | 34.92 | 50.37 | 20.16 | 17.55 | 25.34 | 23.69 | 16.58 | 29.73 |
| `RMSE` residual error, monthly x 12 | reproduced | 51.39 | 30.64 | 34.91 | 50.36 | 20.12 | 18.00 | not computed | not computed | not computed | not computed |
| `RMSE` residual error, monthly x 12 | diff | 0.00 | +0.20 | -0.01 | -0.01 | -0.04 | +0.45 | - | - | - | - |
| `RMSE` residual error, monthly x 12 | status | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `RMSE` residual error, monthly x 12 | cause | - | `vintage_drift` | `revision_opposite` | `revision_sized` | `vintage_drift_inferred` | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |

#### Table I, Panel B: with the Fama-French three factors as controls (p. 1619)

| statistic | value | Mkt | SMB | HML | Mom | RMW | CMA | FX | ROE | IA | BAB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `alpha` alpha, percent a year | published | 5.45 | -0.33 | 2.66 | 10.52 | 3.18 | -0.01 | 2.54 | 5.76 | 1.14 | 5.63 |
| `alpha` alpha, percent a year | reproduced | 5.45 | -0.27 | 2.60 | 10.55 | 3.15 | 0.02 | not computed | not computed | not computed | not computed |
| `alpha` alpha, percent a year | diff | 0.00 | +0.06 | -0.06 | +0.03 | -0.03 | +0.03 | - | - | - | - |
| `alpha` alpha, percent a year | status | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha` alpha, percent a year | cause | - | `revision_sized` | `revision_opposite` | `revision_opposite` | `vintage_drift_inferred` | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `alpha_se` standard error of alpha | published | 1.56 | 0.89 | 1.02 | 1.60 | 0.83 | 0.68 | 1.65 | 0.97 | 0.69 | 0.97 |
| `alpha_se` standard error of alpha | reproduced | 1.56 | 0.90 | 1.02 | 1.60 | 0.83 | 0.70 | not computed | not computed | not computed | not computed |
| `alpha_se` standard error of alpha | diff | 0.00 | +0.01 | 0.00 | 0.00 | 0.00 | +0.02 | - | - | - | - |
| `alpha_se` standard error of alpha | status | PASS | FAIL | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha_se` standard error of alpha | cause | - | `vintage_drift` | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |

### Table II (p. 1622): Volatility-managed mean-variance efficient portfolios

90 cells: 23 PASS, 43 FAIL, 24 NOT_REPLICABLE.

#### Table II, Panel A: full sample (p. 1622)

| statistic | value | Mkt | FF3 | FF3 Mom | FF5 | FF5 Mom | HXZ | HXZ Mom |
|---|---|---|---|---|---|---|---|---|
| `alpha` alpha, percent a year | published | 4.86 | 4.99 | 4.04 | 1.34 | 2.01 | 2.32 | 2.51 |
| `alpha` alpha, percent a year | reproduced | 4.86 | 4.39 | 4.00 | 1.28 | 1.98 | not computed | not computed |
| `alpha` alpha, percent a year | diff | 0.00 | -0.60 | -0.04 | -0.06 | -0.03 | - | - |
| `alpha` alpha, percent a year | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha` alpha, percent a year | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `alpha_se` standard error of alpha | published | 1.56 | 1.00 | 0.57 | 0.32 | 0.39 | 0.38 | 0.44 |
| `alpha_se` standard error of alpha | reproduced | 1.56 | 0.95 | 0.54 | 0.32 | 0.38 | not computed | not computed |
| `alpha_se` standard error of alpha | diff | 0.00 | -0.05 | -0.03 | 0.00 | -0.01 | - | - |
| `alpha_se` standard error of alpha | status | PASS | FAIL | FAIL | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha_se` standard error of alpha | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | - | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `N` months | published | 1065 | 1065 | 1060 | 621 | 621 | 575 | 575 |
| `N` months | reproduced | 1065 | 1065 | 1060 | 621 | 621 | not computed | not computed |
| `N` months | diff | 0 | 0 | 0 | 0 | 0 | - | - |
| `N` months | status | PASS | PASS | PASS | PASS | PASS | NOT_REPLICABLE | NOT_REPLICABLE |
| `N` months | cause | - | - | - | - | - | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `R2` R squared | published | 0.37 | 0.22 | 0.25 | 0.42 | 0.40 | 0.46 | 0.43 |
| `R2` R squared | reproduced | 0.37 | 0.18 | 0.24 | 0.43 | 0.37 | not computed | not computed |
| `R2` R squared | diff | 0.00 | -0.04 | -0.01 | +0.01 | -0.03 | - | - |
| `R2` R squared | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `R2` R squared | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `RMSE` residual error, monthly x 12 | published | 51.39 | 34.50 | 20.27 | 8.28 | 9.11 | 8.80 | 9.55 |
| `RMSE` residual error, monthly x 12 | reproduced | 51.39 | 32.55 | 19.79 | 8.58 | 9.16 | not computed | not computed |
| `RMSE` residual error, monthly x 12 | diff | 0.00 | -1.95 | -0.48 | +0.30 | +0.05 | - | - |
| `RMSE` residual error, monthly x 12 | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `RMSE` residual error, monthly x 12 | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `original_sharpe` Sharpe ratio, unmanaged | published | 0.42 | 0.52 | 0.98 | 1.19 | 1.34 | 1.57 | 1.57 |
| `original_sharpe` Sharpe ratio, unmanaged | reproduced | 0.42 | 0.52 | 0.98 | 1.16 | 1.30 | not computed | not computed |
| `original_sharpe` Sharpe ratio, unmanaged | diff | 0.00 | 0.00 | 0.00 | -0.03 | -0.04 | - | - |
| `original_sharpe` Sharpe ratio, unmanaged | status | PASS | PASS | PASS | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `original_sharpe` Sharpe ratio, unmanaged | cause | - | - | - | `five_factor_inputs_differ` | `five_factor_inputs_differ` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `managed_sharpe` Sharpe ratio, managed | published | 0.51 | 0.69 | 1.09 | 1.20 | 1.42 | 1.69 | 1.73 |
| `managed_sharpe` Sharpe ratio, managed | reproduced | 0.51 | 0.64 | 1.09 | 1.15 | 1.39 | not computed | not computed |
| `managed_sharpe` Sharpe ratio, managed | diff | 0.00 | -0.05 | 0.00 | -0.05 | -0.03 | - | - |
| `managed_sharpe` Sharpe ratio, managed | status | PASS | FAIL | PASS | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `managed_sharpe` Sharpe ratio, managed | cause | - | `mve_weights_from_last_subsample` | - | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `appraisal_ratio` appraisal ratio | published | 0.33 | 0.50 | 0.69 | 0.56 | 0.77 | 0.91 | 0.91 |
| `appraisal_ratio` appraisal ratio | reproduced | 0.33 | 0.47 | 0.70 | 0.52 | 0.75 | not computed | not computed |
| `appraisal_ratio` appraisal ratio | diff | 0.00 | -0.03 | +0.01 | -0.04 | -0.02 | - | - |
| `appraisal_ratio` appraisal ratio | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `appraisal_ratio` appraisal ratio | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |

#### Table II, Panel B: subsample 1926-1955 (p. 1622)

| statistic | value | Mkt | FF3 | FF3 Mom |
|---|---|---|---|---|
| `alpha` alpha, percent a year | published | 8.11 | 1.94 | 2.45 |
| `alpha` alpha, percent a year | reproduced | 8.11 | 1.14 | 2.33 |
| `alpha` alpha, percent a year | diff | 0.00 | -0.80 | -0.12 |
| `alpha` alpha, percent a year | status | PASS | FAIL | FAIL |
| `alpha` alpha, percent a year | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` |
| `alpha_se` standard error of alpha | published | 3.09 | 0.92 | 0.74 |
| `alpha_se` standard error of alpha | reproduced | 3.09 | 0.68 | 0.70 |
| `alpha_se` standard error of alpha | diff | 0.00 | -0.24 | -0.04 |
| `alpha_se` standard error of alpha | status | PASS | FAIL | FAIL |
| `alpha_se` standard error of alpha | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` |

#### Table II, Panel B: subsample 1956-1985 (p. 1622)

| statistic | value | Mkt | FF3 | FF3 Mom | FF5 | FF5 Mom | HXZ | HXZ Mom |
|---|---|---|---|---|---|---|---|---|
| `alpha` alpha, percent a year | published | 2.06 | 0.99 | 2.54 | 0.13 | 0.71 | 0.77 | 1.00 |
| `alpha` alpha, percent a year | reproduced | 2.06 | 1.72 | 2.52 | 0.11 | 0.64 | not computed | not computed |
| `alpha` alpha, percent a year | diff | 0.00 | +0.73 | -0.02 | -0.02 | -0.07 | - | - |
| `alpha` alpha, percent a year | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha` alpha, percent a year | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `alpha_se` standard error of alpha | published | 2.82 | 1.43 | 1.16 | 0.43 | 0.67 | 0.39 | 0.51 |
| `alpha_se` standard error of alpha | reproduced | 2.82 | 1.40 | 1.08 | 0.48 | 0.66 | not computed | not computed |
| `alpha_se` standard error of alpha | diff | 0.00 | -0.03 | -0.08 | +0.05 | -0.01 | - | - |
| `alpha_se` standard error of alpha | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha_se` standard error of alpha | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |

#### Table II, Panel B: subsample 1986-2015 (p. 1622)

| statistic | value | Mkt | FF3 | FF3 Mom | FF5 | FF5 Mom | HXZ | HXZ Mom |
|---|---|---|---|---|---|---|---|---|
| `alpha` alpha, percent a year | published | 4.22 | 5.66 | 4.98 | 1.88 | 2.65 | 3.03 | 3.24 |
| `alpha` alpha, percent a year | reproduced | 4.22 | 3.90 | 4.90 | 1.93 | 2.56 | not computed | not computed |
| `alpha` alpha, percent a year | diff | 0.00 | -1.76 | -0.08 | +0.05 | -0.09 | - | - |
| `alpha` alpha, percent a year | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha` alpha, percent a year | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `alpha_se` standard error of alpha | published | 1.66 | 1.74 | 0.95 | 0.41 | 0.47 | 0.50 | 0.57 |
| `alpha_se` standard error of alpha | reproduced | 1.66 | 1.69 | 0.91 | 0.41 | 0.45 | not computed | not computed |
| `alpha_se` standard error of alpha | diff | 0.00 | -0.05 | -0.04 | 0.00 | -0.02 | - | - |
| `alpha_se` standard error of alpha | status | PASS | FAIL | FAIL | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha_se` standard error of alpha | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | - | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |

### Table III (p. 1624): Recession betas

48 cells: 24 PASS, 6 FAIL, 18 NOT_REPLICABLE.

| statistic | value | Mkt | HML | Mom | RMW | CMA | FX | ROE | IA |
|---|---|---|---|---|---|---|---|---|---|
| `beta0` beta outside recessions | published | 0.83 | 0.73 | 0.74 | 0.63 | 0.77 | 0.73 | 0.74 | 0.77 |
| `beta0` beta outside recessions | reproduced | 0.83 | 0.73 | 0.74 | 0.63 | 0.76 | not computed | not computed | not computed |
| `beta0` beta outside recessions | diff | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | - | - | - |
| `beta0` beta outside recessions | status | PASS | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `beta0` beta outside recessions | cause | - | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `beta0_se` its standard error | published | 0.08 | 0.06 | 0.06 | 0.10 | 0.06 | 0.09 | 0.08 | 0.07 |
| `beta0_se` its standard error | reproduced | 0.08 | 0.06 | 0.06 | 0.10 | 0.07 | not computed | not computed | not computed |
| `beta0_se` its standard error | diff | 0.00 | 0.00 | 0.00 | 0.00 | +0.01 | - | - | - |
| `beta0_se` its standard error | status | PASS | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `beta0_se` its standard error | cause | - | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `beta1_rec` change of beta in recessions | published | -0.51 | -0.43 | -0.53 | -0.08 | -0.41 | -0.26 | -0.42 | -0.39 |
| `beta1_rec` change of beta in recessions | reproduced | -0.51 | -0.43 | -0.53 | -0.08 | -0.40 | not computed | not computed | not computed |
| `beta1_rec` change of beta in recessions | diff | 0.00 | 0.00 | 0.00 | 0.00 | +0.01 | - | - | - |
| `beta1_rec` change of beta in recessions | status | PASS | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `beta1_rec` change of beta in recessions | cause | - | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `beta1_rec_se` its standard error | published | 0.10 | 0.11 | 0.08 | 0.13 | 0.07 | 0.15 | 0.11 | 0.08 |
| `beta1_rec_se` its standard error | reproduced | 0.10 | 0.11 | 0.08 | 0.13 | 0.08 | not computed | not computed | not computed |
| `beta1_rec_se` its standard error | diff | 0.00 | 0.00 | 0.00 | 0.00 | +0.01 | - | - | - |
| `beta1_rec_se` its standard error | status | PASS | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `beta1_rec_se` its standard error | cause | - | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `N` months | published | 1065 | 1065 | 1060 | 621 | 621 | 362 | 575 | 575 |
| `N` months | reproduced | 1065 | 1065 | 1060 | 621 | 621 | not computed | not computed | not computed |
| `N` months | diff | 0 | 0 | 0 | 0 | 0 | - | - | - |
| `N` months | status | PASS | PASS | PASS | PASS | PASS | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `N` months | cause | - | - | - | - | - | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `R2` R squared | published | 0.43 | 0.37 | 0.29 | 0.38 | 0.49 | 0.51 | 0.43 | 0.49 |
| `R2` R squared | reproduced | 0.43 | 0.37 | 0.29 | 0.39 | 0.48 | not computed | not computed | not computed |
| `R2` R squared | diff | 0.00 | 0.00 | 0.00 | +0.01 | -0.01 | - | - | - |
| `R2` R squared | status | PASS | PASS | PASS | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `R2` R squared | cause | - | - | - | `vintage_drift_inferred` | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |

### Table IV (p. 1625): Trading costs of volatility timing, market factor

35 cells: 7 PASS, 28 FAIL.

| statistic | value | realized_variance | realized_vol | expected_variance | no_leverage | leverage_1.5 |
|---|---|---|---|---|---|---|
| `abs_dw` mean absolute monthly change in weight | published | 0.73 | 0.38 | 0.37 | 0.16 | 0.16 |
| `abs_dw` mean absolute monthly change in weight | reproduced | 0.73 | 0.38 | 0.37 | 0.16 | 0.29 |
| `abs_dw` mean absolute monthly change in weight | diff | 0.00 | 0.00 | 0.00 | 0.00 | +0.13 |
| `abs_dw` mean absolute monthly change in weight | status | PASS | PASS | PASS | PASS | FAIL |
| `abs_dw` mean absolute monthly change in weight | cause | - | - | - | - | `paper_turnover_repeated` |
| `mean_return_pct` mean return, percent a year | published | 9.47 | 9.84 | 9.47 | 5.61 | 7.18 |
| `mean_return_pct` mean return, percent a year | reproduced | 9.63 | 9.94 | 9.53 | 5.58 | 7.14 |
| `mean_return_pct` mean return, percent a year | diff | +0.16 | +0.10 | +0.06 | -0.03 | -0.04 |
| `mean_return_pct` mean return, percent a year | status | FAIL | FAIL | FAIL | FAIL | FAIL |
| `mean_return_pct` mean return, percent a year | cause | `paper_mean_return_inconsistent` | `unexplained` | `unexplained` | `capped_rows_unexplained` | `capped_rows_unexplained` |
| `alpha_pct` alpha, percent a year | published | 4.86 | 3.85 | 3.30 | 2.12 | 3.10 |
| `alpha_pct` alpha, percent a year | reproduced | 4.86 | 3.32 | 3.85 | 2.10 | 3.07 |
| `alpha_pct` alpha, percent a year | diff | 0.00 | -0.53 | +0.55 | -0.02 | -0.03 |
| `alpha_pct` alpha, percent a year | status | PASS | FAIL | FAIL | FAIL | FAIL |
| `alpha_pct` alpha, percent a year | cause | - | `paper_alpha_swap` | `paper_alpha_swap` | `capped_rows_unexplained` | `capped_rows_unexplained` |
| `alpha_1bps` alpha after a cost of 1 bp | published | 4.77 | 3.80 | 3.26 | 2.10 | 3.08 |
| `alpha_1bps` alpha after a cost of 1 bp | reproduced | 4.78 | 3.27 | 3.80 | 2.08 | 3.04 |
| `alpha_1bps` alpha after a cost of 1 bp | diff | +0.01 | -0.53 | +0.54 | -0.02 | -0.04 |
| `alpha_1bps` alpha after a cost of 1 bp | status | FAIL | FAIL | FAIL | FAIL | FAIL |
| `alpha_1bps` alpha after a cost of 1 bp | cause | `revision_sized` | `paper_alpha_swap` | `paper_alpha_swap` | `capped_rows_unexplained` | `paper_turnover_repeated` |
| `alpha_10bps` alpha after a cost of 10 bps | published | 3.98 | 3.39 | 2.86 | 1.93 | 2.91 |
| `alpha_10bps` alpha after a cost of 10 bps | reproduced | 3.98 | 2.86 | 3.41 | 1.90 | 2.73 |
| `alpha_10bps` alpha after a cost of 10 bps | diff | 0.00 | -0.53 | +0.55 | -0.03 | -0.18 |
| `alpha_10bps` alpha after a cost of 10 bps | status | PASS | FAIL | FAIL | FAIL | FAIL |
| `alpha_10bps` alpha after a cost of 10 bps | cause | - | `paper_alpha_swap` | `paper_alpha_swap` | `capped_rows_unexplained` | `paper_turnover_repeated` |
| `alpha_14bps` alpha after a cost of 14 bps | published | 3.63 | 3.21 | 2.68 | 1.85 | 2.83 |
| `alpha_14bps` alpha after a cost of 14 bps | reproduced | 3.63 | 2.68 | 3.23 | 1.82 | 2.59 |
| `alpha_14bps` alpha after a cost of 14 bps | diff | 0.00 | -0.53 | +0.55 | -0.03 | -0.24 |
| `alpha_14bps` alpha after a cost of 14 bps | status | PASS | FAIL | FAIL | FAIL | FAIL |
| `alpha_14bps` alpha after a cost of 14 bps | cause | - | `paper_alpha_swap` | `paper_alpha_swap` | `capped_rows_unexplained` | `paper_turnover_repeated` |
| `breakeven_bps` break-even cost, bps | published | 56 | 84 | 74 | 110 | 161 |
| `breakeven_bps` break-even cost, bps | reproduced | 55 | 72 | 87 | 107 | 88 |
| `breakeven_bps` break-even cost, bps | diff | -1 | -12 | +13 | -3 | -73 |
| `breakeven_bps` break-even cost, bps | status | FAIL | FAIL | FAIL | FAIL | FAIL |
| `breakeven_bps` break-even cost, bps | cause | `revision_opposite` | `paper_alpha_swap` | `paper_alpha_swap` | `paper_rounded_breakeven` | `paper_turnover_repeated` |

### Table V (p. 1626): Volatility timing and leverage, market factor

56 cells: 35 PASS, 11 FAIL, 10 NOT_REPLICABLE.

#### Table V, Panel A: performance and weights (p. 1626)

| statistic | value | realized_variance | realized_vol | expected_variance | no_leverage | leverage_1.5 |
|---|---|---|---|---|---|---|
| `alpha` alpha, percent a year | published | 4.86 | 3.30 | 3.85 | 2.12 | 3.10 |
| `alpha` alpha, percent a year | reproduced | 4.86 | 3.32 | 3.85 | 2.10 | 3.07 |
| `alpha` alpha, percent a year | diff | 0.00 | +0.02 | 0.00 | -0.02 | -0.03 |
| `alpha` alpha, percent a year | status | PASS | FAIL | PASS | FAIL | FAIL |
| `alpha` alpha, percent a year | cause | - | `revision_sized` | - | `capped_rows_unexplained` | `capped_rows_unexplained` |
| `alpha_se` standard error of alpha | published | 1.56 | 1.02 | 1.36 | 0.71 | 0.98 |
| `alpha_se` standard error of alpha | reproduced | 1.56 | 1.02 | 1.36 | 0.71 | 0.98 |
| `alpha_se` standard error of alpha | diff | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| `alpha_se` standard error of alpha | status | PASS | PASS | PASS | PASS | PASS |
| `alpha_se` standard error of alpha | cause | - | - | - | - | - |
| `sharpe` Sharpe ratio | published | 0.52 | 0.53 | 0.51 | 0.52 | 0.53 |
| `sharpe` Sharpe ratio | reproduced | 0.51 | 0.53 | 0.51 | 0.52 | 0.53 |
| `sharpe` Sharpe ratio | diff | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| `sharpe` Sharpe ratio | status | FAIL | PASS | PASS | PASS | PASS |
| `sharpe` Sharpe ratio | cause | `paper_sharpe_inconsistent` | - | - | - | - |
| `appraisal_ratio` appraisal ratio | published | 0.34 | 0.33 | 0.30 | 0.30 | 0.33 |
| `appraisal_ratio` appraisal ratio | reproduced | 0.33 | 0.33 | 0.30 | 0.31 | 0.33 |
| `appraisal_ratio` appraisal ratio | diff | -0.01 | 0.00 | 0.00 | +0.01 | 0.00 |
| `appraisal_ratio` appraisal ratio | status | FAIL | PASS | PASS | FAIL | PASS |
| `appraisal_ratio` appraisal ratio | cause | `paper_appraisal_inconsistent` | - | - | `capped_rows_unexplained` | - |
| `w_p50` weight, median | published | 0.93 | 1.23 | 1.11 | 0.93 | 0.93 |
| `w_p50` weight, median | reproduced | 0.92 | 1.23 | 1.11 | 0.92 | 0.92 |
| `w_p50` weight, median | diff | -0.01 | 0.00 | 0.00 | -0.01 | -0.01 |
| `w_p50` weight, median | status | FAIL | PASS | PASS | FAIL | FAIL |
| `w_p50` weight, median | cause | `revision_opposite` | - | - | `revision_opposite` | `revision_opposite` |
| `w_p75` weight, 75th percentile | published | 1.59 | 1.61 | 1.71 | 1 | 1.5 |
| `w_p75` weight, 75th percentile | reproduced | 1.59 | 1.61 | 1.71 | 1 | 1.5 |
| `w_p75` weight, 75th percentile | diff | 0.00 | 0.00 | 0.00 | 0 | 0.0 |
| `w_p75` weight, 75th percentile | status | PASS | PASS | PASS | PASS | PASS |
| `w_p75` weight, 75th percentile | cause | - | - | - | - | - |
| `w_p90` weight, 90th percentile | published | 2.64 | 2.08 | 2.38 | 1 | 1.5 |
| `w_p90` weight, 90th percentile | reproduced | 2.64 | 2.08 | 2.38 | 1 | 1.5 |
| `w_p90` weight, 90th percentile | diff | 0.00 | 0.00 | 0.00 | 0 | 0.0 |
| `w_p90` weight, 90th percentile | status | PASS | PASS | PASS | PASS | PASS |
| `w_p90` weight, 90th percentile | cause | - | - | - | - | - |
| `w_p99` weight, 99th percentile | published | 6.39 | 3.36 | 4.58 | 1 | 1.5 |
| `w_p99` weight, 99th percentile | reproduced | 6.94 | 3.36 | 4.58 | 1 | 1.5 |
| `w_p99` weight, 99th percentile | diff | +0.55 | 0.00 | 0.00 | 0 | 0.0 |
| `w_p99` weight, 99th percentile | status | FAIL | PASS | PASS | PASS | PASS |
| `w_p99` weight, 99th percentile | cause | `unexplained` | - | - | - | - |

#### Table V, Panel B: options, 1986-2012 (p. 1626)

| statistic | value | buy_and_hold | vol_timing | calls | calls_puts |
|---|---|---|---|---|---|
| `sharpe` Sharpe ratio | published | 0.39 | 0.59 | 0.54 | 0.60 |
| `sharpe` Sharpe ratio | reproduced | 0.39 | 0.59 | not computed | not computed |
| `sharpe` Sharpe ratio | diff | 0.00 | 0.00 | - | - |
| `sharpe` Sharpe ratio | status | PASS | PASS | NOT_REPLICABLE | NOT_REPLICABLE |
| `sharpe` Sharpe ratio | cause | - | - | `option_data_proprietary` | `option_data_proprietary` |
| `alpha` alpha, percent a year | published | - | 4.03 | 5.90 | 6.67 |
| `alpha` alpha, percent a year | reproduced | - | 4.03 | not computed | not computed |
| `alpha` alpha, percent a year | diff | - | 0.00 | - | - |
| `alpha` alpha, percent a year | status | - | PASS | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha` alpha, percent a year | cause | - | - | `option_data_proprietary` | `option_data_proprietary` |
| `alpha_se` standard error of alpha | published | - | 1.81 | 3.01 | 2.86 |
| `alpha_se` standard error of alpha | reproduced | - | 1.79 | not computed | not computed |
| `alpha_se` standard error of alpha | diff | - | -0.02 | - | - |
| `alpha_se` standard error of alpha | status | - | FAIL | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha_se` standard error of alpha | cause | - | `option_panel_unexplained` | `option_data_proprietary` | `option_data_proprietary` |
| `beta` slope on the unmanaged factor | published | - | 0.53 | 0.59 | 0.59 |
| `beta` slope on the unmanaged factor | reproduced | - | 0.53 | not computed | not computed |
| `beta` slope on the unmanaged factor | diff | - | 0.00 | - | - |
| `beta` slope on the unmanaged factor | status | - | PASS | NOT_REPLICABLE | NOT_REPLICABLE |
| `beta` slope on the unmanaged factor | cause | - | - | `option_data_proprietary` | `option_data_proprietary` |
| `appraisal_ratio` appraisal ratio | published | - | 0.44 | 0.39 | 0.46 |
| `appraisal_ratio` appraisal ratio | reproduced | - | 0.44 | not computed | not computed |
| `appraisal_ratio` appraisal ratio | diff | - | 0.00 | - | - |
| `appraisal_ratio` appraisal ratio | status | - | PASS | NOT_REPLICABLE | NOT_REPLICABLE |
| `appraisal_ratio` appraisal ratio | cause | - | - | `option_data_proprietary` | `option_data_proprietary` |

### Table VI (p. 1630): Alphas with a risk parity control

40 cells: 9 PASS, 16 FAIL, 15 NOT_REPLICABLE.

| statistic | value | Mkt | FF3 | FF3 Mom | FF5 | FF5 Mom | HXZ | HXZ Mom | BAB |
|---|---|---|---|---|---|---|---|---|---|
| `alpha` alpha, percent a year | published | 4.86 | 5.00 | 4.09 | 1.32 | 1.97 | 2.03 | 2.38 | 5.67 |
| `alpha` alpha, percent a year | reproduced | 4.86 | 4.39 | 4.02 | 1.28 | 2.00 | not computed | not computed | not computed |
| `alpha` alpha, percent a year | diff | 0.00 | -0.61 | -0.07 | -0.04 | +0.03 | - | - | - |
| `alpha` alpha, percent a year | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha` alpha, percent a year | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `alpha_se` standard error of alpha | published | 1.56 | 1.00 | 0.57 | 0.31 | 0.40 | 0.32 | 0.44 | 0.98 |
| `alpha_se` standard error of alpha | reproduced | 1.56 | 0.95 | 0.55 | 0.32 | 0.39 | not computed | not computed | not computed |
| `alpha_se` standard error of alpha | diff | 0.00 | -0.05 | -0.02 | +0.01 | -0.01 | - | - | - |
| `alpha_se` standard error of alpha | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha_se` standard error of alpha | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `N` months | published | 1065 | 1065 | 1060 | 621 | 621 | 575 | 575 | 996 |
| `N` months | reproduced | 1065 | 1065 | 1060 | 621 | 621 | not computed | not computed | not computed |
| `N` months | diff | 0 | 0 | 0 | 0 | 0 | - | - | - |
| `N` months | status | PASS | PASS | PASS | PASS | PASS | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `N` months | cause | - | - | - | - | - | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `R2` R squared | published | 0.37 | 0.23 | 0.26 | 0.42 | 0.40 | 0.50 | 0.44 | 0.33 |
| `R2` R squared | reproduced | 0.37 | 0.18 | 0.25 | 0.43 | 0.37 | not computed | not computed | not computed |
| `R2` R squared | diff | 0.00 | -0.05 | -0.01 | +0.01 | -0.03 | - | - | - |
| `R2` R squared | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `R2` R squared | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |
| `RMSE` residual error, monthly x 12 | published | 51.39 | 34.30 | 20.25 | 8.279 | 9.108 | 8.497 | 9.455 | 29.73 |
| `RMSE` residual error, monthly x 12 | reproduced | 51.39 | 32.55 | 19.70 | 8.551 | 9.156 | not computed | not computed | not computed |
| `RMSE` residual error, monthly x 12 | diff | 0.00 | -1.75 | -0.55 | +0.272 | +0.048 | - | - | - |
| `RMSE` residual error, monthly x 12 | status | PASS | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `RMSE` residual error, monthly x 12 | cause | - | `mve_weights_from_last_subsample` | `mve_weights_differ` | `five_factor_inputs_inferred` | `five_factor_inputs_inferred` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` | `bab_not_from_french_library` |

### Table VII (p. 1631): Scaling by a common volatility

45 cells: 16 PASS, 14 FAIL, 15 NOT_REPLICABLE.

| statistic | value | Mkt | SMB | HML | Mom | RMW | CMA | FX | ROE | IA |
|---|---|---|---|---|---|---|---|---|---|---|
| `alpha` alpha, percent a year | published | 4.22 | 0.24 | 3.09 | 11.00 | 1.16 | -0.22 | -1.28 | 4.21 | 1.24 |
| `alpha` alpha, percent a year | reproduced | 4.24 | 0.31 | 3.12 | 10.92 | 1.12 | -0.14 | not computed | not computed | not computed |
| `alpha` alpha, percent a year | diff | +0.02 | +0.07 | +0.03 | -0.08 | -0.04 | +0.08 | - | - | - |
| `alpha` alpha, percent a year | status | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha` alpha, percent a year | cause | `revision_sized` | `common_component_unproven` | `revision_sized` | `common_component_unproven` | `vintage_drift_inferred` | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `alpha_se` standard error of alpha | published | 1.49 | 0.83 | 0.96 | 1.70 | 0.81 | 0.66 | 1.21 | 1.00 | 0.61 |
| `alpha_se` standard error of alpha | reproduced | 1.49 | 0.83 | 0.96 | 1.70 | 0.81 | 0.68 | not computed | not computed | not computed |
| `alpha_se` standard error of alpha | diff | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | +0.02 | - | - | - |
| `alpha_se` standard error of alpha | status | PASS | PASS | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `alpha_se` standard error of alpha | cause | - | - | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `N` months | published | 1061 | 1061 | 1061 | 1060 | 622 | 622 | 362 | 576 | 576 |
| `N` months | reproduced | 1061 | 1061 | 1061 | 1060 | 622 | 622 | not computed | not computed | not computed |
| `N` months | diff | 0 | 0 | 0 | 0 | 0 | 0 | - | - | - |
| `N` months | status | PASS | PASS | PASS | PASS | PASS | PASS | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `N` months | cause | - | - | - | - | - | - | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `R2` R squared | published | 0.42 | 0.45 | 0.36 | 0.33 | 0.44 | 0.51 | 0.64 | 0.47 | 0.56 |
| `R2` R squared | reproduced | 0.42 | 0.45 | 0.36 | 0.33 | 0.44 | 0.50 | not computed | not computed | not computed |
| `R2` R squared | diff | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | - | - | - |
| `R2` R squared | status | PASS | PASS | PASS | PASS | PASS | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `R2` R squared | cause | - | - | - | - | - | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |
| `RMSE` residual error, monthly x 12 | published | 49.31 | 28.74 | 33.87 | 46.57 | 19.11 | 16.67 | 18.49 | 22.13 | 15.06 |
| `RMSE` residual error, monthly x 12 | reproduced | 49.30 | 28.84 | 33.92 | 46.58 | 19.15 | 17.10 | not computed | not computed | not computed |
| `RMSE` residual error, monthly x 12 | diff | -0.01 | +0.10 | +0.05 | +0.01 | +0.04 | +0.43 | - | - | - |
| `RMSE` residual error, monthly x 12 | status | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | NOT_REPLICABLE | NOT_REPLICABLE | NOT_REPLICABLE |
| `RMSE` residual error, monthly x 12 | cause | `revision_opposite` | `common_component_unproven` | `revision_sized` | `revision_opposite` | `vintage_drift_inferred` | `vintage_drift_inferred` | `fx_daily_data_not_public` | `hxz_2015_vintage_not_archived` | `hxz_2015_vintage_not_archived` |

## Open differences

### Overview: what is open and what would settle it

One row per cause: 18 causes for the 141 FAIL cells, then 4 for the 118 NOT_REPLICABLE cells. Every such cell is counted once. The lists below show each cell.

A miss is the distance between the published and the reproduced value, both at the printed decimals, in units of the last printed digit: 0.62 against 0.61 is one unit, and so is 56 against 55. The largest miss names its cell by table, panel, column and statistic, and the first one listed if several are equal. A dash means that nothing was computed.

The size is information only. A miss of one unit is still a FAIL, and there is no tolerance. The extension to the latest data (`--extend`) is built with these mismatches labelled; it is an extension, not a replication, and has no pass or fail.

| cause | evidence | tables | cells | off by one unit | largest miss, units | cell with the largest miss | what would settle it |
|---|---|---|---|---|---|---|---|
| `revision_sized` | likely | I, IV, V, VII | 10 | 4 | 8 | I A SMB alpha | The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived. |
| `vintage_drift` | likely | I | 2 | 1 | 20 | I A SMB RMSE | The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived. |
| `revision_opposite` | unknown | I, IV, V, VII | 11 | 7 | 6 | I B HML alpha | Not known. No public source found so far explains these cells. |
| `vintage_drift_inferred` | likely | I, III, VII | 23 | 10 | 45 | I A CMA RMSE | The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived. |
| `mve_weights_from_last_subsample` | likely | II, VI | 16 | 0 | 195 | II A FF3 RMSE | The months behind the authors' FF3 weights would settle these cells. Until then the full-sample weights that the paper describes are kept. |
| `mve_weights_differ` | unknown | II, VI | 15 | 3 | 55 | VI FF3 Mom RMSE | How the weights of the two MVE portfolios with data from 1926 were made would settle these cells. |
| `five_factor_inputs_inferred` | likely | II, VI | 26 | 6 | 272 | VI FF5 RMSE | The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived. |
| `five_factor_inputs_differ` | proven | II | 2 | 0 | 4 | II A FF5 Mom original_sharpe | The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived. |
| `paper_mean_return_inconsistent` | proven | IV | 1 | 0 | 16 | IV realized_variance mean_return_pct | No data can give all these printed numbers at once. |
| `unexplained` | unknown | IV, V | 3 | 0 | 55 | V A realized_variance w_p99 | Not known. No public source found so far explains these cells. |
| `paper_alpha_swap` | proven | IV | 10 | 0 | 55 | IV expected_variance alpha_pct | No other data: it appears to be a transposition in the printed table. The cells stay FAIL, because the printed table is the target. |
| `capped_rows_unexplained` | unknown | IV, V | 10 | 1 | 4 | IV leverage_1.5 mean_return_pct | Not known. No public source found so far explains these cells. |
| `paper_rounded_breakeven` | likely | IV | 1 | 0 | 3 | IV no_leverage breakeven_bps | No other data: the other break-even numbers follow from unrounded or rounded inputs alike. |
| `paper_turnover_repeated` | likely | IV | 5 | 0 | 73 | IV leverage_1.5 breakeven_bps | No other data: the turnover in the 50 percent leverage row appears to repeat the no-leverage row. The cells stay FAIL, because the printed table is the target. |
| `paper_sharpe_inconsistent` | proven | V | 1 | 1 | 1 | V A realized_variance sharpe | No other data: the paper's own Table II prints the value reproduced here. |
| `paper_appraisal_inconsistent` | proven | V | 1 | 1 | 1 | V A realized_variance appraisal_ratio | No other data: the paper's own Table II prints 0.33 for the same ratio, and Table I implies it. |
| `option_panel_unexplained` | unknown | V | 1 | 0 | 2 | V B 1986-2012 vol_timing alpha_se | Not known. No public source found so far explains these cells. |
| `common_component_unproven` | unknown | VII | 3 | 0 | 10 | VII SMB RMSE | The loadings of the authors' component and the factors in it would settle these cells. The table headed 'scaled by' shows how the average that footnote 15 names would do. |
| `fx_daily_data_not_public` | data not available | I, III, VII | 20 | - | - | - | The daily currency carry data would close this gap. |
| `hxz_2015_vintage_not_archived` | data not available | I, II, III, VI, VII | 74 | - | - | - | The 2015 files of Hou, Xue and Zhang would close this gap. Today's reconstructed files could only give a labelled approximation, not a replication. |
| `bab_not_from_french_library` | not covered | I, VI | 14 | - | - | - | Nothing within this project: BAB is not from the French library, so it is not covered. |
| `option_data_proprietary` | data not available | V | 10 | - | - | - | The option portfolio returns would close this gap. |
| total | - | I, II, III, IV, V, VI, VII | 259 | 34 | 272 | VI FF5 RMSE | - |

### Cells that do not match (141 FAIL)

Grouped by cause. Each cause is marked proven, likely (it fits the evidence, but is not shown to be true) or unknown.

#### revision_sized (10 cells, likely)

Likely cause, not proven: going back from the archived CRSP 201509 files to the older 201406 files moves this cell toward the printed value, and by at least the gap; see METHOD.md.

What would settle it: The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| I | A | 1619 | SMB | beta | 0.62 | 0.61 | -0.01 |
| I | A | 1619 | SMB | alpha | -0.58 | -0.50 | +0.08 |
| I | A | 1619 | SMB | R2 | 0.38 | 0.37 | -0.01 |
| I | B | 1619 | SMB | alpha | -0.33 | -0.27 | +0.06 |
| I | A | 1619 | Mom | RMSE | 50.37 | 50.36 | -0.01 |
| IV | - | 1625 | realized_variance | alpha_1bps | 4.77 | 4.78 | +0.01 |
| V | A | 1626 | realized_vol | alpha | 3.30 | 3.32 | +0.02 |
| VII | - | 1631 | Mkt | alpha | 4.22 | 4.24 | +0.02 |
| VII | - | 1631 | HML | alpha | 3.09 | 3.12 | +0.03 |
| VII | - | 1631 | HML | RMSE | 33.87 | 33.92 | +0.05 |

#### vintage_drift (2 cells, likely)

Likely cause, not proven: going back from the archived CRSP 201509 files to the older 201406 files moves this cell toward the printed value, but by less than the gap. The authors' mid-2015 French files are not archived; see METHOD.md.

What would settle it: The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| I | A | 1619 | SMB | RMSE | 30.44 | 30.64 | +0.20 |
| I | B | 1619 | SMB | alpha_se | 0.89 | 0.90 | +0.01 |

#### revision_opposite (11 cells, unknown)

Unknown: going back from the archived CRSP 201509 files to the older 201406 files moves this cell away from the printed value, so the measured French revision does not explain the gap, although it is larger than the gap; see METHOD.md.

- The HML and Mom numbers of Table I Panel A stand unchanged since the draft of 2015-11-23, so the authors' files are older than that day. A release between the two archived ones is the natural candidate, and none is archived.

What would settle it: Not known. No public source found so far explains these cells.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| I | A | 1619 | HML | alpha | 1.97 | 1.92 | -0.05 |
| I | A | 1619 | HML | RMSE | 34.92 | 34.91 | -0.01 |
| I | B | 1619 | HML | alpha | 2.66 | 2.60 | -0.06 |
| I | A | 1619 | Mom | alpha | 12.51 | 12.54 | +0.03 |
| I | B | 1619 | Mom | alpha | 10.52 | 10.55 | +0.03 |
| IV | - | 1625 | realized_variance | breakeven_bps | 56 | 55 | -1 |
| V | A | 1626 | realized_variance | w_p50 | 0.93 | 0.92 | -0.01 |
| V | A | 1626 | no_leverage | w_p50 | 0.93 | 0.92 | -0.01 |
| V | A | 1626 | leverage_1.5 | w_p50 | 0.93 | 0.92 | -0.01 |
| VII | - | 1631 | Mkt | RMSE | 49.31 | 49.30 | -0.01 |
| VII | - | 1631 | Mom | RMSE | 46.57 | 46.58 | +0.01 |

#### vintage_drift_inferred (23 cells, likely)

Likely cause, not measured: the authors' mid-2015 French files are not archived, and no earlier five-factor daily file is archived to measure the size of revisions; see METHOD.md.

What would settle it: The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| I | A | 1619 | RMW | alpha | 2.44 | 2.40 | -0.04 |
| I | A | 1619 | RMW | alpha_se | 0.83 | 0.82 | -0.01 |
| I | A | 1619 | RMW | RMSE | 20.16 | 20.12 | -0.04 |
| I | B | 1619 | RMW | alpha | 3.18 | 3.15 | -0.03 |
| I | A | 1619 | CMA | beta | 0.68 | 0.67 | -0.01 |
| I | A | 1619 | CMA | alpha | 0.38 | 0.40 | +0.02 |
| I | A | 1619 | CMA | alpha_se | 0.67 | 0.69 | +0.02 |
| I | A | 1619 | CMA | R2 | 0.46 | 0.45 | -0.01 |
| I | A | 1619 | CMA | RMSE | 17.55 | 18.00 | +0.45 |
| I | B | 1619 | CMA | alpha | -0.01 | 0.02 | +0.03 |
| I | B | 1619 | CMA | alpha_se | 0.68 | 0.70 | +0.02 |
| III | - | 1624 | RMW | R2 | 0.38 | 0.39 | +0.01 |
| III | - | 1624 | CMA | beta0 | 0.77 | 0.76 | -0.01 |
| III | - | 1624 | CMA | beta0_se | 0.06 | 0.07 | +0.01 |
| III | - | 1624 | CMA | beta1_rec | -0.41 | -0.40 | +0.01 |
| III | - | 1624 | CMA | beta1_rec_se | 0.07 | 0.08 | +0.01 |
| III | - | 1624 | CMA | R2 | 0.49 | 0.48 | -0.01 |
| VII | - | 1631 | RMW | alpha | 1.16 | 1.12 | -0.04 |
| VII | - | 1631 | CMA | alpha | -0.22 | -0.14 | +0.08 |
| VII | - | 1631 | CMA | alpha_se | 0.66 | 0.68 | +0.02 |
| VII | - | 1631 | CMA | R2 | 0.51 | 0.50 | -0.01 |
| VII | - | 1631 | RMW | RMSE | 19.11 | 19.15 | +0.04 |
| VII | - | 1631 | CMA | RMSE | 16.67 | 17.10 | +0.43 |

#### mve_weights_from_last_subsample (16 cells, likely)

Likely: weights estimated on 1986-2015 only, instead of on the whole sample, bring all 14 FF3 cells of Table II close to the printed values, and the failing FF3 cells of Table VI too: alpha 5.02, s.e. 1.00, R2 0.22 and RMSE 34.46. Proven is only that the printed column does not come from full-sample weights on these files: its RMSE and R2 imply a portfolio volatility of 11.24 to 11.31 percent a year, and the full-sample weights give 10.36. Every version of the paper describes full-sample weights and none names other months, so nothing is changed; see METHOD.md.

What would settle it: The months behind the authors' FF3 weights would settle these cells. Until then the full-sample weights that the paper describes are kept.

Information only, not used for any cell: Table II with weights estimated on the last subsample. The FF3 weights are then 0.42 Mkt-RF, 0.10 SMB, 0.47 HML. Miss is the sum of all differences in units of the last printed digit. The alternative helps FF3 alone, and a setting for one column is not allowed.

| weights from | PASS | miss | Mkt PASS | FF3 PASS | FF3 Mom PASS | FF5 PASS | FF5 Mom PASS |
|---|---|---|---|---|---|---|---|
| whole sample (used) | 23 | 829 | 14 | 2 | 3 | 3 | 1 |
| 1986-01 to 2015-04 (not used) | 26 | 1027 | 14 | 8 | 1 | 2 | 1 |

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| II | A | 1622 | FF3 | alpha | 4.99 | 4.39 | -0.60 |
| II | A | 1622 | FF3 | alpha_se | 1.00 | 0.95 | -0.05 |
| II | A | 1622 | FF3 | R2 | 0.22 | 0.18 | -0.04 |
| II | A | 1622 | FF3 | RMSE | 34.50 | 32.55 | -1.95 |
| II | A | 1622 | FF3 | managed_sharpe | 0.69 | 0.64 | -0.05 |
| II | A | 1622 | FF3 | appraisal_ratio | 0.50 | 0.47 | -0.03 |
| II | B 1926-1955 | 1622 | FF3 | alpha | 1.94 | 1.14 | -0.80 |
| II | B 1926-1955 | 1622 | FF3 | alpha_se | 0.92 | 0.68 | -0.24 |
| II | B 1956-1985 | 1622 | FF3 | alpha | 0.99 | 1.72 | +0.73 |
| II | B 1956-1985 | 1622 | FF3 | alpha_se | 1.43 | 1.40 | -0.03 |
| II | B 1986-2015 | 1622 | FF3 | alpha | 5.66 | 3.90 | -1.76 |
| II | B 1986-2015 | 1622 | FF3 | alpha_se | 1.74 | 1.69 | -0.05 |
| VI | - | 1630 | FF3 | alpha | 5.00 | 4.39 | -0.61 |
| VI | - | 1630 | FF3 | alpha_se | 1.00 | 0.95 | -0.05 |
| VI | - | 1630 | FF3 | R2 | 0.23 | 0.18 | -0.05 |
| VI | - | 1630 | FF3 | RMSE | 34.30 | 32.55 | -1.75 |

#### mve_weights_differ (15 cells, unknown)

Unknown: the printed RMSE and R2 of this portfolio in Table II imply a volatility of 6.73 to 6.78 percent a year, and the full-sample weights on these files give 6.55 (6.55 on the 2014 files too). So it is proven that the authors' weights differ from these, but not why. Weights from 1986-2015, which help FF3, give 7.60 here and do not explain it.

- The slides of 2016-02-04 (p. 9) print this column already. The draft of 2015-11-23 has another portfolio of the same four factors (Table 1, p. 38: RMSE 25.34, R2 0.33), so the authors changed its weights between the two, without saying how.
- The misses in Table VI have the sign of those in Table II and about their size, so they come with the portfolio and not with the risk parity control.

What would settle it: How the weights of the two MVE portfolios with data from 1926 were made would settle these cells.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| II | A | 1622 | FF3 Mom | alpha | 4.04 | 4.00 | -0.04 |
| II | A | 1622 | FF3 Mom | alpha_se | 0.57 | 0.54 | -0.03 |
| II | A | 1622 | FF3 Mom | R2 | 0.25 | 0.24 | -0.01 |
| II | A | 1622 | FF3 Mom | RMSE | 20.27 | 19.79 | -0.48 |
| II | A | 1622 | FF3 Mom | appraisal_ratio | 0.69 | 0.70 | +0.01 |
| II | B 1926-1955 | 1622 | FF3 Mom | alpha | 2.45 | 2.33 | -0.12 |
| II | B 1926-1955 | 1622 | FF3 Mom | alpha_se | 0.74 | 0.70 | -0.04 |
| II | B 1956-1985 | 1622 | FF3 Mom | alpha | 2.54 | 2.52 | -0.02 |
| II | B 1956-1985 | 1622 | FF3 Mom | alpha_se | 1.16 | 1.08 | -0.08 |
| II | B 1986-2015 | 1622 | FF3 Mom | alpha | 4.98 | 4.90 | -0.08 |
| II | B 1986-2015 | 1622 | FF3 Mom | alpha_se | 0.95 | 0.91 | -0.04 |
| VI | - | 1630 | FF3 Mom | alpha | 4.09 | 4.02 | -0.07 |
| VI | - | 1630 | FF3 Mom | alpha_se | 0.57 | 0.55 | -0.02 |
| VI | - | 1630 | FF3 Mom | R2 | 0.26 | 0.25 | -0.01 |
| VI | - | 1630 | FF3 Mom | RMSE | 20.25 | 19.70 | -0.55 |

#### five_factor_inputs_inferred (26 cells, likely)

Likely: the printed Sharpe ratio of this portfolio cannot be reached on the pinned files, so the authors' five-factor inputs differed; the size of the effect on this cell is not measured.

What would settle it: The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| II | A | 1622 | FF5 | alpha | 1.34 | 1.28 | -0.06 |
| II | A | 1622 | FF5 Mom | alpha | 2.01 | 1.98 | -0.03 |
| II | A | 1622 | FF5 Mom | alpha_se | 0.39 | 0.38 | -0.01 |
| II | A | 1622 | FF5 | R2 | 0.42 | 0.43 | +0.01 |
| II | A | 1622 | FF5 Mom | R2 | 0.40 | 0.37 | -0.03 |
| II | A | 1622 | FF5 | RMSE | 8.28 | 8.58 | +0.30 |
| II | A | 1622 | FF5 Mom | RMSE | 9.11 | 9.16 | +0.05 |
| II | A | 1622 | FF5 | managed_sharpe | 1.20 | 1.15 | -0.05 |
| II | A | 1622 | FF5 Mom | managed_sharpe | 1.42 | 1.39 | -0.03 |
| II | A | 1622 | FF5 | appraisal_ratio | 0.56 | 0.52 | -0.04 |
| II | A | 1622 | FF5 Mom | appraisal_ratio | 0.77 | 0.75 | -0.02 |
| II | B 1956-1985 | 1622 | FF5 | alpha | 0.13 | 0.11 | -0.02 |
| II | B 1956-1985 | 1622 | FF5 | alpha_se | 0.43 | 0.48 | +0.05 |
| II | B 1956-1985 | 1622 | FF5 Mom | alpha | 0.71 | 0.64 | -0.07 |
| II | B 1956-1985 | 1622 | FF5 Mom | alpha_se | 0.67 | 0.66 | -0.01 |
| II | B 1986-2015 | 1622 | FF5 | alpha | 1.88 | 1.93 | +0.05 |
| II | B 1986-2015 | 1622 | FF5 Mom | alpha | 2.65 | 2.56 | -0.09 |
| II | B 1986-2015 | 1622 | FF5 Mom | alpha_se | 0.47 | 0.45 | -0.02 |
| VI | - | 1630 | FF5 | alpha | 1.32 | 1.28 | -0.04 |
| VI | - | 1630 | FF5 Mom | alpha | 1.97 | 2.00 | +0.03 |
| VI | - | 1630 | FF5 | alpha_se | 0.31 | 0.32 | +0.01 |
| VI | - | 1630 | FF5 Mom | alpha_se | 0.40 | 0.39 | -0.01 |
| VI | - | 1630 | FF5 | R2 | 0.42 | 0.43 | +0.01 |
| VI | - | 1630 | FF5 Mom | R2 | 0.40 | 0.37 | -0.03 |
| VI | - | 1630 | FF5 | RMSE | 8.279 | 8.551 | +0.272 |
| VI | - | 1630 | FF5 Mom | RMSE | 9.108 | 9.156 | +0.048 |

#### five_factor_inputs_differ (2 cells, proven)

Proven that the inputs differ: no static weights reach the printed Sharpe ratio on the pinned files, where the maximum over the regression months is 1.1598 (FF5) and 1.3048 (FF5 Mom). That the difference is a French revision of the five-factor files is likely.

- Proven is only that the pinned files cannot give these ratios. Why the authors' inputs differ is likely only.

What would settle it: The French files that the authors downloaded in mid-2015 would settle these cells. They are not archived.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| II | A | 1622 | FF5 | original_sharpe | 1.19 | 1.16 | -0.03 |
| II | A | 1622 | FF5 Mom | original_sharpe | 1.34 | 1.30 | -0.04 |

#### paper_mean_return_inconsistent (1 cell, proven)

The printed values do not agree with each other: with alpha 4.86 and beta 0.61 (Table I), a mean return of 9.47 needs a market mean of 7.48 to 7.64 percent. Over the volatility that the printed RMSE and R2 imply, that is a market Sharpe ratio of 0.40 to 0.41, and Table II prints 0.42. The 9.47 is in print since the draft of 2015-11-23, where the expected-variance row has the same number.

- Proven is that the printed numbers do not agree with each other, if all are from the same months. How the 9.47 came about is not known; a copy from or to the expected-variance row is possible.

What would settle it: No data can give all these printed numbers at once.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| IV | - | 1625 | realized_variance | mean_return_pct | 9.47 | 9.63 | +0.16 |

#### unexplained (3 cells, unknown)

Unknown: no cause established.

- Table IV, mean returns of realized vol and expected variance: 0.10 and 0.06 high here, with the printed values unchanged since the draft of 2015-11-23. The expected-variance row prints the same 9.47 as the baseline.
- Table V, 99th percentile of the baseline weight: no percentile rule tried gives 6.39.

What would settle it: Not known. No public source found so far explains these cells.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| IV | - | 1625 | realized_vol | mean_return_pct | 9.84 | 9.94 | +0.10 |
| IV | - | 1625 | expected_variance | mean_return_pct | 9.47 | 9.53 | +0.06 |
| V | A | 1626 | realized_variance | w_p99 | 6.39 | 6.94 | +0.55 |

#### paper_alpha_swap (10 cells, proven)

Proven: Tables IV and V print these two alphas in opposite order. Table IV prints 3.85 (realized vol) and 3.30 (expected variance), Table V prints 3.30 and 3.85. The authors' 2015 draft agrees with Table V: its appendix table on expected variance (2015-11-23, Table 8, p. 56) has 3.85 with s.e. 1.36, as does the value here. Still inferred: that the 3.30 belongs to realized vol, and that the two were exchanged. The costs and break-even in Table IV follow from the printed alphas.

What would settle it: No other data: it appears to be a transposition in the printed table. The cells stay FAIL, because the printed table is the target.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| IV | - | 1625 | realized_vol | alpha_pct | 3.85 | 3.32 | -0.53 |
| IV | - | 1625 | realized_vol | alpha_1bps | 3.80 | 3.27 | -0.53 |
| IV | - | 1625 | realized_vol | alpha_10bps | 3.39 | 2.86 | -0.53 |
| IV | - | 1625 | realized_vol | alpha_14bps | 3.21 | 2.68 | -0.53 |
| IV | - | 1625 | realized_vol | breakeven_bps | 84 | 72 | -12 |
| IV | - | 1625 | expected_variance | alpha_pct | 3.30 | 3.85 | +0.55 |
| IV | - | 1625 | expected_variance | alpha_1bps | 3.26 | 3.80 | +0.54 |
| IV | - | 1625 | expected_variance | alpha_10bps | 2.86 | 3.41 | +0.55 |
| IV | - | 1625 | expected_variance | alpha_14bps | 2.68 | 3.23 | +0.55 |
| IV | - | 1625 | expected_variance | breakeven_bps | 74 | 87 | +13 |

#### capped_rows_unexplained (10 cells, unknown)

Unknown: the alphas of the two capped strategies are 0.02 to 0.03 low and the mean returns 0.03 to 0.04, and the costs follow from the alpha. These rows are not in the drafts of 2015-11-23 and 2016-04-06 and first appear in the NBER version of April 2016, so they were computed later than the rest of the table. Whether on other files is not known.

What would settle it: Not known. No public source found so far explains these cells.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| IV | - | 1625 | no_leverage | mean_return_pct | 5.61 | 5.58 | -0.03 |
| IV | - | 1625 | no_leverage | alpha_pct | 2.12 | 2.10 | -0.02 |
| IV | - | 1625 | no_leverage | alpha_1bps | 2.10 | 2.08 | -0.02 |
| IV | - | 1625 | no_leverage | alpha_10bps | 1.93 | 1.90 | -0.03 |
| IV | - | 1625 | no_leverage | alpha_14bps | 1.85 | 1.82 | -0.03 |
| IV | - | 1625 | leverage_1.5 | mean_return_pct | 7.18 | 7.14 | -0.04 |
| IV | - | 1625 | leverage_1.5 | alpha_pct | 3.10 | 3.07 | -0.03 |
| V | A | 1626 | no_leverage | alpha | 2.12 | 2.10 | -0.02 |
| V | A | 1626 | no_leverage | appraisal_ratio | 0.30 | 0.31 | +0.01 |
| V | A | 1626 | leverage_1.5 | alpha | 3.10 | 3.07 | -0.03 |

#### paper_rounded_breakeven (1 cell, likely)

Likely: the printed 110 is what the printed, rounded numbers give, 2.12 / (12 x 0.16). With the unrounded turnover of 0.164 even the printed alpha gives 107 or 108.

What would settle it: No other data: the other break-even numbers follow from unrounded or rounded inputs alike.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| IV | - | 1625 | no_leverage | breakeven_bps | 110 | 107 | -3 |

#### paper_turnover_repeated (5 cells, likely)

Likely: the printed |dw| of 0.16 repeats the no-leverage row, and the printed costs and break-even follow from it. A cap at 1.5 cannot trade less than a cap at 1 on the same weight, and trades more whenever the weight moves between 1 and 1.5. The small difference in the alpha itself carries over and is unexplained.

What would settle it: No other data: the turnover in the 50 percent leverage row appears to repeat the no-leverage row. The cells stay FAIL, because the printed table is the target.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| IV | - | 1625 | leverage_1.5 | abs_dw | 0.16 | 0.29 | +0.13 |
| IV | - | 1625 | leverage_1.5 | alpha_1bps | 3.08 | 3.04 | -0.04 |
| IV | - | 1625 | leverage_1.5 | alpha_10bps | 2.91 | 2.73 | -0.18 |
| IV | - | 1625 | leverage_1.5 | alpha_14bps | 2.83 | 2.59 | -0.24 |
| IV | - | 1625 | leverage_1.5 | breakeven_bps | 161 | 88 | -73 |

#### paper_sharpe_inconsistent (1 cell, proven)

The printed values do not agree with each other: Table II (p. 1622, Panel A, Mkt) prints 0.51 as the Sharpe ratio of this same strategy, which is the value reproduced here, and Table V prints 0.52.

What would settle it: No other data: the paper's own Table II prints the value reproduced here.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| V | A | 1626 | realized_variance | sharpe | 0.52 | 0.51 | -0.01 |

#### paper_appraisal_inconsistent (1 cell, proven)

The paper's Table II (p. 1622, Panel A, Mkt) prints an appraisal ratio of 0.33 for this same strategy, and its Table I (p. 1619) implies it: alpha 4.86 and RMSE 51.39 give sqrt(12) x 4.86 / 51.39 = 0.33. Table V prints 0.34.

What would settle it: No other data: the paper's own Table II prints 0.33 for the same ratio, and Table I implies it.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| V | A | 1626 | realized_variance | appraisal_ratio | 0.34 | 0.33 | -0.01 |

#### option_panel_unexplained (1 cell, unknown)

Unknown: the other five option-free cells of this panel match. An open possibility, not a fact: the authors may have used the index return of the option data set instead of the French market factor.

What would settle it: Not known. No public source found so far explains these cells.

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| V | B 1986-2012 | 1626 | vol_timing | alpha_se | 1.81 | 1.79 | -0.02 |

#### common_component_unproven (3 cells, unknown)

Unknown: the gap is larger than what French revisions alone do to this cell. The authors' component also holds factors that are not available here (FX, ROE, IA), which would change its loadings; the plain average of the four variances, with slightly different weights, moves the SMB alpha from 0.31 to 0.27 and the Mom alpha from 10.92 to the printed 11.00. The effect of the missing factors is not measured; see METHOD.md.

What would settle it: The loadings of the authors' component and the factors in it would settle these cells. The table headed 'scaled by' shows how the average that footnote 15 names would do.

Information only, not used for any cell: footnote 15 (p. 1630) says that an equal-weighted average across factors gives similar results. The average of the four realized variances matches more cells than the component. The note to Table VII names the component, so the component is used.

| scaled by | PASS | miss | Mkt PASS | SMB PASS | HML PASS | Mom PASS | RMW PASS | CMA PASS |
|---|---|---|---|---|---|---|---|---|
| first principal component (used) | 16 | 99 | 3 | 3 | 3 | 3 | 3 | 1 |
| average of the four variances (not used) | 20 | 72 | 5 | 3 | 4 | 4 | 3 | 1 |

| table | panel | page | column | statistic | published | reproduced | diff |
|---|---|---|---|---|---|---|---|
| VII | - | 1631 | SMB | alpha | 0.24 | 0.31 | +0.07 |
| VII | - | 1631 | Mom | alpha | 11.00 | 10.92 | -0.08 |
| VII | - | 1631 | SMB | RMSE | 28.74 | 28.84 | +0.10 |

### Cells that are not computed (118 NOT_REPLICABLE)

104 of these cells need data that is not public. 14 are BAB cells, which are not covered because their data is not from the French library. Nothing is computed for any of them.

#### fx_daily_data_not_public (20 cells)

Reason: the authors' volatility uses daily exchange-rate changes of the high and low carry portfolios supplied by Adrien Verdelhan (p. 1616); no public daily series is known.

What would settle it: The daily currency carry data would close this gap.

| table | panel | page | columns | statistics | cells |
|---|---|---|---|---|---|
| I | A | 1619 | FX | beta, beta_se, alpha, alpha_se, N, R2, RMSE | 7 |
| I | B | 1619 | FX | alpha, alpha_se | 2 |
| III | - | 1624 | FX | beta0, beta0_se, beta1_rec, beta1_rec_se, N, R2 | 6 |
| VII | - | 1631 | FX | alpha, alpha_se, N, R2, RMSE | 5 |

#### hxz_2015_vintage_not_archived (74 cells)

Reason: no public 2015 copy of the Hou-Xue-Zhang daily and monthly factors was found; today's global-q.org files are a later reconstruction.

What would settle it: The 2015 files of Hou, Xue and Zhang would close this gap. Today's reconstructed files could only give a labelled approximation, not a replication.

| table | panel | page | columns | statistics | cells |
|---|---|---|---|---|---|
| I | A | 1619 | ROE, IA | beta, beta_se, alpha, alpha_se, N, R2, RMSE | 14 |
| I | B | 1619 | ROE, IA | alpha, alpha_se | 4 |
| II | A | 1622 | HXZ, HXZ Mom | alpha, alpha_se, N, R2, RMSE, original_sharpe, managed_sharpe, appraisal_ratio | 16 |
| II | B 1956-1985 | 1622 | HXZ, HXZ Mom | alpha, alpha_se | 4 |
| II | B 1986-2015 | 1622 | HXZ, HXZ Mom | alpha, alpha_se | 4 |
| III | - | 1624 | ROE, IA | beta0, beta0_se, beta1_rec, beta1_rec_se, N, R2 | 12 |
| VI | - | 1630 | HXZ, HXZ Mom | alpha, alpha_se, N, R2, RMSE | 10 |
| VII | - | 1631 | ROE, IA | alpha, alpha_se, N, R2, RMSE | 10 |

#### bab_not_from_french_library (14 cells)

Reason: not covered: BAB is built from AQR and Frazzini-Pedersen data, not from Kenneth French's library, which is the only factor source of ff-axi.

What would settle it: Nothing within this project: BAB is not from the French library, so it is not covered.

| table | panel | page | columns | statistics | cells |
|---|---|---|---|---|---|
| I | A | 1619 | BAB | beta, beta_se, alpha, alpha_se, N, R2, RMSE | 7 |
| I | B | 1619 | BAB | alpha, alpha_se | 2 |
| VI | - | 1630 | BAB | alpha, alpha_se, N, R2, RMSE | 5 |

#### option_data_proprietary (10 cells)

Reason: needs the S&amp;P 500 option portfolio returns of Constantinides, Jackwerth and Savov (2013), April 1986 to January 2012 (p. 1626); they rest on proprietary option data.

What would settle it: The option portfolio returns would close this gap.

| table | panel | page | columns | statistics | cells |
|---|---|---|---|---|---|
| V | B 1986-2012 | 1626 | calls, calls_puts | sharpe, alpha, alpha_se, beta, appraisal_ratio | 10 |

### Work still open (0 NOT_IMPLEMENTED)

None: every cell is either computed or listed above.

## Comparison with the public replication ballast

ballast (<https://github.com/mal0ware/ballast>) is another public replication of Table I. It is a comparison and never a target: the published paper is the only target, no value here is tuned to ballast, and nothing in this section changes a PASS or a FAIL.

Of the 42 French-factor cells of Table I Panel A, ballast differs from the paper in 28 and equals it in 14. ff-axi equals the paper and ballast does not in 13; ballast equals it and ff-axi does not in 1; both equal it in 13, and neither in 15.

### What ballast used

- Values: ballast commit `96fa404758460215405888c1b7bd2ff59ec4c7fd`, copied to `ballast_table1.json`. MIT license, Copyright (c) 2026 Mal0ss; the notice is in that file. ballast's own result files are copied unchanged to `replication/moreira-muir/ballast/`.
- Data: the files of the CRSP 202609 release, downloaded 2026-11-23. They are not pinned here, so that release was not rerun.
- The paper values here are those of `targets.csv`. ballast read the NBER version, and the paper values in its file agree in all cells. Its own flags of differing cells agree with this table.

| file in ballast | SHA-256 |
|---|---|
| results/table1_paper_sample.csv | `742ccdabcb74db27744038a240aa88ac84359c7ac17284b6e6065a1c34b7b494` |
| results/table1_differences.csv | `fea2c618963fc18faff6504bdffec1e324b5baff8a619365bd3918f97282685b` |
| results/data_vintage.json | `48ed9c80e0ed295327a4f9782ee0aba4281208f58f85507b8d588f17e3368923` |

| choice | ballast | ff-axi |
|---|---|---|
| Realized variance of month t-1 | sum of squared deviations from the month's mean daily return | the same sum divided by the number of days less one |
| Robust standard errors | HC0 (White), no small-sample factor | HC1, variance x n / (n - k) |
| Months behind the standard deviation of f in c | regression months only | every month, also the first one, which has no prior variance |
| Monthly return | French monthly file | the same |
| RMSE | divisor n - k, x 12 | the same |

The sample months and N are the same for every factor, so the start and the end of the sample are ruled out as causes.

| factor | months, ballast | months, ff-axi |
|---|---|---|
| Mkt | 1926-08 to 2015-04 | 1926-08 to 2015-04 |
| SMB | 1926-08 to 2015-04 | 1926-08 to 2015-04 |
| HML | 1926-08 to 2015-04 | 1926-08 to 2015-04 |
| Mom | 1927-01 to 2015-04 | 1927-01 to 2015-04 |
| RMW | 1963-08 to 2015-04 | 1963-08 to 2015-04 |
| CMA | 1963-08 to 2015-04 | 1963-08 to 2015-04 |

### Measured parts and causes

ballast's conventions were run on the pinned 201509 files. The convention part is that value less ff-axi's. The remaining part is ballast's value less that value: it holds the change of data release plus any code difference that was not detected. Both are taken before rounding, and together they make ballast less ff-axi. All other columns are at the printed decimals.

One rule, based on the values at the printed decimals, gives every differing cell its cause. A cause says what the evidence supports; it is not proof. The rule does not weigh the two parts, so read their sizes next to it.

| cause | cells | remaining part is the larger one | rule |
|---|---|---|---|
| data release | 1 | 1 | ballast's conventions on 201509 equal the paper and ballast does not, so the evidence points to the data release. |
| conventions | 3 | 0 | ff-axi equals the paper on 201509 and ballast's conventions on the same files do not, so the conventions alone are enough to lose the cell. The printed value is the one that ballast has. |
| conventions and data release | 9 | 3 | as for conventions, and the remaining part changes the printed value once more. The conventions alone would still lose the cell. |
| unknown | 15 | 10 | neither ff-axi nor ballast's conventions on 201509 equal the paper. The parts are measured, but why the paper's value is not reached is not known. |

| factor | statistic | paper | ff-axi on 201509 | ballast | ballast less paper | ballast's conventions on 201509 | convention part | remaining part | ballast's conventions on 202406 | ballast against paper | cause |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Mkt | beta | 0.61 | 0.61 | 0.60 | -0.01 | 0.60 | -0.0085 | +0.0004 | 0.60 | differs | conventions |
| Mkt | beta_se | 0.05 | 0.05 | 0.05 | 0.00 | 0.05 | -0.0010 | -0.0001 | 0.05 | equals the paper | - |
| Mkt | alpha | 4.86 | 4.86 | 4.93 | +0.07 | 4.95 | +0.0884 | -0.0205 | 4.95 | differs | conventions and data release |
| Mkt | alpha_se | 1.56 | 1.56 | 1.57 | +0.01 | 1.57 | +0.0115 | -0.0011 | 1.57 | differs | conventions |
| Mkt | N | 1065 | 1065 | 1065 | 0 | 1065 | 0.0000 | 0.0000 | 1065 | equals the paper | - |
| Mkt | R2 | 0.37 | 0.37 | 0.36 | -0.01 | 0.36 | -0.0106 | +0.0005 | 0.36 | differs | conventions |
| Mkt | RMSE | 51.39 | 51.39 | 51.79 | +0.40 | 51.84 | +0.4498 | -0.0454 | 51.84 | differs | conventions and data release |
| SMB | beta | 0.62 | 0.61 | 0.60 | -0.02 | 0.60 | -0.0121 | +0.0055 | 0.60 | differs | unknown |
| SMB | beta_se | 0.08 | 0.08 | 0.08 | 0.00 | 0.08 | -0.0008 | -0.0006 | 0.08 | equals the paper | - |
| SMB | alpha | -0.58 | -0.50 | -0.59 | -0.01 | -0.60 | -0.1076 | +0.0153 | -0.52 | differs | unknown |
| SMB | alpha_se | 0.91 | 0.91 | 0.91 | 0.00 | 0.93 | +0.0162 | -0.0140 | 0.92 | equals the paper | - |
| SMB | N | 1065 | 1065 | 1065 | 0 | 1065 | 0.0000 | 0.0000 | 1065 | equals the paper | - |
| SMB | R2 | 0.38 | 0.37 | 0.37 | -0.01 | 0.36 | -0.0147 | +0.0066 | 0.36 | differs | unknown |
| SMB | RMSE | 30.44 | 30.64 | 30.55 | +0.11 | 31.01 | +0.3644 | -0.4612 | 30.77 | differs | unknown |
| HML | beta | 0.57 | 0.57 | 0.54 | -0.03 | 0.55 | -0.0159 | -0.0138 | 0.54 | differs | conventions and data release |
| HML | beta_se | 0.07 | 0.07 | 0.07 | 0.00 | 0.07 | -0.0014 | +0.0014 | 0.07 | equals the paper | - |
| HML | alpha | 1.97 | 1.92 | 1.73 | -0.24 | 1.88 | -0.0418 | -0.1520 | 1.77 | differs | unknown |
| HML | alpha_se | 1.02 | 1.02 | 1.05 | +0.03 | 1.03 | +0.0174 | +0.0174 | 1.05 | differs | conventions and data release |
| HML | N | 1065 | 1065 | 1065 | 0 | 1065 | 0.0000 | 0.0000 | 1065 | equals the paper | - |
| HML | R2 | 0.32 | 0.32 | 0.29 | -0.03 | 0.31 | -0.0178 | -0.0150 | 0.30 | differs | conventions and data release |
| HML | RMSE | 34.92 | 34.91 | 35.68 | +0.76 | 35.37 | +0.4599 | +0.3128 | 35.57 | differs | unknown |
| Mom | beta | 0.47 | 0.47 | 0.45 | -0.02 | 0.46 | -0.0110 | -0.0050 | 0.45 | differs | conventions and data release |
| Mom | beta_se | 0.07 | 0.07 | 0.07 | 0.00 | 0.06 | -0.0009 | +0.0010 | 0.06 | equals the paper | - |
| Mom | alpha | 12.51 | 12.54 | 12.83 | +0.32 | 12.93 | +0.3859 | -0.1017 | 12.95 | differs | unknown |
| Mom | alpha_se | 1.71 | 1.71 | 1.72 | +0.01 | 1.70 | -0.0084 | +0.0163 | 1.71 | differs | conventions and data release |
| Mom | N | 1060 | 1060 | 1060 | 0 | 1060 | 0.0000 | 0.0000 | 1060 | equals the paper | - |
| Mom | R2 | 0.22 | 0.22 | 0.20 | -0.02 | 0.21 | -0.0101 | -0.0046 | 0.20 | differs | conventions and data release |
| Mom | RMSE | 50.37 | 50.36 | 51.08 | +0.71 | 50.69 | +0.3246 | +0.3989 | 50.97 | differs | unknown |
| RMW | beta | 0.62 | 0.62 | 0.58 | -0.04 | 0.62 | +0.0027 | -0.0381 | 0.58 | differs | data release |
| RMW | beta_se | 0.08 | 0.08 | 0.08 | 0.00 | 0.08 | 0.0000 | -0.0003 | 0.08 | equals the paper | - |
| RMW | alpha | 2.44 | 2.40 | 2.80 | +0.36 | 2.33 | -0.0752 | +0.4760 | 2.67 | differs | unknown |
| RMW | alpha_se | 0.83 | 0.82 | 0.89 | +0.06 | 0.82 | -0.0013 | +0.0694 | 0.89 | differs | unknown |
| RMW | N | 621 | 621 | 621 | 0 | 621 | 0.0000 | 0.0000 | 621 | equals the paper | - |
| RMW | R2 | 0.38 | 0.38 | 0.34 | -0.04 | 0.39 | +0.0028 | -0.0458 | 0.34 | differs | conventions and data release |
| RMW | RMSE | 20.16 | 20.12 | 21.84 | +1.68 | 20.09 | -0.0303 | +1.7532 | 21.78 | differs | unknown |
| CMA | beta | 0.68 | 0.67 | 0.67 | -0.01 | 0.67 | -0.0001 | +0.0034 | 0.68 | differs | unknown |
| CMA | beta_se | 0.05 | 0.05 | 0.05 | 0.00 | 0.05 | +0.0001 | -0.0012 | 0.05 | equals the paper | - |
| CMA | alpha | 0.38 | 0.40 | 0.36 | -0.02 | 0.42 | +0.0164 | -0.0606 | 0.45 | differs | unknown |
| CMA | alpha_se | 0.67 | 0.69 | 0.67 | 0.00 | 0.69 | +0.0014 | -0.0189 | 0.67 | equals the paper | - |
| CMA | N | 621 | 621 | 621 | 0 | 621 | 0.0000 | 0.0000 | 621 | equals the paper | - |
| CMA | R2 | 0.46 | 0.45 | 0.45 | -0.01 | 0.45 | -0.0005 | +0.0046 | 0.47 | differs | unknown |
| CMA | RMSE | 17.55 | 18.00 | 17.65 | +0.10 | 18.01 | +0.0153 | -0.3621 | 17.49 | differs | unknown |

### Cross-check on a later release

If the remaining part comes from the data release, the same conventions on a later release should come closer to ballast. 202406 is the latest pinned one. It is not ballast's release, so an exact match is not expected. N is left out. The distance is the sum of the unrounded gaps in units of the last printed digit.

| values | printed value equals ballast's | distance | cells nearer than ff-axi |
|---|---|---|---|
| ff-axi on 201509 | 10 of 36 | 551 | - |
| ballast's conventions on 201509 | 11 of 36 | 444 | 20 |
| ballast's conventions on 202406 | 17 of 36 | 126 | 28 |

Files of the 202406 release, read for this section only:

| id | SHA-256 | source URL |
|---|---|---|
| ff3_daily_202406 | `f384e5577d47eea362e5686c1b55c04995ae87c672d9ab101acd55a6a5def238` | <https://web.archive.org/web/20240810214423id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip> |
| ff3_monthly_202406 | `066e491bd6e37f8638935e2b2cefe213b0fb785a317f4cdfcf8763af6d8563d5` | <https://web.archive.org/web/20240810214237id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip> |
| mom_daily_202406 | `19c1ac08ce061d5af8acdcefe2b1265b72a068e2554b36d226a7193e4140838f` | <https://web.archive.org/web/20240810214407id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_daily_CSV.zip> |
| mom_monthly_202406 | `14b54eb6f0b383ed0a60945f65904c67724961ce144a965aac5ad43122cd622a` | <https://web.archive.org/web/20240810214437id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_CSV.zip> |
| ff5_daily_202406 | `1f385d088b178db96ffb060b30bf73a02869f93186f8ca36ca80eae2bfc4a7c7` | <https://web.archive.org/web/20240810214241id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_daily_CSV.zip> |
| ff5_monthly_202406 | `4938b8e7a569c6a94c2d34613f14f6ebfe2a3100d447036eaab612442abe2a49` | <https://web.archive.org/web/20240810214405id_/http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip> |

## Samples, constants and settings

#### samples

| column | start | end | N | c |
|---|---|---|---|---|
| Mkt | 1926-08 | 2015-04 | 1065 | 0.442515 |
| SMB | 1926-08 | 2015-04 | 1065 | 0.10705 |
| HML | 1926-08 | 2015-04 | 1065 | 0.131441 |
| Mom | 1927-01 | 2015-04 | 1060 | 0.186022 |
| RMW | 1963-08 | 2015-04 | 621 | 0.058752 |
| CMA | 1963-08 | 2015-04 | 621 | 0.065734 |

#### portfolios

| column | start | end | N | c | max_sharpe |
|---|---|---|---|---|---|
| Mkt | 1926-08 | 2015-04 | 1065 | 0.442515 | 0.418 |
| FF3 | 1926-08 | 2015-04 | 1065 | 0.055912 | 0.5227 |
| FF3 Mom | 1927-01 | 2015-04 | 1060 | 0.03684 | 0.9812 |
| FF5 | 1963-08 | 2015-04 | 621 | 0.014725 | 1.1598 |
| FF5 Mom | 1963-08 | 2015-04 | 621 | 0.013923 | 1.3048 |

#### mve_weights

| column | factor | weight |
|---|---|---|
| Mkt | Mkt-RF | 1 |
| FF3 | Mkt-RF | 0.339174 |
| FF3 | SMB | 0.175105 |
| FF3 | HML | 0.485721 |
| FF3 Mom | Mkt-RF | 0.196271 |
| FF3 Mom | SMB | 0.078096 |
| FF3 Mom | HML | 0.340752 |
| FF3 Mom | Mom | 0.384881 |
| FF5 | Mkt-RF | 0.148784 |
| FF5 | SMB | 0.130101 |
| FF5 | HML | -0.019363 |
| FF5 | RMW | 0.32269 |
| FF5 | CMA | 0.417787 |
| FF5 Mom | Mkt-RF | 0.148944 |
| FF5 Mom | SMB | 0.109827 |
| FF5 Mom | HML | 0.039886 |
| FF5 Mom | RMW | 0.262655 |
| FF5 Mom | CMA | 0.329236 |
| FF5 Mom | Mom | 0.109452 |

#### subsamples

| column | panel | start | end | N | c |
|---|---|---|---|---|---|
| Mkt | B 1926-1955 | 1926-08 | 1954-12 | 341 | 0.442515 |
| Mkt | B 1956-1985 | 1955-01 | 1984-12 | 360 | 0.442515 |
| Mkt | B 1986-2015 | 1985-01 | 2015-04 | 364 | 0.442515 |
| FF3 | B 1926-1955 | 1926-08 | 1954-12 | 341 | 0.055912 |
| FF3 | B 1956-1985 | 1955-01 | 1984-12 | 360 | 0.055912 |
| FF3 | B 1986-2015 | 1985-01 | 2015-04 | 364 | 0.055912 |
| FF3 Mom | B 1926-1955 | 1927-01 | 1954-12 | 336 | 0.03684 |
| FF3 Mom | B 1956-1985 | 1955-01 | 1984-12 | 360 | 0.03684 |
| FF3 Mom | B 1986-2015 | 1985-01 | 2015-04 | 364 | 0.03684 |
| FF5 | B 1956-1985 | 1963-08 | 1984-12 | 257 | 0.014725 |
| FF5 | B 1986-2015 | 1985-01 | 2015-04 | 364 | 0.014725 |
| FF5 Mom | B 1956-1985 | 1963-08 | 1984-12 | 257 | 0.013923 |
| FF5 Mom | B 1986-2015 | 1985-01 | 2015-04 | 364 | 0.013923 |

#### recession_samples

| column | start | end | N | recession_months | c |
|---|---|---|---|---|---|
| Mkt | 1926-08 | 2015-04 | 1065 | 199 | 0.442515 |
| HML | 1926-08 | 2015-04 | 1065 | 199 | 0.131441 |
| Mom | 1927-01 | 2015-04 | 1060 | 197 | 0.186022 |
| RMW | 1963-08 | 2015-04 | 621 | 83 | 0.058752 |
| CMA | 1963-08 | 2015-04 | 621 | 83 | 0.065734 |

#### strategies

| column | weight | start | end | N | c |
|---|---|---|---|---|---|
| realized_variance | c / RV_(t-1) | 1926-08 | 2015-04 | 1065 | 0.442515 |
| realized_vol | c / sqrt(RV_(t-1)) | 1926-08 | 2015-04 | 1065 | 0.849575 |
| expected_variance | c / E_(t-1)[RV_t] | 1926-10 | 2015-04 | 1063 | 0.556908 |
| no_leverage | min(c / RV_(t-1), 1) | 1926-08 | 2015-04 | 1065 | 0.442515 |
| leverage_1.5 | min(c / RV_(t-1), 1.5) | 1926-08 | 2015-04 | 1065 | 0.442515 |

#### variance_forecast

| setting | value |
|---|---|
| model | ar3_log_variance |
| lags | 3 |
| a | -0.107077 |
| phi1 | 0.523066 |
| phi2 | 0.161673 |
| phi3 | 0.128938 |
| s2 | 0.496474 |
| note | the authors' drafts use 3 lags of realized log variance for this strategy (2015-11-23, p. 9; 2016-04-06, p. 55), with the alpha, standard error and N of this column. The published notes to Tables IV and V say 'an AR(1) for log variance', which matches no cell of this strategy |

#### table_V_panel_B_sample

| setting | value |
|---|---|
| columns | buy_and_hold,vol_timing |
| start | 1986-04 |
| end | 2012-01 |
| N | 310 |
| c | 0.442515 |

#### risk_parity_samples

| column | start | end | N | short_window_months | parity_beta |
|---|---|---|---|---|---|
| Mkt | 1926-08 | 2015-04 | 1065 | 0 | null |
| FF3 | 1926-08 | 2015-04 | 1065 | 35 | 0.089293 |
| FF3 Mom | 1927-01 | 2015-04 | 1060 | 36 | -0.139295 |
| FF5 | 1963-08 | 2015-04 | 621 | 35 | -0.131572 |
| FF5 Mom | 1963-08 | 2015-04 | 621 | 35 | -0.078658 |

#### risk_parity_mean_weights

| column | factor | weight |
|---|---|---|
| Mkt | Mkt-RF | 1 |
| FF3 | Mkt-RF | 0.231204 |
| FF3 | SMB | 0.391961 |
| FF3 | HML | 0.376836 |
| FF3 Mom | Mkt-RF | 0.17807 |
| FF3 Mom | SMB | 0.302742 |
| FF3 Mom | HML | 0.292349 |
| FF3 Mom | Mom | 0.226839 |
| FF5 | Mkt-RF | 0.113764 |
| FF5 | SMB | 0.171711 |
| FF5 | HML | 0.183658 |
| FF5 | RMW | 0.27734 |
| FF5 | CMA | 0.253527 |
| FF5 Mom | Mkt-RF | 0.099964 |
| FF5 Mom | SMB | 0.150901 |
| FF5 Mom | HML | 0.161607 |
| FF5 Mom | RMW | 0.243648 |
| FF5 Mom | CMA | 0.223524 |
| FF5 Mom | Mom | 0.120356 |

#### common_component

| factor | loading | weight |
|---|---|---|
| Mkt | 0.522066 | 0.261287 |
| SMB | 0.510267 | 0.255382 |
| HML | 0.502435 | 0.251462 |
| Mom | 0.463286 | 0.231868 |

`common_component_variance_share`: 0.7339

#### common_samples

| column | start | end | N | c |
|---|---|---|---|---|
| Mkt | 1926-12 | 2015-04 | 1061 | 0.253366 |
| SMB | 1926-12 | 2015-04 | 1061 | 0.24592 |
| HML | 1926-12 | 2015-04 | 1061 | 0.273291 |
| Mom | 1927-01 | 2015-04 | 1060 | 0.323612 |
| RMW | 1963-07 | 2015-04 | 622 | 0.253166 |
| CMA | 1963-07 | 2015-04 | 622 | 0.214286 |

#### convention

| setting | value |
|---|---|
| rv | var_ddof1 |
| monthly_return | monthly_file |
| c_sample | all_months |
| se | HC1 |
| rmse_dof | n-k |
| end_month | 2015-04 |
| weight_months | all_months |
| covariance | n-1 |
| normalization | sum_to_one |
| subsample_weights | full_sample |
| subsample_c | full_sample |
| subsample_edges | year_earlier |
| recession_start | month_after_peak |
| forecast_model | ar3_log_variance |
| ar_fit | regression |
| forecast | exp |
| forecast_c | own |
| turnover | changes |
| percentile | inverted_cdf |
| costs | unrounded |
| option_panel_c | full_sample |
| parity_volatility | monthly |
| parity_start | expanding |
| pc_loadings | correlation |
| pc_score | raw |
| pc_members | longest |

`method_table_II`: b = Sigma^-1 mu of the monthly factor returns, scaled to sum to one, applied to daily and monthly returns; the portfolio is managed with its own RV_(t-1) (eq. 5, p. 1621)

`subsample_edges_table_II`: Panel B breaks fall after 1954-12 and 1984-12, one year before the printed labels: all six Mkt cells match there and only one with the labelled years; see METHOD.md

`method_table_III`: f_managed_t = a0 + a1 rec_t + beta0 f_t + beta1_rec rec_t f_t + e_t; rec_t is 1 from the month after an NBER peak through the trough month, 0 otherwise

`recession_source`: NBER monthly chronology, <https://www.nber.org/research/data/us-business-cycle-expansions-and-contractions>

`method_tables_IV_V`: market factor only; |dw| is the mean absolute monthly change in weight; alpha after costs = alpha - 12 x cost x |dw|; break-even = alpha / (12 x |dw|); Sharpe and appraisal ratio (alpha / RMSE) are monthly x sqrt(12)

`method_table_VI`: managed Table II portfolio on the static portfolio and RP_t = sum_i b_i f_i,t, b_i = (1/sigma_i) / sum_j (1/sigma_j); sigma_i is the standard deviation of the 36 monthly returns to month t-1 (p. 1630; Asness, Frazzini and Pedersen 2012, p. 48). With one factor (Mkt) RP is the portfolio itself, so the control is left out and the regression is that of Table II

`window_table_VI`: the printed N leaves no room for a 36-month start-up: the first months use the past months that exist, and equal weights while fewer than two exist

`method_table_VII`: f_managed_t = c / PC_(t-1) * f_t with one PC for all factors: the first principal component of the realized variances of Mkt, SMB, HML and Mom (1926-11 to 2015-03), as correlation-matrix loadings times the variances themselves, not centred, so it is positive (p. 1631). RMW and CMA are scaled by it but are not in it

`departure_table_VII`: the paper's component covers all its factors (p. 1630); FX, ROE and IA are missing here because their data is not public, and RMW and CMA are left out because the printed cells fit better without them
