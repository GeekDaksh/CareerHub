"""PhD / Master's-only roles stay hidden (Dec 21-22 2026).   python tests/test_eligible2.py"""
import hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from careers import eligible as EL  # noqa: E402
FAILS = []


def chk(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


d = os.path.join(ROOT, "eval", "careers")
raw = open(os.path.join(d, "eligibility2.jsonl"), "rb").read()
chk(hashlib.sha256(raw).hexdigest() == open(os.path.join(d, "eligibility2.sha256")).read().split()[0], "frozen set unchanged (hash lock)")
rows = [json.loads(l) for l in raw.decode().splitlines()]
ok = lambda desc, title="Engineer": EL.check({"title": title, "desc": desc}, "bachelor", 2027)["ok"]
chk(not [r["title"] for r in rows if not r["gold_ok"] and ok(r["desc"], r["title"])], "no PhD / Master's-only post is shown")
chk(not [r["title"] for r in rows if r["gold_ok"] and not ok(r["desc"], r["title"])], "no post open to a Bachelor's is hidden")
chk(not ok("Minimum qualifications: PhD degree in Computer Science. You should be able to code."), "the English word 'be' is not a B.E. degree")
chk(not ok("Minimum qualifications: PhD in ML, or equivalent practical experience."), "'or equivalent experience' is not a Bachelor's route")
chk(ok("Requirements: B.E. / B.Tech / M.Tech / PhD in Computer Science"), "B.E. / B.Tech is a Bachelor's route")
chk(ok("Requirements: Must be Graduate/Post-Graduate in any stream"), "'Graduate/Post-Graduate' is open to a graduate")
chk(ok("Requirements: Analyze BOM/master data across suppliers"), "'master data' is not a Master's degree")
print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
