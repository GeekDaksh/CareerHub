"""Companies whose job SEARCH we may not read (Google, Goldman Sachs, Flipkart, Wipro …). Until Dec 2026 these ~67
companies were only a link, so none of their jobs ever showed. Two permitted ways in:

  sitemap    the site publishes a list of its job pages for bots, and robots.txt allows the pages → read the newest ones
  websearch  nothing on their site is read at all: a search engine is asked for job pages on that site, and only the
             title, snippet and link it returns are used. The post itself opens in your browser when you click.
"""
import gzip
import html as H
import json
import re
import time
from urllib.parse import unquote, urlparse

from careers import geo
from careers import sources as S
from gigs.sources import SESSION, strip_html, to_epoch

OLD = {}          # {company: {id: stored job}} set by careers.run: a known page is confirmed from the list, not re-read
SEEN = {}         # {url: time} pages already read that aren't in India / not a job (saved between runs)
SEARCHER = [None]
WEB_PER_RUN = [0]
WEB_MAX = 14      # companies asked through web search per run (2 searches each); Google is asked every run

TECH = re.compile(r"intern|graduate|trainee|junior|associate|early|apprentice|fresher|campus|machine|learning|\bai\b|\bml\b|genai|data|vision|research|"
                  r"scientist|software|engineer|developer|\bsde\b|python|analyst|robot", re.I)
EARLY = re.compile(r"intern\b|internship|graduate|trainee|junior|early|apprentice|fresher|campus|new grad|entry|university|student|"
                   r"machine learning|\bai\b|\bml\b|data scien|vision|genai", re.I)
SENIOR = re.compile(r"\b(senior|sr|staff|principal|lead|manager|director|head|vp|vice president|architect|iii|iv|chief|partner|l[4-9]|b[3-9])\b", re.I)
JOB_URL = re.compile(r"/(?:jobs?|careers?|details|positions?|requisitions?|roles?|[A-Z]\w+Group|Visa|Freshworks\w*)/[^?#]*\d{3,}", re.I)


