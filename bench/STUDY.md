# ff-axi Benchmark Study: an agent CLI for Fama-French factor data against plain Python

## Overview

This study measures whether `ff-axi`, a command-line tool for the Fama-French factor files of Kenneth R. French's data library, helps an AI agent answer factor questions better or faster than plain Python with pandas. It is built in the style of an AXI (agent experience interface) tool. Every task has one numeric or exact answer, scored against two independent reference computations. No LLM judge is used.

It covers three rounds of the same benchmark. After each round, the defects it exposed were fixed, and the next round ran unchanged on the fixed tool.

**Agents**: Claude Sonnet 5.5 (`claude-sonnet-5-5`) and Claude Haiku 5.5 (`claude-haiku-5-5`), medium effort, Claude Code CLI 2.1.353, headless
**Judge**: none; exact numeric scoring with tolerances fixed before the runs
**Repeats**: 3 per condition x task x model
**Runs in this round (run 3)**: 342. Main set: 288 (3 conditions x 16 tasks x 2 models x 3 repeats). Extension set: 54 (3 conditions x 6 tasks x Sonnet x 3 repeats).
**All rounds**: 780 runs (run 1: 96, run 2: 342, run 3: 342)
**Dates**: run 1 and run 2 on 2026-12-20, run 3 on 2026-12-21 (UTC)
**Tool versions**: run 1 commit 18f778a, run 2 commit d930838, **run 3 commit b6503fb**

The main set and the extension set are reported separately and never pooled.

## Summary

On Claude Sonnet 5.5, against plain Python on the same day (run 3, main set):

- Wrong answers: 0 of 228 runs with `ff-axi` (192 main set, 36 extension), against 4 of 96 for Python on the main set. Per model the tests are not significant.
- Output tokens: -54% (median per run).
- Wall time: -27%.
- Median cost per task: -39% (notional list price).
- Total tokens: +14% with the tool alone, and a tie (+6%, not significant) with the tool plus its skill file.

On Claude Haiku 5.5 the tool helps only with the skill file. Alone it used more tokens than Python, though not significantly more.

## Conditions

| Condition | Interface | Description |
|---|---|---|
| `python` | Python 3.12, pandas, numpy, statsmodels | The baseline. The agent downloads the raw CSV zips from the library and parses them itself. Run again each round. |
| `ff-axi` | `ff-axi` CLI | The tool on PATH. The agent learns it only from the tool itself: `ff-axi --help` prints every command, the datasets and the conventions in one call. Output is TOON, every result has a `conventions` line, and errors are structured and list the valid values. |
| `ff-axi + skill` | `ff-axi` CLI + context file | As `ff-axi`, plus the tool's own `SKILL.md` appended to the system prompt (run 3: 3,947 bytes, 1,590 tokens per call). Its tokens are counted in this condition's totals. |
| MCP | `vintage-mcp` 0.9.0 (third party) | **Not run.** It installs without a key, but it has no European file and no daily five-factor file, so 5 of 22 tasks are impossible. It computes no statistics, and its default fetch returns only the last 400 values as 148,515 characters of JSON. Declared before any run. |

All conditions: the same prompt except one sentence naming the available tool; built-in tools Bash, Read, Write and Edit only; no MCP servers, hooks or project instructions; a fresh sandbox per run (empty work folder, private home, cold cache, network on); at most 2 runs at once.

## Key Results: main set (16 tasks)

### Claude Sonnet 5.5 (averages over 48 runs per condition)

| Condition | Success% | Avg Cost | Total Cost | Avg Duration | Avg Turns | Avg Total Tokens | Avg Uncached Tokens | Avg Output Tokens |
|---|---|---|---|---|---|---|---|---|
| **ff-axi + skill (run 3)** | **100%** | **$0.0105** | **$0.51** | **8.1s** | **2.5** | 21,455 | **1,602** | **356** |
| **ff-axi (run 3)** | **100%** | $0.0118 | $0.57 | 8.5s | 3.1 | 23,135 | 1,860 | 380 |
| python (run 3) | 94% | $0.0141 | $0.67 | 11.1s | 3.1 | **20,215** | 1,880 | 785 |
| ff-axi + skill (run 2) | 100% | $0.0113 | $0.54 | 7.0s | 2.8 | 23,195 | 1,749 | 366 |
| ff-axi (run 2) | 100% | $0.0120 | $0.58 | 7.3s | 3.1 | 22,513 | 1,900 | 396 |
| python (run 2) | 100% | $0.0136 | $0.65 | 9.9s | 3.0 | 19,514 | 1,818 | 759 |
| ff-axi (run 1) | 100% | $0.0182 | $0.88 | 19.5s | 4.6 | 32,418 | 2,833 | 663 |

