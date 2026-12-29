"""Collect the public PRs from the GitHub search API, unauthenticated, resumable.

Usage: python3 -I code/collect.py <raw folder> [stage ...]   (stages A B C D; default all, in that order)
Each answered page is saved trimmed to the kept fields, gzipped, under <raw>/<collection>/<key>_p<page>.json.gz.
A page already saved is never asked again, so the job can stop and start.
"""
import gzip, hashlib, json, math, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as S
import sample

LINE = re.compile(S.COAUTHOR_LINE_REGEX, re.I)
_last = [0.0]


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def trim(it):
    body = it.get("body") or ""
    return {"id": it["id"], "url": it["html_url"], "repo": it["repository_url"].split("/repos/")[1],
            "number": it["number"], "login": it["user"]["login"] if it.get("user") else None,
            "utype": it["user"]["type"] if it.get("user") else None,
            "created_at": it["created_at"], "closed_at": it["closed_at"],
            "merged_at": (it.get("pull_request") or {}).get("merged_at"), "state": it["state"],
            "comments": it.get("comments"), "assoc": it.get("author_association"),
            "lines": LINE.findall(body)}


def request(q, page):
    url = (S.API + "?q=" + urllib.parse.quote(q) + "&sort=created&order=asc&per_page=%d&page=%d" % (S.PER_PAGE, page))
    for attempt in range(12):
        wait = _last[0] + S.SECONDS_BETWEEN_REQUESTS - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": S.USER_AGENT, "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                j = json.loads(r.read())
            if j.get("incomplete_results") and attempt < 3:
                log("incomplete results, retry: %s p%d" % (q, page))
                time.sleep(20)
                continue
            return j
        except urllib.error.HTTPError as e:
            h = e.headers
            if e.code in (403, 429):
                ra = h.get("Retry-After")
                if ra:
                    pause = int(ra) + 2
                elif h.get("X-RateLimit-Remaining") == "0" and h.get("X-RateLimit-Reset"):
                    pause = max(int(h["X-RateLimit-Reset"]) - int(time.time()), 0) + 3
                else:
                    pause = 60 * (attempt + 1)
                log("HTTP %d, pause %ds" % (e.code, pause))
                time.sleep(pause)
            elif e.code == 422:
                log("HTTP 422 for %s p%d: %s" % (q, page, e.read()[:200]))
                return {"total_count": 0, "incomplete_results": False, "items": [], "error": 422}
            else:
                log("HTTP %d, retry" % e.code)
                time.sleep(30 * (attempt + 1))
        except Exception as e:  # network errors
            log("error %r, retry" % (e,))
            time.sleep(30 * (attempt + 1))
    raise RuntimeError("gave up on %s page %d" % (q, page))


def fmt(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def page_path(folder, q, page):
    key = hashlib.sha1(q.encode()).hexdigest()[:16]
    return os.path.join(folder, "%s_p%d.json.gz" % (key, page))


def get_page(folder, q, page):
    p = page_path(folder, q, page)
    if os.path.exists(p):
        with gzip.open(p, "rt") as f:
            return json.load(f)
    j = request(q, page)
    rec = {"query": q, "page": page, "fetched": fmt(datetime.now(timezone.utc)), "total_count": j.get("total_count"),
           "incomplete_results": j.get("incomplete_results"), "items": [trim(x) for x in j.get("items", [])]}
    tmp = p + ".tmp"
    with gzip.open(tmp, "wt") as f:
        json.dump(rec, f)
    os.replace(tmp, p)
    return rec


def window(folder, template, start, end, **kw):
    """Collect all results of template for created in [start, end] (inclusive, seconds)."""
    q = template.format(window=fmt(start) + ".." + fmt(end), **kw)
    first = get_page(folder, q, 1)
    total = first["total_count"] or 0
    if total > S.MAX_RESULTS_PER_QUERY and (end - start) > S.MIN_WINDOW:
        mid = start + (end - start) / 2
        mid = mid.replace(microsecond=0)
        log("split %s (%d)" % (q, total))
        window(folder, template, start, mid, **kw)
        window(folder, template, mid + timedelta(seconds=1), end, **kw)
        return
    if total > S.MAX_RESULTS_PER_QUERY:
        log("TRUNCATED window at the minimum size: %s (%d)" % (q, total))
    pages = math.ceil(min(total, S.MAX_RESULTS_PER_QUERY) / S.PER_PAGE)
    for p in range(2, pages + 1):
        rec = get_page(folder, q, p)
        if not rec["items"]:
            break


def ranges(name, model, spans):
    step = S.INITIAL_SPLIT.get(name)
    for a, b in spans:
        s, e = S.T(a), S.T(b) + timedelta(seconds=59)
        if not step:
            yield s, e
            continue
        while s <= e:
            nxt = min(s + step - timedelta(seconds=1), e)
            yield s, nxt
            s = nxt + timedelta(seconds=1)


def stage_model(raw, name):
    model, spans = S.COLLECTIONS[name]
    folder = os.path.join(raw, name)
    os.makedirs(folder, exist_ok=True)
    for s, e in ranges(name, model, spans):
        window(folder, S.MODEL_QUERY.replace("{model}", model), s, e)
    log("stage %s done" % name)


def stage_histories(raw):
    folder = os.path.join(raw, "C_histories")
    os.makedirs(folder, exist_ok=True)
    prs = sample.load_raw(raw, only=["A_fable_june"])
    treated = sorted(sample.treated_developers(prs))
    with open(os.path.join(raw, "C_treated_list.txt"), "w") as f:
        f.write("\n".join(treated) + "\n")
    log("treated developers for histories: %d" % len(treated))
    a, b = S.HISTORY_WINDOW
    for i, login in enumerate(treated):
        window(folder, S.HISTORY_QUERY.replace("{login}", login), S.T(a), S.T(b) + timedelta(seconds=59))
        if i % 25 == 0:
            log("histories %d of %d" % (i + 1, len(treated)))
    log("stage C_histories done")


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: collect.py <raw folder> [A B C D]")
    raw = sys.argv[1]
    os.makedirs(raw, exist_ok=True)
    stages = sys.argv[2:] or ["A", "B", "C", "D"]
    for st in stages:
        if st == "A":
            stage_model(raw, "A_fable_june")
        elif st == "B":
            stage_model(raw, "B_fable_wednesdays")
        elif st == "C":
            stage_histories(raw)
        elif st == "D":
            stage_model(raw, "D_opus48")
    log("ALL DONE")


if __name__ == "__main__":
    main()
