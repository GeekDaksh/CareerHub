"""Fit score (Dec 22 2026): ranks jobs that suit the person, not jobs that share keywords.   python tests/test_fit.py"""
import hashlib, importlib.util, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.argv = sys.argv[:1]
from careers import fit as F  # noqa: E402
FAILS = []


def chk(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c:
        FAILS.append(m)


d = os.path.join(ROOT, "eval", "careers")
chk(hashlib.sha256(open(os.path.join(d, "fit.jsonl"), "rb").read()).hexdigest() == open(os.path.join(d, "fit.sha256")).read().split()[0], "frozen set unchanged (hash lock)")
sp = importlib.util.spec_from_file_location("mf", os.path.join(d, "measure_fit.py")); mf = importlib.util.module_from_spec(sp); sp.loader.exec_module(mf)
top = sorted(mf.rows, key=lambda r: -r["fit"])[:10]
old = sorted(mf.rows, key=lambda r: -(r["m"] if r["m"] is not None else -1))[:10]
p, q = sum(r["gold"] > 0 for r in top) / 10, sum(r["gold"] > 0 for r in old) / 10
chk(p >= .85 and p > q, f"top 10 by fit: {p:.0%} sensible (old match %: {q:.0%})")
now = time.time()
J = lambda **k: {"title": "Machine Learning Intern", "family": "ML Engineer / Applied Scientist", "fresher_fit": "fits", "reach": "india",
                 "location": "Pune, India", "posted": now, "skills": [{}] * 8, **k}
f = lambda **k: F.score(J(**k), mf.P, k.pop("m", 70) if "m" in k else 70, True, now)[0]
chk(f() >= 85, "ML intern in Pune posted today scores 85+")
chk(F.score(J(), mf.P, 90, False, now)[0] == 0 and f(fresher_fit="too senior") == 0 and f(visa="no") == 0, "not eligible / too senior / can't sponsor = 0")
chk(f(title="Digital Associate", family="Data Engineering") <= 40, "wrong kind of job can't score high on keywords")
chk(f(location="Tlaquepaque, Jalisco, Mexico") == 0, "a job in Mexico isn't treated as India")
chk(f(reach="abroad", visa="sponsors", location="Berlin, Germany") > f(reach="abroad", visa="unknown", location="Berlin, Germany"), "sponsored visa beats not stated")
import config as C  # noqa: E402
civil = F.profile([], C.ROLE_FOCUS, C.ROLE_CATALOG, ["Pune"], C.CITY_ALIASES, "civil engineering", ml_core=False)
chk(F.score(J(title="Civil Site Engineer", family="Other"), civil, None, True, now)[0] > F.score(J(), civil, None, True, now)[0],
    "another profile's own field decides (civil beats ML for a civil engineer)")
print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)
