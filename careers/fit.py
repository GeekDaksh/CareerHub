"""One "fit" number per job (Dec 22 2026): should THIS person apply? The old match % only counted shared keywords, so a
warehouse 'Digital Associate' scored 100% and a 'Student Researcher' 58%. Fit adds up, out of 100:
    role 35     – is it a job you target (Settings → roles; ML / GenAI / CV count most)
    resume 25   – match % of your best resume, trusted less when the post names few skills
    level 20    – clearly open to freshers > not stated > 1–2 years
    place 12    – your cities > elsewhere in India / open remote > abroad (sponsor > relocation > not stated)
    fresh 8     – newer posts get more replies
Not eligible, too senior or "can't sponsor" = 0. Every part is returned, so the app can show why."""
import re
import time

from careers import geo
from careers.sources import INDIA

PARTS = {"role": 35, "resume": 25, "level": 20, "place": 12, "fresh": 8}
# job kinds that borrow AI / data words but aren't what an engineer targets
OFF = re.compile(r"\b(technician|support|consultant|sales|coach\w*|representative|transportation|maintenance|instructor|"
                 r"annotat\w+|data associate|digital associate|recruit\w*|account (?:manager|executive)|project manager|"
                 r"program manage\w*|product (?:manager|owner|management)|administrator|illustrator|marketing|designer|workforce|"
                 r"solution architect\w*|customer success|operator|accountant|curriculum|partnerships?)\b", re.I)
EXPERT = re.compile(r"\b(expert|specialist|sme)\b", re.I)
CAMPUS = re.compile(r"\b(campus|college intern|university grad\w*|graduate (?:engineer )?trainee|student researcher)\b", re.I)
CORE_FAMILY = {"ML Engineer / Applied Scientist": 1.0, "GenAI / LLM": 1.0, "Computer Vision": 1.0, "AI Research": 1.0,
               "Data Science": .9, "MLOps / ML Platform": .85, "Data Analytics": .6, "Data Engineering": .6,
               "Robotics / Autonomy": .5, "Software Engineering": .5}


def profile(roles, focus, catalog, cities, aliases, field="", ml_core=True):
    """Compile a person's targets once. roles/focus = names in catalog; field = free text (other profiles)."""
    rx = lambda ws: re.compile(r"\b(?:" + "|".join(re.escape(w) for w in ws) + ")", re.I) if ws else None
    words = lambda names: [w for n in names for w in catalog.get(n, [])]
    generic = {"python", "backend", "software engineer", "sde", "developer", "analytics", "business analyst"}
    top = [w for w in words([r for r in roles if r in focus]) if w not in generic]
    rest = [w for w in words([r for r in roles if r not in focus]) if w not in generic]
    f = [w for w in re.findall(r"[a-z]{4,}", field.lower()) if w not in ("engineering", "engineer", "technology", "science")]
    cs = [a for c in cities for a in aliases.get(c, [c.lower()])]
    return {"top": rx(top), "rest": rx(rest + f), "cities": rx(cs), "ml_core": ml_core, "field": bool(f)}


def role_part(j, p):
    t = re.sub(r"[_/]+", " ", str(j.get("title") or ""))
    raw = str(j.get("title") or "")
    s = 0.0
    if p["top"] and (p["top"].search(t) or p["top"].search(raw)):
        s = 1.0
    elif p["rest"] and p["rest"].search(t):
        s = .9
    fam = CORE_FAMILY.get(j.get("family"), 0) if p["ml_core"] else (0 if p["field"] else .5)
    if j.get("family") == "Software Engineering" and "ML-heavy" in (j.get("specialties") or []):
        fam = .8
    s = max(s, fam)
    if re.search(r"\bresearch\b.*\b(engineer|developer|assistant|associate|fellow)\b", t, re.I) and p["ml_core"]:
        s = max(s, .8)
    if CAMPUS.search(t):                 # a campus / student programme is worth a look in any tech family
        s = max(s, .75)
    if OFF.search(t):
        s *= .3
    elif EXPERT.search(t):
        s *= .75
    return s


def resume_part(j, match):
    n = len(j.get("skills") or [])
    if match is None:
        return .45                       # the post names too few skills to judge: neutral, never a boost
    trust = min(1.0, n / 6)              # 3 skills → half trust, 6+ → full
    return trust * match / 100 + (1 - trust) * .45


def level_part(j):
    return {"fits": 1.0, "check": .45, "stretch": .3}.get(j.get("fresher_fit"), 0)


def place_part(j, p):
    r = j.get("reach")
    if r == "abroad":
        return {"sponsors": .8, "relocation": .65}.get(j.get("visa"), .3)
    if str(r or "").startswith("remote"):
        return .85 if r == "remote-open" else .5
    return 1.0 if p["cities"] and p["cities"].search(str(j.get("location") or "")) else .7


def fresh_part(j, now):
    t = j.get("posted") or j.get("first_seen")
    d = (now - float(t)) / 86400 if t else 30
    return max(0.0, 1 - max(0, d - 2) / 45)


def score(j, p, match=None, eligible=True, now=None):
    """→ (fit 0–100, {part: points})."""
    if not eligible or j.get("fresher_fit") == "too senior" or j.get("visa") == "no":
        return 0, {}
    loc = str(j.get("location") or "")
    if j.get("reach") in (None, "india") and not INDIA.search(loc) and geo.regions(loc) == {"americas"}:
        return 0, {}                     # e.g. Jalisco, Mexico: was treated as India when no region matched
    v = {"role": role_part(j, p), "resume": resume_part(j, match), "level": level_part(j), "place": place_part(j, p),
         "fresh": fresh_part(j, now or time.time())}
    parts = {k: round(PARTS[k] * x) for k, x in v.items()}
    total = sum(PARTS[k] * x for k, x in v.items())
    if v["role"] < .35:                  # the wrong kind of job can't be rescued by a good place and a new date
        total = min(total, 40)
    return round(total), parts
