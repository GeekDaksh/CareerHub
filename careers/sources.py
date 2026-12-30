"""Connectors for companies' OWN careers sites (the official source of each vacancy).

Each connector returns jobs in one shape:
  {id, company, title, url, location, posted, desc, kind_hint, official: True, ats}
Only India / India-remote / APAC / worldwide-remote jobs are kept (Daksh applies from India).
Every request has a time and size limit (gigs.sources.get / post_json), and one company failing never
stops the others.

Supported:
  amazon       amazon.jobs search.json (public JSON)
  google       google.com/about/careers results page (data embedded in the page)
  eightfold    Eightfold "PCS" search used by Microsoft's careers site
  workday      {tenant}.wd{n}.myworkdayjobs.com cxs API (NVIDIA, Salesforce, Adobe, Intel, Qualcomm...)
  greenhouse / lever / ashby / smartrecruiters   public job-board APIs
Companies whose sites can't be read politely (robots.txt disallows, or login-only) get an official search
link in the app instead — never scraped.
"""
import html
import json
import re
import time
from careers import robots as ROBOTS
from gigs.sources import MAX_BYTES, MAX_SECONDS, SESSION, get, strip_html, to_epoch

INDIA = re.compile(r"\b(india|bengaluru|bangalore|hyderabad|pune|mumbai|gurugram|gurgaon|noida|delhi|chennai|"
                   r"kolkata|ahmedabad|kochi|jaipur|indore|chandigarh|thiruvananthapuram|coimbatore|ind)\b", re.I)
REMOTE_OPEN = re.compile(r"\b(apac|asia|worldwide|anywhere|global)\b", re.I)
QUERIES = ["machine learning", "artificial intelligence", "data scientist", "computer vision", "generative ai",
           "research", "intern", "graduate", "software engineer"]


# ---------------------------------------------------------------- politeness: pacing + retry on "slow down" (429)
# Measured 2026-11-15..18: Workday sites answered 429 "Too Many Requests" to 9–14 of 30 companies per run when we sent
# ~60 requests per company back to back. Now: a minimum gap between requests to the same site family, and on 429 we
# wait (Retry-After, capped) and retry at most twice before giving up on that company for this run.
PACE = {"myworkdayjobs.com": 1.5, "careers.microsoft.com": 1.5, "smartrecruiters.com": 0.5}
PACE_DEFAULT = 0.3
RETRY_STATUSES = (429, 503)
MAX_RETRIES = 2
MAX_WAIT = 30
_last = {}


def _family(url):
    h = re.sub(r"^https?://", "", str(url)).split("/")[0].lower()
    return next((k for k in PACE if h == k or h.endswith("." + k)), h)


def _pace(url):
    fam = _family(url)
    gap = PACE.get(fam, PACE_DEFAULT)
    wait = _last.get(fam, 0) + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[fam] = time.time()


NO_RETRY = {"myworkdayjobs.com"}     # Workday blocks in bursts: retrying only makes it worse → stop, rest, retry next run


def _polite(call, url, *a, **kw):
    tries = 1 if _family(url) in NO_RETRY else MAX_RETRIES + 1
    for attempt in range(tries):
        _pace(url)
        try:
            return call(url, *a, **kw)
        except Exception as e:
            code = getattr(getattr(e, "response", None), "status_code", None)
            if code not in RETRY_STATUSES or attempt == tries - 1:
                raise
            ra = getattr(e.response, "headers", {}).get("Retry-After", "")
            wait = min(MAX_WAIT, int(ra) if str(ra).isdigit() else 5 * (attempt + 1))
            time.sleep(wait)


# ---------------------------------------------------------------- robots.txt gate (checked every run, per site)
# RFC 9309: robots.txt answering 4xx → no rules (allowed); 5xx / unreachable → treat as disallowed.
_robots = {}


