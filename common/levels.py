"""Experience level from a job title (+ description if we have it). Fixed rule: only fresher / entry-level."""
import re

ENTRY = re.compile(r"\b(intern|internship|fresher|freshers|graduate|grad|new[- ]grad|entry[- ]level|junior|jr\.?|"
                   r"trainee|apprentice|campus|early[- ]career|associate engineer|associate data|associate ml|"
                   r"associate software|level 1|sde[- ]?(?:1|i)\b|engineer i\b|analyst i\b|0\s*[-–]\s*[12]\s*(?:years|yrs))\b", re.I)
SENIOR = re.compile(r"\b(senior|sr\.?|staff|principal|lead(?!\s*gen)|manager|director|head|vp|vice president|chief|"
                    r"architect|distinguished|fellow|sde[- ]?(?:2|3|ii|iii)\b|engineer (?:ii|iii|iv)\b|"
                    r"scientist (?:ii|iii)\b|l[4-9]\b|mts\s*[2-4])\b", re.I)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:[-–]|to)?\s*(?:\d{1,2}\s*)?\+?\s*(?:years|yrs)\.?\s*(?:of\s+)?(?:\w+\s+){0,3}"
                   r"(?:experience|exp\b)", re.I)
MIN_YEARS = re.compile(r"(?:minimum|min\.?|at least)\s*(?:of\s*)?(\d{1,2})\s*\+?\s*(?:years|yrs)", re.I)


YEARS_EXT = [re.compile(r"(\d{1,2})\s*\+?\s*(?:years|yrs)['’]?\s*(?:of\s+)?(?:\w+\s+){0,4}(?:experience|exp\b)", re.I),
             re.compile(r"experience\s*(?:of|:|-)?\s*(\d{1,2})\s*\+?\s*(?:[-–]|to)?\s*(?:\d{1,2}\s*)?(?:years|yrs)", re.I),
             re.compile(r"(\d{1,2})\s*\+\s*(?:years|yrs)\b", re.I)]
SENIOR_EXT = re.compile(r"\b(experienced|team lead|tech lead|supervisor|head of|lead (?:engineer|developer|data|ml|software|scientist))\b", re.I)
SENIOR_DESC = re.compile(r"\b(seasoned|extensive (?:professional |industry )?experience|proven track record|deep expertise|"
                         r"significant (?:professional )?experience)\b", re.I)


def level(title, desc="", opts=None):
    """'entry' (fresher/junior/intern), 'senior' (hide), or 'not stated' (shown, marked 'check level').
    opts = config.LEVEL-style switches (defaults: config)."""
    if opts is None:     # no silent fallback (see trust.scam_reasons)
        import config as _C
        opts = _C.LEVEL
    lv = _level(title, desc, opts)
    if lv == "not stated" and opts.get("hide_not_stated"):
        return "senior"
    return lv


ROLE_AFTER_STAFF = re.compile(r"^\s*(engineer|scientist|developer|software|data|ml|machine|research|product|designer|"
                              r"architect|analyst|backend|frontend|platform|security|site)", re.I)
JUNIOR_BEFORE = re.compile(r"(assistant|asst\.?|associate|junior|jr\.?|deputy|to the|to our|of the)\s+(\w+\s+){0,2}$", re.I)


def senior_hit(t, opts):
    for m in SENIOR.finditer(t):
        w = m.group(0).lower()
        if w == "staff" and opts.get("staff_needs_role") and not ROLE_AFTER_STAFF.match(t[m.end():]):
            continue
        if opts.get("assistant_not_senior") and w in ("manager", "director", "head", "chief", "lead") \
                and JUNIOR_BEFORE.search(t[:m.start()]):
            continue
        return True
    return bool(opts.get("senior_words_ext") and SENIOR_EXT.search(t))


