"""GitHub issues worth solving. Two honest groups:
  paid    a named amount, in a real project (stars, age, recent work), few people on it, no pull request yet
  unpaid  open 'good first issue' / 'help wanted' in well-known AI, automation and Python projects: a merged fix is proof of work

Paid issues are strict on purpose: in Dec 2026 most open 'bounty' issues sat in throwaway repos made to bait people and bots.
  python -m gigs.issues        (counts only in the log)
"""
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config as C  # noqa: E402
from gigs.sources import SESSION, strip_html  # noqa: E402

PATH = os.path.join(os.environ.get("DATA_DIR", "data"), "gigs", "issues.json")
DAY = 86400
PAID_Q = ['commenter:app/algora-pbc is:issue is:open -linked:pr', 'label:"💎 Bounty" is:issue is:open -linked:pr',
          'label:bounty is:issue is:open no:assignee -linked:pr comments:<11', 'label:Bounty language:python is:issue is:open no:assignee -linked:pr',
          '"/bounty $" in:body,comments is:issue is:open no:assignee -linked:pr comments:<11 language:python',
          'commenter:app/opirebot is:issue is:open -linked:pr']
FREE_Q = [f'label:"{lb}" language:python is:issue is:open no:assignee -linked:pr comments:<4 {w}'
          for lb in ("good first issue", "help wanted") for w in ("llm", "agent", "rag", "automation", "scraper", "workflow", "computer vision")]
MONEY = re.compile(r"(?:US)?\$\s?(\d[\d,]*(?:\.\d+)?)\s?(k)?\b|\b(\d[\d,]*)\s?(?:USD|USDC|dollars)\b", re.I)
SKILL = re.compile(r"python|llm|\brag\b|agent|automat|n8n|scrap|workflow|vision|opencv|pytorch|embedding|langchain|langgraph|fastapi|flask|"
                   r"streamlit|whisper|transformer|dataset|\bapi\b|webhook|telegram|\bbot\b", re.I)


def ts(s):
    try:
        return datetime.strptime(str(s)[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return 0


def api(path, params=None):
    h = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    for wait in (20, 45, 0):
        r = SESSION.get("https://api.github.com/" + path, params=params, headers=h, timeout=30)
        if r.status_code in (403, 429) and wait:
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()


def amount(*texts):
    """The biggest dollar amount named, or None."""
    out = []
    for t in texts:
        for m in MONEY.finditer(str(t or "")):
            v = float((m.group(1) or m.group(3)).replace(",", "")) * (1000 if m.group(2) else 1)
            if 10 <= v <= 20000:
                out.append(v)
    return max(out) if out else None


def repo_ok(r, now, paid):
    """A real, living project? (reason it is not, or '')"""
    if r.get("archived") or r.get("fork") or r.get("disabled"):
        return "archived or a copy"
    if (r.get("stargazers_count") or 0) < (C.ISSUE_MIN_STARS_PAID if paid else C.ISSUE_MIN_STARS):
        return "too few stars"
    if now - ts(r.get("created_at")) < 180 * DAY:
        return "too new"
    if now - ts(r.get("pushed_at")) > 45 * DAY:
        return "no recent work"
    return ""


def score(i, r, paid, now):
    text = f"{i['title']} {(i.get('body') or '')[:1500]} {' '.join(r.get('topics') or [])}"
    s = min(40, 8 * len({m.lower() for m in SKILL.findall(text)}))
    s += 20 - 4 * min(5, i.get("comments") or 0)
    s += 15 if len(i.get("body") or "") > 400 else 5                 # a clearly written issue is easier to solve
    s += max(0, 15 - (now - ts(i["created_at"])) / DAY / 4)
    s += 10 if (r.get("stargazers_count") or 0) >= 2000 else 5
    return max(0, min(100, round(s)))


def collect(get=api, now=None, sleep=time.sleep):
    now = now or time.time()
    repos, out, why, errors = {}, {}, {}, 0
    for paid, queries in ((True, PAID_Q), (False, FREE_Q)):
        for q in queries:
            days = 240 if paid else 45
            since = time.strftime("%Y-%m-%d", time.gmtime(now - days * DAY))
            try:
                items = (get("search/issues", {"q": f"{q} created:>{since}", "sort": "created", "per_page": 60}) or {}).get("items", [])
            except Exception as e:
                errors += 1
                print(f"  issues search failed: {type(e).__name__}")
                continue
            sleep(2.2)                                             # GitHub allows 30 searches a minute
            for i in items:
                url = str(i.get("html_url") or "")
                if i.get("id") in out or not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/issues/\d+", url):
                    continue
                name = "/".join(url.split("/")[3:5])
                if name not in repos:
                    try:
                        repos[name] = get("repos/" + name)
                    except Exception:
                        repos[name] = {}
                r = repos[name]
                bad = repo_ok(r, now, paid) if r else "repo not readable"
                labels = [str(l.get("name")) for l in i.get("labels") or []]
                pay = None
                if not bad and paid:
                    pay = amount(*labels, i["title"])
                    if pay is None and i.get("comments"):       # the bounty bot names the amount in a comment
                        try:
                            cs = get(f"repos/{name}/issues/{i['number']}/comments", {"per_page": 30}) or []
                            pay = amount(*[c.get("body") for c in cs if (c.get("user") or {}).get("type") == "Bot"])
                        except Exception:
                            pass
                    bad = "" if pay else "no amount named"
                if bad:
                    why[bad] = why.get(bad, 0) + 1
                    continue
                out[i["id"]] = {"id": f"gh:{i['id']}", "title": strip_html(i["title"], 160), "url": url, "repo": name, "about": strip_html(r.get("description"), 160),
                                "stars": r["stargazers_count"], "language": r.get("language") or "", "paid": paid, "pay_usd": pay, "comments": i.get("comments") or 0,
                                "labels": labels[:6], "posted": ts(i["created_at"]), "body": strip_html(i.get("body"), 1800), "score": score(i, r, paid, now)}
    per, rows = {}, []
    for x in sorted(out.values(), key=lambda x: (not x["paid"], -x["score"])):       # at most 3 per project: a mix, not one repo's list
        per[x["repo"]] = per.get(x["repo"], 0) + 1
        if per[x["repo"]] <= 3:
            rows.append(x)
    return rows[:C.ISSUES_SHOWN], why, errors


def run(get=api, now=None, sleep=time.sleep):
    now = now or time.time()
    rows, why, errors = collect(get, now, sleep)
    if not rows and errors:
        print("issues: GitHub didn't answer, last good list kept")
        return None
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w") as f:
        json.dump({"updated": now, "issues": rows}, f, ensure_ascii=False)
    print(f"issues: {sum(x['paid'] for x in rows)} paid, {sum(not x['paid'] for x in rows)} unpaid shown · left out {why}")
    return rows


if __name__ == "__main__":
    run()
