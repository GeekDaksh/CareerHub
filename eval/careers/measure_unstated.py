"""Posts the old rules left 'Level not stated' (21 real public posts, hand-labelled fresher-OK vs experienced, Dec 20 2026).
Measures the rules alone, then rules + AI reader (needs GEMINI_API_KEY; run on GitHub: probe.yml mode=levels).
python eval/careers/measure_unstated.py [--ai]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from careers import classify as K, llm_level as LL
rows = [json.loads(l) for l in open(os.path.join(os.path.dirname(__file__), "unstated.jsonl"))]
jobs = []
for r in rows:
    j = dict(r, visible=True); j.update(K.classify(j)); jobs.append(j)


def score(label):
    shown_exp = sum(j["fresher_fit"] in ("fits", "check") for j in jobs if j["gold"] == "experienced")
    hidden_fr = sum(j["fresher_fit"] not in ("fits", "check") for j in jobs if j["gold"] == "fresher")
    placed = sum(j["fresher_fit"] != "check" for j in jobs)
    right = sum((j["fresher_fit"] in ("fits",)) == (j["gold"] == "fresher") for j in jobs if j["fresher_fit"] != "check")
    ne, nf = sum(j["gold"] == "experienced" for j in jobs), sum(j["gold"] == "fresher" for j in jobs)
    print(f"{label:16s} experienced still shown {shown_exp}/{ne} · fresher posts hidden {hidden_fr}/{nf} · "
          f"placed {placed}/{len(jobs)} ({right}/{placed or 1} of those right)")


score("rules")
if "--ai" in sys.argv:
    st = LL.apply(jobs, "/tmp/ai_levels_eval.json", max_posts=100)
    print("AI reader:", st)
    score("rules + AI")
    for j in jobs:
        if j.get("level_by") == "ai":
            ok = (j["fresher_fit"] == "fits") == (j["gold"] == "fresher")
            print(("  ok   " if ok else "  WRONG") + f" gold {j['gold']:11s} → {j['fresher_fit']:10s} | {j['level_evidence'][:110]}")
