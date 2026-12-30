"""Startups and small companies where you have a real chance (Dec 31 2026, rebuilt).

  python -m careers.startups find    before the collection: look for the job boards of the next batch of startups
  python -m careers.startups rank    after it: score every startup and write careers/startups.json

Where the names come from (three lists, merged): Y Combinator's public company list (India first, then companies hiring
remotely in AI / data / your sectors), the researched Indian lists in candidates.py, and the job finder's own companies.
A board is only accepted if its posts name the company or its website: short names collide ("peak", "even", "arya").

Score, out of 100 = "is it worth your time, and will a small team notice you?"
  role 35    the best open job there for you (fit score), or that they say they're hiring
  field 20   AI / ML / vision first, then your chosen sectors
  size 15    11–50 people best; over 500 is not a small company and is left out
  place 15   India or open remote > remote, country not stated > abroad
  reach 15   a named person with a good email > a person > a careers email > only a careers page
Counts only in the log (public repo)."""
import csv
import json
import os
import re
import sys
import time
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config as C  # noqa: E402
from careers import candidates as CA, classify as K, eligible as EL, fit as FIT, match as M, registry, sources as S  # noqa: E402
from common import settings as SETTINGS  # noqa: E402

DATA = os.environ.get("DATA_DIR", "data")
DIR = os.path.join(DATA, "careers")
YC = "https://yc-oss.github.io/api/companies/all.json"
FIND_PER_RUN = int(os.environ.get("STARTUP_FIND_PER_RUN", "110"))
FIND_SECONDS = float(os.environ.get("STARTUP_FIND_SECONDS", "420"))
RECHECK_D = 30                       # a startup with no board is looked at again after a month
CORE = re.compile(r"\b(ai|a\.i\.|artificial intelligence|machine learning|ml|llms?|gen ?ai|generative|computer vision|deep learning|agents?|agentic|nlp|speech|voice ai|robot\w*|autonomous|perception)\b", re.I)
BIG = SETTINGS._phrase_re(C.BIG_FIRMS)


