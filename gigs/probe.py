"""Which paid-work sources let you contact the client DIRECTLY, with no marketplace sign-up? Counts only (public repo).
python -m gigs.probe   (GitHub: probe.yml mode=gigs)"""
import re
import time
from collections import Counter

from gigs.sources import SESSION, get, strip_html

EMAIL = re.compile(r"[\w.+-]+\s*(?:@|\(at\)|\[at\]| at )\s*[\w-]+\s*(?:\.|\(dot\)|\[dot\]| dot )\s*\w{2,}", re.I)
AREAS = {"Vasai-Virar": (19.33, 72.76, 19.50, 72.90), "Borivali-Mira Road": (19.21, 72.82, 19.31, 72.89),
         "Andheri-Bandra": (19.04, 72.81, 19.14, 72.88)}


def step(name, fn):
    try:
        print(f"PROBE|{name}|{fn()}", flush=True)
    except Exception as e:
        print(f"PROBE|{name}|FAILED {type(e).__name__}: {str(e)[:120]}", flush=True)


def osm(box):
    b = ",".join(map(str, box))
    q = ('[out:json][timeout:60];(nwr["name"]["shop"](%s);nwr["name"]["amenity"~"clinic|doctors|dentist|restaurant|cafe|'
         'school|college|training|coaching|gym|language_school|music_school"](%s);nwr["name"]["office"](%s);'
         'nwr["name"]["leisure"="fitness_centre"](%s);nwr["name"]["tourism"~"hotel|guest_house"](%s););out tags;') % (b, b, b, b, b)
    r = SESSION.post("https://overpass-api.de/api/interpreter", data={"data": q}, timeout=90)
    r.raise_for_status()
    els = [e.get("tags", {}) for e in r.json().get("elements", [])]
    has = lambda t, *k: any(t.get(x) for x in k)
    web = lambda t: has(t, "website", "contact:website", "url")
    tel = lambda t: has(t, "phone", "contact:phone", "contact:mobile", "contact:whatsapp")
    mail = lambda t: has(t, "email", "contact:email")
    lead = [t for t in els if not web(t) and (tel(t) or mail(t))]
    kinds = Counter(t.get("amenity") or t.get("shop") or t.get("office") or t.get("tourism") or t.get("leisure") for t in lead)
    return (f"{len(els)} businesses, {sum(map(web, els))} with website, {sum(map(tel, els))} with phone, {sum(map(mail, els))} with email, "
            f"{len(lead)} have phone/email but NO website; {dict(kinds.most_common(6))}")


def hn(query, title):
    d = get("https://hn.algolia.com/api/v1/search_by_date", params={"tags": "story,author_whoishiring", "query": query, "hitsPerPage": 10})
    s = next((h for h in d.get("hits", []) if title in (h.get("title") or "").lower()), None)
    if not s:
        return "no thread; titles: " + " / ".join((h.get("title") or "")[:50] for h in d.get("hits", [])[:4])
    kids = get(f"https://hn.algolia.com/api/v1/items/{s['objectID']}").get("children") or []
    t = [strip_html(c.get("text"), 3000) for c in kids if c.get("text")]
    want = [x for x in t if re.search(r"seeking freelancer", x[:200], re.I)] if "freelancer" in title else \
           [x for x in t if re.search(r"\b(contract|part[- ]?time|freelance|intern)", x, re.I)]
    rem = [x for x in want if re.search(r"remote", x, re.I) and not re.search(r"\b(us|usa|uk|eu|canada)[- ]only|remote \((?:us|eu|uk)", x, re.I)]
    return f"{s['title']}: {len(t)} posts, {len(want)} relevant, {len(rem)} remote, {sum(bool(EMAIL.search(x)) for x in rem)} of those give an email"


def bounties():
    out = []
    since = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 45 * 86400))
    for lang in ("python", "jupyter-notebook", "typescript"):
        d = get("https://api.github.com/search/issues", params={
            "q": f'label:"💎 Bounty" state:open is:issue no:assignee language:{lang} created:>{since}', "per_page": 100})
        it = d.get("items") or []
        out.append(f"{lang}: {d.get('total_count')} open ({sum(i['comments'] <= 5 for i in it)} with ≤5 comments)")
        time.sleep(7)
    return "; ".join(out)


if __name__ == "__main__":
    for n, box in AREAS.items():
        step("OSM " + n, lambda: osm(box))
        time.sleep(8)
    step("HN freelancer", lambda: hn("freelancer seeking freelancer", "seeking freelancer"))
    step("HN hiring", lambda: hn("who is hiring", "who is hiring"))
    step("GitHub bounties", bounties)
