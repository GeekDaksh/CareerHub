"""Direct clients, direct-contact posts and ready answers: rules, broken input, privacy, app routes.   python tests/test_clients.py"""
import json, os, shutil, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "tests", ".work", "clients")
shutil.rmtree(WORK, ignore_errors=True)
for d in ("gigs", "careers", "tracker"):
    os.makedirs(os.path.join(WORK, d))
for k in ("APP_PASSWORD", "APP_PASSWORD_ARUJA", "APP_PASSWORD_LUBHANA", "SESSION_SECRET", "RENDER", "HF_TOKEN"):
    os.environ.pop(k, None)
os.environ.update(DATA_DIR=WORK, RENDER="true", SESSION_SECRET="s" * 40, APP_PASSWORD="testpassword123", APP_PASSWORD_ARUJA="arujapassword123")
sys.path[:0] = [ROOT, os.path.join(ROOT, "app")]
import config as C  # noqa: E402
from gigs import clients as K, radar as R  # noqa: E402
from careers import pack as P  # noqa: E402
FAILS = []


def chk(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


el = lambda i, name="Sample Clinic", **t: {"type": "node", "id": i, "tags": {"name": name, "amenity": "clinic", **t}}
L = lambda *a, **k: K.lead(el(*a, **k), "Vasai", 0)
for raw, want, mob in [("+91 98765 43210", "+919876543210", True), ("09876543210", "+919876543210", True), ("022 2345 6789", "+912223456789", False),
                       ("022-23456789; 98765 43210", "+919876543210", True), ("12345", None, False), ("+1 415 555 0100", None, False)]:
    chk(K.phone_of({"phone": raw}) == (want, mob), f"phone {raw!r} -> {want}, mobile {mob}")
chk(L(1, phone="9876543210")["kind"] == "clinic", "a clinic with a phone and no website is a lead")
chk(L(1) is None, "no phone and no email: not a lead")
for extra in ({"website": "x.in"}, {"contact:website": "x.in"}, {"brand": "X"}, {"operator:type": "government"}):
    chk(L(1, phone="9876543210", **extra) is None, f"left out: {extra}")
chk(L(1, "State Bank of India", phone="9876543210") is None and L(1, "Apollo Clinic", phone="9876543210") is None, "banks and chains left out")
chk("<" not in L(1, "Evil <img src=x> Clinic", phone="9876543210")["name"], "markup in a map name is removed")

chk(K.own_site("Shree Ganesh Dental Clinic", [{"url": "https://www.justdial.com/shree-ganesh"}, {"url": "https://www.practo.com/x"}]) is None, "directory pages are not the business's own site")
chk(K.own_site("Smile Craft Dental", [{"url": "https://www.smilecraft.in/"}]) == "https://smilecraft.in" or
    K.own_site("Smile Craft Dental", [{"url": "https://www.smilecraft.in/"}]) == "https://www.smilecraft.in", "its own site is recognised")
chk(K.own_site("Smile Craft Dental", [{"url": "https://www.mumbaidentists.com/list"}]) is None, "a different site is not mistaken for theirs")

fetch = lambda box: [el(int(box[0] * 100) * 10 + i, f"Sample Care {i}", phone=f"98765{int(box[0] * 100)}{i}") for i in range(3)]
a = K.run(fetch=fetch, search=lambda q: [{"url": "https://www.justdial.com/a"}], now=1e9)
chk(len(a) == 3 * C.CLIENT_AREAS_PER_RUN and all(x["web"]["site"] is None for x in a), f"first run: {len(a)} leads, all web-checked")
def down(box): raise RuntimeError("502")
b = K.run(fetch=down, search=lambda q: [], now=1e9 + 9e6)
chk({x["id"] for x in a} == {x["id"] for x in b}, "map servers down: the last good list stays")
c = K.run(fetch=lambda box: fetch(box) + [el(999000 + int(box[0] * 100), "New Sample Clinic", phone=f"91234{int(box[0] * 100)}7")], search=lambda q: [], now=1e9 + 2e7)
new = [x for x in c if x["name"] == "New Sample Clinic"]
chk(new and all(x["web"] is None for x in new), "search down: the business stays 'not checked', never 'no website'")
bad = {"n": 0}
class Resp:
    def __init__(s, d): s.d = d
    def raise_for_status(s):
        if s.d is None: raise RuntimeError("502")
    def json(s): return s.d
def flaky(url, **k):
    bad["n"] += 1
    return Resp(None if bad["n"] < 3 else {"elements": [1]})
chk(K.overpass((1, 2, 3, 4), post=flaky, sleep=lambda s: None) == [1] and bad["n"] == 3, "two map servers down: the third is used")

lead = L(1, "Sample Clinic", phone="9876543210")
m0, m1 = K.messages(lead, {"first_name": "Asha"}), K.messages(lead, {"first_name": "Asha", "portfolio": "https://me.example", "price": "4000"})
chk("₹" not in m0["en"] and "http" not in m0["en"] and "₹4000" in m1["en"] and "https://me.example" in m1["hi"], "price and link appear only when set")
chk(not any(w in json.dumps(m1).lower() for w in ("client of mine", "guarantee", "years of experience", "best price", "% ")), "messages make no invented claims")

for t, want in [("Mail jobs@acme.io now", "jobs@acme.io"), ("joe [at] acme [dot] com", "joe@acme.com"), ("we work at acme.com daily", None), ("logo@2x.png", None)]:
    chk(R.find_email(t) == want, f"email in {t!r}: {want}")
g = lambda s, d="", u="https://b.example/1": {"source": s, "desc": d, "url": u}
chk(R.contact(g("RemoteOK")) is None and R.contact(g("Himalayas")) is None, "a board that makes you register is not direct contact")
chk(R.contact(g("Company sites"))["kind"] == "apply" and R.contact(g("HN Who is hiring", "Apply: https://acme.example/jobs."))["to"] == "https://acme.example/jobs", "company forms count as direct")
chk(R.contact(g("HN Who is hiring", "see https://bit.ly/x")) is None, "a shortened link is not offered")
chk("Freelancer.com" not in open(os.path.join(ROOT, "gigs", "radar.py")).read().split("def collect")[1].split("def run")[0], "the bidding site is no longer collected")

w = lambda n: " ".join(["word"] * n)
good = {"cover": w(100), "why": w(45), "project": w(60)}
chk(P.problems(good, "facts 2027") == [], "a plain draft passes the fact check")
chk(P.problems({**good, "why": w(44) + " 97%"}, "facts 2027"), "an invented number is refused")
chk(P.problems({**good, "cover": w(95) + " with 3 years of experience"}, "3 years"), "invented years of experience are refused")
chk(P.problems({**good, "project": w(60) + " STM32"}, "x") and P.problems({**good, "cover": "short"}, "x") and P.problems(None, "x"), "left-out items, short and empty drafts are refused")
chk(not any(b in json.dumps(P.facts()).lower() for b in P.NOT_IN_PACKS), "the AI never sees the items he leaves out of applications")
src = open(os.path.join(ROOT, "careers", "pack.py")).read()
chk('desc=(j.get("desc") or "")[:2500])' in src and "resume" not in P.PROMPT.lower(), "resume text is not part of the AI prompt")

# ---- the app
now = time.time()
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
chk(d["user"]["id"] == "daksh" and gd["user"]["id"] == "aruja", "both profiles signed in")
un = sum(x["web"] is None for x in c)
chk(len(d["clients"]) == min(300, len(c) - un) and un >= len(new) > 0 and d["clients_info"]["unchecked"] == un and all("msg" in x for x in d["clients"]), "only web-checked businesses are shown; the rest are counted")
chk("clients" not in gd and "offer" not in gd and gd["careers"]["rows"][0]["pack"] is False, "other profiles never get clients, the offer or Daksh's answers")
chk(own.get("/api/job", params={"id": "off:x:1"}).json()["pack"] and not gst.get("/api/job", params={"id": "off:x:1"}).json()["pack"], "ready answers are only on Daksh's job page")
cid = "client:" + d["clients"][0]["id"]
chk(own.post("/api/track", json={"key": cid, "status": "contacted", "meta": {"title": "x", "phone": "+91"}}, headers=H).status_code == 200, "a client can be marked as contacted")
chk(gst.post("/api/track", json={"key": cid, "status": "contacted"}, headers=H).status_code == 400, "another profile can't track clients")
chk(own.post("/api/track", json={"key": cid, "status": "spammed"}, headers=H).status_code == 400, "an unknown step is refused")
chk(own.post("/api/offer", json={"price": "4,000", "portfolio": "https://me.example"}, headers=H).status_code == 200 and "₹4000" in own.get("/api/data?fresh=1").json()["clients"][0]["msg"]["en"], "the offer goes into every message")
for bad_o in ({"price": "free"}, {"price": "-5"}, {"portfolio": "javascript:alert(1)"}, {"portfolio": "https://a b"}):
    chk(own.post("/api/offer", json=bad_o, headers=H).status_code == 400, f"bad offer refused: {bad_o}")
chk(gst.post("/api/offer", json={"price": "1000"}, headers=H).status_code in (401, 403), "another profile can't change the offer")
print(f"\n{len(FAILS)} failed" if FAILS else "\nall client checks passed")
sys.exit(1 if FAILS else 0)
