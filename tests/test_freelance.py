"""Automation projects, GitHub issues, ready job answers: rules, bait, broken input, privacy, app routes.   python tests/test_freelance.py"""
import json, os, shutil, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "tests", ".work", "freelance")
shutil.rmtree(WORK, ignore_errors=True)
for d in ("gigs", "careers", "tracker"):
    os.makedirs(os.path.join(WORK, d))
for k in ("APP_PASSWORD", "APP_PASSWORD_ARUJA", "APP_PASSWORD_LUBHANA", "SESSION_SECRET", "RENDER", "HF_TOKEN", "GH_TOKEN"):
    os.environ.pop(k, None)
os.environ.update(DATA_DIR=WORK, RENDER="true", SESSION_SECRET="s" * 40, APP_PASSWORD="testpassword123", APP_PASSWORD_ARUJA="arujapassword123")
sys.path[:0] = [ROOT, os.path.join(ROOT, "app")]
from gigs import issues as I, radar as R, sources as S  # noqa: E402
from careers import pack as P  # noqa: E402
FAILS, now = [], time.time()
iso = lambda d: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - d * 86400))


def chk(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


# ---- forum posts: people who need work done, not people selling themselves
for t, b, want in [("[HIRING] n8n automation developer (remote)", "We pay $30/h", True), ("Freelancer required: AI automation for manufacturing", "small pilot", True),
                   ("Need help connecting my CRM to WhatsApp", "I can pay for this", True), ("Looking for someone to work on a Make scenario", "budget $200", True),
                   ("[For Hire] n8n builder", "I need work", False), ("AI automation and workflow developer", "I build practical AI automations that save time", False),
                   ("n8n Developer - AI, APIs", "I'm looking for freelance n8n work", False), ("Available for projects", "hire me", False)]:
    chk(S.is_request(t, b) is want, f"{'wants work done' if want else 'sells services'}: {t}")
S.time.sleep = lambda s: None
S.robots_ok = lambda site, path: site != "no.example"
topic = lambda i, title, **k: {"id": i, "title": title, "created_at": iso(3), "posts_count": 4, **k}
S.get = lambda url, **k: {"topic_list": {"topics": [topic(1, "Need n8n workflow for invoices"), topic(2, "[For hire] me"), topic(3, "Need old thing", created_at=iso(90)), topic(4, "Need closed thing", closed=True)]}} \
    if "latest.json" in url else {"post_stream": {"posts": [{"cooked": "<p>Need an <b>n8n</b> workflow <script>x</script></p>"}]}}
got = S.forums([("n8n forum", "ok.example", "jobs", 1), ("Other forum", "no.example", "jobs", 1)])
chk([g["id"] for g in got] == ["forum:ok.example:1"] and got[0]["replies"] == 3 and "<" not in got[0]["desc"], "forum: only the recent, open request is kept, as plain text; a site whose robots.txt says no is skipped")
g = lambda s, t="", d="", u="https://b.example/1": {"source": s, "title": t, "desc": d, "url": u}
chk(R.contact(got[0]) == {"kind": "forum", "to": "https://ok.example/t/1"}, "a forum post is answered on the forum")
for t, want in [("Build a WordPress website for my salon", True), ("Landing page designer", True), ("Automate Shopify orders with n8n", False), ("Website scraper in Python", False), ("AI agent developer", False)]:
    chk(R.basic_web(g("x", t)) is want, f"basic website job {want}: {t}")
for t, want in [("Mail jobs@acme.io now", "jobs@acme.io"), ("joe [at] acme [dot] com", "joe@acme.com"), ("we work at acme.com daily", None), ("logo@2x.png", None)]:
    chk(R.find_email(t) == want, f"email in {t!r}: {want}")
chk(R.contact(g("RemoteOK")) is None, "a board that makes you register is still left out")
chk(R.contact(g("HN Who is hiring", d="see https://bit.ly/x")) is None, "a shortened link is not offered")

# ---- GitHub issues
for t, want in [("$150", 150), ("Bounty: 1,200 USD", 1200), ("$2k", 2000), ("costs $3", None), ("version 2.0", None), ("$1,000,000", None)]:
    chk(I.amount(t) == want, f"amount in {t!r}: {want}")
repo = lambda **k: {"stargazers_count": 5000, "created_at": iso(900), "pushed_at": iso(1), "language": "Python", "description": "x", "topics": [], **k}
for k, want in [({}, ""), ({"stargazers_count": 3}, "too few stars"), ({"created_at": iso(20)}, "too new"), ({"pushed_at": iso(200)}, "no recent work"), ({"fork": True}, "archived or a copy")]:
    chk(I.repo_ok(repo(**k), now, True) == want, f"paid project {k or 'healthy'}: {want or 'kept'}")
REPOS = {"good/ai": repo(), "bait/bounty": repo(stargazers_count=1), "big/tool": repo()}
iss = lambda n, r, title, **k: {"id": n, "number": n, "html_url": f"https://github.com/{r}/issues/{n}", "title": title, "body": "Fix the LLM agent " * 30, "comments": 1, "labels": [], "created_at": iso(2), "user": {}, **k}
def fake(path, params=None):
    if path == "search/issues":
        if "bounty" in params["q"].lower() or "algora" in params["q"] or "opire" in params["q"]:
            return {"items": [iss(1, "good/ai", "Fix agent", labels=[{"name": "$200"}]), iss(2, "bait/bounty", "Easy $500 bounty"), iss(3, "big/tool", "Bounty, amount in comment"), iss(4, "good/ai", "No amount"),
                              iss(9, "good/ai", "x", html_url="javascript:alert(1)")]}
        return {"items": [iss(10 + n, "big/tool", f"Good first <b>issue</b> {n}") for n in range(8)]}
    if path.endswith("/3/comments"):
        return [{"body": "I'll do it for $900", "user": {"type": "User"}}, {"body": "A $75 bounty was added", "user": {"type": "Bot"}}]
    if path.endswith("/comments"):
        return [{"body": "$9999 for me", "user": {"type": "User"}}]
    return REPOS["/".join(path.split("/")[1:3])]
rows = I.run(get=fake, now=now, sleep=lambda s: None)
paid = {x["id"]: x["pay_usd"] for x in rows if x["paid"]}
chk(paid == {"gh:1": 200, "gh:3": 75}, f"paid: bait repo, missing amount and a stranger's claimed price are all left out ({paid})")
chk(rows[0]["paid"] and max(sum(y["repo"] == x["repo"] for y in rows) for x in rows) == 3, "paid first; at most 3 from one project")
chk(all(x["url"].startswith("https://github.com/") and "<" not in x["title"] for x in rows), "only real GitHub links, titles as plain text")
def broken(path, params=None): raise RuntimeError("403")
chk(I.run(get=broken, now=now, sleep=lambda s: None) is None and json.load(open(I.PATH))["issues"], "GitHub down: the last good list stays")

# ---- ready job answers
w = lambda n: " ".join(["word"] * n)
good = {"cover": w(100), "why": w(45), "project": w(60)}
chk(P.problems(good, "facts 2027") == [], "a plain draft passes the fact check")
chk(P.problems({**good, "why": w(44) + " 97%"}, "facts 2027"), "an invented number is refused")
chk(P.problems({**good, "cover": w(95) + " with 3 years of experience"}, "3 years"), "invented years of experience are refused")
chk(P.problems({**good, "project": w(60) + " STM32"}, "x") and P.problems({**good, "cover": "short"}, "x") and P.problems(None, "x"), "left-out items, short and empty drafts are refused")
chk(not any(b in json.dumps(P.facts()).lower() for b in P.NOT_IN_PACKS), "the AI never sees the items he leaves out of applications")
chk("resume" not in P.PROMPT.lower(), "resume text is not part of the AI prompt")

# ---- the app
job = {"id": "off:x:1", "company": "Amazon", "company_tier": "FAANG+", "company_rank": 1, "title": "ML Engineer", "url": "https://www.amazon.jobs/1", "location": "Bengaluru",
       "posted": now, "last_seen": now, "desc": "Python", "family": "ML Engineer / Applied Scientist", "fresher_fit": "fits", "level": "New grad / entry", "is_ml": True,
       "specialties": [], "skills": [], "legit": {"pct": 99, "band": "Very high", "checks": []}, "visible": True, "employment": "Full-time", "work_mode": "Not stated"}
json.dump({"updated": now, "jobs": [job], "companies": [], "links": [], "health": {}}, open(os.path.join(WORK, "careers", "app.json"), "w"))
json.dump({"off:x:1": {**good, "at": now}}, open(os.path.join(WORK, "careers", "packs.json"), "w"))
from fastapi.testclient import TestClient  # noqa: E402
import server  # noqa: E402
H = {"X-Career-Hub": "1"}
def sign_in(u, pw):
    cl = TestClient(server.app, base_url="https://testserver", follow_redirects=False)
    cl.post("/login", data={"password": pw, "profile": u, "user": u}, headers={"origin": "https://testserver"})
    return cl
own, gst = sign_in("daksh", "testpassword123"), sign_in("aruja", "arujapassword123")
d, gd = own.get("/api/data").json(), gst.get("/api/data").json()
chk(len(d["issues"]) == len(rows) and "issues" not in gd and gd["careers"]["rows"][0]["pack"] is False, "issues and ready answers only reach Daksh's profile")
chk(own.get("/api/job", params={"id": "off:x:1"}).json()["pack"] and not gst.get("/api/job", params={"id": "off:x:1"}).json()["pack"], "ready answers are only on Daksh's job page")
chk(own.post("/api/track", json={"key": "issue:1", "status": "working", "meta": {"title": "x"}}, headers=H).status_code == 200, "an issue can be marked as being worked on")
chk(gst.post("/api/track", json={"key": "issue:1", "status": "working"}, headers=H).status_code == 400 and own.post("/api/track", json={"key": "issue:1", "status": "x"}, headers=H).status_code == 400, "other profiles and unknown steps are refused")
# ---- "not for me" follows the job, is saved when the site stops, and stays out of the email
chk(own.post("/api/react", json={"id": "off:x:1", "r": "dislike", "reason": None}, headers=H).status_code == 200, "a job can be rejected")
chk(own.get("/api/data?fresh=1").json()["careers"]["gone"] == ["amazon|ml engineer"] and gst.get("/api/data?fresh=1").json()["careers"]["gone"] == [], "rejected by title and company, for that profile only")
server.flush_on_exit()
chk(json.load(open(os.path.join(WORK, "careerprefs", "reactions.json")))["reactions"]["off:x:1"]["r"] == "dislike", "a click made just before the site stops is saved")
from notify import digest as DG  # noqa: E402
chk(DG.build({})["ready"] == [], "a rejected job is not in the morning email")
own.post("/api/react", json={"id": "off:x:1", "r": "none"}, headers=H); server.flush_on_exit()
chk([j["id"] for j in DG.build({})["ready"]] == ["off:x:1"] and own.get("/api/data?fresh=1").json()["careers"]["gone"] == [], "undo brings it back everywhere")
print(f"\n{len(FAILS)} failed" if FAILS else "\nall freelance checks passed")
sys.exit(1 if FAILS else 0)
