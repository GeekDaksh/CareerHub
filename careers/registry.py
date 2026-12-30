"""Companies whose OWN careers sites Career Hub reads, in priority order: FAANG+ → big tech → finance & payments →
Indian tech companies → Indian IT services → international (visa-sponsoring) → researched startups.
2026-12-11: international companies, more Indian companies and researched startups added from careers/candidates.py
after careers/find.py confirmed each board on GitHub's servers (robots.txt read first).

tier:   "FAANG+" | "Big tech" | "Finance & payments" | "India major" | "Indian IT services" | "International" | "Startup"
sector: optional (AI / ML, Bio / health AI, Drones / defence / space / quantum, …) — shown as a tag
ats:    connector in careers/sources.py, or "link" = official search link only (not collected automatically:
        the site forbids it in robots.txt or needs a login)
Verified 2026-11-15 by careers/probe.py on GitHub's servers (run 43635231183): every automatic entry below
answered with India jobs (Canonical and Cloudflare answered with 0). Failed boards were moved to "link".
2026-11-18 (explore runs 44301457575 + robots audit, read the standard RFC 9309 way — longest rule wins):
Microsoft allows /api/pcsx (kept). Google disallows its search-results pages → link only. SmartRecruiters' API
disallows all bots except LinkedIn's → Bosch, ServiceNow, Freshworks, Visa are links only. Meta (robots notice: written permission needed), Goldman Sachs and Netflix
(robots disallow) stay links. Added: Apple (its search page carries the data; no robots.txt), JPMorgan and Oracle
(Oracle Recruiting Cloud), Mastercard, Citi, Morgan Stanley, Deutsche Bank, PayPal, Fidelity (Workday).
Every run also re-checks robots.txt for each company (sources.robots_allowed), so a rule change is obeyed at once.
"""
FAANG = "FAANG+"
BIG = "Big tech"
FIN = "Finance & payments"
INDIA = "India major"
ITS = "Indian IT services"
INTL = "International"
STARTUP = "Startup"

