"""Made-up search answers in the exact saved format of code/collect.py, with traps, and the truth of which PRs belong.

The labels are set here by construction, with this file's own dates, not with code/settings.py.
python3 -I test/make_fake.py <out raw folder> [seed]   writes <raw>/<collection>/*.json.gz and <raw>/../truth.json
"""
import gzip, json, os, random, sys
from datetime import datetime, timedelta, timezone

U = timezone.utc
D = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=U)
# interiors of the phases, with a margin, as this generator understands Table S2
SLOTS = {"P0": (D("2026-05-26 01:00"), D("2026-06-09 17:00")), "P1": (D("2026-06-09 19:00"), D("2026-06-12 20:00")),
         "P2": (D("2026-06-15 01:00"), D("2026-06-30 23:00")), "P3": (D("2026-07-02 01:00"), D("2026-07-15 23:00"))}
GAPS = [(D("2026-06-12 21:30"), D("2026-06-14 23:00")), (D("2026-07-01 01:00"), D("2026-07-01 23:00"))]
LINE = {"fable 5": "Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>",
        "opus 4.8": "Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>",
        "sonnet 5": "Co-authored-by: Claude Sonnet 5 <noreply@anthropic.com>",
        "none": "Co-Authored-By: Claude <noreply@anthropic.com>"}


