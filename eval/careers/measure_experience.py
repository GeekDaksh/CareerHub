"""Experience-level check (Dec 19 2026): real public posts that were shown as fresher-friendly although the
description states the experience needed. Labels by hand from each post's required qualifications:
fits = 0 years / 0-N years / fresh graduates; stretch = 1-2 years required; too senior = 3+ years required.
python eval/careers/measure_experience.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from careers import classify as K
rows = [json.loads(l) for l in open(os.path.join(os.path.dirname(__file__), "experience.jsonl"))]
ok = wrong_shown = 0
for r in rows:
    got = K.classify(r)["fresher_fit"]
    ok += got == r["gold_fit"]
    shown_by_default = got in ("fits", "check")
    if shown_by_default and r["gold_fit"] not in ("fits", "check"):
        wrong_shown += 1
        if "-v" in sys.argv: print("WRONGLY SHOWN:", r["title"], "→", got, "| should be", r["gold_fit"])
n_bad = sum(r["gold_fit"] not in ("fits", "check") for r in rows)
print(f"exact level: {ok}/{len(rows)} = {ok/len(rows):.0%} · experienced roles wrongly shown as entry-level: {wrong_shown}/{n_bad}")
