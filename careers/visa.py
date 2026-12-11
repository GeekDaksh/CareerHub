"""Does a job abroad say it sponsors a work visa? Read from the job's own text (Dec 2026).
  "sponsors"   – says it sponsors / supports visas (or names a sponsored route such as the EU Blue Card)
  "relocation" – offers relocation help, no visa wording either way
  "no"         – says it can't sponsor, or that you must already have the right to work there
  "unknown"    – says nothing
"no" wins over the others: a post that says "relocation support, but no visa sponsorship" is "no"."""
import re

NO = re.compile(
    r"(?:(?:no|not|unable to|cannot|can't|can ?not|do not|don't|does not|doesn't|will not|won't|are not able to|"
    r"is not able to)\s+(?:currently\s+)?(?:able to\s+)?(?:provide|offer|support|sponsor|be sponsoring|consider sponsoring)?\s*"
    r"(?:work\s+)?(?:visa|immigration)?\s*sponsor(?:ship|ing)?)"
    r"|(?:without (?:the need for |requiring )?(?:visa |work permit |immigration )?sponsorship)"
    r"|(?:sponsorship (?:is )?not (?:available|provided|offered|possible))"
    r"|(?:must (?:already )?(?:have|hold|possess) (?:the |a |full |valid |existing )*(?:right|authori[sz]ation|permission|permit|eligibility) to work)"
    r"|(?:must (?:already )?(?:have|hold|possess) (?:a |the |valid |current )*(?:work permit|work visa|residence permit))"
    r"|(?:(?:already )?(?:have|hold) (?:the |a |full )*(?:right|authori[sz]ation) to work in (?:the )?(?:uk|eu|us|europe|"
    r"germany|netherlands|ireland|australia|singapore|japan|uae|country)[^.]{0,40}(?:required|is a must|mandatory))"
    r"|(?:(?:eu|eea|uk|australian|singapore) (?:citizenship|citizens? only|work permit (?:is )?required|passport (?:is )?required))"
    r"|(?:only (?:consider|accept|hire) (?:candidates|applicants) (?:who are )?(?:already )?(?:based|located|residing|eligible to work) in)"
    r"|(?:(?:currently )?enrolled (?:at|in) a (?:university|school|college) (?:in|within) (?:the )?(?:uk|eu|us|germany|netherlands|"
    r"australia|singapore|japan|europe|country))",
    re.I)
YES = re.compile(
    r"(?:visa sponsorship (?:is |will be )?(?:available|provided|offered|possible|supported))"
    r"|(?:(?:we|will|can|happy to|able to|do) (?:\w+ ){0,2}sponsor (?:your |a |the |work |employment )*(?:visa|work permit|blue card))"
    r"|(?:(?:offer|provide|support|help with|assist with|including|includes?) (?:\w+ ){0,3}(?:visa|work permit|immigration) "
    r"(?:sponsorship|support|process|application|assistance))"
    r"|(?:(?<!require )(?<!requires )(?<!need )\bvisa (?:support|assistance)\b)"
    r"|(?:blue card|skilled worker visa|tech\.?pass|employment pass sponsorship|highly skilled migrant)",
    re.I)
RELOC = re.compile(r"\brelocation (?:support|package|assistance|bonus|help|allowance|budget)|\bhelp (?:you )?relocat|"
                   r"\brelocation (?:is )?(?:offered|provided|available)", re.I)


def status(text):
    t = str(text or "")
    if NO.search(t):
        return "no"
    if YES.search(t):
        return "sponsors"
    if RELOC.search(t):
        return "relocation"
    return "unknown"
