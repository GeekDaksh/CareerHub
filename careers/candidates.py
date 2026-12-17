"""Companies to check for a readable job board (Dec 2026 research). careers/find.py tries each one on the public
job-board APIs (Greenhouse, Lever, Ashby, Workable, Recruitee, Personio) from GitHub's servers, robots.txt first.
Only companies whose board answered are added to careers/registry.py; the rest become links or are dropped.

Sources used to build the list (company names only): Inc42 / YourStory / Tracxn sector lists (AI, healthtech,
drones and defence, spacetech, quantum), the National Quantum Mission cohort, public lists of companies that have
sponsored visas for engineers from India (Europe, Japan, Singapore, Thailand, Australia, UAE).

group: india_product | india_ai | health | deeptech | intl
region: india | europe | asia | australia | mideast
"""

C = []


def add(group, region, sector, names):
    for n in names:
        name, slugs = (n if isinstance(n, tuple) else (n, []))
        C.append({"name": name, "group": group, "region": region, "sector": sector, "slugs": list(slugs)})


# ---- Indian product companies
add("india_product", "india", "Product", [
    "Razorpay", "PhonePe", ("Zomato", ["zomato", "eternal"]), "Zepto", "Blinkit", "Myntra", "Postman", "BrowserStack",
    "Chargebee", "Druva", "Hasura", "Atlan", "Unacademy", ("PhysicsWallah", ["physicswallah", "pw"]), "upGrad",
    ("Urban Company", ["urbancompany", "urbanclap"]), "Lenskart", "Nykaa", "Delhivery", "Rapido", ("Ather Energy", ["atherenergy", "ather"]),
    "MakeMyTrip", "Juspay", "InMobi", "Glance", "ShareChat", ("Dream11", ["dreamsports", "dream11"]), ("Ola", ["olacabs", "ola"]),
    "Paytm", "Cars24", "Spinny", "Udaan", "Licious", "Practo", "PharmEasy", "Innovaccer", "Whatfix", "Mindtickle",
    "Icertis", "MoEngage", "CleverTap", "Sprinklr", "Darwinbox", "LeadSquared", ("Zeta", ["zeta", "zetaglobal"]), ("Pocket FM", ["pocketfm"]),
    ("Games24x7", ["games24x7"]), ("Tata 1mg", ["1mg", "tata1mg"]), "ixigo", "Groww", "Rippling", "Freshworks", "Swiggy", "Flipkart",
])

# ---- AI-first Indian companies and AI / ML / GenAI / CV startups
add("india_ai", "india", "AI / ML", [
    ("Krutrim", ["krutrim", "olakrutrim"]), ("Fractal", ["fractal", "fractalanalytics"]), ("Mad Street Den", ["madstreetden", "vue"]),
    "Uniphore", ("Observe.AI", ["observeai", "observe"]), ("Gnani.ai", ["gnani", "gnaniai"]), ("Skit.ai", ["skit", "skitai"]),
    "Haptik", ("Yellow.ai", ["yellowai", "yellow"]), "Gupshup", "Pixis", ("Arya.ai", ["aryaai", "arya"]),
    ("Detect Technologies", ["detecttechnologies", "detect"]), "CoRover", ("Smallest.ai", ["smallest", "smallestai"]),
    ("Composio", ["composio", "composiohq"]), ("Lyzr", ["lyzr", "lyzrai"]), "Atomicwork", ("Maxim AI", ["maxim", "getmaxim"]),
    "Trupeer", "Neysa", "Tredence", ("Tiger Analytics", ["tigeranalytics"]), "LatentView", "Quantiphi", "Gramener",
    "Infilect", ("Intello Labs", ["intellolabs"]), ("Wadhwani AI", ["wadhwaniai", "wadhwani"]), "Invideo", ("Murf AI", ["murf", "murfai"]),
    ("TrueFoundry", ["truefoundry"]), ("Simplismart", ["simplismart"]), ("Nurix AI", ["nurix", "nurixai"]), "DhiWise",
    ("Sarvam AI", ["sarvam"]), ("Giga ML", ["gigaml", "giga"]), ("Exotel", ["exotel"]), ("Ema", ["ema", "emaunlimited"]),
    ("Eightfold AI", ["eightfold", "eightfoldai"]), ("SpotDraft", ["spotdraft"]), ("Sprinto", ["sprinto"]),
    ("Rocket.new", ["rocket", "rocketnew"]), ("Emergent", ["emergent", "emergentlabs"]), ("Bolna", ["bolna"]),
])

