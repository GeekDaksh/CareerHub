"""Why are Google's search results dropped? Counts only.   python -m common.search_check"""
import re
from collections import Counter
from urllib.parse import unquote

from careers import blocked as B
from careers import registry
from careers import sources as S
from common.search import Searcher

s = Searcher("/tmp/search_check.json")
c = next(x for x in registry.CANDIDATES if x["name"] == "Google")
why = Counter()
for q in B.web_queries(c):
    for r in s.search(q):
        u, t = r["url"], r["title"]
        if "google.com" not in u:
            why["other site"] += 1
        elif not re.search(r"/jobs/results/\d+", u):
            why["google page, not a job"] += 1
        elif B.SENIOR.search(t):
            why["job: senior title"] += 1
        elif not B.TECH.search(t):
            why["job: title not technical"] += 1
        elif not S.INDIA.search(f"{t} {r['snippet']} {unquote(u)}"):
            why["job: India not mentioned in the result"] += 1
        else:
            why["job: passes"] += 1
print("SEARCH|Google|", dict(why))
print("SEARCH|kept by the real reader|", len(B.websearch(c, search=s.search)))
