"""Why aren't good roles showing? Counts only (the repo is public): no resume text, names, skills or job titles.
   python -m careers.diagnose"""
import collections
import json
import os
import time

from careers import eligible as EL, match as M
import config as CFG

DATA = os.environ.get("DATA_DIR", "data")
NOW = time.time()


def load(p, d):
    try:
        return json.load(open(os.path.join(DATA, p)))
    except Exception:
        return d


def age(j):
    t = j.get("posted") or j.get("first_seen")
    if not t:
        return "unknown"
    d = (NOW - t) / 86400
    return "≤30d" if d <= 30 else "31-60d" if d <= 60 else ">60d"


def main():
    out = []
    doc = load("careers/official.json", {})
    jobs = [j for j in doc.get("jobs", []) if j.get("visible") and j.get("family") != "Non-technical" and not j.get("owners")]
    res = load("resumes/resumes.json", {}).get("resumes", [])
    have = [M.skills_in(r.get("text", ""), implied=True) for r in res]
    C = collections.Counter
    out.append(f"BIG: {len(jobs)} tech jobs · tiers {dict(C(j['company_tier'] for j in jobs))}")
    out.append(f"age {dict(C(age(j) for j in jobs))} · posted-date known {sum(1 for j in jobs if j.get('posted'))}")
    out.append(f"level {dict(C(j.get('fresher_fit') for j in jobs))} · interns {sum(1 for j in jobs if j.get('level') == 'Intern')}")
    el = [j for j in jobs if EL.check(j, CFG.PROFILE.get('degree', 'bachelor'), CFG.PROFILE.get('grad_year'))['ok']]
    out.append(f"eligible {len(el)} · ML/AI {sum(1 for j in jobs if j.get('is_ml'))}")
    good = [j for j in el if j.get("fresher_fit") in ("fits", "stretch") and age(j) in ("≤30d", "31-60d", "unknown")]
    out.append(f"fresher+eligible+≤60d {len(good)} (ML {sum(1 for j in good if j.get('is_ml'))}, intern {sum(1 for j in good if j.get('level') == 'Intern')})")
    out.append(f"by family {dict(C(j['family'] for j in good).most_common(8))}")
    out.append(f"by company {dict(C(j['company'] for j in good).most_common(12))}")
    if have:
        best = [max((M.quick(j.get('skills') or [], h) or 0) for h in have) for j in good]
        b = C("≥60" if x >= 60 else "40-59" if x >= 40 else "20-39" if x >= 20 else "<20" for x in best)
        out.append(f"resumes {len(res)} · best match on those jobs {dict(b)}")
    else:
        out.append("resumes 0 (none uploaded)")
    roles = load("roles/roles.json", {}).get("roles", [])
    out.append(f"STARTUPS&MORE: {len(roles)} · visible {sum(1 for r in roles if r.get('visible', True))} · "
               f"level {dict(C(r.get('level') for r in roles))} · age {dict(C(age(r) for r in roles))} · "
               f"type {dict(C(r.get('company_type') for r in roles))}")
    out.append(f"reactions {len(load('careerprefs/reactions.json', {}).get('reactions', {}))} · tracker {len(load('tracker/tracker.json', {}).get('items', {}))}")
    for i in range(0, len(out), 3):
        print(f"::notice title=diagnose {i // 3 + 1}::" + " || ".join(out[i:i + 3]))
    print("\n".join(out))


if __name__ == "__main__":
    main()
