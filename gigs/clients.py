"""Direct clients: local businesses with a public phone number or email but no website, each with a message ready to send.

No marketplace, no sign-up, no bidding. The steps (every one runs by itself; YOU read the message and press send):
  1. OpenStreetMap: businesses in your areas with a phone / email and no website listed   (© OpenStreetMap contributors, ODbL)
  2. drop chains, banks, government offices, and kinds that rarely buy a small website
  3. web search: does it have its own website after all? then it is dropped too
  4. score: how much a website helps this kind of business, how easy it is to reach, area priority
  5. the message is written from facts on file only (messages() below, called by the app)

Contact details stay in the private data store. Logs carry counts only (the repo is public).
  python -m gigs.clients
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config as C  # noqa: E402
from common import trust  # noqa: E402
from gigs.sources import SESSION  # noqa: E402

DATA_DIR = os.environ.get("DATA_DIR", "data")
PATH = os.path.join(DATA_DIR, "gigs", "clients.json")
MIRRORS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]

# OSM value → (what to call it, how much a simple website helps it 0–40, what the page would do for its customers)
KINDS = {
    "clinic": ("clinic", 40, "timings, services and a tap-to-call button"),
    "doctors": ("clinic", 40, "timings, services and a tap-to-call button"),
    "dentist": ("dental clinic", 40, "treatments, timings and a tap-to-call button"),
    "veterinary": ("vet clinic", 36, "services, timings and a tap-to-call button"),
    "training": ("training institute", 38, "courses, batch timings and an enquiry form"),
    "coaching": ("coaching class", 40, "courses, batch timings and an enquiry form"),
    "tutoring": ("coaching class", 40, "courses, batch timings and an enquiry form"),
    "language_school": ("language school", 38, "courses, batch timings and an enquiry form"),
    "music_school": ("music school", 38, "courses, batch timings and an enquiry form"),
    "kindergarten": ("preschool", 36, "photos, admissions details and an enquiry form"),
    "gym": ("gym", 36, "plans, timings and an enquiry form"),
    "fitness_centre": ("gym", 36, "plans, timings and an enquiry form"),
    "hotel": ("hotel", 38, "rooms, photos, directions and direct enquiries"),
    "guest_house": ("guest house", 40, "rooms, photos, directions and direct enquiries"),
    "restaurant": ("restaurant", 28, "menu, photos, timings and directions"),
    "cafe": ("cafe", 28, "menu, photos, timings and directions"),
    "hairdresser": ("salon", 32, "services, prices and booking by phone"),
    "beauty": ("beauty salon", 32, "services, prices and booking by phone"),
    "photo": ("photo studio", 32, "a gallery, packages and an enquiry form"),
    "travel_agency": ("travel agency", 34, "tour packages and an enquiry form"),
    "optician": ("optical shop", 28, "services, brands and directions"),
    "furniture": ("furniture shop", 28, "a product gallery and enquiries"),
    "interior_decoration": ("interior design studio", 36, "a project gallery and an enquiry form"),
    "jewelry": ("jewellery shop", 26, "a product gallery and directions"),
    "boutique": ("boutique", 28, "a product gallery and enquiries"),
    "car_repair": ("garage", 26, "services, timings and a tap-to-call button"),
    "estate_agent": ("property agency", 34, "listings and an enquiry form"),
    "lawyer": ("law office", 30, "practice areas and contact details"),
    "accountant": ("accounting firm", 34, "services and an enquiry form"),
    "tax_advisor": ("tax consultancy", 34, "services and an enquiry form"),
    "architect": ("architecture studio", 34, "a project gallery and an enquiry form"),
}
TAGS = ("amenity", "shop", "office", "tourism", "leisure", "healthcare")
SKIP_NAME = re.compile(
    r"\b(bank|atm|post office|police|municipal|corporation|government|govt|zilla|gram panchayat|railway|metro|bsnl|mtnl|"
    r"mcdonald|domino|kfc|subway|starbucks|cafe coffee day|burger king|pizza hut|oyo|treebo|fabhotel|taj|marriott|novotel|"
    r"apollo|fortis|lenskart|titan|tanishq|kalyan|croma|reliance|d-?mart|lakme|jawed habib|naturals|gold'?s gym|cult|talwalkars|"
    r"euro ?kids|kidzee|byju|allen|aakash|fiitjee|vidyamandir|hospital trust|maruti|hyundai|honda|bajaj|hero)\b", re.I)
# pages about a business that are not the business's own website
DIRECTORY = {"justdial.com", "sulekha.com", "indiamart.com", "practo.com", "zomato.com", "swiggy.com", "facebook.com", "instagram.com",
             "linkedin.com", "youtube.com", "google.com", "tripadvisor.com", "tripadvisor.in", "booking.com", "agoda.com", "makemytrip.com",
             "goibibo.com", "magicpin.in", "dineout.co.in", "eazydiner.com", "restaurant-guru.in", "restaurantguru.com", "yappe.in",
             "wanderlog.com", "asklaila.com", "lybrate.com", "credihealth.com", "bajajfinservhealth.in", "urbanpro.com", "shiksha.com",
             "wikipedia.org", "openstreetmap.org", "mapcarta.com", "whatshot.in", "x.com", "twitter.com", "threads.net", "quora.com",
             "zaubacorp.com", "tofler.in", "99acres.com", "magicbricks.com", "housing.com", "hexahealth.com", "docindia.org", "drlogy.com",
             "nearbuy.com", "fresha.com", "booksy.com", "cybo.com", "yelp.com", "tradeindia.com", "exportersindia.com", "grotal.com"}
GENERIC = {"the", "and", "clinic", "dental", "dentist", "hospital", "doctor", "dr", "hotel", "restaurant", "cafe", "gym", "fitness", "salon",
           "beauty", "parlour", "school", "classes", "class", "coaching", "academy", "institute", "studio", "shop", "store", "house",
           "guest", "resort", "travels", "travel", "tours", "mumbai", "virar", "vasai", "borivali", "andheri", "malad", "kandivali",
           "bhayandar", "mira", "road", "west", "east", "care", "health", "centre", "center", "family", "bar", "food", "foods", "new",
           "sri", "shree", "shri", "sai", "india", "indian", "royal", "and", "for", "unisex", "hair"}


def _load():
    try:
        with open(PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------- 1. OpenStreetMap
def query(box):
    b = ",".join(map(str, box))
    rx = "^(" + "|".join(sorted(KINDS)) + ")$"
    has = '[~"^(phone|contact:phone|contact:mobile|contact:whatsapp|email|contact:email)$"~"."]'      # one light question per tag
    parts = [f'nwr["name"]["{tag}"~"{rx}"]{has}[!"website"][!"contact:website"]({b});' for tag in TAGS]
    return "[out:json][timeout:60];(" + "".join(parts) + ");out tags;"


def overpass(box, post=None, sleep=time.sleep):
    """Ask each free map server in turn; one being down (502 / 504 / busy) must not stop the search."""
    post = post or SESSION.post
    errors = []
    for attempt in range(2):
        for url in MIRRORS:
            try:
                r = post(url, data={"data": query(box)}, timeout=90)
                r.raise_for_status()
                d = r.json()
                if "elements" not in d or "runtime error" in str(d.get("remark", "")):
                    raise ValueError("incomplete answer")
                return d["elements"]
            except Exception as e:
                errors.append(f"{trust.domain(url)} {getattr(getattr(e, 'response', None), 'status_code', None) or type(e).__name__}")
                sleep(4)
        sleep(20)
    raise RuntimeError("all map servers failed: " + ", ".join(errors[-3:]))


# ---------------------------------------------------------------- 2. clean
def phone_of(t):
    """First usable Indian number as +91XXXXXXXXXX, and whether it's a mobile (so WhatsApp can work)."""
    raw = ";".join(str(t.get(k) or "") for k in ("contact:whatsapp", "contact:mobile", "phone", "contact:phone"))
    best = None
    for part in re.split(r"[;,/]| or ", raw):
        d = re.sub(r"\D", "", part)
        d = re.sub(r"^(0091|91(?=\d{10}$)|0(?=\d{10}$))", "", d)
        if len(d) == 10 and d[0] in "6789":
            return "+91" + d, True
        if len(d) == 10 and best is None:
            best = "+91" + d              # landline: call only
    return best, False


