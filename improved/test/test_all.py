"""Tests on made-up answers, and planted errors that must fail them.

python3 -I test/test_all.py <work folder for made-up files>
Prints the results and writes out/tests.txt and out/planted.txt.
"""
import contextlib, csv, json, os, random, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
import settings as S, sample, estimate, collect

RSCRIPT = shutil.which("Rscript")


# ---------- checks ----------
def check_sample(raw, truth):
    rows = sample.build(sample.load_raw(raw))
    got = {(r["id"], r["phase"], r["treated"], r["y"], r["dev"], r["day"]) for r in rows}
    want = {(r["id"], r["phase"], r["treated"], r["y"], r["dev"], r["day"]) for r in truth}
    if got != want:
        return ["sample differs from the made-up truth: %d extra, %d missing" % (len(got - want), len(want - got))]
    # second check, 29 December 2026: the sets above hide a PR counted twice; each PR id must appear once
    if len(rows) != len({r["id"] for r in rows}):
        return ["sample has %d rows for %d distinct PRs" % (len(rows), len({r["id"] for r in rows}))]
    return []


def fixest(rows, tmp):
    p = os.path.join(tmp, "rows.csv")
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["dev", "day", "P0", "P1", "P3", "y"])
        for r in rows:
            t = r["treated"] == 1
            w.writerow([r["dev"], r["day"], int(t and r["phase"] == "P0"), int(t and r["phase"] == "P1"),
                        int(t and r["phase"] == "P3"), r["y"]])
    code = ("suppressMessages(library(fixest)); d <- read.csv('%s'); "
            "m <- feols(y ~ P0 + P1 + P3 | dev + day, data = d, cluster = ~dev, fixef.tol = 1e-10); "
            "b <- coef(m); V <- vcov(m); c <- c(0, .5, .5); "
            "cat(sprintf('%%.12f %%.12f', sum(c*b), sqrt(drop(t(c) %%*%% V %%*%% c))))" % p)
    out = subprocess.run([RSCRIPT, "-e", code], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS="2"))
    if out.returncode:
        raise RuntimeError(out.stderr)
    est, se = map(float, out.stdout.split())
    return est, se


def check_estimator(truth, tmp):
    ours = estimate.fit(truth)
    if not RSCRIPT:
        return ["Rscript missing"]
    est, se = fixest(truth, tmp)
    errs = []
    if abs(ours["contrast"] - est) > 1e-8:
        errs.append("contrast %.10f vs fixest %.10f" % (ours["contrast"], est))
    if abs(ours["contrast_se"] / se - 1) > 1e-3:
        errs.append("se %.8f vs fixest %.8f" % (ours["contrast_se"], se))
    return errs


def fake_items(n, rng):
    """Full answers of the search API (the fields the real answer has), all on 20 June 2026."""
    items = []
    t0 = datetime(2026, 6, 20, tzinfo=timezone.utc)
    for i in range(n):
        when = t0 + timedelta(seconds=rng.randint(0, 86399))
        login = "u%d" % rng.randint(0, 900)
        body = "Summary\n\n" + rng.choice(["Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>",
                                            "co-authored-by: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"])
        items.append({"id": 5 * 10 ** 8 + i, "html_url": "https://github.com/x/y/pull/%d" % i,
                      "repository_url": "https://api.github.com/repos/x/y", "number": i,
                      "user": {"login": login, "type": "User"}, "created_at": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
                      "closed_at": None, "pull_request": {"merged_at": None}, "state": "open", "comments": 0,
                      "author_association": "NONE", "body": body, "title": "t", "labels": []})
    return sorted(items, key=lambda x: x["created_at"])


def check_collector(tmp):
    rng = random.Random(3)
    items = fake_items(2600, rng)

    def fake_request(q, page):
        rng_ = q.split("created:")[1].split()[0]
        a, b = rng_.split("..")
        sel = [x for x in items if a <= x["created_at"] <= b]
        if page * 100 > 1000:
            return {"total_count": len(sel), "incomplete_results": False, "items": [], "error": 422}
        return {"total_count": len(sel), "incomplete_results": False, "items": sel[(page - 1) * 100: page * 100]}

    folder = tempfile.mkdtemp(dir=tmp)
    old = collect.request
    collect.request = fake_request
    try:
        collect.window(folder, S.MODEL_QUERY.replace("{model}", "Opus 4.8"),
                       datetime(2026, 6, 20, tzinfo=timezone.utc), datetime(2026, 6, 20, 23, 59, 59, tzinfo=timezone.utc))
    finally:
        collect.request = old
    got = sample.load_raw(os.path.dirname(folder), only=[os.path.basename(folder)])
    errs = []
    if set(got) != {x["id"] for x in items}:
        errs.append("collector recovered %d of %d PRs" % (len(got), len(items)))
    elif any(r["models"] != {"opus 4.8"} for r in got.values()):
        errs.append("model line not read from the trimmed lines")
    return errs


