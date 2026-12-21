"""Email Daksh at once when a NEW role fits him really well (runs at the end of every collection run).

A role is emailed when ALL hold (values in config.py):
  • first seen in this run (each role is emailed once — careers/alerted.json remembers)
  • posted / first seen within MAX_JOB_AGE_DAYS
  • fresher level: 'fits' (intern / new grad / entry) or 'check' (post doesn't say) — never 'too senior'
  • eligible for his degree and batch (careers/eligible.py)
  • fit ≥ ALERT_MIN_FIT (careers/fit.py: role, resume, level, place, freshness)
  • one of his resumes matches ≥ ALERT_MIN_MATCH %   (careers/match.py: share of the job's skills the resume shows)
Big-company / job-board roles only for now (they have full descriptions to match against).
Only Daksh's profile is emailed (the other profiles have no email address set).
"""
import html
import json
import os
import time

import config as C
from common import settings as SETTINGS
from careers import eligible as EL, fit as FIT, match as M

DATA_DIR = os.environ.get("DATA_DIR", "data")


def _load(p, d):
    try:
        with open(os.path.join(DATA_DIR, p)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def picks(jobs, resumes, now, alerted):
    have = [(r["name"], M.skills_in(r.get("text", ""), implied=True)) for r in resumes]
    out = []
    s = SETTINGS.load_from(_load("settings/settings.json", None))
    fp = FIT.profile(s["roles"], C.ROLE_FOCUS, C.ROLE_CATALOG, SETTINGS.cities(s), C.CITY_ALIASES)
    for j in jobs:
        if j["id"] in alerted or j.get("first_seen") != now or j.get("owners") and "daksh" not in j["owners"]:
            continue
        if not j.get("visible") or j.get("family") == "Non-technical" or j.get("fresher_fit") not in C.ALERT_LEVELS:
            continue
        if j.get("reach") == "abroad" and j.get("visa") not in C.ABROAD_ALERT_VISA:
            continue                       # abroad: only roles that say they sponsor the visa or help you move
        t = j.get("posted") or j.get("first_seen")
        if t and now - t > C.MAX_JOB_AGE_DAYS * 86400:
            continue
        if not EL.check(j, C.PROFILE.get("degree", "bachelor"), C.PROFILE.get("grad_year"))["ok"]:
            continue
        pct, best = M.best_for(j.get("skills") or [], have)
        if pct is not None and pct >= C.ALERT_MIN_MATCH:
            fit, _ = FIT.score(j, fp, pct, True, now)
            if fit >= C.ALERT_MIN_FIT:            # Dec 22: a keyword match alone isn't enough, the job must suit him
                out.append({**j, "_match": pct, "_fit": fit, "_resume": best})
    out.sort(key=lambda j: (-j["_fit"], -j["_match"], j.get("company_rank", 99)))
    return out[:C.ALERT_MAX_PER_EMAIL]


VISA_WORDS = {"sponsors": "sponsors the visa", "relocation": "helps you relocate"}


def render(items, app_url):
    e = html.escape
    rows = "".join(
        f'<tr><td style="padding:10px 0;border-bottom:1px solid #eee"><b>{e(j["title"])}</b><br>'
        f'<span style="color:#555">{e(j["company"])} · {e(str(j.get("location") or ""))[:60]} · {e(j.get("level") or "")}'
        f'{" · abroad, " + e(VISA_WORDS.get(j.get("visa"), "")) if j.get("reach") == "abroad" else ""}</span><br>'
        f'<span style="color:#1a7f37">Fit {j.get("_fit", "")}/100 · {j["_match"]}% match with “{e(j["_resume"])}”</span> · real {j["legit"]["pct"]}%<br>'
        f'<a href="{e(j["url"])}">Open on {e(j["company"])}\'s site</a></td></tr>' for j in items)
    return (f'<div style="font-family:Arial,sans-serif;max-width:640px"><h2>{len(items)} new role(s) that fit you well</h2>'
            f'<p style="color:#555">Entry-level, eligible, recent, in your field, and your resume shows the main skills. Open Career Hub for the details, '
            f'which resume to send and what to put in it.</p><table style="width:100%">{rows}</table>'
            f'<p><a href="{e(app_url)}">Open Career Hub</a></p></div>')


def run(jobs, now, send=None):
    alerted = set(_load("careers/alerted.json", {}).get("ids", []))
    resumes = _load("resumes/resumes.json", {}).get("resumes", [])
    if not resumes:
        print("alerts: no resumes uploaded — skipped")
        return 0
    items = picks(jobs, resumes, now, alerted)
    if not items:
        print("alerts: no new strong matches this run")
        return 0
    if send is None:
        from notify.digest import send
    ok = send(render(items, os.environ.get("APP_URL") or ""), f"Career Hub: {len(items)} new role(s) that fit you — "
              f"{items[0]['company']} {items[0]['title'][:40]}")
    if ok:
        alerted |= {j["id"] for j in items}
        os.makedirs(os.path.join(DATA_DIR, "careers"), exist_ok=True)
        with open(os.path.join(DATA_DIR, "careers", "alerted.json"), "w") as f:
            json.dump({"ids": sorted(alerted)[-5000:], "at": now}, f)
    print(f"alerts: {len(items)} strong match(es) {'emailed' if ok else 'NOT sent'}")
    return len(items) if ok else 0