### Claude Haiku 5.5 (averages over 48 runs per condition)

| Condition | Success% | Avg Cost | Total Cost | Avg Duration | Avg Turns | Avg Total Tokens | Avg Uncached Tokens | Avg Output Tokens |
|---|---|---|---|---|---|---|---|---|
| **ff-axi + skill (run 3)** | **100%** | $0.0019 | $0.09 | **11.0s** | **3.6** | 41,181 | 6,124 | **1,169** |
| ff-axi (run 3) | 100% | $0.0022 | $0.11 | 13.1s | 4.7 | 47,599 | 6,699 | 1,610 |
| python (run 3) | 98% | **$0.0017** | **$0.08** | 12.2s | 3.8 | **30,360** | **4,577** | 1,794 |
| ff-axi + skill (run 2) | 100% | $0.0018 | $0.09 | 12.5s | 4.3 | 44,102 | 4,961 | 1,301 |
| ff-axi (run 2) | 100% | $0.0017 | $0.08 | 11.0s | 4.0 | 36,761 | 5,059 | 1,243 |
| python (run 2) | 100% | $0.0018 | $0.08 | 13.2s | 3.9 | 31,010 | 4,715 | 1,880 |

Cost is the notional list price reported by the CLI; the runs used a subscription and nothing was billed. Total tokens = input + cache write + cache read + output. Averages follow the AXI study's table shape. The claims below use medians and sign tests, because a few long runs dominate the averages.

### Same day, run 3: medians and sign tests over the 16 tasks

| Model | Comparison | Total tokens | Uncached | Output | Duration | Tool calls | Median cost |
|---|---|---|---|---|---|---|---|
| Sonnet | ff-axi vs python | **+14%** (p 0.004, worse) | -61% (p 0.21) | **-54%** (p 0.00003) | **-27%** (p 0.004) | 0% | **-39%** (p 0.004) |
| Sonnet | ff-axi + skill vs python | +6% (p 0.80) | **-29%** (p 0.02) | **-53%** (p 0.00003) | **-30%** (p 0.004) | **-25%** (p 0.02) | **-43%** (p 0.004) |
| Haiku | ff-axi vs python | +18% (p 0.21) | +26% (p 0.45) | -29% (p 0.45) | -11% (p 1) | 0% | +11% (p 0.45) |
| Haiku | ff-axi + skill vs python | -6.5% (p 0.45) | -27% (p 0.45) | **-51%** (p 0.0005) | -34% (p 0.21) | **-33%** (p 0.04) | -32% (p 0.21) |

Bold: two-sided sign test p < 0.05 over per-task medians.

## Key Results: extension set (6 multi-step, comparison, count and error tasks)

### Claude Sonnet 5.5 (averages over 18 runs per condition)

| Condition | Success% | Avg Cost | Total Cost | Avg Duration | Avg Turns | Avg Total Tokens | Avg Output Tokens |
|---|---|---|---|---|---|---|---|
| ff-axi (run 3) | 100% | $0.0180 | $0.32 | **8.5s** | 3.3 | 26,373 | 431 |
| ff-axi + skill (run 3) | 100% | $0.0182 | $0.33 | 9.7s | **2.9** | 29,481 | **394** |
| python (run 3) | 100% | **$0.0145** | **$0.26** | 9.6s | 3.1 | **19,935** | 767 |
| ff-axi (run 2) | 100% | $0.0143 | $0.26 | 9.9s | 3.7 | 28,176 | 504 |
| ff-axi + skill (run 2) | 100% | $0.0157 | $0.28 | 9.0s | 3.6 | 32,802 | 485 |
| python (run 2) | 100% | $0.0143 | $0.26 | 9.1s | 3.0 | 19,506 | 778 |

## Findings

### 1. The tool was never wrong; Python sometimes was

In run 3, all 192 main-set runs and all 36 extension runs with `ff-axi` were right. Plain Python got 4 of 96 main-set answers wrong (3 on Sonnet, 1 on Haiku) and 0 of 18 in the extension. The causes:

