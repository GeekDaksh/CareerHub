"""Harder eligibility set (Dec 21 2026): real posts that mention a PhD in their requirements, hand-labelled
(can a Bachelor's 2027 graduate apply?). python eval/careers/measure_eligibility2.py [-v]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from careers import eligible as EL
rows = [json.loads(l) for l in open(os.path.join(os.path.dirname(__file__), "eligibility2.jsonl"))]
miss = [r for r in rows if not r["gold_ok"] and EL.check(r, "bachelor", 2027)["ok"]]
wrong = [r for r in rows if r["gold_ok"] and not EL.check(r, "bachelor", 2027)["ok"]]
nn, ny = sum(not r["gold_ok"] for r in rows), sum(r["gold_ok"] for r in rows)
print(f"PhD / Master's-only roles still shown: {len(miss)}/{nn} · roles you CAN apply to wrongly hidden: {len(wrong)}/{ny}")
if "-v" in sys.argv:
    for r in miss: print("  STILL SHOWN:", r["title"])
    for r in wrong: print("  WRONGLY HIDDEN:", r["title"], "|", EL.check(r, "bachelor", 2027)["evidence"][:100])
