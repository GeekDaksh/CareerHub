"""Ranking check (Dec 22 2026): 182 real public posts Daksh is eligible for, labelled by hand
(2 = should apply, 1 = reasonable, 0 = no). Compares newest-first, the old match % and the fit score.
Small and labelled by the person who wrote the score, so treat it as a train score.
python eval/careers/measure_fit.py [resume.txt] [-v]"""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, R)
import config as C
from careers import boards as BD, classify as K, fit as F, match as M
SKILLS = "Python PyTorch TensorFlow scikit-learn XGBoost deep learning machine learning computer vision NLP LLMs RAG LangGraph FAISS Transformers Bayesian optimisation SQL Docker FastAPI Flask Git REST APIs Pandas NumPy statistics GitHub Actions Jenkins AI agents"
args = [a for a in sys.argv[1:] if a != "-v"]
have = M.skills_in(open(args[0]).read() if args else SKILLS, implied=True)
s = C.DEFAULT_SETTINGS
P = F.profile(s["roles"], C.ROLE_FOCUS, C.ROLE_CATALOG, C.CITIES, C.CITY_ALIASES)
rows = [json.loads(l) for l in open(os.path.join(R, "eval", "careers", "fit.jsonl"))]
now = max(float(r.get("posted") or 0) for r in rows)
for r in rows:
    r.update(K.classify(r)); r["skills"] = M.job_skills(r); r["reach"] = BD.reach(r.get("location")) or "india"
    r["m"] = M.quick(r["skills"], have); r["fit"], r["parts"] = F.score(r, P, r["m"], True, now)


def report(name, key):
    o = sorted(rows, key=key, reverse=True)
    p10, p15 = sum(r["gold"] > 0 for r in o[:10]) / 10, sum(r["gold"] > 0 for r in o[:15]) / 15
    rec = sum(r["gold"] == 2 for r in o[:20]) / sum(r["gold"] == 2 for r in rows)
    print(f"{name:18s} top 10 sensible {p10:.0%} · top 15 sensible {p15:.0%} · 'should apply' jobs found in the top 20 {rec:.0%}")
    return o


if __name__ == "__main__":
    report("newest first", lambda r: float(r.get("posted") or 0))
    report("old match %", lambda r: r["m"] if r["m"] is not None else -1)
    o = report("fit score", lambda r: r["fit"])
    if "-v" in sys.argv:
        for r in o[:22]: print(f"  {r['fit']:3d} gold {r['gold']} {r['title'][:60]:60s} {r['parts']}")
        print("missed:", [(r["title"][:45], r["fit"], r["parts"]) for r in o[20:] if r["gold"] == 2])