- reading the CMA column instead of RMW, twice;
- losing December 2024 to unstripped date strings;
- subtracting the risk-free rate from long-short factors.

The tool rules all three out. Per model, the frozen Fisher tests are not significant (Sonnet p = 0.24). Pooled over both models (0/192 against 4/96) the difference is significant (p = 0.012), but that test was added after the design was frozen. Run 2 had no Python errors, so the error rate is low and varies by day.

### 2. The tool halves what the agent writes and saves time on Sonnet

With `ff-axi`, Sonnet's median output per run fell **54%** against Python (338 against 726 tokens; lower on 16 of 16 tasks, p = 0.00003). The median run took **27% less time** (8.1 s against 11.0 s; 14 of 16, p = 0.004). With the skill: -53% output and -30% time.

### 3. Cheaper per answer, but not fewer total tokens

On Sonnet the median notional cost per task fell **39%** with the tool and **43%** with the tool and skill (both p = 0.004), because output tokens are the expensive ones. Total tokens did not fall:

- **The tool alone used 14% more** (21,897 against 19,192; 14 of 16 tasks higher, p = 0.004). A Python agent answers in one script and one turn. An `ff-axi` agent spends a turn reading the help, and each turn re-reads the cached context.
- **With the skill, total tokens tie** (+6%, p = 0.80). Tokens not read from cache fall **29%** (p = 0.02), and tool calls fall 25% (p = 0.02). On 7 of 16 Sonnet tasks the skilled agent answered in one call, below Python's tokens.

### 4. Fixing what the second round found made the skill pay off

Run 2 found that the skill advertised flags some commands reject. With that text, 21 of 48 Haiku runs hit an error and the skill cost Haiku 30% more tokens. After the fixes:

- **No more skill-flag errors on Sonnet.** Sonnet's skill runs had no failed call. Haiku's had one flag error, against 21.
- **The skill now saves a tool call on both models** (Sonnet -25%, p = 0.01; Haiku -33%, p = 0.002).
- **On Haiku it also cuts output by 32% (p = 0.0005) and time by 26% (p = 0.02)** against the tool alone.
- **The rolling-beta summary now names the month of each extreme**, so the hardest extension task (E6) fell from 40,744 to 23,090 tokens and from 5 calls to 2.

Against the first round's tool, Sonnet with the current tool and skill uses **27% fewer total tokens** (16 of 16 tasks, p = 0.00003), **half the tool calls** (p = 0.00003) and **54% lower median cost**.

### 5. Haiku without the skill distrusts the tool

Haiku with the tool alone got worse than in run 2 (+45% median total tokens, p = 0.004), while Haiku's Python baseline did not change (-0.6%). In about half its runs, Haiku piped the full monthly series into awk or Python, or unzipped the tool's cached raw files, to recompute numbers the tool had already printed. It wrote things like "the summary rounds to two decimals, so I'll pull the series" and "my recollection of this month is slightly different". Those runs cost twice as much (median 47k against 25k tokens). The skill text cuts this: with it, Haiku beats Python on output (-51%) and tool calls (-33%).

### 6. Findings by task type (Sonnet, medians, run 3)

| type | ff-axi | ff-axi + skill | python |
|---|---|---|---|
| lookup (Q01-Q03, Q16) | 12/12, 21.8k, 7.9s | 12/12, 15.6k, 6.9s | 12/12, 18.8k, 8.5s |
| performance (Q04-Q07) | 12/12, 21.8k, 6.8s | 12/12, 19.7k, 7.9s | 11/12, 19.0k, 10.4s |
| regression (Q08-Q10) | 9/9, 21.9k, 8.1s | 9/9, 24.1k, 6.7s | 9/9, 19.5k, 11.2s |
| rolling (Q11) | 3/3, 21.6k, 8.1s | 3/3, 16.2k, 7.2s | 3/3, 19.3k, 10.8s |
| joint test (Q12, Q13) | 6/6, 30.1k, 10.5s | 6/6, 25.4k, 9.2s | 5/6, 19.7k, 12.6s |
| volatility-managed (Q14, Q15) | 6/6, 22.5k, 8.8s | 6/6, 22.0k, 8.8s | 5/6, 21.0k, 12.6s |

Each cell gives success, median total tokens and median duration.