# ---- Bioinformatics / health AI (India first, then abroad)
add("health", "india", "Bio / health AI", [
    ("Qure.ai", ["qureai", "qure"]), "Niramai", "SigTuple", ("Strand Life Sciences", ["strandls", "strandlifesciences", "strand"]),
    "MedGenome", "Elucidata", "Aganitha", "Excelra", "Cellworks", "Innoplexus", "Tricog", "Cloudphysician", "Dozee",
    "HealthPlix", ("Eka Care", ["ekacare", "eka"]), "Wysa", "Ultrahuman", ("4baseCare", ["4basecare"]), ("Redcliffe Labs", ["redcliffelabs"]),
    "Bugworks", "Pandorum", ("String Bio", ["stringbio"]), "Mapmygenome", ("5C Network", ["5cnetwork"]), "Peptris",
    ("Immuneel", ["immuneel"]), "Eyestem", "CureBay", ("Even Healthcare", ["even", "evenhealthcare"]), ("Aindra", ["aindra", "aindrasystems"]),
    ("Healthify", ["healthify", "healthifyme"]), ("Molecular Connections", ["molecularconnections"]), ("Cellix Bio", ["cellixbio"]),
])
add("health", "europe", "Bio / health AI", [
    ("Isomorphic Labs", ["isomorphiclabs"]), "Owkin", "InstaDeep", ("Cradle", ["cradle", "cradlebio"]), "PhysicsX",
    ("BenevolentAI", ["benevolentai"]), ("Exscientia", ["exscientia"]), ("Peak", ["peak", "peakai"]),
])
add("health", "australia", "Bio / health AI", [("Harrison.ai", ["harrisonai", "harrison"]), ("Annalise.ai", ["annaliseai", "annalise"])])

# ---- Deep tech: drones, defence, space, quantum, robotics, chips, self-driving / autonomy
add("deeptech", "india", "Drones / defence / space / quantum", [
    "ideaForge", ("Garuda Aerospace", ["garudaaerospace"]), ("Tonbo Imaging", ["tonboimaging", "tonbo"]),
    ("NewSpace Research", ["newspace", "newspaceresearch", "nrt"]), ("Zuppa", ["zuppa"]), ("Asteria Aerospace", ["asteria", "asteriaaerospace"]),
    ("Skylark Drones", ["skylarkdrones", "skylark"]), ("Dhaksha Unmanned", ["dhaksha"]), ("Raphe mPhibr", ["raphe", "raphemphibr"]),
    ("Optimized Electrotech", ["optimizedelectrotech"]), ("Big Bang Boom", ["bigbangboom", "bbbs"]), "Airbound", ("Aereo", ["aereo", "aarav"]),
    ("Skyroot Aerospace", ["skyroot", "skyrootaerospace"]), ("Agnikul", ["agnikul"]), ("Pixxel", ["pixxel"]), ("Digantara", ["digantara"]),
    ("Dhruva Space", ["dhruvaspace"]), ("Bellatrix Aerospace", ["bellatrix", "bellatrixaerospace"]), ("GalaxEye", ["galaxeye"]),
    ("SatSure", ["satsure"]), ("QpiAI", ["qpiai"]), ("BosonQ Psi", ["bosonq", "bosonqpsi"]), ("QNu Labs", ["qnulabs", "qnu"]),
    ("CynLr", ["cynlr"]), "Addverb", ("GreyOrange", ["greyorange"]), ("Ati Motors", ["atimotors"]), ("Sastra Robotics", ["sastrarobotics"]),
    ("Genrobotics", ["genrobotics"]), ("Unbox Robotics", ["unboxrobotics"]), ("Minus Zero", ["minuszero"]), ("Swaayatt Robots", ["swaayatt"]),
    ("Flux Auto", ["fluxauto"]), ("Mindgrove", ["mindgrove"]), ("InCore Semiconductors", ["incore", "incoresemi"]), ("Netrasemi", ["netrasemi"]),
    ("Sedemac", ["sedemac"]), ("Ethereal Machines", ["etherealmachines"]), ("Peppermint Robotics", ["peppermintrobotics", "peppermint"]),
])
add("deeptech", "europe", "Drones / defence / space / quantum", [
    "Helsing", ("Wayve", ["wayve"]), ("Quantum Machines", ["quantummachines"]), ("Pasqal", ["pasqal"]), ("IQM", ["iqm", "iqmquantum"]),
    ("Oxford Ionics", ["oxfordionics"]), ("Isar Aerospace", ["isaraerospace"]), ("Quantum Motion", ["quantummotion"]),
])

