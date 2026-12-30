"""Which search engine answers, and for which wording? Status codes and counts only.   python -m common.search_check"""
import os
import re

import requests

from common import search as SE

Q = ['Google careers jobs/results software engineer early career Bengaluru',
     'google.com about careers applications jobs results intern India 2027',
     'Google "Early Career" software engineer Bengaluru job apply google careers',
     'Google student researcher intern India google careers job',
     'site:google.com "Early Career" Bengaluru careers job',
     'site:google.com/about/careers "Bengaluru" engineer',
     'Google data scientist early career Hyderabad careers applications',
     'Meta careers software engineer university grad India metacareers.com jobs',
     'Flipkart careers machine learning intern job apply',
     'Goldman Sachs summer analyst 2027 India engineering apply']
for q in Q:
    for name, fn in (("ddg", SE.ddg),):
        try:
            r = fn(q)
        except Exception as e:
            r = type(e).__name__
        g = [x for x in r if re.search(r"careers/applications/jobs/results/\d|linkedin\.com/jobs/view|razorpay", x["url"])] if isinstance(r, list) else []
        print(f"SEARCH|{name}|{q[:60]}|{'no answer' if r is None else r if isinstance(r, str) else str(len(r)) + ' results'}|useful {len(g)}|{[re.sub('https://(www.)?', '', x['url'])[:70] for x in g[:4]]}")
for name, url, kw in (("serper", "https://google.serper.dev/account", {"headers": {"X-API-KEY": os.environ.get("SERPER_API_KEY", "")}}), ("tavily", "https://api.tavily.com/usage", {"headers": {"Authorization": "Bearer " + os.environ.get("TAVILY_API_KEY", "")}})):
    try:
        r = requests.get(url, timeout=20, **kw)
        d = r.json()
        print(f"SEARCH|{name} account|{r.status_code}|", {k: v for k, v in (d.get("account") or d).items() if isinstance(v, (int, float))})
    except Exception as e:
        print(f"SEARCH|{name} account|{type(e).__name__}")
