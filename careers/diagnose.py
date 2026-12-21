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
    alljobs = doc.get("jobs", [])
    jobs = [j for j in alljobs if j.get("visible") and j.get("family") != "Non-technical"
            and (not j.get("owners") or "daksh" in j["owners"])]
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
    # Dec 20: why is the level "not stated"? (counts + anonymous year wording only — no titles, no companies)
    chk = [j for j in jobs if j.get("fresher_fit") == "check" and age(j) in ("≤30d", "31-60d", "unknown")]
    ln = C("none" if not (j.get("desc") or "").strip() else "<300" if len(j["desc"]) < 300 else "<1500" if len(j["desc"]) < 1500 else "1500+" for j in chk)
    out.append(f"NOT-STATED {len(chk)} · description length {dict(ln)} · by site type {dict(C(j.get('ats') for j in chk).most_common(8))}")
    import re as _re
    yr = _re.compile(r"[^.\n]{0,50}\b(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\b[^.\n]{0,12}\b(?:years?|yrs?)\b[^.\n]{0,50}", _re.I)
    withy = [j for j in chk if yr.search(j.get("desc") or "")]
    out.append(f"NOT-STATED but the text mentions N years: {len(withy)}")
    for j in withy[:60]:
        out.append("  YEARS| " + " ".join(yr.search(j["desc"]).group(0).split())[:150])
    F = [("technical, visible", lambda j: True), ("last 60 days", lambda j: age(j) in ("≤30d", "31-60d", "unknown")),
         ("eligible (degree, batch)", lambda j: EL.check(j, "bachelor", CFG.PROFILE.get("grad_year"))["ok"]),
         ("fresher-level", lambda j: j.get("fresher_fit") == "fits"),
         ("your field (ML/AI, data, CV, bio, research)", lambda j: j.get("is_ml") or _re.search(
             r"data|machine learning|\bai\b|\bml\b|vision|bioinf|research|python|analyt", j.get("title", ""), _re.I)),
         ("resume match 45%+", lambda j: max([M.quick(j.get("skills") or [], h) or 0 for h in have] or [0]) >= 45),
         ("in India / remote", lambda j: j.get("reach") != "abroad")]
    left, line = jobs, []
    for n, f in F:
        left = [j for j in left if f(j)]
        line.append(f"{n} {len(left)}")
    out.append("FUNNEL " + " → ".join(line))
    out.append(f"FUNNEL-END by company {len(set(j['company'] for j in left))} companies · intern {sum(j.get('level') == 'Intern' for j in left)} · "
               f"employment {dict(C(j.get('employment') for j in left))}")
    from careers import fit as FIT
    from common import settings as ST
    s = ST.load_from(load("settings/settings.json", None))
    fp = FIT.profile(s["roles"], CFG.ROLE_FOCUS, CFG.ROLE_CATALOG, ST.cities(s), CFG.CITY_ALIASES)
    sc = []
    for j in jobs:
        if age(j) == ">60d":
            continue
        m = max([M.quick(j.get("skills") or [], h) or 0 for h in have] or [0]) or None
        sc.append((FIT.score(j, fp, m, EL.check(j, "bachelor", CFG.PROFILE.get("grad_year"))["ok"])[0], j))
    sl = [j for f, j in sc if f >= 65]
    out.append(f"SHORTLIST fit≥65: {len(sl)} · fit≥75: {sum(f >= 75 for f, _ in sc)} · reach {dict(C(j.get('reach') for j in sl))} · "
               f"level {dict(C(j.get('fresher_fit') for j in sl))} · companies {len(set(j['company'] for j in sl))}")
    pw = [j for j in jobs if j.get("employment") in ("Contract", "Part-time") and age(j) != ">60d" and j.get("fresher_fit") in ("fits", "stretch", "check")]
    out.append(f"PAID-SHORT contract/part-time on company sites {len(pw)} · reach {dict(C(j.get('reach') for j in pw))} · level {dict(C(j.get('fresher_fit') for j in pw))}")
    gd = load("gigs/gigs.json", {}).get("gigs", [])
    gv = [g for g in gd if g.get("visible")]
    bids = sorted(g["bids"] for g in gv if isinstance(g.get("bids"), (int, float)))
    out.append(f"GIGS shown {len(gv)} · by source {dict(C(g['source'] for g in gv))} · median bids {bids[len(bids)//2] if bids else None} · "
               f"≤10 bids {sum(b <= 10 for b in bids)}")
    cd = load("gigs/clients.json", {})
    cl = cd.get("clients", [])
    rd = [c for c in cl if c.get("web") and not c["web"].get("site")]
    out.append(f"CLIENTS {len(cl)} · web-checked {sum(bool(c.get('web')) for c in cl)} · ready (no site) {len(rd)} · mobile {sum(bool(c.get('mobile')) for c in rd)} · "
               f"by area {dict(C(c['area'] for c in cl))} · area errors {sum('error' in a for a in cd.get('areas', {}).values())} · answers ready {len(load('careers/packs.json', {}))}")
    ab = [j for j in good if j.get("reach") == "abroad"]
    out.append(f"WHERE (fresher+eligible+≤60d): {dict(C(j.get('reach') for j in good))} · abroad by region {dict(C(j.get('region') for j in ab))}")
    out.append(f"abroad visa tags {dict(C(j.get('visa') for j in ab))} · hidden as 'can't sponsor' (all levels) "
               f"{sum(1 for j in alljobs if j.get('visa') == 'no')} · abroad by company {dict(C(j['company'] for j in ab).most_common(10))}")
    out.append(f"by tier (fresher+eligible+≤60d) {dict(C(j['company_tier'] for j in good))} · startup sectors {dict(C(j.get('sector') for j in good if j.get('sector')))}")
    if have:
        best = [max((M.quick(j.get('skills') or [], h) or 0) for h in have) for j in good]
        b = C("≥60" if x >= 60 else "40-59" if x >= 40 else "20-39" if x >= 20 else "<20" for x in best)
        out.append(f"resumes {len(res)} · best match on those jobs {dict(b)}")
        ba = C("≥60" if x >= 60 else "40-59" if x >= 40 else "<40" for x, j in zip(best, good) if j.get("reach") == "abroad")
        out.append(f"best match, abroad only {dict(ba)}")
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
