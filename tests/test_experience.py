"""Experience level read from the job description (Dec 19 2026): the post's LARGEST stated requirement decides.
python tests/test_experience.py"""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FAILS = []


def chk(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


from careers import classify as K  # noqa: E402
from common import levels as L  # noqa: E402

# ---- frozen real posts (hand-labelled), hash-locked
d = os.path.join(ROOT, "eval", "careers")
chk(hashlib.sha256(open(os.path.join(d, "experience.jsonl"), "rb").read()).hexdigest()
    == open(os.path.join(d, "experience.sha256")).read().split()[0], "frozen experience set unchanged (hash lock)")
rows = [json.loads(l) for l in open(os.path.join(d, "experience.jsonl"))]
bad = [r for r in rows if r["gold_fit"] not in ("fits", "check")]
leak = sum(K.classify(r)["fresher_fit"] in ("fits", "check") for r in bad)
print(f"experienced roles wrongly shown as entry-level: {leak}/{len(bad)} (was 39/39 before the fix)")
chk(leak <= 2, f"at most 2 of {len(bad)} experienced roles slip through ({leak})")
good = [r for r in rows if r["gold_fit"] == "fits"]
chk(all(K.classify(r)["fresher_fit"] in ("fits", "check") for r in good), "posts open to freshers are still shown")

# ---- the rules, one by one
def fit(title, desc, hint=""):
    return K.classify({"title": title, "desc": desc, "kind_hint": hint})["fresher_fit"]


chk(fit("Software Engineer", "Minimum qualifications: Bachelor's degree and 5 years of experience with software development, "
        "and 1 year of experience with design.") == "too senior", "largest requirement wins (5 years, not 1)")
chk(fit("Data Engineer I", "Basic qualifications: - 2+ years of data engineering experience") == "stretch",
    "'Engineer I' title asking 2+ years is a stretch, not entry-level")
chk(fit("SDE I", "Basic qualifications: - 1+ years of non-internship professional software development experience") == "stretch",
    "'1+ years of non-internship experience' is not a fresher job")
chk(fit("Support Engineer", "Bachelors with 8 plus years of experience as a Support Engineer") == "too senior", "'8 plus years'")
chk(fit("Support Engineer", "Minimum 8-year experience working as Support Engineer") == "too senior", "'minimum 8-year experience'")
chk(fit("Analyst", "You have two (2) years of professional experience.") == "stretch", "years written as words")
chk(fit("Product Designer", "What you bring: - 4+ years designing digital products end to end") == "too senior",
    "bullet style '4+ years designing…' (no word 'experience')")
chk(fit("Analyst", "Requirements: Excel. Preferred qualifications: - 1+ years of logistics experience") in ("fits", "check"),
    "years asked only under 'preferred' don't count")
chk(fit("ML Engineer", "We have 25+ years of innovation behind us. Freshers welcome, 0-1 years of experience.") == "fits",
    "company history ('25+ years of innovation') is not a requirement")
chk(fit("Data Associate", "- 2+ years of previous internship or relevant work experience") != "too senior",
    "internship years count for a fresher")
chk(fit("ML Engineer Intern", "3+ years of Python coding") == "fits", "interns stay interns")
chk(fit("Student Researcher, 2027", "Pursuing a degree.") == "fits", "Student Researcher = internship")
chk(fit("Deputy Manager - Analytics", "Lead analytics for the region.") == "too senior", "'Deputy Manager' is mid-level")
chk(fit("Sr. Engineer / Assistant Manager - Junior Planner", "") == "too senior", "explicit 'Sr.' beats 'Junior' in a mixed title")
chk(fit("Graduate Engineer", "0–3 years of experience in engineering support") == "fits", "'0-3 years' is open to freshers")
chk(L.level("Junior Data Engineer", "Requirements: 3+ years of Spark experience") == "senior",
    "startup / LinkedIn radar: a 'Junior' title asking 3+ years is hidden")

print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
