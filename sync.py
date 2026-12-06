import html, json, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).parent
BASE='https://www.duchessofneverland.com'
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'NeverlandMap/1.0 (site owner content sync)'}),timeout=30) as r: return r.read().decode('utf-8')
class Meta(HTMLParser):
    def __init__(self): super().__init__(); self.meta={}; self.tags=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta':
            k=a.get('property',a.get('name','')); v=a.get('content',''); self.meta[k]=v
            if k in ('article:tag','article:section','keywords'): self.tags.append(v)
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
        elif node.tag.endswith('url'):
            images=node.findall('{*}image')
            titles=[html.unescape(t.text) for i in images for t in i.findall('{*}title') if t.text]
            title=re.sub(r'^Home - ', '', titles[0]) if titles else ''
            title=title.removesuffix(' - Make it stand out')
            img=images[0].findtext('{*}loc','') if images else ''
            out.append((u,title,img))
    return out
def key(u): return urllib.parse.urlparse(u).path.rstrip('/')
def image_url(url):
    if not url: return ''
    u=urllib.parse.urlsplit(urllib.parse.urljoin(BASE,url))
    if u.hostname and (u.hostname.endswith('.squarespace.com') or u.hostname.endswith('.squarespace-cdn.com')):
        q=dict(urllib.parse.parse_qsl(u.query)); q['format']='300w'
        return urllib.parse.urlunsplit(('https',u.netloc,u.path,urllib.parse.urlencode(q),''))
    return url

def classify(k,title,tags):
    if not k.startswith('/home/') or re.search(r'/(category|tag)(/|$)',k): return None
    slug=k.rsplit('/',1)[-1].lower().replace('-',' ')
    t=title.lower()
    s=slug+' '+t
    if slug in ('ai travel planning guide','cat travel guide'): return None
    if re.search(r'\b(travel guide|itinerary|things to do|days in|day trips?|christmas markets?|winter guide|city guide)\b',s): return 'destination_guide'
    if re.search(r'\b(hotel|resort|ryokan)\b',s) and 'review' in s: return 'hotel'
    if re.search(r'\b(unique hotels|best hotels|where to stay|luxury hotels|hotel guide)\b',s): return 'hotel_roundup'
    if 'hotel reviews' in tags.lower(): return 'hotel_candidate'
    return None

def main():
    existing=json.loads((ROOT/'locations.json').read_text()); seeds=json.loads((ROOT/'locations.seed.json').read_text()); overrides=json.loads((ROOT/'overrides.json').read_text())
    roundup='/home/unique-hotels-in-paris'
    by={key(h['review']):h for h in seeds+existing if key(h['review'])!=roundup}; pending=[]; errors=0
    urls=sitemap(BASE+'/sitemap.xml'); print('Discovered',len(urls),'URLs')
    if not urls: raise RuntimeError('Empty sitemap; preserving existing map')
    for u, fallback_title, fallback_img in sorted(set(urls)):
        k=key(u)
        if re.search(r'/(category|tag)(/|$)',k): continue
        if k not in by and k not in overrides and not k.startswith('/home/'): continue
        if k in overrides and overrides[k] is None: continue
        try:
            p=Meta(); p.feed(fetch(u)); m=p.meta; title=m.get('og:title') or fallback_title; img=image_url(m.get('og:image') or fallback_img); tags='; '.join(p.tags)
            h=by.get(k,{}).copy(); h.update(overrides.get(k,{})); category='hotel' if k in by else classify(k,title,tags)
            if category not in ('hotel','hotel_roundup','destination_guide') and fallback_title:
                fallback_category=classify(k,fallback_title,tags)
                if fallback_category: category=fallback_category; title=fallback_title
            if k==roundup: category='hotel_roundup'
            if not category and not h: continue
            category=h.get('category',category)
            if category!='hotel' or not all(h.get(x) for x in ('name','coordinates','continent','country','region','location')):
                item={'url':u,'title':title,'image':img,'category':category,'metadata':p.tags}
                if k==roundup: item.update(continent='Europe',country='France',region='Paris & surroundings')
                pending.append(item); continue
            h.update(review=u,category='hotel',linkLabel=h.get('linkLabel','Read my review'))
            h['image']=image_url(h.get('image') or img)
            if h['image']: by[k]=h
        except Exception as e: errors+=1; print('Skipped',u,str(e))
        finally: time.sleep(.25)
    if errors: raise RuntimeError(f'{errors} fetch errors; preserving previous files')
    result=[h for k,h in by.items() if not (k in overrides and overrides[k] is None)]
    from collections import Counter
    print('Map hotels:',len(result),'Pending:',dict(Counter(h['category'] for h in pending)))
    for name,data in [('locations.json',result),('pending.json',pending)]: (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__': main()
