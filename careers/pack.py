"""Application answers, written before you open the job. For your best new matches: a short cover note, 'why this role'
and 'a project you're proud of'. You check them, change what you like, and submit the form yourself.

Sent to the free AI: the public job post and the project list in config.py. Never your resume text, phone or email.
Checked before saving: any number that is not in those two texts, or a claim of work experience in years, rejects the draft.
  python -m careers.pack        (counts only in the log)
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config as C  # noqa: E402
from careers import eligible as EL, fit as FIT, match as M  # noqa: E402
from common import llm, settings as SETTINGS  # noqa: E402

DATA_DIR = os.environ.get("DATA_DIR", "data")
NOT_IN_PACKS = ("meshnet", "stm32", "c++", "embedded")          # his standing rule for applications
FIELDS = {"cover": (60, 170), "why": (25, 90), "project": (30, 110)}      # allowed length in words

PROMPT = """Write three short application answers for a student. Plain, specific, first person, no buzzwords, no flattery.
Use ONLY the facts below. Never invent employers, clients, numbers, tools or years of experience.

Student: {name}, {intro}.
Skills: {skills}
Projects: {projects}

Job: {title} at {company}
Post: {desc}

Return JSON:
{{"cover": "90-130 words. Open with what the team needs, in the post's own terms. Then the one or two projects that fit it best. End with being ready to talk.",
  "why": "40-60 words answering 'Why do you want this role?'. Name one concrete thing from the post.",
  "project": "50-80 words answering 'Tell us about a project you are proud of'. The project closest to this job."}}"""


def _load(p, d):
    try:
        with open(os.path.join(DATA_DIR, p)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def facts():
    ok = lambda s: not any(b in s.lower() for b in NOT_IN_PACKS)
    return {"name": C.PROFILE["first_name"], "intro": C.PROFILE["intro"], "skills": ", ".join(s for s in C.PROFILE["skills"] if ok(s)),
            "projects": "; ".join(p["name"] for p in C.PROFILE["projects"] if ok(p["name"]))}


def problems(out, source):
    """Why a draft can't be used (empty list = fine)."""
    if not isinstance(out, dict):
        return ["not an object"]
    bad, src = [], source.lower()
    nums = set(re.findall(r"\d+(?:[.,]\d+)*", src))
    for k, (lo, hi) in FIELDS.items():
        t = out.get(k)
        if not isinstance(t, str) or not lo <= len(t.split()) <= hi:
            bad.append(f"{k}: length")
            continue
        extra = [n for n in re.findall(r"\d+(?:[.,]\d+)*", t) if n not in nums]
        if extra:
            bad.append(f"{k}: number not in the facts")
        if re.search(r"\b(years? of (?:\w+ ){0,3}experience|years' experience)\b", t, re.I):
            bad.append(f"{k}: claims years of experience")
        if any(re.search(r"(?<!\w)" + re.escape(b) + r"(?!\w)", t.lower()) for b in NOT_IN_PACKS):
            bad.append(f"{k}: left-out item")
        if re.search(r"\[[^\]]+\]|<[^>]+>|https?://", t):
            bad.append(f"{k}: placeholder or link")
    return bad


def best(jobs, resumes, tracker, reactions, now):
    have = [M.skills_in(r.get("text", ""), implied=True) for r in resumes]
    s = SETTINGS.load_from(_load("settings/settings.json", None))
    fp = FIT.profile(s["roles"], C.ROLE_FOCUS, C.ROLE_CATALOG, SETTINGS.cities(s), C.CITY_ALIASES)
    out = []
    for j in jobs:
        t = j.get("posted") or j.get("first_seen")
        if not j.get("visible") or j.get("fresher_fit") not in ("fits", "check") or (t and now - float(t) > C.MAX_JOB_AGE_DAYS * 86400):
            continue
        if (tracker.get("role:" + j["id"]) or {}).get("status") in ("applied", "interview", "offer", "rejected", "hidden") \
                or (reactions.get(j["id"]) or {}).get("r") in ("dislike", "hidden") or len(j.get("desc") or "") < 300:
            continue
        m = max([M.quick(j.get("skills") or [], h) or 0 for h in have] or [0]) or None
        f, _ = FIT.score(j, fp, m, EL.check(j, C.PROFILE.get("degree"), C.PROFILE.get("grad_year"))["ok"], now)
        if f >= 65:
            out.append((f + (100 if (tracker.get("role:" + j["id"]) or {}).get("status") == "queued" else 0), j))
    return [j for _, j in sorted(out, key=lambda x: -x[0])]


def run(now=None):
    now = now or time.time()
    jobs = _load("careers/app.json", {}).get("jobs", [])
    packs = {k: v for k, v in _load("careers/packs.json", {}).items() if now - v.get("at", 0) < 70 * 86400}
    todo = [j for j in best(jobs, _load("resumes/resumes.json", {}).get("resumes", []), _load("tracker/tracker.json", {}).get("items", {}),
                            _load("careerprefs/reactions.json", {}).get("reactions", {}), now) if j["id"] not in packs]
    made = refused = 0
    for j in todo[:C.PACKS_PER_RUN]:
        p = PROMPT.format(**facts(), title=j["title"], company=j["company"], desc=(j.get("desc") or "")[:2500])
        out = llm.ask_json(p)
        if isinstance(out, list):
            out = next((x for x in out if isinstance(x, dict)), None)
        if out is None:
            if llm.exhausted():
                break
            continue
        if problems(out, " ".join(map(str, facts().values())) + f" {j['title']} {j['company']} {(j.get('desc') or '')[:2500]}"):
            refused += 1
            continue
        packs[j["id"]] = {k: out[k].strip() for k in FIELDS} | {"at": now}
        made += 1
    os.makedirs(os.path.join(DATA_DIR, "careers"), exist_ok=True)
    with open(os.path.join(DATA_DIR, "careers", "packs.json"), "w") as f:
        json.dump(packs, f, ensure_ascii=False)
    print(f"answers: {made} written, {refused} refused by the fact check, {len(packs)} ready, {max(0, len(todo) - made)} strong matches still without")
    return packs


if __name__ == "__main__":
    run()