def email_of(t):
    m = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", str(t.get("email") or t.get("contact:email") or ""))
    return m.group(0).lower() if m else None


def lead(el, area, rank):
    t = el.get("tags") or {}
    kind = next((t[k] for k in TAGS if t.get(k) in KINDS), None)
    name = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f<>]", " ", str(t.get("name:en") or t.get("name") or ""))).strip()[:80]
    if not kind or len(name) < 3 or SKIP_NAME.search(name):
        return None
    if any(t.get(k) for k in ("website", "contact:website", "url", "brand", "brand:wikidata", "disused", "abandoned")) \
            or str(t.get("operator:type")) in ("government", "public"):
        return None
    phone, mobile = phone_of(t)
    mail = email_of(t)
    if not phone and not mail:
        return None
    label, value, page = KINDS[kind]
    s = value + (25 if mobile else 12 if phone else 0) + (10 if mail else 0) + (5 if t.get("opening_hours") else 0) + max(0, 15 - rank)
    addr = ", ".join(x for x in (t.get("addr:street"), t.get("addr:suburb") or t.get("addr:neighbourhood")) if x)[:120]
    return {"id": f"osm:{el.get('type', 'node')}/{el.get('id')}", "name": name, "kind": label, "page": page, "area": area,
            "phone": phone, "mobile": mobile, "email": mail, "address": addr, "hours": str(t.get("opening_hours") or "")[:80],
            "social": bool(t.get("contact:facebook") or t.get("contact:instagram")),
            "map": f"https://www.openstreetmap.org/{el.get('type', 'node')}/{el.get('id')}", "score": min(100, s), "web": None}


