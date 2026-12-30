"""How many jobs do we MISS? For a sample of companies, read the newest India jobs from the company's own list (no search
words, newest first) and check how many are in our store, then why the fresher ones aren't shown.
Counts only (public repo).   python -m careers.recall        (Diagnose workflow, mode=recall)"""
import collections
import json
import os
import re
import sys
import time

from careers import classify as K, eligible as EL, registry, sources as S
import config as CFG

DATA = os.environ.get("DATA_DIR", "data")
TECH = re.compile(r"engineer|develop|scien|data|machine|\bml\b|\bai\b|research|software|\bsde\b|intern|graduate|analyst|vision|trainee|student", re.I)
SENIOR = re.compile(r"\b(senior|sr|staff|principal|lead|manager|director|head|vp|architect|ii|iii|iv|2|3|4)\b", re.I)


def amazon_all(pages=4):
    out = {}
    for p in range(pages):
        d = S.cget("https://www.amazon.jobs/en/search.json", params={"country": "IND", "loc_query": "India", "result_limit": 100, "offset": p * 100, "sort": "recent"})
        for x in d.get("jobs") or []:
            out[str(x["id"])] = x.get("title") or ""
    return out, d.get("hits")


def workday_all(c, pages=5):
    host = f"https://{c['tenant']}.{c['wd']}.myworkdayjobs.com"
    api = f"{host}/wday/cxs/{c['tenant']}/{c['site']}/jobs"
    d = S.cpost(api, {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": ""})
    f = S.india_facet(d.get("facets")) if hasattr(S, "india_facet") else india_facet(d.get("facets"))
    if not f:
        return None, None
    out, total = {}, None
    for p in range(pages):
        d = S.cpost(api, {"appliedFacets": f, "limit": 20, "offset": p * 20, "searchText": ""})
        total = d.get("total") or total
        got = d.get("jobPostings") or []
        for x in got:
            path = x.get("externalPath") or ""
            out[path.rsplit("_", 1)[-1] or path] = x.get("title") or ""
        if len(got) < 20:
            break
    return out, total


def india_facet(facets, depth=0):
    for f in facets or []:
        for v in f.get("values") or []:
            if str(v.get("descriptor", "")).strip().lower() == "india" and v.get("id"):
                return {f["facetParameter"]: [v["id"]]}
        for v in f.get("values") or []:
            if isinstance(v, dict) and v.get("values") and depth < 3:
                r = india_facet([v], depth + 1)
                if r:
                    return r
    return None


def main():
    with open(os.path.join(DATA, "careers", "official.json")) as fh:
        jobs = json.load(fh)["jobs"]
    have = collections.defaultdict(dict)
    for j in jobs:
        have[j["company"]][str(j["id"]).rsplit(":", 1)[-1]] = j
    print("STORE ids sample", {k: len(v) for k, v in have.items() if k in ("Google", "Amazon", "Apple", "Microsoft")})
    tot = collections.Counter()

    def compare(name, got, total):
        early = {i: t for i, t in got.items() if TECH.search(t) and not SENIOR.search(t)}
        h = have.get(name, {})
        seen, es = sum(i in h for i in got), [h[i] for i in early if i in h]
        shown = [j for j in es if j.get("visible") and j.get("fresher_fit") in ("fits", "check") and EL.check(j, "bachelor", CFG.PROFILE.get("grad_year"))["ok"]]
        why = collections.Counter("not visible" if not j.get("visible") else j.get("fresher_fit") if j.get("fresher_fit") not in ("fits", "check") else "degree/batch"
                                  for j in es if j not in shown)
        tot.update(all=len(got), saved=seen, early=len(early), early_saved=len(es), early_shown=len(shown))
        print(f"RECALL|{name}|site says {total}|newest read {len(got)}|we have {seen}|early-career titles {len(early)}|we have {len(es)}|shown {len(shown)}|hidden because {dict(why)}")

    for name, fn in (("Amazon", amazon_all),):
        try:
            compare(name, *fn())
        except Exception as e:
            print(f"RECALL|{name}|FAILED {type(e).__name__} {str(e)[:90]}")
    t0 = time.time()
    for c in registry.CANDIDATES if os.environ.get("CAREERS_WORKDAY_PER_RUN") != "0" else []:
        if c.get("ats") == "workday" and time.time() - t0 < float(os.environ.get("RECALL_SECONDS", "420")):
            try:
                got, total = workday_all(c, 3)
                if got is None:
                    print(f"RECALL|{c['name']}|no 'India' filter on this site")
                    continue
                compare(c["name"], got, total)
            except Exception as e:
                print(f"RECALL|{c['name']}|FAILED {str(e)[:70]}")
    print("RECALL-TOTAL", dict(tot))


if __name__ == "__main__":
    sys.exit(main())
