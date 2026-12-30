# Improvement report: Higher-Scoring Coding Models Did Not Get More Work Done

| | |
|---|---|
| Study | Higher-Scoring Coding Models Did Not Get More Work Done |
| Authors | Yining Hua, 2026 |
| Version used | arXiv 2611.23216, version 1, November 2026 (https://arxiv.org/abs/2611.23216) |
| Census score before | 2 of 6: method described in detail; the repository the paper names for its data and code does not open, and no other copy was found |
| Census score after | 4 of 6: the full chain runs again from raw public data (GitHub pull requests), and the main number misses (+1.7 against +1.4); mark "new collection from GitHub, December 2026" |
| Date | 29 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 8.25 dollars at API list prices: 5.32 for the searches, the code and its checks and 2.93 for the second check and this repository |

The study is about models made by Anthropic, the maker of the model that carried out this improvement.

## 1. Summary
The paper promises its hashed pull-request data and its code in a GitHub repository that does not open, so its numbers could not be run again. This repository collects the public pull requests again from the GitHub search API with the paper's printed queries, applies its printed sample rules, and fits its difference-in-differences model. The chain runs end to end from raw public data, but the main estimate is +1.70 percentage points (standard error 1.54) against the printed +1.4, which is a miss under the census rule, so the score is 4.

## 2. What the authors published
- The paper (arXiv version 1) prints the search queries, the windows, the phases, the exclusions, the model and the clustering (section 3 and Table S2).
- The paper names https://github.com/ningkko/benchmarks-vs-merges for the hashed data and the code. It answered "Not Found" on 25 December 2026 and again on 29 December 2026 (GitHub API, without sign-in).
- The author's 49 public repositories hold none for this study (25 December 2026). The archives OSF and Harvard Dataverse refused the census project's searches; Zenodo timed out (25 December 2026).

## 3. What was improved
- A collector (`code/collect.py`) that asks the public GitHub search API, without any token, for every pull request whose description carries the Claude co-author line of a given model in a given time window. Windows above 1,000 results are split in halves, as Table S2 says. Each answer is cut down to the fields the analysis needs and saved, so the collection can stop and resume. It ran on 29 December 2026: 888 pages, 53,019 distinct pull requests, about 1 hour 40 minutes at the public limit of 10 requests a minute.
- The sample rules (`code/sample.py`): one Claude model named, a user account, the four phases and the excluded days in UTC, the treated developers (a pull request naming Fable 5 in P1), and the control developers (a pull request naming Opus 4.8 from 26 May to 15 July, and none naming Fable 5 in the June or July to August samples).
- The estimator (`code/estimate.py`): a linear probability model with developer and calendar-day fixed effects, absorbed by alternating projections, standard errors clustered by developer (CR1), and the reversal contrast (beta1+beta3)/2.
- Every choice sits in one settings file (`code/settings.py`) with its place in the paper. One command runs the analysis: `python3 code/run_all.py <inputs folder>`.

## 4. How it was checked
- Main number: +1.70 percentage points (standard error 1.54; 95% interval -1.31 to +4.71) against the printed +1.4 (-1.4 to +4.3). The census rule needs a value within 4 percent of 1.4 that also rounds to 1.4. Result: miss.
- Side numbers: placebo -2.06 (-6.14 to +2.02) against -2.6 (-6.2 to +1.1), a miss. Treated: 291 developers and 5,262 pull requests against 297 and 6,352. Control: 8,540 developers and 32,404 pull requests against 8,908 and 34,013.
- The estimator gives the same contrast as R's fixest package on the collected sample (equal to six decimals; standard errors 1.5352 and 1.5355; `test/estimator_real.py`).
- A second check by a new agent wrote its own program from the paper and the saved answers before reading this code. It sweeps the developer effects exactly and puts the day effects in as dummies. It gave the same sample and the same estimate: +1.698 percentage points, standard error 1.535.
- Tests on made-up search answers in the saved format: the sample must equal the made-up truth, the estimate must equal fixest, and the collector must recover every result of a day with 2,600 results. Eleven planted errors each fail these tests: a P1 that ends at midnight on 12 June, a P2 that starts on 12 June at 21:00, bot accounts kept, pull requests naming two models kept, Fable 5 users left among the controls, treated developers taken from any June Fable 5 pull request, standard errors clustered by pull request, "ever merged" in place of "merged within 7 days", a collector that keeps only the first 1,000 results of a window, a pull request found in two collections counted twice, and a two-model rule that counts co-author lines in place of distinct models. The second check added the last two. Both passed the first tests: the sample was compared as a set, and no made-up description repeated its model line. 332 kept pull requests of the real collection repeat their one model line.
- A second run from a clean copy gave the same files.
- Diagnostics after the result, which do not decide the score: 984 pull requests of the treated developers name no model, and 955 of them carry a Claude co-author line. Keeping those gives 6,217 treated pull requests, near the printed 6,352, and a contrast of +1.82 (standard error 1.53), also a miss. Reading the June sample of Fable 5 as 10 and 11 June only (the June days of the paper's pooled sample) keeps 8,559 control developers and gives +1.75 (standard error 1.52), also a miss. Four treated developers' accounts can no longer be searched. Their pull requests enter only through the searches by model.

## 5. What it does not do
- It does not use the authors' data. Their hashed file is not public, so the pull requests are collected again, two months after the authors' collection of 2 November 2026. Pull requests deleted or hidden since then are missing. The paper reports 1.6 percent gone by November 2026. Merge states may also have changed, and the search index may differ. These are known causes of difference, and nothing was tuned to close the gap.
- It covers the suspension analysis only, not the upgrade analysis, the weekly counts, the reviews, the reverts or the checks.
- No result here says the authors made an error. The gap is consistent with a different set of pull requests.

## 6. Choices the paper does not state
All are in `out/choices.tsv` and `code/settings.py`. The ones that matter most:
- The model line is read with a pattern written from the paper's description: the co-author line, then Claude, a family (Opus, Sonnet, Haiku, Fable or Mythos) and a version.
- Treated pull requests are those of a treated developer that name exactly one model, of any family. This was fixed before any result. The paper's own words favor the other reading. Its data section says the treated group keeps every pull request with a Claude co-author line, and its appendix on the as-used comparison says the reversal contrast counts Claude lines with no model name as treated. The treated count of that reading (6,217) is also close to the printed 6,352. It gives +1.82, a miss as well, so the score is 4 under either reading (diagnostics above).
- The June sample of Fable 5 is every pull request naming it from 1 to 30 June. The July to August sample is the seven Wednesdays from 8 July to 19 August (the paper's pooled sample).
- Control pull requests are the controls' pull requests naming Opus 4.8. No history search is printed for the controls.
- "Jun 15 to 30" and "Jul 2 to 15" are read as whole days in UTC.
- Bots: the account type must be "User".
- Results are sorted by creation time so that pages are stable.

## 7. How to get the data
GitHub holds the pull requests. They are public and need no account: the public search API answers 10 requests a minute without a token. From the folder `improved/`, run `python3 code/collect.py inputs/github` (about two hours). The repository holds no data. The collected answers hold GitHub user names, which the authors replaced by hash codes.

## 8. How to run it
Python 3.11 with numpy 1.26 and scipy 1.13 for the analysis. R 4 with fixest 0.14 for two tests. From the folder `improved/`:
1. `python3 code/collect.py inputs/github` (resumable; stages A, B, C, D in order).
2. `python3 code/run_all.py inputs out` (sample, estimate, and the comparison with the printed numbers in `out/checks.txt`).
3. `python3 test/test_all.py <scratch folder>` (made-up answers and the eleven planted errors).
4. `python3 code/diagnostics.py inputs` and `python3 test/estimator_real.py inputs out` (diagnostics; fixest on the collected sample).

## 9. Files
- `code/`: settings, collector, sample rules, estimator, one command for all, diagnostics.
- `test/`: the generator of made-up answers, the tests with planted errors, and the comparison with the printed numbers (the only place they appear).
- `out/`: result, checks, choices, tests, planted errors, diagnostics.
- `test/estimator_real.py`: fixest on the collected sample, a second estimator for the main number.
- `log/`: the note frozen before any result.
- `inputs/`: the list of sources only. The collected answers are not here: they hold GitHub user names, which the authors replaced by hash codes. `code/collect.py` collects them again.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 4 of 6, does not change.