# ---- International companies known to sponsor work visas (Europe, Asia, Australia, Middle East)
add("intl", "europe", "International", [
    "Zalando", ("Delivery Hero", ["deliveryhero"]), "Celonis", ("AUTO1 Group", ["auto1", "auto1group"]), "Personio", "HelloFresh", "Omio",
    "SumUp", ("FlixBus", ["flix", "flixbus"]), "Taxfix", "Babbel", "ResearchGate", ("Booking.com", ["booking", "bookingcom"]),
    ("Just Eat Takeaway", ["justeattakeaway", "jet"]), "TomTom", ("bol.com", ["bol", "bolcom"]), "Catawiki", "Spotify", "King", "Tobii",
    ("Epidemic Sound", ["epidemicsound"]), ("Voi", ["voi", "voitechnology"]), "HubSpot", "Deliveroo", "Monzo", "Trustpilot", "Unity",
    "Wolt", "Glovo", "Typeform", ("Factorial", ["factorial", "factorialhr"]), "Adevinta", "Allegro", "Bolt", "Brainly", "BlaBlaCar",
    "Deezer", "OVHcloud", "Kahoot", "Unbabel", "Feedzai", ("Bending Spoons", ["bendingspoons"]), ("Picnic", ["picnic", "picnictechnologies"]),
    "Miro", "GetYourGuide", "Contentful", "Intercom", "DeepL", "Synthesia", ("Mistral AI", ["mistral", "mistralai"]),
    ("Hugging Face", ["huggingface"]), ("Aleph Alpha", ["alephalpha"]), ("Black Forest Labs", ["blackforestlabs"]), "Trivago",
    ("Free Now", ["freenow"]), "Blinkist", "Pitch", ("Back Market", ["backmarket"]), "Getir", ("Kiwi.com", ["kiwi", "kiwicom"]),
    ("Revolut", ["revolut"]), ("Wise", ["wise", "transferwise"]), ("Spotify", ["spotify"]), ("Elastic", ["elastic"]),
])
add("intl", "asia", "International", [
    "Mercari", "Rakuten", ("Preferred Networks", ["preferrednetworks", "pfn"]), "SmartNews", ("Money Forward", ["moneyforward"]),
    ("LY Corporation", ["lycorp", "line"]), ("Woven by Toyota", ["woven", "wovenbytoyota"]), "Agoda", "Grab", ("Shopee", ["shopee", "sea"]),
    ("Ninja Van", ["ninjavan"]), ("GoTo", ["goto", "gojek"]), ("Circles.Life", ["circleslife", "circles"]), "Traveloka", "Carousell",
    "Zendesk", ("Sakana AI", ["sakana", "sakanaai"]), ("Ubie", ["ubie"]), ("Paidy", ["paidy"]),
])
add("intl", "australia", "International", [
    "Canva", "SafetyCulture", ("Culture Amp", ["cultureamp"]), "Rokt", "Linktree", ("Employment Hero", ["employmenthero"]),
    ("Airwallex", ["airwallex"]), ("Leonardo.Ai", ["leonardoai", "leonardo"]),
])
add("intl", "mideast", "International", [
    "Careem", ("Talabat", ["talabat"]), ("G42", ["g42"]), ("Technology Innovation Institute", ["tii"]), ("Noon", ["noon"]),
    ("Presight", ["presight"]), ("Inception", ["inception", "inceptionai"]),
])

# de-duplicate by name (first wins)
_seen = set()
CANDIDATES = [c for c in C if not (c["name"].lower() in _seen or _seen.add(c["name"].lower()))]