# ---------------------------------------------------------------- 3. does it have its own website after all?
def _words(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2 and w not in GENERIC]


def own_site(name, results):
    """The first search result that looks like this business's OWN site (its name is in the address), else None."""
    words = _words(name)
    for r in results:
        d = trust.domain(r.get("url"))
        if not d or any(d == x or d.endswith("." + x) for x in DIRECTORY):
            continue
        host = re.sub(r"[^a-z0-9]", "", d.rsplit(".", 1)[0].replace("www.", ""))
        if words and (sum(w in host for w in words) >= min(2, len(words)) or "".join(words[:2]) in host):
            return "https://" + d
    return None


def check_web(leads, search, limit, now):
    n = {"checked": 0, "has_site": 0, "no_answer": 0}
    for l in leads:
        if n["checked"] >= limit:
            break
        if l["web"]:
            continue
        res = search(f"{l['name']} {l['area']} {l['kind']} website")
        n["checked"] += 1
        if not res:                      # the search itself gave nothing: say 'not checked', never 'no website'
            n["no_answer"] += 1
            if n["no_answer"] >= 5 and n["no_answer"] == n["checked"]:
                break                    # search is down for this run
            continue
        site = own_site(l["name"], res)
        l["web"] = {"at": now, "site": site}
        n["has_site"] += bool(site)
    return n


# ---------------------------------------------------------------- 5. the messages (used by the app)
def messages(l, me):
    """Ready messages in English and Hinglish, plus the follow-up. Built from facts on file only: no invented clients,
    results or prices. me = {first_name, city, portfolio, price}."""
    who, link, price = me.get("first_name") or "", (me.get("portfolio") or "").strip(), str(me.get("price") or "").strip()
    city = (me.get("city") or "Mumbai").strip()
    n, k, page = l["name"], l["kind"], l["page"]
    work = f" You can see my work here: {link}" if link else ""
    cost = f" The price is ₹{price}, and you pay only after you approve the page." if price else ""
    kaam = f" Mera kaam yahan dekh sakte hain: {link}" if link else ""
    kharcha = f" Price ₹{price} hai, aur payment page pasand aane ke baad hi." if price else ""
    return {
        "subject": f"A simple website for {n}",
        "en": (f"Hello, I'm {who}, an AI and web developer from {city}. I came across {n} on the map and couldn't find a website for it. "
               f"I build simple one-page sites, and for a {k} that means {page}.{work}{cost} "
               f"Shall I make a free sample page for {n}, so you can see it before deciding?"),
        "hi": (f"Namaste, main {who}, {city} se AI aur web developer. {n} map par dekha, par website nahi mili. "
               f"Main simple one-page website banata hoon: {page}.{kaam}{kharcha} "
               f"Kya main {n} ke liye ek free sample page bana kar dikhaun?"),
        "follow_en": (f"Hello, {who} here. I wrote a few days ago about a simple website for {n}. "
                      f"Would you like to see a free sample page? If not, no problem, I won't message again."),
        "follow_hi": (f"Namaste, main {who}. Kuch din pehle {n} ki website ke baare mein message kiya tha. "
                      f"Kya free sample page dekhna chahenge? Nahi, toh koi baat nahi, phir message nahi karunga."),
        "call": (f"Hello, is this {n}? I'm {who}, a web developer from {city}. I couldn't find a website for you, so I'd like to make "
                 f"a free sample page for you to look at. Who should I send it to?"),
    }


