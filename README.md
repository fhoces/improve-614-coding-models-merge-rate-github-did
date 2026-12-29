# Improvement of "Higher-Scoring Coding Models Did Not Get More Work Done" (Hua, 2026)

arXiv 2611.23216, version 1, November 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that collects the public GitHub pull requests again and fits the paper's difference-in-differences model of the
suspension of Fable 5. Everything is in `improved/`. It holds none of the authors' materials and no collected data.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2611.23216 (version 1).
- **The authors' data and code**: the paper names https://github.com/ningkko/benchmarks-vs-merges for its hashed data and code. It answered
  "Not Found" on 25 and 29 December 2026. Section 2 of the report lists the places searched.
- **Pull requests** (public): the GitHub REST search API, https://api.github.com/search/issues, without an account or a token.

## Running

Python 3 with numpy and scipy; R with fixest for two tests. From `improved/`:

    python3 code/collect.py inputs/github     # collect the pull requests again, about two hours, resumable
    python3 code/run_all.py inputs out        # sample, estimate, comparison with the printed numbers
    python3 test/estimator_real.py inputs out # the same estimate by R fixest, added to out/checks.txt (needs R with fixest)
    python3 test/test_all.py /tmp/work614     # made-up answers and eleven planted errors, about a minute

The collected answers hold GitHub user names. Keep them out of any public copy.