# ---- Companies without a readable board: official careers / fresher-programme pages, shown as links.
# (tier, name, url, sector). careers/find.py "links" checks each one answers before it is used.
LINKS = [
    ("India major", "Razorpay", "https://razorpay.com/careers/", ""),
    ("India major", "PhonePe", "https://www.phonepe.com/careers/", ""),
    ("India major", "Zepto", "https://www.zepto.com/careers", ""),
    ("India major", "Postman", "https://www.postman.com/company/careers/", ""),
    ("India major", "BrowserStack", "https://www.browserstack.com/careers", ""),
    ("India major", "Myntra", "https://careers.myntra.com/", ""),
    ("India major", "Zomato", "https://www.eternal.com/careers/", ""),
    ("India major", "Juspay", "https://juspay.io/careers", ""),
    ("India major", "Krutrim", "https://careers.olakrutrim.com/", "AI / ML"),
        ("India major", "Uniphore", "https://www.uniphore.com/careers/", "AI / ML"),
    ("Indian IT services", "TCS (NQT, fresher hiring)", "https://www.tcs.com/careers/india", ""),
    ("Indian IT services", "Infosys", "https://www.infosys.com/careers/", ""),
    ("Indian IT services", "Wipro", "https://careers.wipro.com/", ""),
    ("Indian IT services", "HCLTech", "https://careers.hcltech.com/", ""),
    ("Indian IT services", "Tech Mahindra", "https://careers.techmahindra.com/", ""),
    ("Indian IT services", "Cognizant", "https://careers.cognizant.com/global-en/", ""),
    ("Indian IT services", "Accenture", "https://www.accenture.com/in-en/careers", ""),
    ("Indian IT services", "Capgemini", "https://www.capgemini.com/in-en/careers/", ""),
    ("Indian IT services", "LTIMindtree (LTM)", "https://www.ltm.com/careers/", ""),
    ("Indian IT services", "Persistent", "https://careers.persistent.com/", ""),
    ("Indian IT services", "Tata Elxsi", "https://www.tataelxsi.com/careers", ""),
    ("Indian IT services", "L&T Technology Services", "https://www.ltts.com/careers", ""),
    ("Indian IT services", "KPIT", "https://www.kpit.com/careers-overview/", ""),
    ("Startup", "ideaForge", "https://ideaforgetech.com/careers", "Drones / defence / space / quantum"),
    ("Startup", "Skyroot Aerospace", "https://www.skyroot.in/careers", "Drones / defence / space / quantum"),
    ("Startup", "Pixxel", "https://www.pixxel.space/careers", "Drones / defence / space / quantum"),
    ("Startup", "Digantara", "https://www.digantara.co.in/careers", "Drones / defence / space / quantum"),
    ("Startup", "QpiAI", "https://www.qpiai.tech/careers", "Drones / defence / space / quantum"),
    ("Startup", "Tonbo Imaging", "https://tonboimaging.com/defense/careers/", "Drones / defence / space / quantum"),
    ("Startup", "Qure.ai", "https://www.qure.ai/careers/", "Bio / health AI"),
    ("Startup", "Niramai", "https://niramai.com/careers/", "Bio / health AI"),
    ("Startup", "Elucidata", "https://www.elucidata.io/company/careers-elucidata", "Bio / health AI"),
    ("Startup", "MedGenome", "https://www.medgenome.com/careers/", "Bio / health AI"),
    ("Startup", "Aganitha", "https://www.aganitha.ai/careers/", "Bio / health AI"),
    ("Startup", "Excelra", "https://www.excelra.com/careers/", "Bio / health AI"),
    ("Startup", "Wadhwani AI", "https://www.wadhwaniai.org/careers/", "AI / ML"),
    ("International", "Booking.com (Amsterdam)", "https://jobs.booking.com/booking/jobs", ""),
    ("International", "Zalando (Berlin)", "https://jobs.zalando.com/en/jobs", ""),
    ("International", "Spotify (Stockholm, London)", "https://www.lifeatspotify.com/jobs", ""),
    ("International", "Canva (Sydney)", "https://www.lifeatcanva.com/en/jobs/", ""),
    ("International", "Grab (Singapore)", "https://www.grab.careers/en/jobs/", ""),
    ("International", "Shopee (Singapore)", "https://careers.shopee.sg/jobs", ""),
    ("International", "Mercari (Tokyo)", "https://careers.mercari.com/en/", ""),
    ("International", "Preferred Networks (Tokyo)", "https://www.preferred.jp/en/careers/", "AI / ML"),
    ("International", "Delivery Hero (Berlin)", "https://careers.deliveryhero.com/", ""),
    ("International", "Bending Spoons (Milan)", "https://jobs.bendingspoons.com/", ""),
    ("International", "SAP (Germany)", "https://jobs.sap.com/en/", ""),
    ("International", "Hugging Face", "https://apply.workable.com/huggingface/", "AI / ML"),
    ("International", "Mistral AI (Paris)", "https://mistral.ai/careers/", "AI / ML"),
    ("International", "ASML (Eindhoven)", "https://www.asml.com/en/careers/find-your-job", ""),
    ("International", "TII (Abu Dhabi)", "https://careers.tii.ae/us/en", "AI / ML"),
]


