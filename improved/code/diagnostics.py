"""Diagnostics after the frozen result (they do not decide the level): where the sample differs from the printed counts."""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as S, sample, estimate

raw = os.path.join(sys.argv[1], "github")
prs = sample.load_raw(raw)
treated = sample.treated_developers(prs)
c = collections.Counter()
for r in prs.values():
    if r["login"] in treated and sample.phase_of(r["created"]):
        n = len(r["models"])
        c["bot" if r["utype"] != "User" else ("no model" if n == 0 else ("one model" if n == 1 else "two or more models"))] += 1
print("DIAGNOSTIC treated developers' Claude-line PRs in P0 to P3, by models named:", dict(c))
# second check, 29 December 2026: counted from the saved answers, not from the collection log (which holds user names)
in_hist = {r["login"] for r in prs.values() if "C_histories" in r["sources"]}
print("DIAGNOSTIC treated developers with no answer to their history search (account refused or gone; their PRs enter only"
      " through the model-line samples):", len(treated - in_hist))
S.TREATED_REQUIRE_ONE_MODEL = False
rows = sample.build(prs)
r = estimate.fit(rows)
nt = sum(x["treated"] for x in rows)
print("DIAGNOSTIC treated PRs also kept when the Claude line names no model: treated PRs %d, contrast %+.2f pp (se %.2f), placebo %+.2f"
      % (nt, 100 * r["contrast"], 100 * r["contrast_se"], 100 * r["placebo"]))

# second check, 29 December 2026: the June sample read as the pooled sample's June days (10 and 11 June) in place of all of June
S.TREATED_REQUIRE_ONE_MODEL = True
orig_fable_users = sample.fable_users
sample.fable_users = lambda prs: {r["login"] for r in prs.values()
                                  if S.TREATED_MODEL in r["models"] and ("B_fable_wednesdays" in r["sources"] or (
                                      "A_fable_june" in r["sources"] and r["created"].strftime("%m-%d") in ("06-10", "06-11")))}
rows = sample.build(prs)
r = estimate.fit(rows)
print("DIAGNOSTIC controls excluded by Fable 5 PRs of 10 and 11 June only (not all of June): control developers %d, PRs %d, contrast %+.2f pp (se %.2f)"
      % (len({x["dev"] for x in rows if not x["treated"]}), sum(1 for x in rows if not x["treated"]), 100 * r["contrast"], 100 * r["contrast_se"]))
sample.fable_users = orig_fable_users
