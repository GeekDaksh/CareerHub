"""Which search engine answers, and for which wording? Status codes and counts only.   python -m common.search_check"""
import os
import re

import requests

from common import search as SE

Q = ['site:google.com/about/careers/applications/jobs/results early career India', 'google.com/about/careers/applications/jobs/results "Early Career" Bengaluru India',
     'Google careers "Software Engineer" "Early Career" Bengaluru 2027 jobs/results', 'site:razorpay.com/jobs intern OR graduate India job', 'Razorpay careers intern machine learning Bengaluru',
     'site:linkedin.com/jobs/view "Google" intern OR "early career" India', 'site:linkedin.com/jobs/view "Razorpay" intern OR graduate India']
for q in Q:
    for name, fn in (("ddg", SE.ddg), ("tavily", SE.tavily), ("serper", SE.serper)):
        try:
            r = fn(q)
        except Exception as e:
            r = type(e).__name__
        g = [x for x in r if re.search(r"careers/applications/jobs/results/\d|linkedin\.com/jobs/view|razorpay", x["url"])] if isinstance(r, list) else []
        print(f"SEARCH|{name}|{q[:60]}|{'no answer' if r is None else r if isinstance(r, str) else str(len(r)) + ' results'}|useful {len(g)}|{[re.sub('https://(www.)?', '', x['url'])[:70] for x in g[:2]]}")
for name, url, kw in (("serper", "https://google.serper.dev/account", {"headers": {"X-API-KEY": os.environ.get("SERPER_API_KEY", "")}}), ("tavily", "https://api.tavily.com/usage", {"headers": {"Authorization": "Bearer " + os.environ.get("TAVILY_API_KEY", "")}})):
    try:
        r = requests.get(url, timeout=20, **kw)
        d = r.json()
        print(f"SEARCH|{name} account|{r.status_code}|", {k: v for k, v in (d.get("account") or d).items() if isinstance(v, (int, float))})
    except Exception as e:
        print(f"SEARCH|{name} account|{type(e).__name__}")