# ---- Workday careers sites of large employers with India tech / R&D centres (Dec 17 2026): pharma & bio (fits
# bioinformatics), chips, banks and retail tech. (name, tier, tenant, wd, site, sector). careers/find.py "workday"
# checks each one answers (and robots.txt allows it) before it goes into the registry.
WORKDAY = [
    ("Novartis", "Big tech", "novartis", "wd3", "Novartis_Careers", "Bio / health AI"),
    ("AstraZeneca", "Big tech", "astrazeneca", "wd3", "Careers", "Bio / health AI"),
    ("Amgen", "Big tech", "amgen", "wd1", "Careers", "Bio / health AI"),
    ("Eli Lilly", "Big tech", "lilly", "wd5", "LLY", "Bio / health AI"),
    ("GSK", "Big tech", "gsk", "wd5", "GSKCareers", "Bio / health AI"),
    ("Sanofi", "Big tech", "sanofi", "wd3", "SanofiCareers", "Bio / health AI"),
    ("MSD (Merck)", "Big tech", "msd", "wd5", "SearchJobs", "Bio / health AI"),
    ("Roche", "Big tech", "roche", "wd3", "roche-ext", "Bio / health AI"),
    ("Johnson & Johnson", "Big tech", "jj", "wd5", "JJ", "Bio / health AI"),
    ("Pfizer", "Big tech", "pfizer", "wd1", "PfizerCareers", "Bio / health AI"),
    ("Medtronic", "Big tech", "medtronic", "wd1", "MedtronicCareers", "Bio / health AI"),
    ("Abbott", "Big tech", "abbott", "wd5", "abbottcareers", "Bio / health AI"),
    ("Thermo Fisher", "Big tech", "thermofisher", "wd5", "ThermoFisherCareers", "Bio / health AI"),
    ("Danaher", "Big tech", "danaher", "wd1", "DanaherJobs", "Bio / health AI"),
    ("IQVIA", "Big tech", "iqvia", "wd1", "IQVIA", "Bio / health AI"),
    ("GE HealthCare", "Big tech", "gehc", "wd5", "GEHC_ExternalSite", "Bio / health AI"),
    ("Philips", "Big tech", "philips", "wd3", "jobs-and-careers", "Bio / health AI"),
    ("AMD", "Big tech", "amd", "wd1", "External", ""),
    ("NXP", "Big tech", "nxp", "wd3", "careers", ""),
    ("KLA", "Big tech", "kla", "wd1", "Search", ""),
    ("Dell", "Big tech", "dell", "wd1", "External", ""),
    ("Walmart Global Tech", "Big tech", "walmart", "wd5", "WalmartExternal", ""),
    ("Target", "Big tech", "target", "wd5", "targetcareers", ""),
    ("Comcast", "Big tech", "comcast", "wd5", "Comcast_Careers", ""),
    ("Thomson Reuters", "Big tech", "thomsonreuters", "wd5", "External_Career_Site", ""),
    ("S&P Global", "Finance & payments", "spgi", "wd5", "SPGI_Careers", ""),
    ("Gartner", "Big tech", "gartner", "wd5", "EXT", ""),
    ("Honeywell", "Big tech", "honeywell", "wd5", "Honeywell", ""),
    ("Caterpillar", "Big tech", "cat", "wd5", "CaterpillarCareers", ""),
    ("Shell", "Big tech", "shell", "wd3", "ShellCareers", ""),
    ("Wells Fargo", "Finance & payments", "wf", "wd1", "WellsFargoJobs", ""),
    ("BlackRock", "Finance & payments", "blackrock", "wd1", "BlackRock_Professional", ""),
    ("State Street", "Finance & payments", "statestreet", "wd1", "Global", ""),
    ("Accenture", "Indian IT services", "accenture", "wd103", "AccentureCareers", ""),
]
