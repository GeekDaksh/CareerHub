"""How many job posts does the web search find for each company that blocks bots? Company names and counts only.
python -m common.search_check"""
import os
import time

from careers import blocked as B
from careers import registry
from common.search import Searcher

os.environ.setdefault("SEARCH_PAUSE", "1")
s = Searcher("/tmp/search_check.json")
t0, total, some, n = time.time(), 0, 0, 0
for c in registry.CANDIDATES:
    if c["ats"] != "websearch" or time.time() - t0 > 1500:
        continue
    raw = []
    def ask(q):
        r = s.search(q); raw.append(len(r)); return r
    n += 1
    try:
        got = B.websearch(c, search=ask)
    except Exception as e:
        got, raw = [], raw + [str(e)[:40]]
    total += len(got); some += bool(got)
    print(f"SEARCH|{c['name']}|results {raw}|job posts kept {len(got)}", flush=True)
print(f"SEARCH-TOTAL|{total} posts from {some} of {n} companies|{time.time() - t0:.0f}s")