def robots_allowed(url):
    """(allowed, reason) for the exact address a connector will use."""
    from urllib.parse import urlparse
    p = urlparse(url)
    key = f"{p.scheme}://{p.netloc}"
    if key not in _robots:
        try:
            _pace(url)
            r = SESSION.get(key + "/robots.txt", timeout=20)
            if r.status_code >= 500:
                _robots[key] = ("down", None)
            elif r.status_code >= 400:
                _robots[key] = ("none", None)
            else:
                _robots[key] = ("rules", r.text)
        except Exception:
            _robots[key] = ("down", None)
    kind, text = _robots[key]
    if kind == "down":
        return False, "robots.txt unreachable — skipped to be safe"
    if kind == "none":
        return True, "no robots.txt rules"
    path = p.path + (f"?{p.query}" if p.query else "")
    ok = ROBOTS.allowed(text, path or "/", SESSION.headers.get("User-Agent", "*"))
    return ok, ("allowed by robots.txt" if ok else f"robots.txt disallows {p.path}")


def cget(url, params=None, as_json=True):
    return _polite(get, url, params=params, as_json=as_json)


def cpost(url, body):
    return _polite(post_json, url, body)


def run_queries(n=3, now=None):
    """Which search words this run uses: 'intern' + 'graduate' always (fresher focus), plus n more that rotate
    every 6 hours, so every word is used within a day without hammering any site."""
    rest = [q for q in QUERIES if q not in ("intern", "graduate")]
    k = int((now or time.time()) // 21600)
    return ["intern", "graduate"] + [rest[(k * n + i) % len(rest)] for i in range(n)]


def in_reach(loc):
    """Location open to someone in India."""
    return bool(INDIA.search(str(loc or "")) or (REMOTE_OPEN.search(str(loc or ""))
                                                 and re.search(r"remote", str(loc or ""), re.I)))


def ok_loc(c, loc):
    """Built-in companies: India / remote-open-to-India, plus offices in the target regions abroad (config.ABROAD_*). Boards found by web search: plain "Remote" is kept
    too (marked unclear later); remote tied to another country is dropped (careers.boards.reach)."""
    from careers.boards import abroad_region, reach
    if c.get("discovered"):
        return reach(loc) is not None
    return in_reach(loc) or abroad_region(loc) is not None


def post_json(url, body, headers=None, timeout=30):
    """POST with the same whole-request time and size limits as get()."""
    start = time.time()
    h = {"Content-Type": "application/json", "Accept": "application/json", "Accept-Language": "en-US"}
    h.update(headers or {})
    with SESSION.post(url, data=json.dumps(body), headers=h, timeout=timeout, stream=True) as r:
        r.raise_for_status()
        buf = bytearray()
        r.raw.decode_content = True
        while True:
            chunk = r.raw.read1(65536) if hasattr(r.raw, "read1") else r.raw.read(65536)
            if not chunk:
                break
            buf += chunk
            if len(buf) > MAX_BYTES or time.time() - start > MAX_SECONDS:
                raise RuntimeError("response too big or too slow")
    return json.loads(bytes(buf).decode("utf-8", "replace"))


def clean_title(t):
    """'Manager I, ML Data Ops , Manager I, ML Data Ops' → once (some sites repeat the title)."""
    parts = [x.strip() for x in str(t or "").split(",")]
    out = []
    for x in parts:
        if x and x.lower() not in [o.lower() for o in out]:
            out.append(x)
    return ", ".join(out)


def _job(company, jid, title, url, loc, posted, desc="", kind="", ats="", extra=None):
    j = {"id": f"off:{company.lower().replace(' ', '')}:{jid}", "company": company, "title": clean_title(strip_html(title, 200)),
         "url": url, "location": strip_html(loc, 200), "posted": to_epoch(posted), "desc": strip_html(desc, 6000),
         "kind_hint": kind, "official": True, "ats": ats}
    j.update(extra or {})
    return j


# ---------------------------------------------------------------- Amazon
AMAZON_ABROAD_QUERIES = ["graduate", "intern", "machine learning"]
AMAZON_CC = {"IRL": "Ireland", "LUX": "Luxembourg", "DEU": "Germany", "GBR": "United Kingdom", "NLD": "Netherlands",
             "JPN": "Japan", "SGP": "Singapore", "AUS": "Australia", "ARE": "UAE"}


def amazon(c, pages=25):
    import config as CFG
    out = {}
    if CFG.ABROAD_ON:                          # new-grad / intern / ML roles in the target countries abroad (1 page each)
        for cc in CFG.AMAZON_ABROAD:
            for q in AMAZON_ABROAD_QUERIES:
                d = cget("https://www.amazon.jobs/en/search.json", params={
                    "base_query": q, "country": cc, "result_limit": 50, "offset": 0, "sort": "recent"})
                for x in d.get("jobs") or []:
                    if str(x.get("country_code", "")).upper() != cc:
                        continue
                    desc = " ".join(filter(None, [x.get("description"), "Basic qualifications: " + str(x.get("basic_qualifications") or ""),
                                                  "Preferred qualifications: " + str(x.get("preferred_qualifications") or "")]))
                    kind = "internship" if x.get("is_intern") else ("graduate" if x.get("university_job") else "")
                    loc = x.get("normalized_location") or x.get("location") or ""
                    if AMAZON_CC.get(cc, "") and AMAZON_CC[cc].lower() not in loc.lower():
                        loc = f"{loc}, {AMAZON_CC[cc]}".strip(", ")      # so the country is always readable
                    out[x["id"]] = _job(c["name"], x["id"], x.get("title"), "https://www.amazon.jobs" + str(x.get("job_path") or ""),
                                        loc, x.get("posted_date"), desc, kind, "amazon.jobs", {"team": x.get("job_category")})
    # The whole India list, newest first, no search words (Dec 31 2026: with search words we had 163 of the newest 400)
    for p in range(pages):
        d = cget("https://www.amazon.jobs/en/search.json", params={
            "loc_query": "India", "country": "IND", "result_limit": 100, "offset": p * 100, "sort": "recent"})
        jobs = d.get("jobs") or []
        for x in jobs:
            if str(x.get("country_code", "")).upper() not in ("IND", "IN") and not in_reach(x.get("location")):
                continue
            desc = " ".join(filter(None, [x.get("description"), "Basic qualifications: " + str(x.get("basic_qualifications") or ""),
                                          "Preferred qualifications: " + str(x.get("preferred_qualifications") or "")]))
            kind = "internship" if x.get("is_intern") else ("graduate" if x.get("university_job") else "")
            out[x["id"]] = _job(c["name"], x["id"], x.get("title"), "https://www.amazon.jobs" + str(x.get("job_path") or ""),
                                x.get("normalized_location") or x.get("location"), x.get("posted_date"), desc, kind,
                                "amazon.jobs", {"team": x.get("job_category")})
        if len(jobs) < 100:
            break
    return list(out.values())


# ---------------------------------------------------------------- Eightfold (Microsoft)
def eightfold(c, queries=None, details=12):
    out = {}
    base, domain = c["base"], c["domain"]
    step = 10
    for q, start in [("", n * step) for n in range(15)] + [(q, 0) for q in queries or ["intern", "graduate", "machine learning", "research"]]:
        d = cget(f"{base}/api/pcsx/search", params={"domain": domain, "query": q, "location": "India", "start": start,
                                                   "sort_by": "timestamp"})
        jobs = (d.get("data") or {}).get("positions") or d.get("positions") or []
        for x in jobs:
            locs = "; ".join(x.get("locations") or [x.get("location") or ""])
            if not in_reach(locs):
                continue
            url = x.get("positionUrl") or x.get("canonicalPositionUrl") or f"{base}/careers/job/{x.get('id')}"
            if url.startswith("/"):
                url = base + url
            out[x.get("id")] = _job(c["name"], x.get("id"), x.get("name") or x.get("title"), url, locs,
                                    x.get("postedTs") or x.get("t_create"), x.get("job_description") or "", "", "eightfold")
    fetched = 0                      # the list has no descriptions: fetch them (allowed path /api/pcsx), new jobs only
    for jid, j in out.items():
        if fetched >= details or j["desc"] or j["id"] in c.get("_known", ()):
            continue
        fetched += 1
        try:
            dd = cget(f"{base}/api/pcsx/position_details", params={"position_id": jid, "domain": domain, "hl": "en"})
            d2 = dd.get("data") or dd
            text = d2.get("jobDescription") or d2.get("job_description") or d2.get("description") or ""
            if text:
                j["desc"] = strip_html(text, 6000)
        except Exception:
            pass
    return list(out.values())


# ---------------------------------------------------------------- Workday
FACETS = {}          # {company: the site's own "India" filter}; saved between runs by careers.run


def india_facet(facets, depth=0):
    """The site's own location filter for India, e.g. {"locationCountry": ["…"]}, or None."""
    for f in facets or []:
        for v in f.get("values") or []:
            if isinstance(v, dict) and str(v.get("descriptor", "")).strip().lower() == "india" and v.get("id") and f.get("facetParameter"):
                return {f["facetParameter"]: [v["id"]]}
        for v in f.get("values") or []:
            if isinstance(v, dict) and v.get("values") and depth < 3:
                r = india_facet([v], depth + 1)
                if r:
                    return r
    return None


def workday(c, queries=None, details=12, pages=3):
    """The newest India jobs through the site's own India filter (Dec 31 2026: before, 3 guessed search words a run)."""
    tenant, wd, site = c["tenant"], c["wd"], c["site"]
    host = f"https://{tenant}.{wd}.myworkdayjobs.com"
    api = f"{host}/wday/cxs/{tenant}/{site}"
    out = {}
    if c["name"] not in FACETS:
        FACETS[c["name"]] = india_facet(cpost(f"{api}/jobs", {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": ""}).get("facets")) or {}
    f = FACETS[c["name"]]
    if f and not queries:
        plan = [("", n * 20) for n in range(pages)] + [("intern", 0), ("graduate", 0)]
    else:                                              # no India filter on this site: search words + "India"
        plan = [(f"{q} India", o) for q in queries or run_queries(n=1) for o in (0, 20)]
    done = set()
    for q, offset in plan:
        if (q, "end") in done:
            continue
        d = cpost(f"{api}/jobs", {"appliedFacets": f, "limit": 20, "offset": offset, "searchText": q})
        posts = d.get("jobPostings") or []
        for x in posts:
            if not f and not in_reach(x.get("locationsText")) and "Locations" not in str(x.get("locationsText")):
                continue
            path = x.get("externalPath") or ""
            loc = x.get("locationsText") or ""
            out.setdefault(path, {"path": path, "title": x.get("title"), "loc": loc if not f or in_reach(loc) else f"{loc}; India".strip("; ")})
        if len(posts) < 20:
            done.add((q, "end"))
    jobs, fetched = [], 0
    # details (one request each) only for new jobs, ML / fresher-looking titles first, capped per run
    order = sorted(out.values(), key=lambda x: not re.search(r"intern|graduate|early|junior|associate|machine|\bml\b|"
                                                             r"\bai\b|data|vision|research|scientist", str(x["title"]), re.I))
    for x in order:
        desc, loc, posted = "", x["loc"], None
        if fetched < details and x["path"] not in c.get("_known", ()):
            fetched += 1
            try:
                dd = cget(f"{api}{x['path']}").get("jobPostingInfo") or {}
                desc = dd.get("jobDescription") or ""
                loc = "; ".join(filter(None, [dd.get("location")] + list(dd.get("additionalLocations") or []))) or loc
                posted = dd.get("startDate")
            except Exception:
                pass
        if not in_reach(loc):
            continue
        jobs.append(_job(c["name"], x["path"].rsplit("_", 1)[-1] or x["path"], x["title"], f"{host}/{site}{x['path']}",
                         loc, posted, desc, "", "workday", {"src_key": x["path"]}))
    return jobs


# ---------------------------------------------------------------- public job-board APIs
def greenhouse(c):
    d = cget(f"https://boards-api.greenhouse.io/v1/boards/{c['slug']}/jobs", params={"content": "true"})
    return [_job(c["name"], j["id"], j.get("title"), j.get("absolute_url"), (j.get("location") or {}).get("name"),
                 j.get("updated_at"), html.unescape(j.get("content") or ""),
                 "", "greenhouse")
            for j in d.get("jobs") or [] if ok_loc(c, (j.get("location") or {}).get("name"))]


def _lever_loc(j):
    """'Bengaluru' + workplace 'remote' → 'Bengaluru; remote', without repeating 'Remote; remote'."""
    loc, wp = str((j.get("categories") or {}).get("location") or ""), str(j.get("workplaceType") or "")
    return loc if not wp or wp.lower() in loc.lower() or wp == "unspecified" else "; ".join(filter(None, [loc, wp]))


def lever(c):
    d = cget(f"https://api.lever.co/v0/postings/{c['slug']}", params={"mode": "json"})
    return [_job(c["name"], j["id"], j.get("text"), j.get("hostedUrl"), _lever_loc(j),
                 j.get("createdAt"), j.get("descriptionPlain") or "", (j.get("categories") or {}).get("commitment") or "", "lever")
            for j in d or [] if ok_loc(c, _lever_loc(j))]


def ashby(c):
    d = cget(f"https://api.ashbyhq.com/posting-api/job-board/{c['slug']}")
    out = []
    for j in d.get("jobs") or []:
        loc = "; ".join(filter(None, [j.get("location")] + [x.get("location") for x in j.get("secondaryLocations") or []
                                                            if isinstance(x, dict)]))
        if j.get("isRemote") and "remote" not in loc.lower():
            loc = (loc + "; Remote").strip("; ")
        if ok_loc(c, loc):
            out.append(_job(c["name"], j["id"], j.get("title"), j.get("jobUrl"), loc, j.get("publishedAt"),
                            j.get("descriptionPlain") or "", j.get("employmentType") or "", "ashby"))
    return out


SR_TECH = re.compile(r"engineer|developer|scientist|data|machine|\bml\b|\bai\b|intern|graduate|trainee|research|"
                     r"software|vision|analyst|architect", re.I)


def smartrecruiters(c, details=40):
    """List API has no description, so fetch it (one request each) for new technical-looking jobs, capped."""
    api = f"https://api.smartrecruiters.com/v1/companies/{c['slug']}/postings"
    out, offset = [], 0
    while offset < 300:
        d = cget(api, params={"country": "in", "limit": 100, "offset": offset})
        page = d.get("content") or []
        out += page
        if len(page) < 100:
            break
        offset += 100
    jobs, fetched = [], 0
    for j in out:
        loc = j.get("location") or {}
        locs = ", ".join(filter(None, [loc.get("city"), loc.get("region"), loc.get("country")]))
        if not in_reach(locs):
            continue
        desc = ""
        jid = f"off:{c['name'].lower().replace(' ', '')}:{j['id']}"
        if fetched < details and jid not in c.get("_known", ()) and SR_TECH.search(j.get("name") or ""):
            fetched += 1
            try:
                ad = (cget(f"{api}/{j['id']}").get("jobAd") or {}).get("sections") or {}
                desc = " ".join(f"{(v or {}).get('title', '')}: {(v or {}).get('text', '')}" for v in ad.values())
            except Exception:
                pass
        jobs.append(_job(c["name"], j["id"], j.get("name"), f"https://jobs.smartrecruiters.com/{c['slug']}/{j['id']}", locs,
                         j.get("releasedDate"), desc, (j.get("typeOfEmployment") or {}).get("label", ""), "smartrecruiters"))
    return jobs


# ---------------------------------------------------------------- Apple (its search page carries the results as data)
def _apple_items(html_text):
    m = re.search(r"__staticRouterHydrationData\s*=\s*JSON\.parse\((\".*?\")\);", html_text, re.S)
    if not m:
        raise RuntimeError("Apple jobs page layout changed (hydration data not found)")
    found = []

    def walk(x):
        if isinstance(x, dict):
            if "positionId" in x and "postingTitle" in x:
                found.append(x)
            else:
                for v in x.values():
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(json.loads(json.loads(m.group(1))))
    return found


def apple(c, queries=None, pages=2):
    out = {}
    for q, n in [(None, 12)] + [(q, pages) for q in queries or ["intern", "machine learning"]]:     # everything, newest first; then by word
        for page in range(1, n + 1):
            items = _apple_items(cget("https://jobs.apple.com/en-in/search", params={
                "location": "india-INDC", "page": page, "sort": "newest", **({"search": q} if q else {})}, as_json=False))
            for x in items:
                team = str((x.get("team") or {}).get("teamName") or "")
                if "retail" in team.lower():
                    continue                                     # Apple Store roles, not tech
                locs = "; ".join(filter(None, [", ".join(filter(None, [l.get("name") or l.get("city"), l.get("countryName")]))
                                               for l in x.get("locations") or [] if isinstance(l, dict)]))
                if not INDIA.search(locs):
                    locs = (locs + "; India").strip("; ")                    # the search itself is limited to India
                pid = str(x["positionId"])
                url = f"https://jobs.apple.com/en-in/details/{pid}/{x.get('transformedPostingTitle') or ''}".rstrip("/")
                out[pid] = _job(c["name"], pid, x.get("postingTitle"), url, locs, x.get("postDateInGMT"),
                                f"Team: {team}. {x.get('jobSummary') or ''}", "", "apple", {"team": team})
            if len(items) < 20:
                break
    return list(out.values())


# ---------------------------------------------------------------- Oracle Recruiting Cloud (JPMorgan, Oracle, …)
def orc(c, queries=None, details=10):
    host, site = c["host"], c["site"]
    api = f"https://{host}/hcmRestApi/resources/latest"
    out, fetched = {}, 0
    for q in queries or QUERIES:
        q = re.sub(r"[^\w ]", "", q)
        for off in (0, 25, 50):
            d = cget(f"{api}/recruitingCEJobRequisitions", params={
                "onlyData": "true", "expand": "requisitionList.secondaryLocations",
                "finder": f'findReqs;siteNumber={site},limit=25,offset={off},keyword="{q}",sortBy=POSTING_DATES_DESC'})
            reqs = ((d.get("items") or [{}])[0].get("requisitionList")) or []
            for r in reqs:
                locs = "; ".join(filter(None, [r.get("PrimaryLocation")] + [x.get("Name") for x in r.get("secondaryLocations") or []
                                                                             if isinstance(x, dict)]))
                if r.get("PrimaryLocationCountry") != "IN" and not in_reach(locs):
                    continue
                parts = [r.get("ShortDescriptionStr"), r.get("ExternalResponsibilitiesStr"), r.get("ExternalQualificationsStr")]
                desc = " ".join(str(p) for p in parts if p and str(p) != "None")
                jid = f"off:{c['name'].lower().replace(' ', '')}:{r['Id']}"
                if fetched < details and jid not in c.get("_known", ()):
                    fetched += 1
                    try:
                        dd = cget(f"{api}/recruitingCEJobRequisitionDetails", params={
                            "onlyData": "true", "expand": "all", "finder": f'ById;Id="{r["Id"]}",siteNumber={site}'})
                        it = (dd.get("items") or [{}])[0]
                        desc = " ".join(str(it.get(k)) for k in ("ExternalDescriptionStr", "ExternalResponsibilitiesStr",
                                                                   "ExternalQualificationsStr") if it.get(k)) or desc
                    except Exception:
                        pass
                out[r["Id"]] = _job(c["name"], r["Id"], r.get("Title"), f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{r['Id']}",
                                    locs, r.get("PostedDate"), desc, "", "oracle recruiting")
            if len(reqs) < 25:
                break
    return list(out.values())


def workable(c):
    """Small companies' job board (public widget data)."""
    d = cget(f"https://apply.workable.com/api/v1/widget/accounts/{c['slug']}", params={"details": "true"})
    out = []
    for j in d.get("jobs") or []:
        loc = ", ".join(filter(None, [j.get("city"), j.get("state"), j.get("country")]))
        if j.get("telecommuting"):
            loc = (loc + "; Remote").strip("; ")
        if ok_loc(c, loc):
            out.append(_job(c["name"], j.get("shortcode"), j.get("title"), j.get("url") or f"https://apply.workable.com/{c['slug']}/j/{j.get('shortcode')}/",
                            loc, j.get("published_on") or j.get("created_at"), j.get("description") or "", j.get("employment_type") or "", "workable"))
    return out


def _blocked(kind):
    def f(c):
        from careers import blocked
        return getattr(blocked, kind)(c)
    return f


CONNECTORS = {"workable": workable, "sitemap": _blocked("sitemap"), "websearch": _blocked("websearch"),
              "amazon": amazon, "eightfold": eightfold, "workday": workday,
              "greenhouse": greenhouse, "lever": lever, "ashby": ashby, "smartrecruiters": smartrecruiters,
              "apple": apple, "orc": orc}


def search_link(c):
    """Official careers search link for companies we don't collect automatically."""
    return c.get("search_url", "")


def collect(companies, health, now=None, budget_s=420, known=None):
    """Run every company's connector. One failing company never stops the others; the whole step has a budget.
    known = {company: set of job ids/paths already stored} so details are fetched only for new jobs."""
    now, t0, out = now or time.time(), time.time(), []
    for c in companies:
        fn = CONNECTORS.get(c.get("ats"))
        if not fn:
            continue
        c = {**c, "_known": (known or {}).get(c["name"], set())}
        until = (health.get(c["name"]) or {}).get("backoff_until", 0)
        if until > now:
            health[c["name"]] = {**health.get(c["name"], {}), "ok": False, "count": 0, "at": now,
                                 "error": f"resting after being told to slow down (until {time.strftime('%d %b %H:%M', time.gmtime(until))} UTC)"}
            continue
        # web search reads nothing on the company's site; the sitemap reader checks robots.txt for every page it opens
        allowed, why = (True, "") if c["ats"] in ("websearch", "sitemap") else robots_allowed(api_url(c))
        if not allowed:
            health[c["name"]] = {"ok": False, "count": 0, "at": now, "error": why, "robots": False}
            continue
        if time.time() - t0 > budget_s:
            health[c["name"]] = {"ok": False, "count": 0, "at": now, "error": "skipped: time budget used, next run"}
            continue
        s = time.time()
        try:
            got = fn(c)
            for j in got:
                j.update(company_tier=c["tier"], company_rank=c.get("rank", 99))
            out += got
            health[c["name"]] = {"ok": True, "count": len(got), "at": now, "secs": round(time.time() - s, 1), "strikes": 0}
        except Exception as e:
            h = {"ok": False, "count": 0, "at": now, "error": str(e)[:200]}
            if getattr(getattr(e, "response", None), "status_code", None) in RETRY_STATUSES:
                k = min(4, (health.get(c["name"]) or {}).get("strikes", 0) + 1)      # rest 6h, 12h, 24h, 24h
                h.update(strikes=k, backoff_until=now + min(24, 6 * 2 ** (k - 1)) * 3600,
                         error="site said 'too many requests' — resting, will retry later")
            health[c["name"]] = h
    return out


def api_url(c):
    """The exact address each connector reads (used for the robots.txt check)."""
    a = c.get("ats")
    return {"amazon": "https://www.amazon.jobs/en/search.json",
            "eightfold": f"{c.get('base')}/api/pcsx/search",
            "workday": f"https://{c.get('tenant')}.{c.get('wd')}.myworkdayjobs.com/wday/cxs/{c.get('tenant')}/{c.get('site')}/jobs",
            "greenhouse": f"https://boards-api.greenhouse.io/v1/boards/{c.get('slug')}/jobs",
            "lever": f"https://api.lever.co/v0/postings/{c.get('slug')}",
            "ashby": f"https://api.ashbyhq.com/posting-api/job-board/{c.get('slug')}",
            "smartrecruiters": f"https://api.smartrecruiters.com/v1/companies/{c.get('slug')}/postings",
            "workable": f"https://apply.workable.com/api/v1/widget/accounts/{c.get('slug')}",
            "apple": "https://jobs.apple.com/en-in/search",
            "orc": f"https://{c.get('host')}/hcmRestApi/resources/latest/recruitingCEJobRequisitions"}.get(a, "")
