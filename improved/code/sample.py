"""From the saved search answers to the analysis sample of the suspension analysis (section 3.2, 3.3, Table S2)."""
import glob, gzip, json, os, re, sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as S

MODEL = re.compile(S.MODEL_REGEX, re.I)


def parse_time(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if s else None


def models_named(lines):
    """Distinct models named in the Claude co-author lines, as 'family version'."""
    out = set()
    for ln in lines:
        for fam, ver in MODEL.findall(ln):
            out.add(fam.lower() + " " + ver)
    return out


def load_raw(raw, only=None):
    """All saved PRs, one record per PR id, with the collections it came from."""
    prs = {}
    folders = sorted(d for d in os.listdir(raw) if os.path.isdir(os.path.join(raw, d)))
    if only:
        folders = [d for d in folders if d in only]
    if not folders:
        sys.exit("no collection folder in %s" % raw)
    for d in folders:
        for p in sorted(glob.glob(os.path.join(raw, d, "*.json.gz"))):
            with gzip.open(p, "rt") as f:
                rec = json.load(f)
            for it in rec["items"]:
                r = prs.get(it["id"])
                if r is None:
                    r = dict(it)
                    r["sources"] = set()
                    r["models"] = models_named(it["lines"])
                    r["created"] = parse_time(it["created_at"])
                    r["merged"] = parse_time(it["merged_at"])
                    prs[it["id"]] = r
                r["sources"].add(d)
    return prs


def phase_of(t):
    for name, a, b in S.PHASES:
        if a <= t < b:
            return name
    return None


def kept_one_model(r):
    """Section 3.2 rules (1) and (2): one Claude model named, a user account."""
    if r["utype"] != S.USER_TYPE_KEPT:
        return False
    n = len(r["models"])
    if S.DROP_TWO_MODEL_BODIES and n >= 2:
        return False
    return n == 1


def treated_developers(prs):
    out = set()
    for r in prs.values():
        if ("A_fable_june" in r["sources"] or "C_histories" in r["sources"]) and kept_one_model(r) \
                and S.TREATED_MODEL in r["models"] and phase_of(r["created"]) == "P1":
            out.add(r["login"])
    return out


def fable_users(prs):
    """Anyone whose co-author lines name Fable 5 in the June or July to August samples (any number of models)."""
    return {r["login"] for r in prs.values()
            if ({"A_fable_june", "B_fable_wednesdays"} & r["sources"]) and S.TREATED_MODEL in r["models"]}


def build(prs):
    """Rows: id, developer, day, phase, treated, y."""
    treated = treated_developers(prs)
    excluded = fable_users(prs) | treated
    rows = []
    for r in prs.values():
        ph = phase_of(r["created"])
        if ph is None:
            continue
        if r["login"] in treated:
            loose = (not S.TREATED_REQUIRE_ONE_MODEL and r["utype"] == S.USER_TYPE_KEPT and not r["models"]
                     and r["lines"])
            if not (kept_one_model(r) or loose):
                continue
            grp = 1
        elif kept_one_model(r) and r["login"] not in excluded and "D_opus48" in r["sources"] and S.CONTROL_MODEL in r["models"] \
                and S.CONTROL_WINDOW[0] <= r["created"] < S.CONTROL_WINDOW[1]:
            grp = 0
        else:
            continue
        y = 1 if (r["merged"] is not None and (r["merged"] - r["created"]).total_seconds() <= S.MERGE_WINDOW_SECONDS) else 0
        rows.append({"id": r["id"], "dev": r["login"], "day": r["created"].strftime("%Y-%m-%d"),
                     "phase": ph, "treated": grp, "y": y})
    return rows