def _text(url):
    S._pace(url)
    r = SESSION.get(url, timeout=40)
    r.raise_for_status()
    b = r.content
    if len(b) > 40_000_000:
        raise RuntimeError("list over 40 MB")
    return (gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode("utf-8", "ignore")


def entries(xml):
    """[(url, last changed)] from a sitemap."""
    out = []
    for blk in re.findall(r"<(?:url|sitemap)>(.*?)</(?:url|sitemap)>", xml, re.S):
        m = re.search(r"<loc>\s*(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?\s*</loc>", blk, re.S)
        d = re.search(r"<lastmod>\s*(.*?)\s*</lastmod>", blk)
        if m:
            out.append((H.unescape(m.group(1)), to_epoch(d.group(1)) if d else None))
    return out


def job_pages(c, get=None, max_files=14):
    get = get or _text
    host = "https://" + urlparse(c["search_url"]).netloc
    todo = list(c.get("sitemaps") or [])
    if not todo:
        todo = [m.strip() for m in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", get(host + "/robots.txt"))] or [host + "/sitemap.xml"]
    out, n, errs = {}, 0, []
    while todo and n < max_files:
        u = todo.pop(0)
        if not S.robots_allowed(u)[0]:
            continue
        n += 1
        try:
            xml = get(u)
        except Exception as e:
            errs.append(str(e)[:60])
            continue
        es = entries(xml)
        if "<sitemapindex" in xml[:4000]:
            subs = [e[0] for e in es]
            todo = sorted(subs, key=lambda z: not re.search("job|career|posting", z, re.I))[:max_files] + todo
        else:
            out.update({e[0]: e[1] for e in es if JOB_URL.search(e[0])})
    if not out:
        raise RuntimeError("no job pages in the site's list" + (f" ({errs[0]})" if errs else ""))
    return out


def page_job(html):
    """(title, location, date, text) from a job page: its JobPosting data when present, else title and text."""
    for blk in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", html, re.S):
        try:
            d = json.loads(blk.strip())
        except ValueError:
            continue
        for x in (d if isinstance(d, list) else d.get("@graph", [d]) if isinstance(d, dict) else []):
            if isinstance(x, dict) and x.get("@type") == "JobPosting":
                ls = x.get("jobLocation") or []
                locs = []
                for l in ls if isinstance(ls, list) else [ls]:
                    a = (l or {}).get("address") if isinstance(l, dict) else l
                    if isinstance(a, dict):
                        ct = a.get("addressCountry")
                        locs.append(", ".join(str(v) for v in (a.get("addressLocality"), a.get("addressRegion"), ct.get("name") if isinstance(ct, dict) else ct) if v))
                    elif a:
                        locs.append(str(a))
                return strip_html(x.get("title"), 200), "; ".join(locs), x.get("datePosted"), strip_html(x.get("description"), 6000)
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S) or re.search(r"<title>(.*?)</title>", html, re.S)
    body = re.sub(r"<(script|style|nav|footer|header)\b.*?</\1>", " ", html, flags=re.S | re.I)
    return strip_html(m.group(1), 200) if m else "", "", None, strip_html(body, 6000)


def _jid(url):
    ids = re.findall(r"[A-Za-z]{0,4}-?\d{3,}", urlparse(url).path)
    return ids[-1] if ids else re.sub(r"\W+", "-", urlparse(url).path)[-60:]


def sitemap(c, get=None, now=None, details=25):
    get, now = get or _text, now or time.time()
    old = OLD.get(c["name"], {})
    pages, out, todo = job_pages(c, get), [], []
    for u, mod in pages.items():
        k = f"off:{c['name'].lower().replace(' ', '')}:{_jid(u)}"
        if k in old:
            out.append({**old[k], "url": u})                 # still in the site's own list → still open
            continue
        words = re.sub(r"[-_/+]+", " ", unquote(urlparse(u).path))
        if u in SEEN or (mod and now - mod > 45 * 86400) or SENIOR.search(words):
            continue
        if re.search(r"[a-z]{4,}[- ][a-z]{3,}", words, re.I) and not TECH.search(words) and re.search(r"\d", words) and len(words.split()) > 4:
            continue
        todo.append((not EARLY.search(words), not S.INDIA.search(words), -(mod or 0), u))
    read = 0
    for *_, u in sorted(todo):
        if read >= details:
            break
        if not S.robots_allowed(u)[0]:
            SEEN[u] = now
            continue
        read += 1
        try:
            title, loc, posted, text = page_job(get(u))
        except Exception:
            continue
        if not loc:
            m = S.INDIA.search(unquote(u).replace("-", " ")) or S.INDIA.search(text[:2500])
            loc = f"{m.group(0).title()}, India" if m and m.group(0).lower() not in ("india", "ind") else "India" if m else ""
        loc = re.sub(r"\bIN\b", "India", loc)
        if not title or not S.in_reach(loc):
            SEEN[u] = now
            continue
        out.append(S._job(c["name"], _jid(u), title, u, loc, posted or pages[u], text, "", "sitemap"))
    return out


# ---------------------------------------------------------------- web search only
def site_of(c):
    if c.get("q_site"):
        return c["q_site"]
    p = urlparse(c["search_url"])
    return re.sub(r"^www\.", "", p.netloc)


def web_queries(c):
    """Plain words, not "site:host/path": measured 31 Dec, the free search returned nothing for site: with a path but
    found real job pages for plain wording. Results from any other site are dropped afterwards."""
    s, n = site_of(c), re.sub(r"\s*\(.*?\)", "", c["name"])
    return c.get("queries") or [f"{n} careers intern OR graduate engineer India job apply {s.split('/')[0]}", f"site:{s.split('/')[0]} {n} software OR machine learning engineer India job"]


def websearch(c, search=None):
    if search is None:
        if SEARCHER[0] is None:
            return []
        if WEB_PER_RUN[0] >= WEB_MAX and not c.get("every_run"):
            raise RuntimeError("skipped: time budget used, next run")
        WEB_PER_RUN[0] += 1
        search = SEARCHER[0].search
    base, out, answered = re.sub(r"^www\.", "", site_of(c).split("/")[0]), {}, False
    for q in web_queries(c):
        res = search(q)
        answered = answered or bool(res)
        for r in res or []:
            u = str(r.get("url") or "").split("#")[0]
            h = re.sub(r"^www\.", "", urlparse(u).netloc)
            if not u.startswith("https://") or not (h == base or h.endswith("." + base)):
                continue
            if "/" in site_of(c) and site_of(c).split("/", 1)[1].lower() not in u.lower():
                continue                                  # another company on the same shared job site
            if c.get("url_rx") and not re.search(c["url_rx"], u) or not c.get("url_rx") and not JOB_URL.search(u):
                continue                                  # a careers article or list page, not one job
            title = re.split(r"\s+[-|–—:]\s+(?=[^-|–—]*(?:career|job|google|%s)\b)" % re.escape(c["name"].split()[0].lower()), str(r.get("title") or ""), flags=re.I)[0].strip(" .…")
            snip = str(r.get("snippet") or "")
            m = [x.group(0) for x in S.INDIA.finditer(f"{r.get('title')} {snip} {unquote(u)}")]
            city = next((x.title() for x in m if x.lower() not in ("india", "ind")), None)
            if len(title) < 5 or SENIOR.search(title) or not TECH.search(title) or not (m or c.get("every_run") or c["tier"] in ("India major", "Indian IT services", "Startup")):
                continue
            if not m and geo.regions(f"{r.get('title')} {snip} {unquote(u)}"):
                continue                                  # names a place, and it isn't India
            out[u] = S._job(c["name"], _jid(u), title, u, f"{city}, India" if city else "India" if m or not c.get("every_run") else "Place not shown, check the post", None, snip, "", "websearch")
    if not answered:
        raise RuntimeError("the web search gave no answer")
    return list(out.values())
