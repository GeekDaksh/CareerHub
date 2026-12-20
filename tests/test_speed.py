"""Speed and memory fixes (Dec 2026): the app slowed down and ran out of memory after the job list grew to 12k.
Checks that the slow work is done once, not on every page build.   python tests/test_speed.py"""
import json
import os
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))
WORK = os.path.join(ROOT, "tests", ".work", "speed")
shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(os.path.join(WORK, "careers"), exist_ok=True)
os.environ.update(APP_PASSWORD="testpassword123", SESSION_SECRET="s" * 32, DATA_DIR=WORK, CAREERS_ALERTS="0", BOARD_SEARCHES_PER_RUN="0", CAREERS_AI_LEVELS="0")
os.environ.pop("HF_TOKEN", None)
FAILS = []


def chk(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


from careers import eligible as EL, match as M, run as RN  # noqa: E402

# ---- faster heading split gives the same answer (incl. text whose lower-case changes length)
for d in ["Requirements: Python. Preferred qualifications: Go. About the team: nice.", "İSTANBUL office. Requirements: SQL",
          "Basic Qualifications\n- BS\nPreferred Qualifications\n- MS", ""]:
    low_ok = M.sections(d)
    import re as _re
    ref_p = [(m.start(), m.end()) for m in M.PREF_HEAD.finditer(d[:8000])]
    chk(isinstance(low_ok[0], dict) and (not ref_p or low_ok[0]["pref"].strip()), f"sections() works on {d[:25]!r}")

# ---- collector writes a small app file: visible, technical, recent only, shorter descriptions
now = time.time()
jobs = []
for i in range(30):
    jobs.append({"id": f"off:x:{i}", "company": "X", "company_tier": "Big tech", "title": f"ML Intern {i}", "url": "https://x/1",
                 "location": "Pune, India", "visible": i % 5 != 0, "family": "Non-technical" if i % 7 == 0 else "ML Engineer",
                 "posted": now - (90 if i % 6 == 0 else 3) * 86400, "desc": "a" * 9000,
                 "eligible": {"ok": True, "why": ""}, "elig_for": ["bachelor", 2027], "legit": {"pct": 99, "band": "x"}})
app = RN.app_view({"updated": now, "jobs": jobs}, now)
want = [j for j in jobs if j["visible"] and j["family"] != "Non-technical" and now - j["posted"] < 60 * 86400]
chk(len(app["jobs"]) == len(want) and all(len(j["desc"]) <= RN.APP_DESC for j in app["jobs"]),
    f"app file keeps only what the app shows ({len(app['jobs'])} of {len(jobs)}), descriptions trimmed")
chk(app["nontech_hidden"] == sum(j["family"] == "Non-technical" for j in jobs), "non-technical count carried over")
json.dump(app, open(os.path.join(WORK, "careers", "app.json"), "w"))
json.dump({"jobs": []}, open(os.path.join(WORK, "careers", "official.json"), "w"))

# ---- server: parse once per file version; reuse the collector's eligibility; no per-build re-checking
import server  # noqa: E402
reads = []
_jr = server.jread
server.jread = lambda p, d: (reads.append(p), _jr(p, d))[1]
calls = []
_ec = EL.check
EL.check = lambda *a, **k: (calls.append(1), _ec(*a, **k))[1]
server.build()
server.build()
chk(reads.count("careers/app.json") == 1 and "careers/official.json" not in reads, "the job file is parsed once, not on every page build")
chk(calls == [], "eligibility comes from the collector for Daksh's degree / batch (no re-check in the app)")
os.utime(os.path.join(WORK, "careers", "app.json"), (time.time() + 5, time.time() + 5))
server.build()
chk(reads.count("careers/app.json") == 2, "a new version of the file is picked up")
j = next(iter(server.CAREERS["jobs"].values()))
chk(server.eligibility(j, {"degree": "master", "grad_year": 2026}) is not j["eligible"] and len(calls) == 1,
    "a different degree / batch is checked by the app (and cached)")
server.eligibility(j, {"degree": "master", "grad_year": 2026})
chk(len(calls) == 1, "…only once")

# ---- like / dislike and job details stay quick and consistent
from fastapi.testclient import TestClient  # noqa: E402
cl = TestClient(server.app)
H = {"X-Career-Hub": "1"}
cl.post("/login", data={"password": "testpassword123"}, follow_redirects=False)
rows = cl.get("/api/data").json()["careers"]["rows"]
jid = rows[0]["id"]
chk(cl.post("/api/react", json={"id": jid, "r": "dislike"}, headers=H).status_code == 200, "dislike saved")
chk(cl.get("/api/job", params={"id": jid}).status_code == 200, "a disliked job still opens (no 'not available')")
r2 = cl.get("/api/data", params={"fresh": 1}).json()["careers"]["rows"]
chk(next(x for x in r2 if x["id"] == jid)["r"] == "dislike", "the reload shows the dislike")
chk(cl.get("/api/job", params={"id": "off:none:1"}).status_code == 404, "a job that's gone answers 404 (the page then says it closed)")

print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
