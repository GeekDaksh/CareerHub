"""Where a job is: India, a target region abroad (Europe, Asia, Australia / NZ, Middle East), the Americas, or remote.
Used for the "International" view (Dec 2026). Matching is on whole words in the job's location text."""
import re

_REG = {
    "europe": r"europe|emea|eu|european union|uk|united kingdom|england|scotland|wales|london|manchester|cambridge|oxford|"
              r"edinburgh|glasgow|bristol|ireland|dublin|cork|germany|deutschland|berlin|munich|münchen|hamburg|frankfurt|"
              r"cologne|köln|stuttgart|walldorf|düsseldorf|netherlands|holland|amsterdam|rotterdam|eindhoven|utrecht|"
              r"the hague|france|paris|lyon|toulouse|spain|madrid|barcelona|valencia|portugal|lisbon|porto|italy|milan|"
              r"rome|turin|switzerland|zurich|zürich|geneva|lausanne|basel|austria|vienna|belgium|brussels|ghent|"
              r"luxembourg|sweden|stockholm|gothenburg|malmö|denmark|copenhagen|aarhus|norway|oslo|finland|helsinki|"
              r"espoo|poland|warsaw|krakow|kraków|wroclaw|wrocław|gdansk|czech|czechia|prague|brno|estonia|tallinn|"
              r"latvia|riga|lithuania|vilnius|romania|bucharest|cluj|hungary|budapest|greece|athens|croatia|zagreb|"
              r"serbia|belgrade|bulgaria|sofia|slovakia|bratislava|slovenia|ljubljana|iceland|reykjavik|cyprus|malta",
    "asia": r"apac|asia|asia pacific|singapore|japan|tokyo|osaka|kyoto|fukuoka|south korea|korea|seoul|hong kong|"
            r"taiwan|taipei|thailand|bangkok|malaysia|kuala lumpur|indonesia|jakarta|bali|vietnam|ho chi minh|hanoi|"
            r"philippines|manila|sri lanka|colombo|nepal|kathmandu|bangladesh|dhaka|china|shanghai|beijing|shenzhen",
    "australia": r"australia|sydney|melbourne|brisbane|perth|adelaide|canberra|new zealand|auckland|wellington",
    "mideast": r"uae|united arab emirates|dubai|abu dhabi|saudi arabia|saudi|riyadh|jeddah|qatar|doha|bahrain|manama|"
               r"oman|muscat|kuwait|israel|tel aviv|turkey|türkiye|istanbul|egypt|cairo",
    "americas": r"us|usa|u\.s\.|united states|america|canada|toronto|vancouver|montreal|new york|nyc|san francisco|"
                r"seattle|austin|boston|chicago|los angeles|bay area|california|texas|washington|mexico|jalisco|guadalajara|brazil|"
                r"são paulo|sao paulo|argentina|buenos aires|colombia|bogotá|bogota|chile|latam|north america|"
                r"pst|est|cst",
}
REGION_RE = {k: re.compile(r"(?<![\w-])(" + v + r")(?![\w-])", re.I) for k, v in _REG.items()}
ABROAD = ("europe", "asia", "australia", "mideast")          # target regions abroad (Americas left out on purpose)
LABEL = {"europe": "Europe", "asia": "Asia", "australia": "Australia / NZ", "mideast": "Middle East"}


def regions(loc):
    """All regions named in a location string, e.g. 'Berlin, Germany; Remote (US)' → {'europe', 'americas'}."""
    loc = str(loc or "")
    return {k for k, rx in REGION_RE.items() if rx.search(loc)}


def abroad_region(loc):
    """The first target region abroad named in loc, or None."""
    rs = regions(loc)
    return next((r for r in ABROAD if r in rs), None)
