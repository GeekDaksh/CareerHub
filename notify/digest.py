"""Morning email: jobs that fit, automation projects, GitHub issues, follow-ups that are due.
Sent once a day by the gig workflow (first run after DIGEST_HOUR_IST). Needs GMAIL_ADDRESS + GMAIL_APP_PASSWORD.
  python -m notify.digest            (respects the once-a-day rule)
  python -m notify.digest --force    (send now)
"""
import html
import json
import os
import smtplib
import sys
import time
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config as C  # noqa: E402

DATA_DIR = os.environ.get("DATA_DIR", "data")
IST = timezone(timedelta(hours=5, minutes=30))


def jload(path, default):
    try:
        with open(os.path.join(DATA_DIR, path)) as f:
            return json.load(f)
    except Exception:
        return default


def _days(iso, now):
    try:
        return (now - datetime.fromisoformat(str(iso)).timestamp()) / 86400
    except ValueError:
        return 0


def build(state, now=None):
    now = now or time.time()
    tracker = jload("tracker/tracker.json", {"items": {}, "earnings": []})
    items = tracker.get("items", {})
    st = lambda k, d="": items.get(k, {}).get("status", d)
    month = datetime.now(IST).strftime("%Y-%m")
    apps = {j["id"]: j for j in jload("careers/app.json", {}).get("jobs", [])}
    packs = jload("careers/packs.json", {})
    # answers are written only for the best matches, best first, so the newest packs are the day's picks
    # jobs you applied to, rejected or marked "not for me" stay out of the email too, copies in other cities included
    same = lambda x: " ".join(f"{str(x.get('company'))[:60]}|{str(x.get('title'))[:120]}".lower().split())
    gone = {same(v) for v in jload("careerprefs/reactions.json", {}).get("reactions", {}).values() if v.get("r") in ("dislike", "hidden")}
    gone |= {same(v["meta"]) for k, v in items.items() if k.startswith("role:") and v.get("meta") and v.get("status") in ("applied", "interview", "offer", "rejected", "hidden")}
    ready = [apps[k] for k, v in sorted(packs.items(), key=lambda kv: -kv[1].get("at", 0)) if k in apps and not st("role:" + k) and same(apps[k]) not in gone][:5]
    roles = [r for r in jload("roles/roles.json", {}).get("roles", []) if r.get("location_ok", True) and not st(f"role:{r['id']}") and same(r) not in gone][:3]
    small = [x for x in jload("careers/startups.json", {}).get("startups", []) if x.get("group") == "hiring" and not st("company:" + x["id"])][:4]
    issues = [x for x in jload("gigs/issues.json", {}).get("issues", []) if not st("issue:" + x["id"].split(":", 1)[1])][:3]
    posts = [g for g in jload("gigs/gigs.json", {}).get("gigs", []) if g.get("visible") and g.get("contact") and not st(f"gig:{g['id']}")]
    due = [v for k, v in items.items() if k.startswith("gig:") and v.get("status") in ("contacted", "bid") and _days(v.get("updated"), now) >= 3]
    late = [v for k, v in items.items() if k.startswith("role:") and v.get("status") == "applied" and _days(v.get("updated"), now) >= 7]
    earned = sum(float(e.get("amount_inr", 0)) for e in tracker.get("earnings", []) if str(e.get("date", "")).startswith(month))
    return {"ready": ready, "roles": roles, "issues": issues, "startups": small, "posts": posts[:3], "due": len(due), "late": len(late), "earned": earned}


def render(b, app_url):
    e = html.escape
    li = lambda title, sub, url=None: ("<li style='margin-bottom:10px'>" + (f"<a href='{e(url)}' style='color:#2b4c9b;font-weight:600;text-decoration:none'>{e(title)}</a>"
         if url and str(url).startswith("https://") else f"<b>{e(title)}</b>") + f"<br><span style='color:#5b6170;font-size:13px'>{e(sub)}</span></li>")
    sec = lambda h, rows: f"<h3 style='margin:24px 0 8px 0'>{h}</h3><ul style='padding-left:18px;margin:0'>{''.join(rows)}</ul>" if rows else ""
    todo = [x for x in (f"{b['due']} client follow-up{'s' if b['due'] != 1 else ''}" if b["due"] else "",
                        f"{b['late']} application{'s' if b['late'] != 1 else ''} with no news for a week" if b["late"] else "") if x]
    return f"""<div style="font-family:Inter,Segoe UI,Arial,sans-serif;max-width:620px;margin:auto;color:#22262f;background:#fbfbfd;padding:24px">
<h2 style="margin:0 0 4px 0">Good morning, {e(C.PROFILE['first_name'])}</h2>
<p style="margin:0;color:#5b6170">Earned this month: ₹{b['earned']:,.0f}.{' Waiting for you: ' + e(' and ').join(todo) + '.' if todo else ''}</p>
{sec("Jobs with answers ready", [li(j["title"], f"{j['company']} · {str(j.get('location') or '')[:60]}", j["url"]) for j in b["ready"]])}
{sec("Startups hiring for your kind of work", [li(x["name"], f"{x['roles'][0]['title']} · {x.get('city') or x.get('where') or ''}", x.get("site")) for x in b["startups"] if x.get("roles")])}
{sec("From job boards and alerts", [li(r["title"], f"{r.get('company') or ''} · {r.get('location') or ''} · {r.get('platform') or ''}", r["url"]) for r in b["roles"]])}
{sec("Automation and AI projects", [li(g["title"], f"{g.get('company') or g['source']}", g["url"]) for g in b["posts"]])}
{sec("GitHub issues to solve", [li(x["title"], f"{x['repo']} · " + (f"${x['pay_usd']:,.0f}" if x["paid"] else "unpaid, builds your profile"), x["url"]) for x in b["issues"]])}
<p style="margin-top:24px"><a href="{e(app_url)}" style="background:#2b4c9b;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none">Open Career Hub</a></p>
<p style="color:#6b7180;font-size:12px;margin-top:18px">Sent by your Career Hub.</p></div>"""


def send(html_body, subject):
    user, pw = os.environ.get("GMAIL_ADDRESS"), os.environ.get("GMAIL_APP_PASSWORD")
    to = os.environ.get("DIGEST_TO") or user
    if not (user and pw):
        print("digest: GMAIL_ADDRESS / GMAIL_APP_PASSWORD not set, skipped")
        return False
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, user, to
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
        s.login(user, pw)
        s.sendmail(user, [to], msg.as_string())
    print("digest: sent to", to)
    return True


def main(force=False):
    state = jload("gigs/state.json", {})
    now_ist = datetime.now(IST)
    today = now_ist.strftime("%Y-%m-%d")
    if not force and (now_ist.hour < C.DIGEST_HOUR_IST or state.get("digest_last_day") == today):
        print("digest: not due yet")
        return
    b = build(state)
    body = render(b, os.environ.get("APP_URL") or "https://dashboard.render.com")   # your Render link (repo variable APP_URL)
    subject = f"Career Hub {now_ist.strftime('%d %b')}: {len(b['ready'])} jobs ready, {len(b['posts'])} projects"
    if send(body, subject):
        state["digest_last_day"], state["digest_last_ts"] = today, time.time()
        os.makedirs(os.path.join(DATA_DIR, "gigs"), exist_ok=True)
        with open(os.path.join(DATA_DIR, "gigs", "state.json"), "w") as f:
            json.dump(state, f, indent=1)


if __name__ == "__main__":
    main(force="--force" in sys.argv)
