"""Compare out/result.json with the printed numbers of the paper (the only place the printed targets live).

python3 -I test/compare.py <out folder>   writes <out>/checks.txt
"""
import json, os, sys

TARGETS = {
    # Table 2 and Table S5 Panel A, first row; abstract; section 4.1
    "contrast_pp": 1.4, "contrast_ci_pp": (-1.4, 4.3),
    "placebo_pp": -2.6, "placebo_ci_pp": (-6.2, 1.1),
    # Table S2 and section 3.3
    "treated_developers": 297, "treated_prs": 6352, "control_developers": 8908, "control_prs": 34013,
}


def main():
    out = sys.argv[1]
    r = json.load(open(os.path.join(out, "result.json")))
    est = 100 * r["contrast"]
    lines = []
    t = TARGETS["contrast_pp"]
    band = abs(est - t) <= 0.04 * abs(t) and (est > 0) == (t > 0)
    rounds = round(est, 1) == t
    ok = band and rounds
    lines.append("MAIN reversal contrast (pp): ours %+.3f (se %.3f) vs printed %+.1f | within 4%% band and same direction: %s | "
                 "rounds to 1.4: %s | %s" % (est, 100 * r["contrast_se"], t, band, rounds, "MATCH" if ok else "MISS"))
    lo, hi = (100 * x for x in r["contrast_ci"])
    lines.append("side: 95%% CI of the contrast (pp): ours %+.2f to %+.2f vs printed %+.1f to %+.1f" % (lo, hi, *TARGETS["contrast_ci_pp"]))
    p = 100 * r["placebo"]
    pb = abs(p - TARGETS["placebo_pp"]) <= 0.04 * abs(TARGETS["placebo_pp"]) and round(p, 1) == TARGETS["placebo_pp"]
    lines.append("side: placebo b0 (pp): ours %+.3f vs printed %+.1f | %s" % (p, TARGETS["placebo_pp"], "match" if pb else "miss"))
    plo, phi = (100 * x for x in r["placebo_ci"])
    lines.append("side: placebo 95%% CI (pp): ours %+.2f to %+.2f vs printed %+.1f to %+.1f" % (plo, phi, *TARGETS["placebo_ci_pp"]))
    for k in ("treated_developers", "treated_prs", "control_developers", "control_prs"):
        lines.append("side: %s: ours %d vs printed %d (%+.1f%%)" % (k, r[k], TARGETS[k], 100 * (r[k] / TARGETS[k] - 1)))
    open(os.path.join(out, "checks.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