def _json(p, d):
    try:
        with open(os.path.join(DATA, p)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _rows(p):
    try:
        with open(os.path.join(DATA, p), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def _save(p, o):
    os.makedirs(os.path.dirname(os.path.join(DATA, p)), exist_ok=True)
    with open(os.path.join(DATA, p) + ".tmp", "w") as f:
        json.dump(o, f, ensure_ascii=False)
    os.replace(os.path.join(DATA, p) + ".tmp", os.path.join(DATA, p))


def norm(n):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\((.*?)\)|\b(pvt|private|ltd|limited|inc|technologies|technology|labs)\b\.?", "", str(n or "").lower()))


def dom(u):
    u = str(u or "")
    h = urlparse(u if "://" in u else "https://" + u).netloc.lower()
    return h[4:] if h.startswith("www.") else h


# ---------------------------------------------------------------- the list of startups
def pool(yc=None):
    """{key: startup} from all three lists. order = who gets looked at first."""
    out = {}

    def add(name, order, **k):
        key = norm(name)
        if not key or BIG.search(str(name).lower()):
            return
        o = out.setdefault(key, {"name": str(name).strip()[:80], "order": order, "sources": []})
        o["order"] = min(o["order"], order)
        o["sources"] = sorted(set(o["sources"]) | {k.pop("source")})
        for a, v in k.items():
            if v not in (None, "", []) and not o.get(a):
                o[a] = v
    for c in yc if isinstance(yc, list) else []:
        if c.get("status") != "Active" or not c.get("name") or (c.get("team_size") or 0) > 500:
            continue
        where = f"{c.get('all_locations')} {c.get('regions')}"
        text = " ".join(str(x) for x in (c.get("one_liner"), c.get("tags"), c.get("industries"), c.get("subindustry"), (c.get("long_description") or "")[:500]))
        india, remote = "India" in where, bool(re.search("Remote", where))
        mine = bool(CORE.search(text) or sectors(text))
        if not (india or (c.get("isHiring") and remote and mine)):
            continue
        add(c["name"], 0 if india and c.get("isHiring") else 1 if india else 3, source="Y Combinator", site=c.get("website"), size=c.get("team_size"), what=c.get("one_liner"),
            text=text[:900], where="India" if india else "Remote", city=str(c.get("all_locations") or "").split(";")[0].split(",")[0] if india else "", hiring=bool(c.get("isHiring")),
            batch=c.get("batch"), yc=c.get("url"), slugs=[c.get("slug")])
    for c in CA.C:
        if c["region"] == "india":
            add(c["name"], 1, source="Indian startup lists", where="India", text=c["sector"], slugs=c["slugs"], sector=c["sector"])
    for r in _rows("jobs/ranked.csv"):
        if str(r.get("tier") or "")[:1] in ("1", "2"):
            add(r.get("company"), 1 if str(r["tier"]).startswith("1") else 4, source="Job finder", site=r.get("website"), what=r.get("what_they_do") or r.get("one_liner"),
                text=f"{r.get('fields')} {r.get('what_they_do')}", where="India" if str(r["tier"]).startswith("1") else "Abroad", city=r.get("city"),
                stage=r.get("last_round") or r.get("stage"), key=r.get("_key") or r.get("company"))
    return out


def sectors(text):
    t = str(text or "").lower()
    return [s for s, ws in C.SECTOR_CATALOG.items() if any(re.search(r"\b" + re.escape(re.sub(r"\b(ai|startup|tech)\b", "", w.lower()).strip()) + r"\b", t)
                                                          for w in ws if len(re.sub(r"\b(ai|startup|tech)\b", "", w.lower()).strip()) > 4)]


# ---------------------------------------------------------------- find their job boards
def variants(s):
    base = s["name"].lower()
    v = [x for x in s.get("slugs") or [] if x] + [re.sub(r"[^a-z0-9]", "", base), re.sub(r"[^a-z0-9]+", "-", base).strip("-"), dom(s.get("site")).split(".")[0]]
    return [x for i, x in enumerate(v) if x and len(x) > 1 and x not in v[:i]][:3]


def _raw(ats, slug, get):
    """(jobs, all their text) of one public board, or None."""
    if ats == "ashby":
        d = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        js = d.get("jobs") or []
        return js, " ".join(f"{j.get('title')} {j.get('descriptionPlain') or ''}"[:4000] for j in js[:6])
    if ats == "greenhouse":
        d = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", params={"content": "true"})
        js = d.get("jobs") or []
        return js, " ".join(f"{j.get('title')} {j.get('company_name') or ''} {j.get('content') or ''}"[:4000] for j in js[:6])
    if ats == "lever":
        js = get(f"https://api.lever.co/v0/postings/{slug}", params={"mode": "json"})
        if not isinstance(js, list):
            return None
        return js, " ".join(f"{j.get('text')} {j.get('descriptionPlain') or ''} {j.get('additionalPlain') or ''}"[:4000] for j in js[:6])
    d = get(f"https://apply.workable.com/api/v1/widget/accounts/{slug}", params={"details": "true"})
    return d.get("jobs") or [], f"{d.get('name')} " + " ".join(str(j.get("description") or "")[:3000] for j in (d.get("jobs") or [])[:6])


def is_theirs(s, text):
    """The posts must name the company (whole word, its capitals) or its website."""
    d = dom(s.get("site"))
    if d and d in text.lower():
        return True
    n = re.sub(r"\s*\(.*?\)", "", s["name"]).strip()
    return bool(re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text)) and (len(n) > 4 or n != n.lower())


def find(now=None, get=None, yc=None):
    now, get, t0 = now or time.time(), get or S.cget, time.time()
    if yc is None:
        c = _json("careers/yc.json", {})
        if now - c.get("at", 0) > 3 * 86400:
            try:
                keep = ("name", "slug", "website", "all_locations", "long_description", "one_liner", "team_size", "industries", "subindustry", "tags", "isHiring", "batch", "status", "regions", "url")
                c = {"at": now, "list": [{k: x.get(k) for k in keep} for x in get(YC) if x.get("status") == "Active"]}
                _save("careers/yc.json", c)
            except Exception as e:
                print("startups: the YC list didn't answer, last copy used:", type(e).__name__)
        yc = c.get("list", [])
    P, known = pool(yc), _json("careers/startup_boards.json", {})
    built_in = {norm(c["name"]) for c in registry.CANDIDATES if c["ats"] not in ("link", "websearch")}
    todo = sorted((k for k in P if k not in built_in and now - known.get(k, {}).get("at", 0) > RECHECK_D * 86400), key=lambda k: (P[k]["order"], known.get(k, {}).get("at", 0), k))
    tried = found = wrong = 0
    for k in todo[:FIND_PER_RUN]:
        if time.time() - t0 > FIND_SECONDS:
            break
        tried += 1
        s, hit, busy = P[k], None, False
        for slug in variants(s):
            for ats in ("ashby", "greenhouse", "lever", "workable"):
                if not S.robots_allowed(S.api_url({"ats": ats, "slug": slug}))[0]:
                    continue
                try:
                    r = _raw(ats, slug, get)
                except Exception as e:
                    busy = busy or getattr(getattr(e, "response", None), "status_code", 404) in (429, 500, 502, 503)
                    continue
                if not r or not r[0]:
                    continue
                if is_theirs(s, r[1]):
                    hit = {"ats": ats, "slug": slug, "jobs": len(r[0])}
                    break
                wrong += 1
            if hit:
                break
        if hit or not busy:
            known[k] = {"at": now, **(hit or {})}
            found += bool(hit)
    _save("careers/startup_boards.json", {k: v for k, v in known.items() if k in P or v.get("ats")})
    # hand the boards to the normal collector (it reads the whole board, with every usual check)
    store = _json("careers/boards.json", {})
    B = store.setdefault("boards", {})
    n = 0
    for k, v in known.items():
        if v.get("ats") and k in P and v.get("jobs", 0) <= 200:
            b = B.setdefault(f"{v['ats']}:{v['slug'].lower()}", {"ats": v["ats"], "slug": v["slug"], "first_seen": now, "owners": [], "hits": 0})
            b.update(name=P[k]["name"], last_hit=now, startup=k)
            if "daksh" not in b["owners"]:
                b["owners"].append("daksh")
            n += 1
    _save("careers/boards.json", store)
    print(f"startups: {len(P)} known · looked for {tried} job boards, found {found}, {wrong} turned out to be another company's · {n} boards in total · {max(0, len(todo) - tried)} still to look for")
    return known


# ---------------------------------------------------------------- score
def size_part(n):
    try:
        n = int(float(n))
    except (TypeError, ValueError):
        return .55
    return .8 if n <= 10 else 1.0 if n <= 50 else .8 if n <= 200 else .4 if n <= 500 else 0


def contact_part(p):
    g = [str(c.get("email_grade") or "")[:1] for c in p]
    if any(x in "AB" for x in g if x):
        return 1.0
    return .7 if any(c.get("linkedin") or c.get("email") for c in p) else 0


def score(s, roles, people, careers_email=None):
    """→ (0–100, {part: points}). roles = [{'fit', 'level', 'reach'}] open there now."""
    best = max((r["fit"] for r in roles), default=0)
    role = best / 100 if best >= 50 else .3 if roles else .25 if s.get("hiring") else 0
    text = f"{s.get('text')} {s.get('what')} {s.get('sector')}"
    field = 1.0 if CORE.search(text) else .75 if set(sectors(text)) & set(C.DEFAULT_SETTINGS["main_sectors"]) else .5 if sectors(text) else .2
    reaches = {r.get("reach") for r in roles}
    place = 1.0 if s.get("where") == "India" or "india" in reaches else .85 if "remote-open" in reaches else .5 if s.get("where") == "Remote" or "remote-unclear" in reaches else .2
    reach = max(contact_part(people), .5 if careers_email else 0, .3 if s.get("site") else 0)
    v = {"role": 35 * role, "field": 20 * field, "size": 15 * size_part(s.get("size")), "place": 15 * place, "reach": 15 * reach}
    return round(sum(v.values())), {k: round(x) for k, x in v.items()}


def open_roles(now):
    """{company key: [role]} from company boards (app.json) and from job sites (roles.json), each with YOUR fit score."""
    s = SETTINGS.load_from(_json("settings/settings.json", None))
    fp = FIT.profile(s["roles"], C.ROLE_FOCUS, C.ROLE_CATALOG, SETTINGS.cities(s), C.CITY_ALIASES)
    have = [M.skills_in(r.get("text", ""), implied=True) for r in _json("resumes/resumes.json", {}).get("resumes", [])]
    out, sizes = {}, {}

    def put(company, k, j):
        if j.get("fresher_fit") not in ("fits", "check"):
            return
        t = j.get("posted") or j.get("first_seen")
        if t and now - float(t) > C.MAX_JOB_AGE_DAYS * 86400:
            return
        m = max([M.quick(j.get("skills") or [], h) or 0 for h in have] or [0]) or None
        f, _ = FIT.score(j, fp, m, EL.check(j, C.PROFILE.get("degree"), C.PROFILE.get("grad_year"))["ok"], now)
        if f:
            out.setdefault(norm(company), []).append({"k": k, "title": j["title"], "loc": j.get("location") or "", "fit": f, "level": j["fresher_fit"], "reach": j.get("reach"), "at": t})
    for j in _json("careers/app.json", {}).get("jobs", []):
        if j.get("company_tier") == "Startup":
            sizes[norm(j["company"])] = sizes.get(norm(j["company"]), 0) + 1
            put(j["company"], "job:" + j["id"], j)
    from careers.boards import reach
    for r in _json("roles/roles.json", {}).get("roles", []):
        if r.get("company") and r.get("company_type") != "big" and r.get("location_ok", True):
            j = {**r, "location": r.get("location") or "", "kind_hint": ""}
            j.update(K.classify(j))
            j["skills"], j["reach"] = M.job_skills(j), reach(r.get("location")) or "india"
            put(r["company"], "role:" + r["id"], j)
    return out, sizes


def rank(now=None, yc=None):
    now = now or time.time()
    P = pool(yc if yc is not None else _json("careers/yc.json", {}).get("list", []))
    roles, sizes = open_roles(now)
    people, plan = {}, {}
    for c in _rows("jobs/contacts.csv"):
        if str(c.get("key_contact")) == "True":
            people.setdefault(norm(c.get("company")), []).append(c)
    for p in _rows("jobs/outreach_plan.csv"):
        plan[norm(p.get("company"))] = p
    for c in registry.CANDIDATES:                       # researched startups that are built in
        if c["tier"] == "Startup":
            P.setdefault(norm(c["name"]), {"name": c["name"], "sources": ["Researched"], "where": "India", "text": c.get("sector", ""), "sector": c.get("sector"), "site": c.get("search_url")})
    roster = {norm(c["name"]): c for c in registry.CANDIDATES}
    for k, rs in roles.items():                         # small companies we only know from a good open role
        if k not in P and k not in roster and max(r["fit"] for r in rs) >= 60:
            P[k] = {"name": None, "sources": ["Found through a job post"], "where": "", "text": " ".join(r["title"] for r in rs[:5])}
    names = {}
    for j in _json("careers/app.json", {}).get("jobs", []) + _json("roles/roles.json", {}).get("roles", []):
        names.setdefault(norm(j.get("company")), j.get("company"))
    out = []
    for k, s in P.items():
        name = s["name"] or names.get(k)
        if not name or BIG.search(str(name).lower()) or sizes.get(k, 0) > 150 or (k in roster and roster[k]["tier"] != "Startup"):
            continue
        rs = sorted(roles.get(k, []), key=lambda r: -r["fit"])
        pl = plan.get(k, {})
        sc, parts = score(s, rs, people.get(k, []), pl.get("careers_email") or pl.get("general_email"))
        near = {r.get("reach") for r in rs}
        if not s.get("where"):
            s["where"] = "India" if "india" in near else "Remote" if near & {"remote-open", "remote-unclear"} else "Abroad" if near else ""
        good = [r for r in rs if r["fit"] >= 55]
        if not good and (sc < 45 or s.get("where") == "Abroad"):
            continue
        out.append({"id": k, "name": name, "what": str(s.get("what") or "")[:300], "city": s.get("city") or "", "where": s.get("where") or "", "size": s.get("size"), "stage": s.get("stage") or "",
                    "batch": s.get("batch") or "", "site": s.get("site") or "", "yc": s.get("yc") or "", "sector": s.get("sector") or ", ".join(sectors(f"{s.get('text')} {s.get('what')}")[:3]),
                    "hiring": bool(s.get("hiring") or rs), "sources": s["sources"], "score": sc, "parts": parts, "group": "hiring" if good else "write", "roles": rs[:8],
                    "key": s.get("key") or pl.get("_key") or pl.get("company") or "", "people": len(people.get(k, []))})
    out.sort(key=lambda x: (-x["score"], x["name"]))
    h, w = [x for x in out if x["group"] == "hiring"][:200], [x for x in out if x["group"] == "write"][:200]
    _save("careers/startups.json", {"updated": now, "startups": h + w})
    print(f"startups: {len(h)} hiring for your kind of work ({sum(x['where'] == 'India' for x in h)} in India, {sum(len(x['roles']) for x in h)} roles) · {len(w)} worth writing to ({sum(x['people'] > 0 for x in w)} with a named person)")
    return h + w


if __name__ == "__main__":
    {"find": find, "rank": rank}[sys.argv[1] if len(sys.argv) > 1 else "rank"]()