def _level(title, desc, opts):
    t = str(title or "")
    if re.search(r"\bintern(ship)?\b", t, re.I):
        return "entry"
    if opts.get("entry_words_win") and ENTRY.search(t):
        y, _ = required_years(str(desc or "")[:12000])    # Dec 19: 'Junior Data Engineer' asking 3+ years is not entry
        return "senior" if y is not None and y > opts.get("max_years_entry", 0) else "entry"
    if senior_hit(t, opts):
        return "senior"
    if ENTRY.search(t):
        return "entry"
    d = str(desc or "")[:12000]
    y0, _ = required_years(d)
    if (y0 is None or y0 == 0) and re.search(r"\b0\s*(?:[-–]|to)\s*[123]\s*(?:years|yrs)|\bfreshers?\b|\bno experience required\b|\bentry[- ]level\b", d, re.I):
        return "entry"
    y, _ = required_years(d)
    if y is not None:                          # the largest requirement decides (Dec 19 fix: it was the smallest)
        return "senior" if y > opts.get("max_years_entry", 0) else "entry"
    if opts.get("senior_from_desc") and SENIOR_DESC.search(d):
        return "senior"
    return "not stated"


def min_years(desc):
    """Smallest 'N years of experience' the description asks for (None if it never says). Uses the accepted
    patterns from the improvement loop (YEARS, MIN_YEARS, YEARS_EXT) and '0-2 years' style ranges."""
    d = str(desc or "")[:6000]
    if re.search(r"\b0\s*(?:[-–]|to)\s*\d\s*(?:years|yrs)", d, re.I):
        return 0
    yrs = [int(m.group(1)) for m in YEARS.finditer(d)] + [int(m.group(1)) for m in MIN_YEARS.finditer(d)]
    yrs += [int(m.group(1)) for rx in YEARS_EXT for m in rx.finditer(d)]
    yrs += [int(m.group(1)) for m in re.finditer(r"(?:minimum|min\.?|at least)\s*(?:of\s*)?(\d{1,2})\s*\+?\s*(?:years?|yrs?)\b", d, re.I)]
    yrs += [int(m.group(1)) for m in re.finditer(r"\b(\d{1,2})\s*\+?\s*(?:years?|yrs?)\s*(?:of\s+)?(?:\w+\s+){0,4}experience", d, re.I)]
    yrs = [y for y in yrs if y < 30]
    return min(yrs) if yrs else None


_NUM = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
        "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15}
_N = r"(\d{1,2}|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen)"
# "5+ years of …experience", "8 plus years of experience", "minimum 8-year experience", "1–3 years experience",
# "two (2) years of experience", "experience: 3-5 years", "at least 4 years in …"  (the number is the LOWER bound)
_REQ = [
    re.compile(r"(?:\[\s*)?\+?" + _N + r"\s*(?:\(\d{1,2}\)\s*)?(?:\+|\s*plus|\s*or more)?\s*\]?\s*(?:(?:[-–]|to)\s*\d{1,2}\s*\+?\s*)?[- ]?(?:years?|yrs?)(?:\(s\))?['’]?"
               r"\s*(?:of\s+)?(?:[\w/&,()-]+\s+){0,12}?(?:experience|exp\b|work(?:ing)?\b|industry)", re.I),
    re.compile(r"experience\s*(?:of|:|-|–)?\s*(?:minimum|min\.?|at least)?\s*(?:of\s*)?\+?" + _N + r"\s*\+?\s*(?:(?:[-–]|to)\s*\d{1,2}\s*)?(?:years?|yrs?)", re.I),
    re.compile(r"(?:minimum|min\.?|at least)\s*(?:of\s*)?" + _N + r"\s*\+?\s*[- ]?(?:years?|yrs?)", re.I),
    re.compile(r"(?:typically has|requires?|with)\s+" + _N + r"\s*(?:[-–]|to)\s*\d{1,2}\s*(?:years?|yrs?)", re.I),
    # degree + years: "BE +10 years / M.Tech +8 years", "Bachelor's with 3 years", "B.Tech and 2 yrs"
    re.compile(r"\b(?:b\.?\s?e|b\.?\s?tech|b\.?\s?s|bachelor'?s?(?: degree)?|m\.?\s?tech|m\.?\s?s|master'?s?(?: degree)?)\s*"
               r"(?:\+|with|and|&|plus)\s*" + _N + r"\s*\+?\s*(?:years?|yrs?)", re.I),
    # a range anywhere: "• 2–5 years in DevOps, SRE" (not a contract length)
    re.compile(r"(\d{1,2})\s*(?:[-–]|to)\s*\d{1,2}\s*(?:years?|yrs?)\b(?!\s+(?:contract|duration|program|programme|tenure|fixed))", re.I),
    # bullet style without the word 'experience': "- 4+ years designing digital products", "3+ yrs building APIs"
    re.compile(r"(\d{1,2})\s*\+\s*(?:years?|yrs?)\b(?!\s+(?:of\s+)?(?:history|legacy|heritage|innovation|excellence|"
               r"in business|of operations|old|of age|of service to|serving|of trust|of research at))", re.I),
]
_RANGE = re.compile(r"(\d{1,2})\s*(?:[-–]|to)\s*(\d{1,2})\s*(?:or more\s*)?\+?\s*(?:years?|yrs?)", re.I)