def run_checks(raw, truth, tmp):
    errs = []
    errs += check_sample(raw, truth)
    errs += check_estimator(truth, tmp)
    errs += check_collector(tmp)
    return errs


# ---------- planted errors ----------
@contextlib.contextmanager
def patch(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


def wrong_p1_end():
    P = list(S.PHASES); P[1] = ("P1", S.T("2026-06-09 18:00"), S.T("2026-06-12 00:00"))
    return patch(S, "PHASES", P)


def wrong_p2_start():
    P = list(S.PHASES); P[2] = ("P2", S.T("2026-06-12 21:00"), S.T("2026-07-01 00:00"))
    return patch(S, "PHASES", P)


def bots_kept():
    return patch(sample, "kept_one_model", lambda r: len(r["models"]) == 1)


def two_models_kept():
    return patch(sample, "kept_one_model", lambda r: r["utype"] == "User" and len(r["models"]) >= 1)


def fable_users_left_in_controls():
    return patch(sample, "fable_users", lambda prs: set())


def treated_any_fable():
    def t(prs):
        return {r["login"] for r in prs.values() if sample.kept_one_model(r) and S.TREATED_MODEL in r["models"]
                and "A_fable_june" in r["sources"]}
    return patch(sample, "treated_developers", t)


def cluster_by_pr():
    orig = estimate.fit
    return patch(estimate, "fit", lambda rows, cluster_by="developer": orig(rows, cluster_by="pr"))


def ever_merged():
    return patch(S, "MERGE_WINDOW_SECONDS", 10 ** 9)


def pr_counted_once_per_collection():
    """Second check: a PR found in two collections (for example the June sample and a history) kept twice."""
    orig = sample.build
    def b(prs):
        rows = orig(prs)
        return rows + [dict(r) for r in rows if len(prs[r["id"]]["sources"]) > 1]
    return patch(sample, "build", b)


def two_lines_as_two_models():
    """Second check: the two-model rule counts co-author lines, not distinct models."""
    orig = sample.kept_one_model
    return patch(sample, "kept_one_model", lambda r: orig(r) and len(r["lines"]) < 2)


def no_window_split():
    return patch(S, "MIN_WINDOW", timedelta(days=400))


PLANTED = [("a1 wrong phase boundary: P1 ends 12 June 00:00", wrong_p1_end),
           ("a2 wrong phase boundary: P2 starts 12 June 21:00", wrong_p2_start),
           ("b bot accounts kept", bots_kept),
           ("c PR naming two models kept", two_models_kept),
           ("d1 wrong developer group: Fable 5 users left among the controls", fable_users_left_in_controls),
           ("d2 wrong developer group: treated by any June Fable 5 PR", treated_any_fable),
           ("e standard errors clustered by PR", cluster_by_pr),
           ("f outcome ever merged instead of within 7 days", ever_merged),
           ("g window splitter off (first 1,000 results only)", no_window_split),
           ("h a PR found in two collections counted twice (second check)", pr_counted_once_per_collection),
           ("i two-model rule counts co-author lines, not distinct models (second check)", two_lines_as_two_models)]


def main():
    work = sys.argv[1]
    os.makedirs(work, exist_ok=True)
    raw = os.path.join(work, "raw")
    shutil.rmtree(raw, ignore_errors=True)
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_fake.py"), raw, "7"], check=True)
    truth = json.load(open(os.path.join(work, "truth.json")))
    lines = []
    errs = run_checks(raw, truth, work)
    lines.append("clean code on made-up files: %s %s" % ("PASS" if not errs else "FAIL", "; ".join(errs)))
    ours = estimate.fit(truth)
    lines.append("  made-up truth sample: N=%d, contrast %.6f se %.6f" % (ours["N"], ours["contrast"], ours["contrast_se"]))
    planted = []
    for name, mk in PLANTED:
        with mk():
            e = run_checks(raw, truth, work)
        planted.append("%s: %s (%s)" % (name, "caught" if e else "NOT CAUGHT", "; ".join(e)))
    out = os.path.join(ROOT, "out")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "tests.txt"), "w").write("\n".join(lines) + "\n")
    open(os.path.join(out, "planted.txt"), "w").write("\n".join(planted) + "\n")
    print("\n".join(lines + planted))
    if errs or any("NOT CAUGHT" in p for p in planted):
        sys.exit(1)


if __name__ == "__main__":
    main()