CANDIDATES = [
    # ---- FAANG+
    {"name": "Google", "tier": FAANG, "ats": "link",
     "search_url": "https://www.google.com/about/careers/applications/jobs/results?location=India&target_level=EARLY&target_level=INTERN_AND_APPRENTICE",
     "why": "robots.txt disallows reading its search results (single job pages only)"},
    {"name": "Amazon", "tier": FAANG, "ats": "amazon"},
    {"name": "Apple", "tier": FAANG, "ats": "apple", "domains": ["apple.com"]},
    {"name": "Microsoft", "tier": FAANG, "ats": "eightfold", "base": "https://apply.careers.microsoft.com", "domain": "microsoft.com",
     "domains": ["microsoft.com"]},
    {"name": "Meta", "tier": FAANG, "ats": "link", "search_url": "https://www.metacareers.com/jobs?offices[0]=Bangalore%2C%20India",
     "why": "needs Meta's written permission for automated collection"},
    {"name": "Netflix", "tier": FAANG, "ats": "link", "search_url": "https://explore.jobs.netflix.net/careers?location=India",
     "why": "robots.txt disallows bots"},
    # ---- Big tech (Workday career sites)
    {"name": "NVIDIA", "tier": BIG, "ats": "workday", "tenant": "nvidia", "wd": "wd5", "site": "NVIDIAExternalCareerSite"},
    {"name": "Salesforce", "tier": BIG, "ats": "workday", "tenant": "salesforce", "wd": "wd12", "site": "External_Career_Site"},
    {"name": "Adobe", "tier": BIG, "ats": "workday", "tenant": "adobe", "wd": "wd5", "site": "external_experienced"},
    {"name": "Intel", "tier": BIG, "ats": "workday", "tenant": "intel", "wd": "wd1", "site": "External"},
    {"name": "Qualcomm", "tier": BIG, "ats": "link", "search_url": "https://www.qualcomm.com/company/careers"},
    {"name": "Micron", "tier": BIG, "ats": "workday", "tenant": "micron", "wd": "wd1", "site": "External"},
    {"name": "Dell", "tier": BIG, "ats": "link", "search_url": "https://jobs.dell.com/en/search-jobs/India"},
    {"name": "HP", "tier": BIG, "ats": "workday", "tenant": "hp", "wd": "wd5", "site": "ExternalCareerSite"},
    {"name": "Walmart Global Tech", "tier": BIG, "ats": "link", "search_url": "https://careers.walmart.com/"},
    {"name": "Autodesk", "tier": BIG, "ats": "workday", "tenant": "autodesk", "wd": "wd1", "site": "Ext"},
    {"name": "Applied Materials", "tier": BIG, "ats": "workday", "tenant": "amat", "wd": "wd1", "site": "External"},
    {"name": "Analog Devices", "tier": BIG, "ats": "workday", "tenant": "analogdevices", "wd": "wd1", "site": "External"},
    {"name": "Cadence", "tier": BIG, "ats": "workday", "tenant": "cadence", "wd": "wd1", "site": "External_Careers"},
    {"name": "Workday", "tier": BIG, "ats": "workday", "tenant": "workday", "wd": "wd5", "site": "Workday"},
    {"name": "Nutanix", "tier": BIG, "ats": "link", "search_url": "https://careers.nutanix.com/"},
    {"name": "Oracle", "tier": BIG, "ats": "orc", "host": "eeho.fa.us2.oraclecloud.com", "site": "CX_45001",
     "domains": ["oracle.com"]},
    {"name": "Bosch", "tier": BIG, "ats": "link", "search_url": "https://careers.smartrecruiters.com/BoschGroup/india",
     "why": "SmartRecruiters' API disallows bots in robots.txt"},
    {"name": "ServiceNow", "tier": BIG, "ats": "link", "search_url": "https://careers.servicenow.com/jobs/?location=India",
     "why": "SmartRecruiters' API disallows bots in robots.txt"},
    # ---- Big tech (public job-board APIs)
    {"name": "Databricks", "tier": BIG, "ats": "greenhouse", "slug": "databricks", "domains": ["databricks.com"]},
    {"name": "Rubrik", "tier": BIG, "ats": "greenhouse", "slug": "rubrik", "domains": ["rubrik.com"]},
    {"name": "Cloudflare", "tier": BIG, "ats": "greenhouse", "slug": "cloudflare", "domains": ["cloudflare.com"]},
    {"name": "Airbnb", "tier": BIG, "ats": "greenhouse", "slug": "airbnb", "domains": ["airbnb.com"]},
    {"name": "Zscaler", "tier": BIG, "ats": "greenhouse", "slug": "zscaler", "domains": ["zscaler.com"]},
    {"name": "GitLab", "tier": BIG, "ats": "greenhouse", "slug": "gitlab", "domains": ["gitlab.com"]},
    {"name": "Elastic", "tier": BIG, "ats": "greenhouse", "slug": "elastic", "domains": ["elastic.co"]},
    {"name": "MongoDB", "tier": BIG, "ats": "greenhouse", "slug": "mongodb", "domains": ["mongodb.com"]},
    {"name": "Datadog", "tier": BIG, "ats": "greenhouse", "slug": "datadog", "domains": ["datadoghq.com"]},
    {"name": "Canonical", "tier": BIG, "ats": "greenhouse", "slug": "canonical", "domains": ["canonical.com"]},
    {"name": "Atlassian", "tier": BIG, "ats": "link", "search_url": "https://www.atlassian.com/company/careers/all-jobs"},
    # ---- Finance & payments
    {"name": "JPMorgan Chase", "tier": FIN, "ats": "orc", "host": "jpmc.fa.oraclecloud.com", "site": "CX_1001",
     "domains": ["jpmorganchase.com", "jpmorgan.com"]},
    {"name": "Goldman Sachs", "tier": FIN, "ats": "link", "search_url": "https://higher.gs.com/results?LOCATION=Bengaluru|Hyderabad",
     "why": "robots.txt disallows bots"},
    {"name": "Mastercard", "tier": FIN, "ats": "workday", "tenant": "mastercard", "wd": "wd1", "site": "CorporateCareers"},
    {"name": "Visa", "tier": FIN, "ats": "link", "search_url": "https://corporate.visa.com/en/jobs/?cities=Bangalore",
     "why": "its job host (SmartRecruiters API) disallows bots in robots.txt"},
    {"name": "Citi", "tier": FIN, "ats": "workday", "tenant": "citi", "wd": "wd5", "site": "2"},
    {"name": "Morgan Stanley", "tier": FIN, "ats": "workday", "tenant": "ms", "wd": "wd5", "site": "External"},
    {"name": "Deutsche Bank", "tier": FIN, "ats": "workday", "tenant": "db", "wd": "wd3", "site": "DBWebSite"},
    {"name": "PayPal", "tier": FIN, "ats": "workday", "tenant": "paypal", "wd": "wd1", "site": "jobs"},
    {"name": "Fidelity", "tier": FIN, "ats": "workday", "tenant": "fmr", "wd": "wd1", "site": "FidelityCareers"},
    {"name": "American Express", "tier": FIN, "ats": "link", "search_url": "https://www.americanexpress.com/en-us/careers/",
     "why": "its Workday address didn't answer (422)"},
    # ---- India majors
    {"name": "Freshworks", "tier": INDIA, "ats": "link", "search_url": "https://www.freshworks.com/company/careers/",
     "why": "SmartRecruiters' API disallows bots in robots.txt"},
    {"name": "Swiggy", "tier": INDIA, "ats": "link", "search_url": "https://careers.swiggy.com/"},
    {"name": "Meesho", "tier": INDIA, "ats": "lever", "slug": "meesho"},
    {"name": "CRED", "tier": INDIA, "ats": "lever", "slug": "cred"},
    {"name": "Sarvam AI", "tier": INDIA, "ats": "ashby", "slug": "sarvam"},
    {"name": "Flipkart", "tier": INDIA, "ats": "link", "search_url": "https://www.flipkartcareers.com/#!/joblist"},
    {"name": "TCS Research", "tier": INDIA, "ats": "link", "search_url": "https://ibegin.tcs.com/iBegin/jobs/search"},
    {"name": "Zoho", "tier": INDIA, "ats": "link", "search_url": "https://www.zoho.com/careers/jobs.html"},
    # ---- Added 2026-12-11 (careers/find.py run 48768291357: each board answered on GitHub's servers, robots.txt allowed)
    # Indian tech companies
    {"name": "InMobi", "tier": INDIA, "ats": "greenhouse", "slug": "inmobi"},
    {"name": "Paytm", "tier": INDIA, "ats": "lever", "slug": "paytm"},
    {"name": "Zeta", "tier": INDIA, "ats": "greenhouse", "slug": "zetaglobal"},
    {"name": "Glance", "tier": INDIA, "ats": "greenhouse", "slug": "glance"},
    {"name": "Groww", "tier": INDIA, "ats": "greenhouse", "slug": "groww"},
    {"name": "Druva", "tier": INDIA, "ats": "greenhouse", "slug": "druva"},
    {"name": "Mindtickle", "tier": INDIA, "ats": "lever", "slug": "mindtickle"},
    {"name": "Atlan", "tier": INDIA, "ats": "ashby", "slug": "atlan"},
    {"name": "Pocket FM", "tier": INDIA, "ats": "lever", "slug": "pocketfm"},
    # International: companies with a record of sponsoring visas (Europe, Asia, Australia, Middle East)
    {"name": "Agoda", "tier": INTL, "ats": "greenhouse", "slug": "agoda"},
    {"name": "Wolt", "tier": INTL, "ats": "greenhouse", "slug": "wolt"},
    {"name": "HelloFresh", "tier": INTL, "ats": "greenhouse", "slug": "hellofresh"},
    {"name": "Ninja Van", "tier": INTL, "ats": "lever", "slug": "ninjavan"},
    {"name": "AUTO1 Group", "tier": INTL, "ats": "greenhouse", "slug": "auto1group"},
    {"name": "Celonis", "tier": INTL, "ats": "greenhouse", "slug": "celonis"},
    {"name": "Deliveroo", "tier": INTL, "ats": "greenhouse", "slug": "deliveroo"},
    {"name": "FlixBus", "tier": INTL, "ats": "greenhouse", "slug": "flix"},
    {"name": "Woven by Toyota", "tier": INTL, "ats": "lever", "slug": "woven-by-toyota"},
    {"name": "Airwallex", "tier": INTL, "ats": "ashby", "slug": "airwallex"},
    {"name": "SumUp", "tier": INTL, "ats": "greenhouse", "slug": "sumup"},
    {"name": "Back Market", "tier": INTL, "ats": "ashby", "slug": "backmarket"},
    {"name": "Catawiki", "tier": INTL, "ats": "greenhouse", "slug": "catawiki"},
    {"name": "Intercom", "tier": INTL, "ats": "greenhouse", "slug": "intercom"},
    {"name": "GetYourGuide", "tier": INTL, "ats": "ashby", "slug": "getyourguide"},
    {"name": "Monzo", "tier": INTL, "ats": "greenhouse", "slug": "monzo"},
    {"name": "Trustpilot", "tier": INTL, "ats": "greenhouse", "slug": "trustpilot"},
    {"name": "bol.com", "tier": INTL, "ats": "greenhouse", "slug": "bolcom"},
    {"name": "Contentful", "tier": INTL, "ats": "greenhouse", "slug": "contentful"},
    {"name": "Epidemic Sound", "tier": INTL, "ats": "ashby", "slug": "epidemic-sound"},
    {"name": "Babbel", "tier": INTL, "ats": "ashby", "slug": "babbel"},
    {"name": "Trivago", "tier": INTL, "ats": "greenhouse", "slug": "trivago"},
    {"name": "Free Now", "tier": INTL, "ats": "greenhouse", "slug": "freenow"},
    {"name": "Culture Amp", "tier": INTL, "ats": "greenhouse", "slug": "cultureamp"},
    {"name": "Miro", "tier": INTL, "ats": "ashby", "slug": "miro"},
    {"name": "Careem", "tier": INTL, "ats": "greenhouse", "slug": "careem"},
    {"name": "BlaBlaCar", "tier": INTL, "ats": "lever", "slug": "blablacar"},
    {"name": "Typeform", "tier": INTL, "ats": "greenhouse", "slug": "typeform"},
    {"name": "Feedzai", "tier": INTL, "ats": "greenhouse", "slug": "feedzai", "sector": "AI / ML"},
    {"name": "Brainly", "tier": INTL, "ats": "ashby", "slug": "brainly"},
    {"name": "ResearchGate", "tier": INTL, "ats": "lever", "slug": "researchgate"},
    {"name": "Synthesia", "tier": INTL, "ats": "ashby", "slug": "synthesia", "sector": "AI / ML"},
    {"name": "DeepL", "tier": INTL, "ats": "ashby", "slug": "deepl", "sector": "AI / ML"},
    {"name": "Aleph Alpha", "tier": INTL, "ats": "ashby", "slug": "alephalpha", "sector": "AI / ML"},
    {"name": "Black Forest Labs", "tier": INTL, "ats": "ashby", "slug": "black-forest-labs", "sector": "AI / ML"},
    {"name": "PhysicsX", "tier": INTL, "ats": "greenhouse", "slug": "physicsx", "sector": "AI / ML"},
    {"name": "Isomorphic Labs", "tier": INTL, "ats": "greenhouse", "slug": "isomorphiclabs", "sector": "Bio / health AI"},
    {"name": "Owkin", "tier": INTL, "ats": "ashby", "slug": "owkin", "sector": "Bio / health AI"},
    {"name": "Cradle", "tier": INTL, "ats": "ashby", "slug": "cradlebio", "sector": "Bio / health AI"},
    {"name": "Helsing", "tier": INTL, "ats": "greenhouse", "slug": "helsing", "sector": "Drones / defence / space / quantum"},
    {"name": "Wayve", "tier": INTL, "ats": "ashby", "slug": "wayve", "sector": "Drones / defence / space / quantum"},
    {"name": "Isar Aerospace", "tier": INTL, "ats": "greenhouse", "slug": "isaraerospace", "sector": "Drones / defence / space / quantum"},
    {"name": "IQM Quantum", "tier": INTL, "ats": "lever", "slug": "iqm", "sector": "Drones / defence / space / quantum"},
    # Startups (researched): AI / ML / GenAI / CV, bio & health AI, drones / defence / space / robotics
    {"name": "Composio", "tier": STARTUP, "ats": "ashby", "slug": "composio", "sector": "AI / ML"},
    {"name": "Lyzr", "tier": STARTUP, "ats": "ashby", "slug": "lyzr", "sector": "AI / ML"},
    {"name": "Ema", "tier": STARTUP, "ats": "ashby", "slug": "ema", "sector": "AI / ML"},
    {"name": "TrueFoundry", "tier": STARTUP, "ats": "greenhouse", "slug": "truefoundry", "sector": "AI / ML"},
    {"name": "Observe.AI", "tier": STARTUP, "ats": "greenhouse", "slug": "observeai", "sector": "AI / ML"},
    {"name": "SpotDraft", "tier": STARTUP, "ats": "ashby", "slug": "spotdraft", "sector": "AI / ML"},
    {"name": "Bolna", "tier": STARTUP, "ats": "ashby", "slug": "bolna", "sector": "AI / ML"},
    {"name": "Smallest.ai", "tier": STARTUP, "ats": "ashby", "slug": "smallest", "sector": "AI / ML"},
    {"name": "Giga ML", "tier": STARTUP, "ats": "ashby", "slug": "gigaml", "sector": "AI / ML"},
    {"name": "Dozee", "tier": STARTUP, "ats": "lever", "slug": "dozee", "sector": "Bio / health AI"},
    {"name": "CynLr", "tier": STARTUP, "ats": "ashby", "slug": "cynlr", "sector": "Robotics / computer vision"},
    {"name": "Airbound", "tier": STARTUP, "ats": "ashby", "slug": "airbound", "sector": "Drones / defence / space / quantum"},
    # Workday sites of large employers with India tech / R&D centres — checked 2026-12-17 (careers/find.py workday)
    {"name": "Novartis", "tier": BIG, "ats": "workday", "tenant": "novartis", "wd": "wd3", "site": "Novartis_Careers", "sector": "Bio / health AI"},
    {"name": "AstraZeneca", "tier": BIG, "ats": "workday", "tenant": "astrazeneca", "wd": "wd3", "site": "Careers", "sector": "Bio / health AI"},
    {"name": "Amgen", "tier": BIG, "ats": "workday", "tenant": "amgen", "wd": "wd1", "site": "Careers", "sector": "Bio / health AI"},
    {"name": "GSK", "tier": BIG, "ats": "workday", "tenant": "gsk", "wd": "wd5", "site": "GSKCareers", "sector": "Bio / health AI"},
    {"name": "Sanofi", "tier": BIG, "ats": "workday", "tenant": "sanofi", "wd": "wd3", "site": "SanofiCareers", "sector": "Bio / health AI"},
    {"name": "MSD (Merck)", "tier": BIG, "ats": "workday", "tenant": "msd", "wd": "wd5", "site": "SearchJobs", "sector": "Bio / health AI"},
    {"name": "Roche", "tier": BIG, "ats": "workday", "tenant": "roche", "wd": "wd3", "site": "roche-ext", "sector": "Bio / health AI"},
    {"name": "Johnson & Johnson", "tier": BIG, "ats": "workday", "tenant": "jj", "wd": "wd5", "site": "JJ", "sector": "Bio / health AI"},
    {"name": "Pfizer", "tier": BIG, "ats": "workday", "tenant": "pfizer", "wd": "wd1", "site": "PfizerCareers", "sector": "Bio / health AI"},
    {"name": "Medtronic", "tier": BIG, "ats": "workday", "tenant": "medtronic", "wd": "wd1", "site": "MedtronicCareers", "sector": "Bio / health AI"},
    {"name": "Abbott", "tier": BIG, "ats": "workday", "tenant": "abbott", "wd": "wd5", "site": "abbottcareers", "sector": "Bio / health AI"},
    {"name": "Thermo Fisher", "tier": BIG, "ats": "workday", "tenant": "thermofisher", "wd": "wd5", "site": "ThermoFisherCareers", "sector": "Bio / health AI"},
    {"name": "Danaher", "tier": BIG, "ats": "workday", "tenant": "danaher", "wd": "wd1", "site": "DanaherJobs", "sector": "Bio / health AI"},
    {"name": "IQVIA", "tier": BIG, "ats": "workday", "tenant": "iqvia", "wd": "wd1", "site": "IQVIA", "sector": "Bio / health AI"},
    {"name": "GE HealthCare", "tier": BIG, "ats": "workday", "tenant": "gehc", "wd": "wd5", "site": "GEHC_ExternalSite", "sector": "Bio / health AI"},
    {"name": "Philips", "tier": BIG, "ats": "workday", "tenant": "philips", "wd": "wd3", "site": "jobs-and-careers", "sector": "Bio / health AI"},
    {"name": "KLA", "tier": BIG, "ats": "workday", "tenant": "kla", "wd": "wd1", "site": "Search"},
    {"name": "Target", "tier": BIG, "ats": "workday", "tenant": "target", "wd": "wd5", "site": "targetcareers"},
    {"name": "S&P Global", "tier": FIN, "ats": "workday", "tenant": "spgi", "wd": "wd5", "site": "SPGI_Careers"},
    {"name": "Gartner", "tier": BIG, "ats": "workday", "tenant": "gartner", "wd": "wd5", "site": "EXT"},
    {"name": "Caterpillar", "tier": BIG, "ats": "workday", "tenant": "cat", "wd": "wd5", "site": "CaterpillarCareers"},
    {"name": "Shell", "tier": BIG, "ats": "workday", "tenant": "shell", "wd": "wd3", "site": "ShellCareers"},
    {"name": "Wells Fargo", "tier": FIN, "ats": "workday", "tenant": "wf", "wd": "wd1", "site": "WellsFargoJobs"},
    {"name": "BlackRock", "tier": FIN, "ats": "workday", "tenant": "blackrock", "wd": "wd1", "site": "BlackRock_Professional"},
    {"name": "State Street", "tier": FIN, "ats": "workday", "tenant": "statestreet", "wd": "wd1", "site": "Global"},
    # Official careers pages (no readable job board): checked to answer on 2026-12-11; 403/406 = blocks bots but opens in a browser
    {"name": "Razorpay", "tier": INDIA, "ats": "link", "search_url": "https://razorpay.com/careers/"},
    {"name": "PhonePe", "tier": INDIA, "ats": "link", "search_url": "https://www.phonepe.com/careers/"},
    {"name": "Zepto", "tier": INDIA, "ats": "link", "search_url": "https://www.zepto.com/careers"},
    {"name": "Postman", "tier": INDIA, "ats": "link", "search_url": "https://www.postman.com/company/careers/"},
    {"name": "BrowserStack", "tier": INDIA, "ats": "link", "search_url": "https://www.browserstack.com/careers"},
    {"name": "Myntra", "tier": INDIA, "ats": "link", "search_url": "https://careers.myntra.com/"},
    {"name": "Zomato", "tier": INDIA, "ats": "link", "search_url": "https://www.eternal.com/careers/"},
    {"name": "Juspay", "tier": INDIA, "ats": "link", "search_url": "https://juspay.io/careers"},
    {"name": "Uniphore", "tier": INDIA, "ats": "link", "search_url": "https://www.uniphore.com/careers/", "sector": "AI / ML"},
    {"name": "TCS (NQT, fresher hiring)", "tier": ITS, "ats": "link", "search_url": "https://www.tcs.com/careers/india"},
    {"name": "Infosys", "tier": ITS, "ats": "link", "search_url": "https://www.infosys.com/careers/"},
    {"name": "Wipro", "tier": ITS, "ats": "link", "search_url": "https://careers.wipro.com/"},
    {"name": "HCLTech", "tier": ITS, "ats": "link", "search_url": "https://careers.hcltech.com/"},
    {"name": "Tech Mahindra", "tier": ITS, "ats": "link", "search_url": "https://careers.techmahindra.com/"},
    {"name": "Cognizant", "tier": ITS, "ats": "link", "search_url": "https://careers.cognizant.com/global-en/"},
    {"name": "Accenture", "tier": ITS, "ats": "link", "search_url": "https://www.accenture.com/in-en/careers"},
    {"name": "Capgemini", "tier": ITS, "ats": "link", "search_url": "https://www.capgemini.com/in-en/careers/"},
    {"name": "LTIMindtree (LTM)", "tier": ITS, "ats": "link", "search_url": "https://www.ltm.com/careers/"},
    {"name": "Persistent", "tier": ITS, "ats": "link", "search_url": "https://careers.persistent.com/"},
    {"name": "Tata Elxsi", "tier": ITS, "ats": "link", "search_url": "https://www.tataelxsi.com/careers"},
    {"name": "L&T Technology Services", "tier": ITS, "ats": "link", "search_url": "https://www.ltts.com/careers"},
    {"name": "KPIT", "tier": ITS, "ats": "link", "search_url": "https://www.kpit.com/careers-overview/"},
    {"name": "ideaForge", "tier": STARTUP, "ats": "link", "search_url": "https://ideaforgetech.com/careers", "sector": "Drones / defence / space / quantum"},
    {"name": "Skyroot Aerospace", "tier": STARTUP, "ats": "link", "search_url": "https://www.skyroot.in/careers", "sector": "Drones / defence / space / quantum"},
    {"name": "Pixxel", "tier": STARTUP, "ats": "link", "search_url": "https://www.pixxel.space/careers", "sector": "Drones / defence / space / quantum"},
    {"name": "Digantara", "tier": STARTUP, "ats": "link", "search_url": "https://www.digantara.co.in/careers", "sector": "Drones / defence / space / quantum"},
    {"name": "QpiAI", "tier": STARTUP, "ats": "link", "search_url": "https://www.qpiai.tech/careers", "sector": "Drones / defence / space / quantum"},
    {"name": "Tonbo Imaging", "tier": STARTUP, "ats": "link", "search_url": "https://tonboimaging.com/defense/careers/", "sector": "Drones / defence / space / quantum"},
    {"name": "Niramai", "tier": STARTUP, "ats": "link", "search_url": "https://niramai.com/careers/", "sector": "Bio / health AI"},
    {"name": "Elucidata", "tier": STARTUP, "ats": "link", "search_url": "https://www.elucidata.io/company/careers-elucidata", "sector": "Bio / health AI"},
    {"name": "MedGenome", "tier": STARTUP, "ats": "link", "search_url": "https://www.medgenome.com/careers/", "sector": "Bio / health AI"},
    {"name": "Aganitha", "tier": STARTUP, "ats": "link", "search_url": "https://www.aganitha.ai/careers/", "sector": "Bio / health AI"},
    {"name": "Excelra", "tier": STARTUP, "ats": "link", "search_url": "https://www.excelra.com/careers/", "sector": "Bio / health AI"},
    {"name": "Wadhwani AI", "tier": STARTUP, "ats": "link", "search_url": "https://www.wadhwaniai.org/careers/", "sector": "AI / ML"},
    {"name": "Booking.com (Amsterdam)", "tier": INTL, "ats": "link", "search_url": "https://jobs.booking.com/booking/jobs"},
    {"name": "Zalando (Berlin)", "tier": INTL, "ats": "link", "search_url": "https://jobs.zalando.com/en/jobs"},
    {"name": "Spotify (Stockholm, London)", "tier": INTL, "ats": "link", "search_url": "https://www.lifeatspotify.com/jobs"},
    {"name": "Canva (Sydney)", "tier": INTL, "ats": "link", "search_url": "https://www.lifeatcanva.com/en/jobs/"},
    {"name": "Grab (Singapore)", "tier": INTL, "ats": "link", "search_url": "https://www.grab.careers/en/jobs/"},
    {"name": "Shopee (Singapore)", "tier": INTL, "ats": "link", "search_url": "https://careers.shopee.sg/jobs"},
    {"name": "Mercari (Tokyo)", "tier": INTL, "ats": "link", "search_url": "https://careers.mercari.com/en/"},
    {"name": "Preferred Networks (Tokyo)", "tier": INTL, "ats": "link", "search_url": "https://www.preferred.jp/en/careers/", "sector": "AI / ML"},
    {"name": "Delivery Hero (Berlin)", "tier": INTL, "ats": "link", "search_url": "https://careers.deliveryhero.com/"},
    {"name": "Bending Spoons (Milan)", "tier": INTL, "ats": "link", "search_url": "https://jobs.bendingspoons.com/"},
    {"name": "SAP (Germany)", "tier": INTL, "ats": "link", "search_url": "https://jobs.sap.com/en/"},
    {"name": "Hugging Face", "tier": INTL, "ats": "workable", "slug": "huggingface", "sector": "AI / ML"},
    {"name": "Mistral AI (Paris)", "tier": INTL, "ats": "link", "search_url": "https://mistral.ai/careers/", "sector": "AI / ML"},
    {"name": "ASML (Eindhoven)", "tier": INTL, "ats": "link", "search_url": "https://www.asml.com/en/careers/find-your-job"},
    {"name": "TII (Abu Dhabi)", "tier": INTL, "ats": "link", "search_url": "https://careers.tii.ae/us/en", "sector": "AI / ML"},
    {"name": "Fractal", "tier": INDIA, "ats": "workday", "tenant": "fractal", "wd": "wd1", "site": "Careers", "sector": "AI / ML"},
]