# "less than two years", "under 2 years", "up to five years", "zero to three years", "0-2 years": open to freshers
OPEN = re.compile(r"\b(?:less than|under|up to|upto|max(?:imum)?\.? of|zero to|0\s*(?:[-–]|to))\s*(?:\d{1,2}|one|two|three|four|five)?\s*"
                  r"(?:[-–]|to)?\s*(?:\d{1,2}|one|two|three|four|five)?\s*(?:years?|yrs?)\b", re.I)


_MONTHS = re.compile(r"(\d{1,2})\s*(?:\+|\s*(?:[-–]|to)\s*\d{1,2})?\s*months?\s*(?:of\s+)?(?:[\w/&,()-]+\s+){0,6}?(?:work\s+)?(?:experience|exp\b)", re.I)


def required_years(desc):
    """Years of experience the post REQUIRES, read the way a fresher needs it (Dec 19 2026 fix):
    the LARGEST requirement wins. 'Bachelor's + 5 years of software development, and 1 year of design' needs 5,
    not 1 (the old rule took the smallest and showed such jobs as entry-level). Ranges count by their lower end
    ('1-3 years' = 1, '0-2 years' = 0). Numbers in words count ('two years'). Only mentions tied to experience /
    work count, so 'over the next three years' does not. → (years or None, the matching text)."""
    d = str(desc or "")[:12000]
    best, ev = None, ""
    for rx in _REQ:
        for m in rx.finditer(d):
            if OPEN.search(d[max(0, m.start() - 22):m.end()]):
                best, ev = (0, m.group(0)[:80]) if best is None else (best, ev)
                continue                 # 'less than two years of experience' = freshers welcome
            g = m.group(1).lower()
            y = _NUM.get(g, None) if not g.isdigit() else int(g)
            rg = _RANGE.search(m.group(0))
            if rg:                       # a range counts by its lower end ('6 - 5 years' typo → 5)
                y = min(int(rg.group(1)), int(rg.group(2)))
            if y is None or y >= 20:
                continue
            if re.search(r"(?<!non-)(?<!non )\bintern(ship)?s?\b", m.group(0) + d[m.end():m.end() + 45], re.I):
                continue                 # '2+ years of internship or relevant work': internships count, fine for a fresher
            if best is None or y > best:
                best, ev = y, m.group(0)[:80]
    for m in _MONTHS.finditer(d):          # "12-24 months of work experience" = 1 year
        if re.search(r"(?<!non-)(?<!non )\bintern(ship)?s?\b", m.group(0), re.I):
            continue
        y = int(m.group(1)) // 12
        if best is None or y > best:
            best, ev = y, m.group(0)[:80]
    return best, ev


def allowed(lvl):
    return lvl in ("entry", "not stated")
