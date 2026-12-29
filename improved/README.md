# Code of the improvement

What this is, how it was checked and what it does not do: [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/collect.py` collects the public pull requests again from the GitHub search API, without a token, into `inputs/github/` (about two hours at 10 requests a minute). It can stop and resume.
- `code/run_all.py inputs out` builds the sample, fits the model and compares the result with the paper's printed numbers (`out/checks.txt`).
- `test/test_all.py <scratch folder>` runs the tests on made-up search answers, with eleven planted errors that must fail.
- `code/diagnostics.py inputs` and `test/estimator_real.py inputs out` give the diagnostics and the fixest estimate on the collected sample.

The collected answers are not in this repository. They hold GitHub user names, which the authors replaced by hash codes.
A new collection will differ a little from the one of 29 December 2026: pull requests are deleted, hidden or merged over time.