TIER_RANK = {FAANG: 1, BIG: 2, FIN: 3, INDIA: 4, ITS: 5, INTL: 6, STARTUP: 7}
TIERS = [FAANG, BIG, FIN, INDIA, ITS, INTL, STARTUP]

# Dec 31 2026: "link" used to mean "none of its jobs are ever shown" (67 companies). Now (careers/blocked.py):
#   sitemap   = the site publishes a list of its job pages and robots.txt allows them (tested by careers/explore_sources.py)
#   websearch = nothing on the site is read; a search engine is asked for its job pages (Google, Goldman Sachs, Flipkart …)
#   Meta asks bots for written permission, so it is web search only.
SITEMAPS = {"Netflix", "Walmart Global Tech", "ServiceNow", "Atlassian", "Wipro", "HCLTech", "Cognizant", "Zalando (Berlin)", "Canva (Sydney)",
            "Grab (Singapore)", "Delivery Hero (Berlin)", "SAP (Germany)", "ASML (Eindhoven)", "TII (Abu Dhabi)"}
WEB = {"Google": {"every_run": True, "q_site": "google.com/about/careers/applications/jobs/results", "url_rx": r"/jobs/results/\d+",
                  "queries": ['site:google.com "Early Career" Bengaluru careers job', 'site:google.com "Early Career" Hyderabad careers job',
                              "Google careers jobs/results software engineer early career Bengaluru", "Google careers jobs/results intern India 2027",
                              "Google student researcher intern India google careers job", "Google careers jobs/results machine learning early career India",
                              "Google careers jobs/results data scientist India", "Google careers jobs/results university graduate India 2027",
                              "Google careers jobs/results AI engineer Bengaluru", "Google careers jobs/results software engineering intern India"]},
       "Bosch": {"q_site": "jobs.smartrecruiters.com/BoschGroup", "domains": ["jobs.smartrecruiters.com"]},
       "Visa": {"q_site": "jobs.smartrecruiters.com/Visa", "domains": ["jobs.smartrecruiters.com"]},
       "Freshworks": {"q_site": "jobs.smartrecruiters.com/Freshworks", "domains": ["jobs.smartrecruiters.com"]},
       "Meta": {"url_rx": r"/job_details/\d+|/jobs/\d+"}}
for _c in CANDIDATES:
    if _c["ats"] == "link":
        _c["ats"] = "sitemap" if _c["name"] in SITEMAPS else "websearch"
        _c.update(WEB.get(_c["name"], {}))

for _i, _c in enumerate(CANDIDATES):       # rank = order above (FAANG+ first)
    _c.setdefault("rank", _i)