# ---------------------------------------------------------------- run
def run(fetch=overpass, search=None, now=None):
    now = now or time.time()
    doc = _load()
    old, areas = {l["id"]: l for l in doc.get("clients", [])}, doc.get("areas", {})
    keep = dict(old)
    order = sorted(C.CLIENT_AREAS, key=lambda a: (areas.get(a, {}).get("ok_at", 0), areas.get(a, {}).get("tried", 0), list(C.CLIENT_AREAS).index(a)))
    done, began = 0, time.time()
    for a in order:
        if time.time() - began > C.CLIENT_MAX_SECONDS or done >= C.CLIENT_AREAS_PER_RUN or now - areas.get(a, {}).get("ok_at", 0) < C.CLIENT_AREA_DAYS * 86400:
            break
        done += 1
        rank = list(C.CLIENT_AREAS).index(a)
        try:
            got = [x for x in (lead(e, a, rank) for e in fetch(C.CLIENT_AREAS[a])) if x]
        except Exception as e:
            areas[a] = {**areas.get(a, {}), "error": str(e)[:120], "tried": now}
            print(f"  clients {a}: FAILED {str(e)[:120]} (last good list kept)")
            continue
        prev = [i for i, l in old.items() if l["area"] == a]
        if len(prev) >= 10 and len(got) < 0.2 * len(prev):       # a broken answer must not empty the list
            areas[a] = {**areas.get(a, {}), "error": "far fewer than last time: kept the old list", "tried": now}
            continue
        for i in prev:
            keep.pop(i, None)
        for l in got:
            l["web"] = (old.get(l["id"]) or {}).get("web")
            l["first_seen"] = (old.get(l["id"]) or {}).get("first_seen") or now
            keep[l["id"]] = l
        areas[a] = {"ok_at": now, "count": len(got)}
        print(f"  clients {a}: {len(got)} with a phone / email and no website listed")
        if fetch is overpass:
            time.sleep(6)
    seen, uniq = set(), []                                        # one business mapped twice = one lead
    for l in sorted(keep.values(), key=lambda l: -l["score"]):
        k = l["phone"] or l["email"]
        if k not in seen:
            seen.add(k)
            uniq.append(l)
    if search is None:
        from common.search import Searcher
        s = Searcher(os.path.join(DATA_DIR, "gigs", "client_search.json"), max_age_days=60)
        n = check_web([l for l in uniq], s.search, C.CLIENT_WEB_CHECKS_PER_RUN, now)
        s.save()
    else:
        n = check_web(uniq, search, C.CLIENT_WEB_CHECKS_PER_RUN, now)
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH + ".tmp", "w") as f:
        json.dump({"updated": now, "areas": areas, "clients": uniq}, f, ensure_ascii=False)
    os.replace(PATH + ".tmp", PATH)
    ready = [l for l in uniq if l["web"] and not l["web"]["site"]]
    print(f"clients: {len(uniq)} leads · web check: {n['checked']} this run, {n['has_site']} already had a site, {n['no_answer']} no answer · "
          f"{len(ready)} confirmed without a site · {sum(l['mobile'] for l in ready)} of those on a mobile number")
    return uniq


if __name__ == "__main__":
    run()
