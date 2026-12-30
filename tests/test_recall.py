"""Not missing jobs: full lists, companies that block bots, startups' boards and ranking.   python tests/test_recall.py"""
import json, os, shutil, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "tests", ".work", "recall")
shutil.rmtree(WORK, ignore_errors=True)
for d in ("careers", "jobs", "roles"):
    os.makedirs(os.path.join(WORK, d))
os.environ["DATA_DIR"] = WORK
sys.path[:0] = [ROOT]
import config as C  # noqa: E402
from careers import blocked as B, legit, registry as REG, sources as S, startups as T  # noqa: E402
FAILS, now = [], time.time()


def chk(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


S._pace = lambda url: None
S.robots_allowed = lambda u: ("private" not in u, "")
# ---- Amazon: every page, no search words
C.ABROAD_ON, seen = False, []
def amz(url, params=None, as_json=True):
    seen.append(params)
    n = 100 if params["offset"] < 200 else 30
    return {"jobs": [{"id": params["offset"] + i, "title": "SDE", "country_code": "IND", "location": "Bengaluru, India"} for i in range(n)]}
S.cget = amz
got = S.amazon({"name": "Amazon"})
chk(len(got) == 230 and all("base_query" not in p for p in seen), f"Amazon: the whole India list is read, not a word search ({len(got)})")
# ---- Workday: the site's own India filter, remembered
posts = lambda n, o=0: [{"title": f"Engineer {o + i}", "externalPath": f"/job/x_R{o + i}", "locationsText": "3 Locations"} for i in range(n)]
calls = []
def wd(url, body):
    calls.append(body)
    if not body["appliedFacets"]:
        return {"facets": [{"facetParameter": "locationMainGroup", "values": [{"facetParameter": "locationCountry", "values": [{"descriptor": "India", "id": "IN1"}]}]}], "jobPostings": []}
    return {"jobPostings": posts(20, body["offset"]) if not body["searchText"] and body["offset"] < 40 else posts(3, 500)}
S.cpost, S.cget = wd, lambda *a, **k: {"jobPostingInfo": {"jobDescription": "Python", "location": "Pune, India"}}
w = {"name": "T", "tenant": "t", "wd": "wd1", "site": "s"}
got = S.workday(w)
chk(len(got) == 43 and all(b["appliedFacets"] == {"locationCountry": ["IN1"]} for b in calls[1:]), f"Workday: newest jobs through the site's India filter ({len(got)})")
n = len(calls); S.workday(w)
chk(len(calls) - n == n - 1, "Workday: the filter is looked up once, then remembered")
chk(all("India" in j["location"] for j in got), "Workday: '3 Locations' is understood as India when the filter says so")
S.FACETS["U"], calls[:] = {}, []
S.workday({**w, "name": "U"}, queries=["intern"])
chk(calls[0]["searchText"] == "intern India", "Workday: no India filter on the site → search words as before")

# ---- companies that publish a list of their job pages
ld = lambda t, city, c="IN": '<script type="application/ld+json">' + json.dumps({"@type": "JobPosting", "title": t, "description": "Python and ML", "datePosted": "2026-12-20",
                                                                      "jobLocation": {"address": {"addressLocality": city, "addressCountry": c}}}) + "</script>"
day = lambda d: time.strftime("%Y-%m-%d", time.gmtime(now - d * 86400))
u = lambda s: f"<url><loc>https://jobs.acme.com/{s}</loc><lastmod>{day(2)}</lastmod></url>"
PAGES = {"https://jobs.acme.com/robots.txt": "Sitemap: https://jobs.acme.com/index.xml", "https://jobs.acme.com/index.xml": "<sitemapindex><sitemap><loc>https://jobs.acme.com/jobs.xml</loc></sitemap></sitemapindex>",
         "https://jobs.acme.com/jobs.xml": u("job/ML-Engineer/1001") + u("job/Graduate-Engineer/1002") + u("job/Senior-Director-Sales/1003") + u("private/job/Intern/1004") + u("about/team") +
         f"<url><loc>https://jobs.acme.com/job/Old-Intern/1005</loc><lastmod>{day(200)}</lastmod></url>" + u("job/Known-Role-Engineer/1006"),
         "https://jobs.acme.com/job/ML-Engineer/1001": ld("ML Engineer", "Pune"), "https://jobs.acme.com/job/Graduate-Engineer/1002": ld("Graduate Engineer", "Austin", "US")}
opened = []
def web(url):
    opened.append(url)
    return PAGES[url]
co = {"name": "Acme", "ats": "sitemap", "tier": "Big tech", "search_url": "https://jobs.acme.com/"}
B.OLD["Acme"] = {"off:acme:1006": {"id": "off:acme:1006", "company": "Acme", "title": "Known", "url": "x", "location": "Pune", "desc": "kept text"}}
got = B.sitemap(co, get=web, now=now)
chk(sorted(j["title"] for j in got) == ["Known", "ML Engineer"], f"job list: India jobs read, abroad left out, known one confirmed ({[j['title'] for j in got]})")
chk(not any(x in " ".join(opened) for x in ("1003", "private", "1005", "1006")), "job list: senior, old, already known and forbidden pages are never opened")
n = len(opened); B.sitemap(co, get=web, now=now)
chk("https://jobs.acme.com/job/Graduate-Engineer/1002" not in opened[n:], "a page that wasn't in India isn't opened again")
g = next(c for c in REG.CANDIDATES if c["name"] == "Google")
res = [{"title": "Software Engineer, Early Career - Google Careers", "url": "https://www.google.com/about/careers/applications/jobs/results/123-software", "snippet": "Bengaluru, Karnataka, India. Minimum qualifications"},
       {"title": "Senior Staff Engineer", "url": "https://www.google.com/about/careers/applications/jobs/results/124-x", "snippet": "Pune, India"},
       {"title": "ML Engineer", "url": "https://www.google.com/about/careers/applications/jobs/results/125-x", "snippet": "Zurich"},
       {"title": "ML Intern India", "url": "https://evil.example/about/careers/applications/jobs/results/126", "snippet": "India"}]
got = B.websearch(g, search=lambda q: res)
chk([j["title"] for j in got] == ["Software Engineer, Early Career"] and got[0]["location"].startswith("Bengaluru"), f"Google: web search results only; senior, abroad and look-alike sites dropped ({[j['title'] for j in got]})")
L = legit.official({**got[0], "last_seen": now}, g, now, now)
chk(L["pct"] >= 80 and "web search" in L["checks"][0]["label"], f"…and the app says it came from a web search ({L['pct']}%)")
v = next(c for c in REG.CANDIDATES if c["name"] == "Visa")
chk(B.websearch(v, search=lambda q: [{"title": "Data Engineer Intern", "url": "https://jobs.smartrecruiters.com/OtherCo/744000123", "snippet": "India"}]) == [], "shared job sites: another company's post is not taken for Visa's")
try:
    B.websearch(g, search=lambda q: []); chk(False, "x")
except RuntimeError:
    chk(True, "no answer from the search is reported as a failure, not as 'no jobs'")
chk(not [c["name"] for c in REG.CANDIDATES if c["ats"] == "link"], "no company is 'link only' any more")

# ---- startups
yc = [{"name": "Visionly", "slug": "visionly", "website": "https://visionly.ai", "all_locations": "Bengaluru, India", "regions": ["India"], "status": "Active", "isHiring": True, "team_size": 12, "one_liner": "Computer vision for factories", "tags": ["AI"], "batch": "W25", "url": "https://yc/v"},
      {"name": "Remotely", "slug": "remotely", "website": "https://remotely.ai", "all_locations": "San Francisco", "regions": ["Remote"], "status": "Active", "isHiring": True, "team_size": 30, "one_liner": "LLM agents", "tags": []},
      {"name": "Huge", "slug": "huge", "website": "https://huge.com", "all_locations": "Pune, India", "regions": ["India"], "status": "Active", "isHiring": True, "team_size": 4000, "one_liner": "AI"},
      {"name": "Bakery", "slug": "bakery", "website": "https://b.com", "all_locations": "Paris", "regions": ["Remote"], "status": "Active", "isHiring": True, "team_size": 5, "one_liner": "Bread"},
      {"name": "Even", "slug": "even", "website": "https://even.in", "all_locations": "Mumbai, India", "regions": ["India"], "status": "Active", "isHiring": False, "team_size": 40, "one_liner": "Health plans with AI"}]
p = T.pool(yc)
chk("visionly" in p and "remotely" in p and "huge" not in p and "bakery" not in p, "startups: India + remote in your field; huge companies and unrelated ones left out")
T.CA.C[:] = []
def board(url, params=None, as_json=True):
    if url.endswith("job-board/visionly"):
        return {"jobs": [{"title": "ML Intern", "descriptionPlain": "Visionly builds cameras"}]}
    if url.endswith("job-board/even"):
        return {"jobs": [{"title": "Barista", "descriptionPlain": "We even pay for lunch"}]}
    raise RuntimeError("404")
k = T.find(now=now, get=board, yc=yc)
store = json.load(open(os.path.join(WORK, "careers", "boards.json")))["boards"]
chk(k["visionly"]["ats"] == "ashby" and "ashby:visionly" in store and store["ashby:visionly"]["name"] == "Visionly", "a startup's job board is found and handed to the collector")
chk(not k["even"].get("ats"), "a board with the same short name but another company is refused")
job = {"id": "off:visionly:1", "company": "Visionly", "company_tier": "Startup", "title": "Machine Learning Intern", "location": "Bengaluru, India", "reach": "india", "family": "ML Engineer / Applied Scientist",
       "fresher_fit": "fits", "skills": [], "posted": now, "desc": "Python", "eligible": {"ok": True}}
json.dump({"jobs": [job]}, open(os.path.join(WORK, "careers", "app.json"), "w"))
r = T.rank(now=now, yc=yc)
chk(r[0]["id"] == "visionly" and r[0]["group"] == "hiring" and r[0]["roles"][0]["k"] == "job:off:visionly:1" and r[0]["score"] >= 70, f"a small Indian AI startup with an open ML internship ranks first ({r[0]['score']})")
chk(all(x["group"] == "write" for x in r[1:]) and "huge" not in [x["id"] for x in r], "companies with no fitting role go under 'worth writing to'")
chk(sum(T.score(p["visionly"], [{"fit": 90, "level": "fits", "reach": "india"}], [{"email_grade": "A"}])[1].values()) <= 100 and T.size_part(4000) == 0 and T.size_part(30) > T.size_part(400), "score parts add up; smaller teams score higher")

# ---- Google's own alert emails
from roles import radar as RR  # noqa: E402
RR.llm.ask_json = lambda *a, **k: [{"title": "Student Researcher 2027", "company": "x", "location": "Bengaluru", "link": None}, {"title": "Invented Job", "link": None}]
j = RR.parse_alert("Google Careers", "<p>New jobs for you: Student Researcher 2027, Bengaluru</p><a href='https://c.gle/abc'>View</a>", None)
chk(len(j) == 1 and j[0]["company"] == "Google" and "q=Student+Researcher+2027" in j[0]["url"], "Google alert email: job read from the text, a made-up one refused, link opens Google's own search")
chk(RR.parse_alert("LinkedIn", "<p>Student Researcher 2027</p>", None) == [], "other alert emails still need a real job link")
print(f"\n{len(FAILS)} failed" if FAILS else "\nall recall checks passed")
sys.exit(1 if FAILS else 0)
