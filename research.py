"""Daily public search signals. No API keys or generated metrics."""
from collections import defaultdict
import json
import urllib.request as http
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

def region(code):
    try:
        url = 'https://trends.google.com/trending/rss?geo=' + code
        with http.urlopen(url,timeout=15) as r:
            items=ET.fromstring(r.read(2000000)).findall('./channel/item')
        return [i.findtext('title').strip() for i in items[:15] if i.findtext('title')]
    except Exception:
        return []

def research():
    codes='IN US GB AU BR MX DE JP ZA CA FR ID'.split()
    scores=defaultdict(list)
    with ThreadPoolExecutor(4) as pool:
        for code,topics in zip(codes,pool.map(region,codes)):
            print(code,len(topics))
            for pos,t in enumerate(topics):
                scores[t.casefold()].append((code,pos+1))
    if len({c for rows in scores.values() for c,_ in rows})<3:
        raise RuntimeError('Insufficient regional coverage')
    return dict(sorted(scores.items(),key=lambda row:-sum(16-i for _,i in row[1]))[:60])

if __name__=='__main__':
    ranking=research()
    with open('trends.json','w') as f:
        json.dump(ranking,f)
    print('Ranked',len(ranking),'topics')
