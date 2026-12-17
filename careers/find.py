"""Find which candidate companies (careers/candidates.py) have a public job board we may read.
Run on GitHub's servers:  python -m careers.find <shard> <shards>
For each company it tries a few name spellings on Greenhouse, Lever, Ashby, Workable, Recruitee and Personio,
reading robots.txt first, and stops at the first board that answers. Prints one line per company:
  FIND|name|group|region|ats|slug|total|india|abroad|remote|fresher
Company names and counts only (the repo is public)."""
import re
import sys
import time

from careers import candidates as CA, geo, sources as S

FRESH = re.compile(r"\b(intern|internship|graduate|new grad|junior|entry|trainee|fresher|apprentice|associate)\b", re.I)
REMOTE = re.compile(r"\b(remote|anywhere|worldwide)\b", re.I)


def variants(c):
    base = c["name"]
    v = list(c["slugs"]) + [re.sub(r"[^a-z0-9]", "", base.lower()), re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")]
    out = []
    for s in v:
        if s and s not in out:
            out.append(s)
    return out[:4]


def _gh(slug):
    d = S.cget(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
    return [(j.get("title"), (j.get("location") or {}).get("name")) for j in d.get("jobs", [])]


def _lever(slug):
    d = S.cget(f"https://api.lever.co/v0/postings/{slug}", params={"mode": "json"})
    if not isinstance(d, list):
        raise ValueError("not a board")
    return [(j.get("text"), "; ".join((j.get("categories") or {}).get("allLocations") or [(j.get("categories") or {}).get("location") or ""]))
            for j in d]


def _ashby(slug):
    d = S.cget(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    if "jobs" not in d:
        raise ValueError("not a board")
    return [(j.get("title"), "; ".join([j.get("location") or ""] + [x.get("location", "") for x in j.get("secondaryLocations") or []]))
            for j in d["jobs"]]


def _workable(slug):
    d = S.cget(f"https://apply.workable.com/api/v1/widget/accounts/{slug}")
    if "jobs" not in d:
        raise ValueError("not a board")
    return [(j.get("title"), ", ".join(filter(None, [j.get("city"), j.get("country")])) + (" remote" if j.get("telecommuting") else ""))
            for j in d["jobs"]]


def _recruitee(slug):
    d = S.cget(f"https://{slug}.recruitee.com/api/offers/")
    if "offers" not in d:
        raise ValueError("not a board")
    return [(j.get("title"), ", ".join(filter(None, [j.get("location"), j.get("country")])) + (" remote" if j.get("remote") else ""))
            for j in d["offers"]]


def _personio(slug):
    t = S.cget(f"https://{slug}.jobs.personio.de/xml", as_json=False)
    if "<workzag-jobs" not in str(t):
        raise ValueError("not a board")
    names = re.findall(r"<name>(.*?)</name>", t)
    offices = re.findall(r"<office>(.*?)</office>", t)
    return list(zip(names, offices + [""] * (len(names) - len(offices))))


TRY = [("greenhouse", _gh, "https://boards-api.greenhouse.io/v1/boards/{s}/jobs"),
       ("lever", _lever, "https://api.lever.co/v0/postings/{s}"),
       ("ashby", _ashby, "https://api.ashbyhq.com/posting-api/job-board/{s}"),
       ("workable", _workable, "https://apply.workable.com/api/v1/widget/accounts/{s}"),
       ("recruitee", _recruitee, "https://{s}.recruitee.com/api/offers/"),
       ("personio", _personio, "https://{s}.jobs.personio.de/xml")]


def find(c):
    for ats, fn, pattern in TRY:
        if ats == "personio" and c["region"] != "europe":
            continue
        for slug in variants(c):
            url = pattern.format(s=slug)
            ok, why = S.robots_allowed(url)
            if not ok:
                if "unreachable" in why and ats in ("recruitee", "personio"):
                    continue                           # that spelling has no subdomain at all
                print(f"ROBOTS|{c['name']}|{ats}|{why}")
                break                                  # same host for every spelling
            try:
                rows = fn(slug)
            except Exception:
                continue
            locs = [str(l or "") for _, l in rows]
            return {"ats": ats, "slug": slug, "total": len(rows),
                    "india": sum(bool(S.INDIA.search(l)) for l in locs),
                    "abroad": sum(bool(geo.abroad_region(l)) for l in locs),
                    "remote": sum(bool(REMOTE.search(l)) for l in locs),
                    "fresher": sum(bool(FRESH.search(str(t or ""))) for t, _ in rows)}
    return None


def check_links():
    """Does each careers link in candidates.LINKS answer (status under 400)? One GET each, paced."""
    from gigs.sources import SESSION
    for tier, name, url, _ in CA.LINKS:
        try:
            S._pace(url)
            r = SESSION.get(url, timeout=25, allow_redirects=True)
            print(f"LINK|{name}|{r.status_code}|{r.url[:120]}", flush=True)
        except Exception as e:
            print(f"LINK|{name}|ERR|{type(e).__name__}", flush=True)


def check_workday():
    """Does each Workday site in candidates.WORKDAY answer a 1-job search (robots.txt read first)?"""
    for name, tier, tenant, wd, site, _ in CA.WORKDAY:
        api = f"https://{tenant}.{wd}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs"
        ok, why = S.robots_allowed(api)
        if not ok:
            print(f"WD|{name}|ROBOTS|{why}", flush=True)
            continue
        try:
            d = S.cpost(api, {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "India"})
            posts = d.get("jobPostings") or []
            india = sum(bool(S.INDIA.search(str(x.get("locationsText")))) for x in posts)
            print(f"WD|{name}|OK|total {d.get('total')}|india-in-first-20 {india}", flush=True)
        except Exception as e:
            print(f"WD|{name}|ERR|{str(e)[:80]}", flush=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "links":
        return check_links()
    if len(sys.argv) > 1 and sys.argv[1] == "workday":
        return check_workday()
    shard, shards = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
    mine = [c for i, c in enumerate(CA.CANDIDATES) if i % shards == shard]
    t0, hits = time.time(), 0
    for c in mine:
        r = find(c)
        if r:
            hits += 1
            print("FIND|" + "|".join(str(x) for x in (c["name"], c["group"], c["region"], r["ats"], r["slug"], r["total"],
                                                         r["india"], r["abroad"], r["remote"], r["fresher"])), flush=True)
        else:
            print(f"NONE|{c['name']}|{c['group']}|{c['region']}", flush=True)
    print(f"::notice title=find {shard}/{shards}::{hits} of {len(mine)} companies have a readable board "
          f"({round(time.time() - t0)} s)")


if __name__ == "__main__":
    main()