def main():
    raw = sys.argv[1]
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 7)
    prs, truth = [], []
    nid = [10 ** 9]

    def t_in(a, b):
        return a + timedelta(seconds=rng.randint(0, int((b - a).total_seconds())))

    def add(login, utype, when, models, p_merge, colls, label=None, late=False):
        nid[0] += rng.randint(1, 50)
        merged = None
        y = 0
        if late:                         # merged after more than 7 days
            merged = when + timedelta(days=rng.uniform(7.3, 12))
        elif rng.random() < p_merge:
            merged = when + timedelta(seconds=rng.randint(60, 7 * 86400 - 60)); y = 1
        elif rng.random() < 0.3:
            merged = when + timedelta(days=rng.uniform(7.2, 20))
        closed = merged or (when + timedelta(days=rng.uniform(0.1, 30)) if rng.random() < 0.5 else None)
        repo = "%s/repo%d" % (login, rng.randint(1, 4)) if rng.random() < 0.7 else "org%d/proj" % rng.randint(1, 40)
        it = {"id": nid[0], "url": "https://github.com/%s/pull/%d" % (repo, nid[0] % 997), "repo": repo,
              "number": nid[0] % 997, "login": login, "utype": utype, "created_at": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "closed_at": closed.strftime("%Y-%m-%dT%H:%M:%SZ") if closed else None,
              "merged_at": merged.strftime("%Y-%m-%dT%H:%M:%SZ") if merged else None,
              "state": "closed" if closed else "open", "comments": rng.randint(0, 5),
              "assoc": "OWNER" if repo.startswith(login) else "CONTRIBUTOR", "lines": [LINE[m] for m in models]}
        # second check, 29 December 2026: one PR in seven repeats its single model line once per commit, as real
        # descriptions often do (332 kept PRs of the collection); it still names one model. No new random draw.
        if len(models) == 1 and models[0] != "none" and nid[0] % 7 == 0:
            it["lines"].append(LINE[models[0]].replace("Co-Authored-By", "Co-authored-by"))
        prs.append((it, colls))
        if label:
            truth.append({"id": it["id"], "dev": login, "day": when.strftime("%Y-%m-%d"), "phase": label[0],
                          "treated": label[1], "y": y})

    def history(login):
        return ["C_histories"]

    # treated developers: a Fable 5 PR in P1, Claude-line PRs in all phases
    for i in range(70):
        lg = "tdev%03d" % i
        base = rng.uniform(0.45, 0.85)
        for ph, (a, b) in SLOTS.items():
            for _ in range(rng.randint(2, 9) if ph != "P1" else rng.randint(1, 4)):
                m = rng.choice(["fable 5"] if ph == "P1" else (["opus 4.8", "sonnet 5"] if ph == "P2" else ["fable 5", "opus 4.8"]))
                p = base + (0.06 if ph in ("P1", "P3") else 0) + (-0.03 if ph == "P0" else 0)
                when = t_in(a, b)
                colls = ["C_histories"] + (["A_fable_june"] if (m == "fable 5" and when.month == 6) else []) + \
                        (["D_opus48"] if m == "opus 4.8" else [])
                add(lg, "User", when, [m], p, colls, label=(ph, 1))
        # one P1 Fable PR late in P1 (19:00 to 20:59 on 12 June): in P1 by the rule, lost by a wrong end of P1
        add(lg, "User", t_in(D("2026-06-12 19:00"), D("2026-06-12 20:59")), ["fable 5"], 0.97, ["C_histories", "A_fable_june"],
            label=("P1", 1))
        # traps inside a treated history
        a, b = SLOTS["P2"]
        add(lg, "User", t_in(a, b), ["fable 5", "opus 4.8"], 0.99, ["C_histories"])            # two models: dropped
        add(lg, "User", t_in(a, b), ["none"], 0.99, ["C_histories"])                            # no model: dropped
        add(lg, "User", t_in(*GAPS[0]), ["fable 5"], 0.0, ["C_histories", "A_fable_june"])     # excluded days
        add(lg, "User", t_in(*GAPS[1]), ["opus 4.8"], 0.0, ["C_histories", "D_opus48"])
        add(lg, "User", t_in(*SLOTS["P3"]), ["fable 5"], 0.0, ["C_histories"], label=("P3", 1), late=True)  # merged after 7 days
        add(lg, "User", t_in(*SLOTS["P1"]), ["fable 5"], 0.0, ["C_histories", "A_fable_june"], label=("P1", 1), late=True)
    # bots that look treated
    for i in range(12):
        lg = "ci-helper%02d[bot]" % i
        add(lg, "Bot", t_in(*SLOTS["P1"]), ["fable 5"], 1.0, ["A_fable_june", "C_histories"])
        for ph in ("P0", "P2"):
            for _ in range(4):
                add(lg, "Bot", t_in(*SLOTS[ph]), ["opus 4.8"], 0.0, ["C_histories", "D_opus48"])
        for _ in range(4):
            add(lg, "Bot", t_in(*SLOTS["P3"]), ["fable 5"], 1.0, ["C_histories"])
    # developers whose only June Fable 5 PR falls in the excluded days after P1: not treated, not controls
    for i in range(25):
        lg = "late%03d" % i
        add(lg, "User", t_in(D("2026-06-12 21:10"), D("2026-06-14 22:00")), ["fable 5"], 0.5, ["A_fable_june"])
        for ph in ("P0", "P1", "P2", "P3"):
            for _ in range(rng.randint(2, 5)):
                add(lg, "User", t_in(*SLOTS[ph]), ["opus 4.8"], 0.95 if ph == "P2" else 0.3, ["D_opus48"])
    # developers who name Fable 5 only on a Wednesday of July or August: not controls
    for i in range(40):
        lg = "wed%03d" % i
        wd = rng.choice(["2026-07-08", "2026-07-22", "2026-08-19"])
        add(lg, "User", t_in(D(wd + " 00:30"), D(wd + " 23:30")), ["fable 5"], 0.6, ["B_fable_wednesdays"])
        for ph in ("P0", "P1", "P2", "P3"):
            for _ in range(rng.randint(2, 5)):
                add(lg, "User", t_in(*SLOTS[ph]), ["opus 4.8"], 0.95 if ph == "P2" else 0.3, ["D_opus48"])
    # developers whose Fable 5 PR in P1 names two models: not treated (and not controls)
    for i in range(15):
        lg = "dual%03d" % i
        add(lg, "User", t_in(*SLOTS["P1"]), ["fable 5", "opus 4.8"], 0.5, ["A_fable_june"])
        for ph in ("P0", "P1", "P2", "P3"):
            for _ in range(rng.randint(2, 4)):
                add(lg, "User", t_in(*SLOTS[ph]), ["opus 4.8"], 0.95 if ph == "P2" else 0.3, ["D_opus48"])
    # controls: Opus 4.8 only, a few with Sonnet PRs that are not collected
    for i in range(500):
        lg = "cdev%04d" % i
        base = rng.uniform(0.4, 0.9)
        for _ in range(rng.randint(1, 8)):
            ph = rng.choice(["P0", "P1", "P2", "P2", "P3", "P3"])
            add(lg, "User", t_in(*SLOTS[ph]), ["opus 4.8"], base, ["D_opus48"], label=(ph, 0))
        if rng.random() < 0.2:
            add(lg, "User", t_in(*GAPS[1]), ["opus 4.8"], 0.5, ["D_opus48"])          # 1 July: excluded
        if rng.random() < 0.1:
            add(lg, "User", t_in(*SLOTS["P2"]), ["opus 4.8", "sonnet 5"], 1.0, ["D_opus48"])   # two models
    # control-like bots
    for i in range(10):
        lg = "deploy-bot%02d" % i
        for ph in ("P1", "P3"):
            for _ in range(5):
                add(lg, "Bot", t_in(*SLOTS[ph]), ["opus 4.8"], 0.0, ["D_opus48"])

    # write pages of 100, per collection, in order of creation
    for coll in ["A_fable_june", "B_fable_wednesdays", "C_histories", "D_opus48"]:
        items = sorted([it for it, cs in prs if coll in cs], key=lambda x: x["created_at"])
        os.makedirs(os.path.join(raw, coll), exist_ok=True)
        for k in range(0, len(items), 100):
            rec = {"query": "fake %s" % coll, "page": k // 100 + 1, "fetched": "2026-12-29T00:00:00Z",
                   "total_count": len(items), "incomplete_results": False, "items": items[k:k + 100]}
            with gzip.open(os.path.join(raw, coll, "fake%04d_p1.json.gz" % (k // 100)), "wt") as f:
                json.dump(rec, f)
    with open(os.path.join(os.path.dirname(os.path.abspath(raw)), "truth.json"), "w") as f:
        json.dump(truth, f)
    print("made-up PRs: %d, in the sample by construction: %d" % (len(prs), len(truth)))


if __name__ == "__main__":
    main()
