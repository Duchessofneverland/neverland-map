import json, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).parent
BASE='https://www.duchessofneverland.com'
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'NeverlandMap/1.0 (site owner content sync)'}),timeout=30) as r: return r.read().decode('utf-8')
class Meta(HTMLParser):
    def __init__(self): super().__init__(); self.meta={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta': self.meta[a.get('property',a.get('name',''))]=a.get('content','')
def sitemap(url,seen=None):
    seen=set() if seen is None else seen
    if url in seen: return []
    seen.add(url); root=ET.fromstring(fetch(url)); out=[]
    for node in root:
        loc=node.find('{*}loc')
        if loc is None or not loc.text: continue
        u=loc.text.strip()
        if urllib.parse.urlparse(u).hostname not in ('www.duchessofneverland.com','duchessofneverland.com'): continue
        if node.tag.endswith('sitemap'): out.extend(sitemap(u,seen))
        elif node.tag.endswith('url'): out.append(u)
    return out
def key(u): return urllib.parse.urlparse(u).path.rstrip('/')
def main():
    existing=json.loads((ROOT/'locations.json').read_text()); seeds=json.loads((ROOT/'locations.seed.json').read_text()); overrides=json.loads((ROOT/'overrides.json').read_text()); by={key(h['review']):h for h in seeds+existing}; pending=[]
    urls=sitemap(BASE+'/sitemap.xml'); print('Discovered',len(urls),'URLs')
    if not urls: raise RuntimeError('Empty sitemap; preserving existing map')
    for u in sorted(set(urls)):
        k=key(u)
        if k not in by and k not in overrides and not re.search(r'review|hotel|travel|guide|destinations',k,re.I): continue
        if k in overrides and overrides[k] is None: continue
        try:
            p=Meta(); p.feed(fetch(u)); m=p.meta; title=m.get('og:title',''); img=m.get('og:image',''); h=by.get(k,{}).copy(); h.update(overrides.get(k,{}));
            if not h:
                pending.append({'url':u,'title':title,'image':img}); continue
            if not all(h.get(x) for x in ('name','coordinates','continent','country','region','location')):
                pending.append({'url':u,'title':title,'image':img}); continue
            h.update(review=u,category=h.get('category','hotel'),linkLabel=h.get('linkLabel','Read my review'))
            if img and not h.get('image'): h['image']=img
            if h.get('image'): by[k]=h
        except Exception as e: print('Skipped',u,str(e))
        finally: time.sleep(.25)
    result=[h for k,h in by.items() if not (k in overrides and overrides[k] is None)]
    for name,data in [('locations.json',result),('pending.json',pending)]: (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__': main()
