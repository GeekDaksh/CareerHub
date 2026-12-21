"""Which automation / AI forums let a program read their 'hiring' posts? Checks robots.txt first. Counts only (public repo).
python -m gigs.probe   (GitHub: probe.yml mode=gigs)"""
import re
import time
from urllib.robotparser import RobotFileParser

from gigs.sources import SESSION, UA

SITES = ["community.n8n.io", "community.make.com", "forum.bubble.io", "community.openai.com", "discuss.huggingface.co", "forum.cursor.com",
         "community.latenode.com", "forum.langchain.com", "community.flowiseai.com", "community.pipedream.com", "community.activepieces.com",
         "forum.obsidian.md", "community.retool.com", "community.glideapps.com", "forum.weweb.io", "community.flutterflow.io", "discuss.streamlit.io",
         "community.home-assistant.io", "forum.arduino.cc", "discourse.webflow.com", "community.airtable.com", "meta.discourse.org", "discuss.ai.google.dev"]
WANT = re.compile(r"job|hir(e|ing)|freelanc|marketplace|gig|paid|work", re.I)


def allowed(site, path):
    r = SESSION.get(f"https://{site}/robots.txt", timeout=20)
    if r.status_code in (404, 410):
        return True
    r.raise_for_status()
    p = RobotFileParser()
    p.parse(r.text.splitlines())
    return p.can_fetch(UA["User-Agent"], f"https://{site}{path}")


if __name__ == "__main__":
    for s in SITES:
        try:
            if not allowed(s, "/site.json"):
                print(f"PROBE|{s}|robots.txt says no")
                continue
            d = SESSION.get(f"https://{s}/site.json", timeout=25)
            cats = [c for c in d.json().get("categories", []) if WANT.search(c["name"] + " " + c["slug"])]
            for c in cats[:5]:
                p = f"/c/{c['slug']}/{c['id']}/l/latest.json"
                if not allowed(s, p):
                    print(f"PROBE|{s}|{c['name']}|robots.txt says no")
                    continue
                t = SESSION.get(f"https://{s}{p}", timeout=25).json()["topic_list"]["topics"]
                new = [x for x in t if time.time() - time.mktime(time.strptime(x["created_at"][:19], "%Y-%m-%dT%H:%M:%S")) < 45 * 86400]
                hire = [x for x in new if not re.search(r"for hire|available|open to work|looking for (work|opportunit)", x["title"], re.I)]
                print(f"PROBE|{s}|{c['name']} id {c['id']} slug {c['slug']}|{len(t)} listed, {len(new)} from last 45 days, {len(hire)} not 'for hire' ads")
                time.sleep(2)
            if not cats:
                print(f"PROBE|{s}|no hiring category")
        except Exception as e:
            print(f"PROBE|{s}|FAILED {type(e).__name__} {str(e)[:80]}")
