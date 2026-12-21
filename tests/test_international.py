"""International roles (Dec 2026): where a job is, visa wording, who sees jobs abroad, alerts, searches, new companies.
python tests/test_international.py"""
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["BOARD_SEARCHES_PER_RUN"] = "0"
os.environ["CAREERS_ALERTS"] = "0"
os.environ["CAREERS_AI_LEVELS"] = "0"                # …and never call the AI
FAILS = []


def chk(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


import config as CFG  # noqa: E402
from careers import alerts as AL, boards as BD, geo, registry as R, sources as S, visa as V  # noqa: E402

# ---- where is it
chk(geo.abroad_region("Berlin, Germany") == "europe" and geo.abroad_region("Singapore") == "asia"
    and geo.abroad_region("Sydney, NSW, Australia") == "australia" and geo.abroad_region("Dubai, UAE") == "mideast",
    "Europe / Asia / Australia / Middle East offices are recognised")
chk(geo.abroad_region("New York, NY") is None and geo.abroad_region("Toronto, Canada") is None and geo.abroad_region("Bengaluru") is None,
    "the Americas and India are not 'abroad' targets")
chk(BD.reach("Amsterdam, Netherlands") == "abroad" and BD.reach("Remote - Germany") == "abroad" and BD.reach("Remote - US") is None
    and BD.reach("Bengaluru, India; London, UK") == "india" and BD.reach("Remote (Worldwide)") == "remote-open",
    "reach: office abroad → 'abroad'; remote tied to a target country → 'abroad'; India wins when both are listed")
chk(S.ok_loc({"ats": "greenhouse"}, "Berlin, Germany") and not S.ok_loc({"ats": "greenhouse"}, "Austin, Texas"),
    "built-in companies now keep offices abroad (target regions only)")
CFG.ABROAD_ON = False
chk(BD.reach("Berlin, Germany") is None and not S.ok_loc({"ats": "greenhouse"}, "Berlin, Germany"), "switching abroad off brings back the old rule")
CFG.ABROAD_ON = True

# ---- visa wording (frozen hand-written set; written and tuned on the same set, so treat this as a train score)
d = os.path.join(ROOT, "eval")
chk(hashlib.sha256(open(os.path.join(d, "visa_gold.jsonl"), "rb").read()).hexdigest() == open(os.path.join(d, "visa_gold.sha256")).read().split()[0],
    "frozen visa set unchanged (hash lock)")
rows = [json.loads(l) for l in open(os.path.join(d, "visa_gold.jsonl"))]
acc = sum(V.status(r["t"]) == r["y"] for r in rows) / len(rows)
print(f"visa wording: {acc:.0%} of {len(rows)} correct")
chk(acc >= 0.9, f"visa wording ≥ 90% on the frozen set ({acc:.0%})")
chk(V.status("Relocation support available, but we can't sponsor visas.") == "no", "'no sponsorship' beats 'relocation'")
chk(V.status("Will you now or in the future require visa sponsorship?") == "unknown", "an application question is not an offer")

# ---- enrich: tags, hidden when it can't sponsor, only Daksh sees abroad
from careers import run as RN  # noqa: E402
co = {"name": "Wolt", "tier": "International", "ats": "greenhouse", "slug": "wolt"}
base = {"id": "off:wolt:1", "company": "Wolt", "company_tier": "International", "title": "Software Engineer Intern",
        "url": "https://boards.greenhouse.io/wolt/1", "location": "Berlin, Germany", "posted": time.time(), "official": True,
        "ats": "greenhouse", "desc": "Requirements: Python, PyTorch, SQL, Docker, Git. We offer visa sponsorship and relocation support.", "kind_hint": ""}
j = RN.enrich(dict(base), co, time.time())
chk(j["reach"] == "abroad" and j["region"] == "europe" and j["visa"] == "sponsors" and j["visible"], "job abroad tagged Europe · sponsors visa")
j2 = RN.enrich(dict(base, desc="Requirements: Python. Candidates must have the right to work in Germany."), co, time.time())
chk(j2["visa"] == "no" and not j2["visible"], "job abroad that needs existing work rights is hidden")
j3 = RN.enrich(dict(base, location="Pune, India"), co, time.time())
chk(j3["reach"] == "india" and "visa" not in j3, "jobs in India get no visa tag")

# ---- alerts: abroad only if it helps with the move
now = time.time()
from careers import eligible as EL  # noqa: E402
good = dict(j, title="Machine Learning Intern", first_seen=now, visible=True, family="ML Engineer / Applied Scientist", fresher_fit="fits", legit={"pct": 99})
res = [{"name": "Main", "text": "Python PyTorch SQL Docker Git"}]
chk([x["id"] for x in AL.picks([good], res, now, set())] == ["off:wolt:1"], "abroad + sponsors visa can be emailed")
chk(AL.picks([dict(good, visa="unknown")], res, now, set()) == [], "abroad + visa not stated is not emailed")
chk(AL.picks([dict(good, owners=["aruja"])], res, now, set()) == [], "jobs abroad owned by another profile are never emailed to Daksh")

# ---- searches: abroad places only for Daksh
qs = BD.queries({"daksh": ["ML Engineer"], "aruja": ["Civil Engineer"]})
chk(any(o == "daksh" and "visa sponsorship" in q for o, q in qs) and not any(o == "aruja" and "visa" in q for o, q in qs),
    "job-board searches add 'visa sponsorship' / 'relocation' for Daksh only")

# ---- Amazon abroad: country always readable in the location
calls = []


def fake_cget(url, params=None, as_json=True):
    calls.append(params)
    if params.get("country") == "IRL" and params.get("base_query") == "graduate":
        return {"jobs": [{"id": "a1", "title": "SDE I (New Grad)", "country_code": "IRL", "normalized_location": "Dublin",
                          "job_path": "/en/jobs/a1", "posted_date": "December 1, 2026", "description": "Python",
                          "university_job": True}]}
    return {"jobs": []}


S.cget, _old = fake_cget, S.cget
out = S.amazon({"name": "Amazon"}, queries=[], pages=1)
S.cget = _old
chk(len(out) == 1 and "Ireland" in out[0]["location"] and BD.reach(out[0]["location"]) == "abroad",
    "Amazon new-grad roles abroad are read, with the country added to the location")
chk(len(calls) == len(CFG.AMAZON_ABROAD) * len(S.AMAZON_ABROAD_QUERIES), "Amazon abroad: one page per country and word (polite)")

# ---- registry
names = [c["name"] for c in R.CANDIDATES]
chk(len(names) == len(set(names)), "no company is listed twice")
chk(all(c["tier"] in R.TIERS for c in R.CANDIDATES), "every company is in a known group")
chk(sum(c["tier"] == "International" for c in R.CANDIDATES) >= 30 and sum(c["tier"] == "Startup" for c in R.CANDIDATES) >= 10,
    "international companies and researched startups added")
chk(all(c.get("search_url", "").startswith("https://") for c in R.CANDIDATES if c["ats"] == "link"), "every link is https")

print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
