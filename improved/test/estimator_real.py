"""Second estimator on the collected sample: R fixest (feols, developer and day effects, clustered by developer).

python3 -I test/estimator_real.py <inputs folder> [out folder]   needs Rscript with fixest; appends one line to <out>/checks.txt
Developer names are replaced by short hash codes in the temporary file, which is deleted.
"""
import csv, hashlib, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "code"))
import sample, estimate


def main():
    raw = os.path.join(sys.argv[1], "github")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "out")
    if not shutil.which("Rscript"):
        sys.exit("Rscript not found")
    rows = sample.build(sample.load_raw(raw))
    ours = estimate.fit(rows)
    tmp = tempfile.mkdtemp()
    try:
        p = os.path.join(tmp, "rows.csv")
        with open(p, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["dev", "day", "P0", "P1", "P3", "y"])
            for r in rows:
                t = r["treated"] == 1
                w.writerow([hashlib.sha256(r["dev"].encode()).hexdigest()[:16], r["day"], int(t and r["phase"] == "P0"),
                            int(t and r["phase"] == "P1"), int(t and r["phase"] == "P3"), r["y"]])
        code = ("suppressMessages(library(fixest)); d <- read.csv('%s'); "
                "m <- feols(y ~ P0 + P1 + P3 | dev + day, data = d, cluster = ~dev, fixef.tol = 1e-10, notes = FALSE); "
                "b <- coef(m); V <- vcov(m); c <- c(0, .5, .5); "
                "cat(sprintf('%%.12f %%.12f', sum(c*b), sqrt(drop(t(c) %%*%% V %%*%% c))))" % p)
        res = subprocess.run(["Rscript", "-e", code], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS="2"))
        if res.returncode:
            sys.exit(res.stderr)
        est, se = map(float, res.stdout.split())
    finally:
        shutil.rmtree(tmp)
    line = ("check: estimator check on the collected sample: ours %+.6f pp (se %.6f) vs R fixest %+.6f pp (se %.6f; fixest drops"
            " singleton developers, which leaves the point estimate unchanged) | %s"
            % (100 * ours["contrast"], 100 * ours["contrast_se"], 100 * est, 100 * se,
               "equal" if abs(ours["contrast"] - est) < 1e-8 and abs(ours["contrast_se"] / se - 1) < 1e-3 else "DIFFERENT"))
    path = os.path.join(out, "checks.txt")
    kept = [l for l in open(path) if not l.startswith("check: estimator check")] if os.path.exists(path) else []
    open(path, "w").write("".join(kept) + line + "\n")
    print(line)


if __name__ == "__main__":
    main()