- **Lookups, statistics and rolling regressions:** with the skill, the tool is the cheapest and fastest condition.
- **Regressions:** the tool is fastest; Python agents write the longest code here.
- **Joint tests:** the tool costs one extra turn, because agents add `--full`, which `grs` and `spanning` now reject (a new defect).
- **Volatility-managed factors:** the tool is faster, and it was correct where Python was not.
- **Extension:** the tool used more total tokens than Python on all 6 tasks (p = 0.03) and less output on all 6 (p = 0.03).
  - The worst case is now counting: E3 asks how many months had a negative momentum return. The agent dumps all 1,176 months to count them (with the skill, 47.7k against 18.7k tokens).
  - The error case (E5: a period the European file does not cover) was answered NONE by every condition.

## Known limits of the tool (found by run 3, not fixed)

These are defects in `ff-axi` commit b6503fb that the runs exposed. This study lists them and changes no code.

1. `--full` is rejected with a usage error on commands that print no list (`grs`, `spanning`). Agents add it because the help presents it as the way to "show all". This cost Sonnet an extra turn on every joint-test run (29.9k and 30.3k tokens, against 21.6k and 21.9k with the run 2 tool).
2. `--full` implies `--series` even with `--by-year`, so a calendar-year question prints every month (1,176 rows) before the 98-row year table. Without `--full`, `--by-year` alone prints 122 lines and all 98 years.
3. `summary` prints two decimals without saying they are rounded from full precision, and Haiku then recomputes.
4. There is no count or sign summary for count-dependent questions. On E3 the agent dumps all 1,176 months and counts them itself (with the skill, 47.7k tokens against 18.7k for Python).
5. Minor: the tool's file cache holds the raw French zips, and Haiku agents that distrust the tool find and unzip them. The help does not say that results are computed from these exact files at full precision.

## Methodology

- 16 main tasks and 6 extension tasks, with fixed text, answer parts and tolerances. They are identical in all three rounds, and each round's design was written and hashed before any of its runs.
- Reference answers come from two separate programs: one in the Python standard library with exact rational arithmetic, and one in pandas and statsmodels. They agree to 1e-6 on every value. The raw files are one release (202610), SHA-256 checked each round.
- Correct means every part of the agent's final `ANSWER:` line is within tolerance. The tolerances are 0.011 for two-decimal values, 0.021 for t and F statistics, 5% relative for p-values, and exact for years, counts, names and months. A wrong, missing or timed-out (15 minutes) answer counts as a failure. No run was dropped, and no round had a CLI failure to repeat.
- Each run is a fresh headless CLI process in a bubblewrap sandbox. Usage comes from the CLI's stream-json result event.
- Run order was shuffled with a fixed seed, one queue per set, 2 runs at a time.
- Statistics: medians with quartiles per run; two-sided sign tests over per-task medians; Fisher exact test on failures.

## Limits

- Errors are rare in every condition, so the study cannot prove an accuracy benefit per model. The significant pooled test was not pre-registered.
- 3 repeats; 16 and 6 tasks. The extension set has little statistical power: the smallest possible p is 0.03.
- The tasks were written by the tool's author, with every convention stated, which also makes them easy for plain Python.
- The baseline is strong: both models know the library's URLs and file layout from training.
- The context file was given in full in the system prompt; an installed skill would normally load on demand.
- Durations depend on service load: the Python baseline's Sonnet median was 24% slower in run 3 than in run 2. Only same-day durations are compared.
- No MCP condition: the one third-party MCP server for this library cannot answer the tasks.

## Files in this folder

- `questions.json`, `questions_ext.json`: the frozen tasks, answer parts and tolerances (main set Q01-Q16, extension set E1-E6)
- `runs.csv`, `runs_ext.csv`: one row per run, for all three rounds, with the scored answer, tokens, time, tool calls and cost

Arm labels in the CSV files: `A1` = `ff-axi` in run 1 (Sonnet only); `A2`, `S2`, `B2` = `ff-axi`, `ff-axi + skill` and `python` in run 2; `A3`, `S3`, `B3` = the same three in run 3.

Not published here:

- The scoring script, the runners and the reference programs. They hold absolute paths of the author's machine and read the raw transcripts. The scoring rule is stated under Methodology.
- The raw transcripts. They contain the sandbox home path, which includes a local user name.
- The design notes and hashes fixed before the runs.
