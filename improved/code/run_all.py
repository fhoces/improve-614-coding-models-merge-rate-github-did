"""One command: python3 -I code/run_all.py <inputs folder> [out folder]

<inputs folder> holds github/ (the saved answers of code/collect.py). Writes counts and the estimate to <out folder> (default out/).
"""
import collections, csv, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sample, estimate


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: run_all.py <inputs folder> [out folder]")
    raw = os.path.join(sys.argv[1], "github")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "out")
    if not os.path.isdir(raw):
        sys.exit("missing input folder: %s (run code/collect.py first)" % raw)
    os.makedirs(out, exist_ok=True)
    prs = sample.load_raw(raw)
    rows = sample.build(prs)
    if not rows:
        sys.exit("empty sample")
    by = collections.Counter((r["treated"], r["phase"]) for r in rows)
    devs = {g: len({r["dev"] for r in rows if r["treated"] == g}) for g in (0, 1)}
    n = {g: sum(1 for r in rows if r["treated"] == g) for g in (0, 1)}
    res = estimate.fit(rows)
    res.update({"treated_developers": devs[1], "treated_prs": n[1], "control_developers": devs[0], "control_prs": n[0],
                "prs_collected": len(prs), "cells": {"%s_%s" % (g, p): c for (g, p), c in sorted(by.items())},
                "merge_rate_cells": {"%s_%s" % (g, p): sum(r["y"] for r in rows if r["treated"] == g and r["phase"] == p) / c
                                     for (g, p), c in sorted(by.items())}})
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    with open(os.path.join(out, "result.txt"), "w") as f:
        f.write("PRs collected (distinct): %d\n" % len(prs))
        f.write("Treated: %d developers, %d PRs in P0 to P3\n" % (devs[1], n[1]))
        f.write("Control: %d developers, %d PRs in P0 to P3\n" % (devs[0], n[0]))
        f.write("Reversal contrast (b1+b3)/2: %+.2f percentage points, se %.2f, 95%% CI %+.2f to %+.2f\n" % (
            100 * res["contrast"], 100 * res["contrast_se"], 100 * res["contrast_ci"][0], 100 * res["contrast_ci"][1]))
        f.write("Placebo b0: %+.2f percentage points, 95%% CI %+.2f to %+.2f\n" % (
            100 * res["placebo"], 100 * res["placebo_ci"][0], 100 * res["placebo_ci"][1]))
        for k, v in res["cells"].items():
            f.write("cell %s: %d PRs, 7-day merge rate %.3f\n" % (k, v, res["merge_rate_cells"][k]))
    print(open(os.path.join(out, "result.txt")).read())
    cmp_ = os.path.join(HERE, "..", "test", "compare.py")
    if os.path.exists(cmp_):
        subprocess.run([sys.executable, "-I", cmp_, out], check=True)


if __name__ == "__main__":
    main()
