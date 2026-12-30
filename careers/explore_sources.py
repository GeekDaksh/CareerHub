"""One-off research on GitHub's servers: which permitted sources would fill our gaps? Counts only.
  1. link-only companies: does robots.txt point to a sitemap that lists job pages, and may we read those pages?
  2. startups: YC's public company list, and the hiring systems small Indian companies use (Keka, Zoho Recruit, Freshteam, Workable, Recruitee)
  python -m careers.explore_sources     (probe.yml mode=sources)"""
import collections
import gzip
import json
import re
import time
from urllib.parse import urlparse

from careers import candidates as CA, registry, sources as S
from gigs.sources import SESSION

JOB = re.compile(r"/(jobs?|careers?|position|requisition|vacanc|opening)[^?]*\d{4,}", re.I)


def text_of(url):
    r = SESSION.get(url, timeout=30, stream=False)
    r.raise_for_status()
    b = r.content[:60_000_000]
    return gzip.decompress(b).decode("utf-8", "ignore") if b[:2] == b"\x1f\x8b" else b.decode("utf-8", "ignore")


def locs(xml):
    return re.findall(r"<loc>\s*(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?\s*</loc>", xml, re.S)


def sitemap(c):
    host = "https://" + urlparse(c["search_url"]).netloc
    if c["name"] == "Google":
        host = "https://www.google.com"
    rb = text_of(host + "/robots.txt")
    maps = [m.strip() for m in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", rb)] or [host + "/sitemap.xml"]
    if c["name"] == "Google":
        print("PROBE|Google robots|" + " ; ".join(l for l in rb.splitlines() if "career" in l.lower())[:700])
        maps = [m for m in maps if "career" in m] or ["https://www.google.com/about/careers/applications/sitemap.xml"]
    jobs, seen, todo = [], 0, maps[:6]
    while todo and seen < 12:
        u = todo.pop(0)
        if not S.robots_allowed(u)[0]:
            continue
        seen += 1
        try:
            x = text_of(u)
        except Exception as e:
            print(f"PROBE|{c['name']}|sitemap {urlparse(u).path[:50]} {str(e)[:50]}")
            continue
        l = locs(x)
        if "<sitemapindex" in x[:3000]:
            todo = sorted(l, key=lambda z: not re.search("job|career|posting", z, re.I))[:8] + todo
        else:
            jobs += [z for z in l if JOB.search(z)]
    info = f"{len(jobs)} job pages in the sitemap"
    if jobs:
        ok, why = S.robots_allowed(jobs[0])
        info += f"|page allowed {ok}"
        if ok:
            h = text_of(jobs[0])
            ld = re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', h, re.S)
            info += f"|JobPosting data {any('JobPosting' in z for z in ld)}|page {len(h) // 1000}k|sample path {urlparse(jobs[0]).path[:70]}"
    print(f"PROBE|{c['name']}|{info}")


def startups():
    d = SESSION.get("https://yc-oss.github.io/api/companies/all.json", timeout=90).json()
    act = [c for c in d if c.get("status") == "Active"]
    hi = [c for c in act if c.get("isHiring")]
    ind = [c for c in hi if "India" in str(c.get("regions")) + str(c.get("all_locations"))]
    rem = [c for c in hi if re.search("Remote", str(c.get("regions")))]
    print(f"PROBE|YC|{len(d)} companies|active {len(act)}|hiring {len(hi)}|hiring + India {len(ind)}|hiring + remote {len(rem)}|India any {sum('India' in str(c.get('regions')) + str(c.get('all_locations')) for c in act)}")
    print("PROBE|YC keys|" + ",".join(d[0].keys())[:400])
    names = [(c["name"], c["slugs"]) for c in CA.C if c["region"] == "india"]
    kinds = {"keka": "https://{}.keka.com/careers/", "zoho.in": "https://{}.zohorecruit.in/jobs/Careers", "zoho.com": "https://{}.zohorecruit.com/jobs/Careers",
             "freshteam": "https://{}.freshteam.com/jobs", "workable": "https://apply.workable.com/api/v1/widget/accounts/{}", "recruitee": "https://{}.recruitee.com/api/offers/"}
    hit, t0, shown = collections.Counter(), time.time(), set()
    for n, sl in names:
        if time.time() - t0 > 700:
            print("PROBE|stopped at", n)
            break
        slug = (sl or [re.sub(r"[^a-z0-9]", "", n.lower())])[0]
        for k, u in kinds.items():
            url = u.format(slug)
            try:
                if not S.robots_allowed(url)[0]:
                    hit[k + " robots no"] += 1
                    continue
                r = SESSION.get(url, timeout=12, allow_redirects=False)
            except Exception:
                continue
            if r.status_code == 200 and len(r.text) > 500:
                hit[k] += 1
                if k not in shown:
                    shown.add(k)
                    t = r.text
                    hints = sorted(set(re.findall(r"/careers/api/[^\"' ]{3,70}|embedjobs[^\"' ]{0,60}|jobs *= *JSON.parse|id=.jobs.|JobPosting", t)))[:6]
                    print(f"PROBE|{k} first page|{len(t)} chars|json {t[:1] in '[{'}|hints {hints}")
    print("PROBE|small-company systems|" + json.dumps(hit))


if __name__ == "__main__":
    for c in registry.CANDIDATES:
        if c.get("ats") == "link":
            try:
                sitemap(c)
            except Exception as e:
                print(f"PROBE|{c['name']}|FAILED {type(e).__name__} {str(e)[:70]}")
    startups()
