import html, json, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).parent
BASE='https://www.duchessofneverland.com'

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'NeverlandMap/1.0 (site owner content sync)'}),timeout=30) as r: return r.read().decode('utf-8')

class Meta(HTMLParser):
    def __init__(self):
        super().__init__(); self.meta={}; self.tags=[]; self.original_tags=[]; self.heading=None; self.heading_text=[]; self.in_location=False; self.location_text=[]
    def add_tag(self,value):
        value=' '.join(value.split())
        if value and value.casefold() not in {t.casefold() for t in self.tags}: self.tags.append(value)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ("h1","h2","h3","h4"):
            self.heading=tag; self.heading_text=[]
        if tag=='meta':
            k=a.get('property',a.get('name','')); v=a.get('content',''); self.meta[k]=v
            if k in ('article:tag','article:section','keywords'):
                self.original_tags.append(v)
                for part in re.split(r'[,;]',v): self.add_tag(part)
        if tag=='a' and a.get('href'):
            u=urllib.parse.urlsplit(urllib.parse.urljoin(BASE,a['href']))
            if u.hostname not in ('www.duchessofneverland.com','duchessofneverland.com'): return
            match=re.search(r'/tag/([^/]+)/?$',u.path,re.I)
            if match: self.add_tag(urllib.parse.unquote_plus(match.group(1)))
            for k,values in urllib.parse.parse_qs(u.query).items():
                if k.casefold()=='tag':
                    for value in values: self.add_tag(value)

    def handle_data(self,data):
        if self.heading: self.heading_text.append(data)
        elif self.in_location and sum(map(len,self.location_text))<2500: self.location_text.append(data)
    def handle_endtag(self,tag):
        if tag==self.heading:
            heading=' '.join(self.heading_text).strip().lower()
            self.in_location=bool(re.search(r'\blocation\b|^where is ',heading))
            self.heading=None


CONTINENTS={x.casefold():x for x in ('Europe','Asia','Africa','North America','South America','Oceania','Antarctica')}
CONTINENTS.update({'australasia':'Oceania'})
COUNTRIES = {} # populated below with embedded country names
COUNTRIES.update({'afghanistan': 'Afghanistan', 'albania': 'Albania', 'algeria': 'Algeria', 'american samoa': 'American Samoa', 'andorra': 'Andorra', 'angola': 'Angola', 'anguilla': 'Anguilla', 'antarctica': 'Antarctica', 'antigua & barbuda': 'Antigua & Barbuda', 'antigua and barbuda': 'Antigua & Barbuda', 'arab republic of egypt': 'Egypt', 'argentina': 'Argentina', 'argentine republic': 'Argentina', 'armenia': 'Armenia', 'aruba': 'Aruba', 'australia': 'Australia', 'austria': 'Austria', 'azerbaijan': 'Azerbaijan', 'bahamas': 'Bahamas', 'bahrain': 'Bahrain', 'bangladesh': 'Bangladesh', 'barbados': 'Barbados', 'belarus': 'Belarus', 'belgium': 'Belgium', 'belize': 'Belize', 'benin': 'Benin', 'bermuda': 'Bermuda', 'bhutan': 'Bhutan', 'bolivarian republic of venezuela': 'Venezuela', 'bolivia': 'Bolivia', 'bolivia, plurinational state of': 'Bolivia', 'bonaire, sint eustatius and saba': 'Caribbean Netherlands', 'bosnia & herzegovina': 'Bosnia & Herzegovina', 'bosnia and herzegovina': 'Bosnia & Herzegovina', 'botswana': 'Botswana', 'bouvet island': 'Bouvet Island', 'brazil': 'Brazil', 'british indian ocean territory': 'British Indian Ocean Territory', 'british virgin islands': 'British Virgin Islands', 'brunei': 'Brunei', 'brunei darussalam': 'Brunei', 'bulgaria': 'Bulgaria', 'burkina faso': 'Burkina Faso', 'burundi': 'Burundi', 'cabo verde': 'Cape Verde', 'cambodia': 'Cambodia', 'cameroon': 'Cameroon', 'canada': 'Canada', 'cape verde': 'Cape Verde', 'caribbean netherlands': 'Caribbean Netherlands', 'cayman islands': 'Cayman Islands', 'central african republic': 'Central African Republic', 'chad': 'Chad', 'chile': 'Chile', 'china': 'China', 'christmas island': 'Christmas Island', 'cocos (keeling) islands': 'Cocos (Keeling) Islands', 'colombia': 'Colombia', 'commonwealth of dominica': 'Dominica', 'commonwealth of the bahamas': 'Bahamas', 'commonwealth of the northern mariana islands': 'Northern Mariana Islands', 'comoros': 'Comoros', 'congo': 'Congo - Brazzaville', 'congo - brazzaville': 'Congo - Brazzaville', 'congo - kinshasa': 'Congo - Kinshasa', 'congo, the democratic republic of the': 'Congo - Kinshasa', 'cook islands': 'Cook Islands', 'costa rica': 'Costa Rica', 'croatia': 'Croatia', 'cuba': 'Cuba', 'curaçao': 'Curaçao', 'cyprus': 'Cyprus', 'czech republic': 'Czechia', 'czechia': 'Czechia', "côte d'ivoire": 'Côte d’Ivoire', 'côte d’ivoire': 'Côte d’Ivoire', "democratic people's republic of korea": 'North Korea', 'democratic republic of sao tome and principe': 'São Tomé & Príncipe', 'democratic republic of timor-leste': 'Timor-Leste', 'democratic socialist republic of sri lanka': 'Sri Lanka', 'denmark': 'Denmark', 'djibouti': 'Djibouti', 'dominica': 'Dominica', 'dominican republic': 'Dominican Republic', 'eastern republic of uruguay': 'Uruguay', 'ecuador': 'Ecuador', 'egypt': 'Egypt', 'el salvador': 'El Salvador', 'england': 'United Kingdom', 'equatorial guinea': 'Equatorial Guinea', 'eritrea': 'Eritrea', 'estonia': 'Estonia', 'eswatini': 'Eswatini', 'ethiopia': 'Ethiopia', 'falkland islands': 'Falkland Islands', 'falkland islands (malvinas)': 'Falkland Islands', 'faroe islands': 'Faroe Islands', 'federal democratic republic of ethiopia': 'Ethiopia', 'federal democratic republic of nepal': 'Nepal', 'federal republic of germany': 'Germany', 'federal republic of nigeria': 'Nigeria', 'federal republic of somalia': 'Somalia', 'federated states of micronesia': 'Micronesia', 'federative republic of brazil': 'Brazil', 'fiji': 'Fiji', 'finland': 'Finland', 'france': 'France', 'french guiana': 'French Guiana', 'french polynesia': 'French Polynesia', 'french republic': 'France', 'french southern territories': 'French Southern Territories', 'gabon': 'Gabon', 'gabonese republic': 'Gabon', 'gambia': 'Gambia', 'georgia': 'Georgia', 'germany': 'Germany', 'ghana': 'Ghana', 'gibraltar': 'Gibraltar', 'grand duchy of luxembourg': 'Luxembourg', 'great britain': 'United Kingdom', 'greece': 'Greece', 'greenland': 'Greenland', 'grenada': 'Grenada', 'guadeloupe': 'Guadeloupe', 'guam': 'Guam', 'guatemala': 'Guatemala', 'guernsey': 'Guernsey', 'guinea': 'Guinea', 'guinea-bissau': 'Guinea-Bissau', 'guyana': 'Guyana', 'haiti': 'Haiti', 'hashemite kingdom of jordan': 'Jordan', 'heard & mcdonald islands': 'Heard & McDonald Islands', 'heard island and mcdonald islands': 'Heard & McDonald Islands', 'hellenic republic': 'Greece', 'holy see (vatican city state)': 'Vatican City', 'honduras': 'Honduras', 'hong kong': 'Hong Kong SAR China', 'hong kong sar china': 'Hong Kong SAR China', 'hong kong special administrative region of china': 'Hong Kong SAR China', 'hungary': 'Hungary', 'iceland': 'Iceland', 'independent state of papua new guinea': 'Papua New Guinea', 'independent state of samoa': 'Samoa', 'india': 'India', 'indonesia': 'Indonesia', 'iran': 'Iran', 'iran, islamic republic of': 'Iran', 'iraq': 'Iraq', 'ireland': 'Ireland', 'islamic republic of afghanistan': 'Afghanistan', 'islamic republic of iran': 'Iran', 'islamic republic of mauritania': 'Mauritania', 'islamic republic of pakistan': 'Pakistan', 'isle of man': 'Isle of Man', 'israel': 'Israel', 'italian republic': 'Italy', 'italy': 'Italy', 'jamaica': 'Jamaica', 'japan': 'Japan', 'jersey': 'Jersey', 'jordan': 'Jordan', 'kazakhstan': 'Kazakhstan', 'kenya': 'Kenya', 'kingdom of bahrain': 'Bahrain', 'kingdom of belgium': 'Belgium', 'kingdom of bhutan': 'Bhutan', 'kingdom of cambodia': 'Cambodia', 'kingdom of denmark': 'Denmark', 'kingdom of eswatini': 'Eswatini', 'kingdom of lesotho': 'Lesotho', 'kingdom of morocco': 'Morocco', 'kingdom of norway': 'Norway', 'kingdom of saudi arabia': 'Saudi Arabia', 'kingdom of spain': 'Spain', 'kingdom of sweden': 'Sweden', 'kingdom of thailand': 'Thailand', 'kingdom of the netherlands': 'Netherlands', 'kingdom of tonga': 'Tonga', 'kiribati': 'Kiribati', "korea, democratic people's republic of": 'North Korea', 'korea, republic of': 'South Korea', 'kuwait': 'Kuwait', 'kyrgyz republic': 'Kyrgyzstan', 'kyrgyzstan': 'Kyrgyzstan', "lao people's democratic republic": 'Laos', 'laos': 'Laos', 'latvia': 'Latvia', 'lebanese republic': 'Lebanon', 'lebanon': 'Lebanon', 'lesotho': 'Lesotho', 'liberia': 'Liberia', 'libya': 'Libya', 'liechtenstein': 'Liechtenstein', 'lithuania': 'Lithuania', 'luxembourg': 'Luxembourg', 'macao': 'Macao SAR China', 'macao sar china': 'Macao SAR China', 'macao special administrative region of china': 'Macao SAR China', 'madagascar': 'Madagascar', 'malawi': 'Malawi', 'malaysia': 'Malaysia', 'maldives': 'Maldives', 'mali': 'Mali', 'malta': 'Malta', 'marshall islands': 'Marshall Islands', 'martinique': 'Martinique', 'mauritania': 'Mauritania', 'mauritius': 'Mauritius', 'mayotte': 'Mayotte', 'mexico': 'Mexico', 'micronesia': 'Micronesia', 'micronesia, federated states of': 'Micronesia', 'moldova': 'Moldova', 'moldova, republic of': 'Moldova', 'monaco': 'Monaco', 'mongolia': 'Mongolia', 'montenegro': 'Montenegro', 'montserrat': 'Montserrat', 'morocco': 'Morocco', 'mozambique': 'Mozambique', 'myanmar': 'Myanmar (Burma)', 'myanmar (burma)': 'Myanmar (Burma)', 'namibia': 'Namibia', 'nauru': 'Nauru', 'nepal': 'Nepal', 'netherlands': 'Netherlands', 'new caledonia': 'New Caledonia', 'new zealand': 'New Zealand', 'nicaragua': 'Nicaragua', 'niger': 'Niger', 'nigeria': 'Nigeria', 'niue': 'Niue', 'norfolk island': 'Norfolk Island', 'north korea': 'North Korea', 'north macedonia': 'North Macedonia', 'northern ireland': 'United Kingdom', 'northern mariana islands': 'Northern Mariana Islands', 'norway': 'Norway', 'oman': 'Oman', 'pakistan': 'Pakistan', 'palau': 'Palau', 'palestine, state of': 'Palestinian Territories', 'palestinian territories': 'Palestinian Territories', 'panama': 'Panama', 'papua new guinea': 'Papua New Guinea', 'paraguay': 'Paraguay', "people's democratic republic of algeria": 'Algeria', "people's republic of bangladesh": 'Bangladesh', "people's republic of china": 'China', 'peru': 'Peru', 'philippines': 'Philippines', 'pitcairn': 'Pitcairn Islands', 'pitcairn islands': 'Pitcairn Islands', 'plurinational state of bolivia': 'Bolivia', 'poland': 'Poland', 'portugal': 'Portugal', 'portuguese republic': 'Portugal', 'principality of andorra': 'Andorra', 'principality of liechtenstein': 'Liechtenstein', 'principality of monaco': 'Monaco', 'puerto rico': 'Puerto Rico', 'qatar': 'Qatar', 'republic of albania': 'Albania', 'republic of angola': 'Angola', 'republic of armenia': 'Armenia', 'republic of austria': 'Austria', 'republic of azerbaijan': 'Azerbaijan', 'republic of belarus': 'Belarus', 'republic of benin': 'Benin', 'republic of bosnia and herzegovina': 'Bosnia & Herzegovina', 'republic of botswana': 'Botswana', 'republic of bulgaria': 'Bulgaria', 'republic of burundi': 'Burundi', 'republic of cabo verde': 'Cape Verde', 'republic of cameroon': 'Cameroon', 'republic of chad': 'Chad', 'republic of chile': 'Chile', 'republic of colombia': 'Colombia', 'republic of costa rica': 'Costa Rica', 'republic of croatia': 'Croatia', 'republic of cuba': 'Cuba', 'republic of cyprus': 'Cyprus', "republic of côte d'ivoire": 'Côte d’Ivoire', 'republic of djibouti': 'Djibouti', 'republic of ecuador': 'Ecuador', 'republic of el salvador': 'El Salvador', 'republic of equatorial guinea': 'Equatorial Guinea', 'republic of estonia': 'Estonia', 'republic of fiji': 'Fiji', 'republic of finland': 'Finland', 'republic of ghana': 'Ghana', 'republic of guatemala': 'Guatemala', 'republic of guinea': 'Guinea', 'republic of guinea-bissau': 'Guinea-Bissau', 'republic of guyana': 'Guyana', 'republic of haiti': 'Haiti', 'republic of honduras': 'Honduras', 'republic of iceland': 'Iceland', 'republic of india': 'India', 'republic of indonesia': 'Indonesia', 'republic of iraq': 'Iraq', 'republic of kazakhstan': 'Kazakhstan', 'republic of kenya': 'Kenya', 'republic of kiribati': 'Kiribati', 'republic of latvia': 'Latvia', 'republic of liberia': 'Liberia', 'republic of lithuania': 'Lithuania', 'republic of madagascar': 'Madagascar', 'republic of malawi': 'Malawi', 'republic of maldives': 'Maldives', 'republic of mali': 'Mali', 'republic of malta': 'Malta', 'republic of mauritius': 'Mauritius', 'republic of moldova': 'Moldova', 'republic of mozambique': 'Mozambique', 'republic of myanmar': 'Myanmar (Burma)', 'republic of namibia': 'Namibia', 'republic of nauru': 'Nauru', 'republic of nicaragua': 'Nicaragua', 'republic of north macedonia': 'North Macedonia', 'republic of palau': 'Palau', 'republic of panama': 'Panama', 'republic of paraguay': 'Paraguay', 'republic of peru': 'Peru', 'republic of poland': 'Poland', 'republic of san marino': 'San Marino', 'republic of senegal': 'Senegal', 'republic of serbia': 'Serbia', 'republic of seychelles': 'Seychelles', 'republic of sierra leone': 'Sierra Leone', 'republic of singapore': 'Singapore', 'republic of slovenia': 'Slovenia', 'republic of south africa': 'South Africa', 'republic of south sudan': 'South Sudan', 'republic of suriname': 'Suriname', 'republic of tajikistan': 'Tajikistan', 'republic of the congo': 'Congo - Brazzaville', 'republic of the gambia': 'Gambia', 'republic of the marshall islands': 'Marshall Islands', 'republic of the niger': 'Niger', 'republic of the philippines': 'Philippines', 'republic of the sudan': 'Sudan', 'republic of trinidad and tobago': 'Trinidad & Tobago', 'republic of tunisia': 'Tunisia', 'republic of türkiye': 'Türkiye', 'republic of uganda': 'Uganda', 'republic of uzbekistan': 'Uzbekistan', 'republic of vanuatu': 'Vanuatu', 'republic of yemen': 'Yemen', 'republic of zambia': 'Zambia', 'republic of zimbabwe': 'Zimbabwe', 'romania': 'Romania', 'russia': 'Russia', 'russian federation': 'Russia', 'rwanda': 'Rwanda', 'rwandese republic': 'Rwanda', 'réunion': 'Réunion', 'saint barthélemy': 'St. Barthélemy', 'saint helena, ascension and tristan da cunha': 'St. Helena', 'saint kitts and nevis': 'St. Kitts & Nevis', 'saint lucia': 'St. Lucia', 'saint martin (french part)': 'St. Martin', 'saint pierre and miquelon': 'St. Pierre & Miquelon', 'saint vincent and the grenadines': 'St. Vincent & Grenadines', 'samoa': 'Samoa', 'san marino': 'San Marino', 'sao tome and principe': 'São Tomé & Príncipe', 'saudi arabia': 'Saudi Arabia', 'scotland': 'United Kingdom', 'senegal': 'Senegal', 'serbia': 'Serbia', 'seychelles': 'Seychelles', 'sierra leone': 'Sierra Leone', 'singapore': 'Singapore', 'sint maarten': 'Sint Maarten', 'sint maarten (dutch part)': 'Sint Maarten', 'slovak republic': 'Slovakia', 'slovakia': 'Slovakia', 'slovenia': 'Slovenia', 'socialist republic of viet nam': 'Vietnam', 'solomon islands': 'Solomon Islands', 'somalia': 'Somalia', 'south africa': 'South Africa', 'south georgia & south sandwich islands': 'South Georgia & South Sandwich Islands', 'south georgia and the south sandwich islands': 'South Georgia & South Sandwich Islands', 'south korea': 'South Korea', 'south sudan': 'South Sudan', 'spain': 'Spain', 'sri lanka': 'Sri Lanka', 'st. barthélemy': 'St. Barthélemy', 'st. helena': 'St. Helena', 'st. kitts & nevis': 'St. Kitts & Nevis', 'st. lucia': 'St. Lucia', 'st. martin': 'St. Martin', 'st. pierre & miquelon': 'St. Pierre & Miquelon', 'st. vincent & grenadines': 'St. Vincent & Grenadines', 'state of israel': 'Israel', 'state of kuwait': 'Kuwait', 'state of qatar': 'Qatar', 'sudan': 'Sudan', 'sultanate of oman': 'Oman', 'suriname': 'Suriname', 'svalbard & jan mayen': 'Svalbard & Jan Mayen', 'svalbard and jan mayen': 'Svalbard & Jan Mayen', 'sweden': 'Sweden', 'swiss confederation': 'Switzerland', 'switzerland': 'Switzerland', 'syria': 'Syria', 'syrian arab republic': 'Syria', 'são tomé & príncipe': 'São Tomé & Príncipe', 'taiwan': 'Taiwan', 'taiwan, province of china': 'Taiwan', 'tajikistan': 'Tajikistan', 'tanzania': 'Tanzania', 'tanzania, united republic of': 'Tanzania', 'thailand': 'Thailand', 'the netherlands': 'Netherlands', 'the state of eritrea': 'Eritrea', 'the state of palestine': 'Palestinian Territories', 'timor-leste': 'Timor-Leste', 'togo': 'Togo', 'togolese republic': 'Togo', 'tokelau': 'Tokelau', 'tonga': 'Tonga', 'trinidad & tobago': 'Trinidad & Tobago', 'trinidad and tobago': 'Trinidad & Tobago', 'tunisia': 'Tunisia', 'turkmenistan': 'Turkmenistan', 'turks & caicos islands': 'Turks & Caicos Islands', 'turks and caicos islands': 'Turks & Caicos Islands', 'tuvalu': 'Tuvalu', 'türkiye': 'Türkiye', 'u.s. outlying islands': 'U.S. Outlying Islands', 'u.s. virgin islands': 'U.S. Virgin Islands', 'uae': 'United Arab Emirates', 'uganda': 'Uganda', 'uk': 'United Kingdom', 'ukraine': 'Ukraine', 'union of the comoros': 'Comoros', 'united arab emirates': 'United Arab Emirates', 'united kingdom': 'United Kingdom', 'united kingdom of great britain and northern ireland': 'United Kingdom', 'united mexican states': 'Mexico', 'united republic of tanzania': 'Tanzania', 'united states': 'United States', 'united states minor outlying islands': 'U.S. Outlying Islands', 'united states of america': 'United States', 'uruguay': 'Uruguay', 'us': 'United States', 'usa': 'United States', 'uzbekistan': 'Uzbekistan', 'vanuatu': 'Vanuatu', 'vatican city': 'Vatican City', 'venezuela': 'Venezuela', 'venezuela, bolivarian republic of': 'Venezuela', 'viet nam': 'Vietnam', 'vietnam': 'Vietnam', 'virgin islands of the united states': 'U.S. Virgin Islands', 'virgin islands, british': 'British Virgin Islands', 'virgin islands, u.s.': 'U.S. Virgin Islands', 'wales': 'United Kingdom', 'wallis & futuna': 'Wallis & Futuna', 'wallis and futuna': 'Wallis & Futuna', 'western sahara': 'Western Sahara', 'yemen': 'Yemen', 'zambia': 'Zambia', 'zimbabwe': 'Zimbabwe', 'åland islands': 'Åland Islands'})

# Offline geographical grouping; transcontinental countries may use explicit tags.
CONTINENT_GROUPS = {
    'Europe': 'Albania|Andorra|Austria|Belarus|Belgium|Bosnia & Herzegovina|Bulgaria|Croatia|Czechia|Denmark|Estonia|Faroe Islands|Finland|France|Germany|Gibraltar|Greece|Guernsey|Hungary|Iceland|Ireland|Isle of Man|Italy|Jersey|Latvia|Liechtenstein|Lithuania|Luxembourg|Malta|Moldova|Monaco|Montenegro|Netherlands|North Macedonia|Norway|Poland|Portugal|Romania|Russia|San Marino|Serbia|Slovakia|Slovenia|Spain|Svalbard & Jan Mayen|Sweden|Switzerland|Ukraine|United Kingdom|Vatican City|Åland Islands|Kosovo',
    'Asia': 'Afghanistan|Armenia|Azerbaijan|Bahrain|Bangladesh|Bhutan|Brunei|Cambodia|China|Cyprus|Georgia|Hong Kong SAR China|India|Indonesia|Iran|Iraq|Israel|Japan|Jordan|Kazakhstan|Kuwait|Kyrgyzstan|Laos|Lebanon|Macao SAR China|Malaysia|Maldives|Mongolia|Myanmar (Burma)|Nepal|North Korea|Oman|Pakistan|Palestinian Territories|Philippines|Qatar|Saudi Arabia|Singapore|South Korea|Sri Lanka|Syria|Taiwan|Tajikistan|Thailand|Timor-Leste|Türkiye|Turkmenistan|United Arab Emirates|Uzbekistan|Vietnam|Yemen',
    'Africa': 'Algeria|Angola|Benin|Botswana|Burkina Faso|Burundi|Cape Verde|Cameroon|Central African Republic|Chad|Comoros|Congo - Brazzaville|Congo - Kinshasa|Côte d’Ivoire|Djibouti|Egypt|Equatorial Guinea|Eritrea|Eswatini|Ethiopia|Gabon|Gambia|Ghana|Guinea|Guinea-Bissau|Kenya|Lesotho|Liberia|Libya|Madagascar|Malawi|Mali|Mauritania|Mauritius|Mayotte|Morocco|Mozambique|Namibia|Niger|Nigeria|Réunion|Rwanda|São Tomé & Príncipe|Senegal|Seychelles|Sierra Leone|Somalia|South Africa|South Sudan|St. Helena|Sudan|Tanzania|Togo|Tunisia|Uganda|Western Sahara|Zambia|Zimbabwe|British Indian Ocean Territory',
    'North America': 'Anguilla|Antigua & Barbuda|Aruba|Bahamas|Barbados|Belize|Bermuda|British Virgin Islands|Canada|Caribbean Netherlands|Cayman Islands|Costa Rica|Cuba|Curaçao|Dominica|Dominican Republic|El Salvador|Greenland|Grenada|Guadeloupe|Guatemala|Haiti|Honduras|Jamaica|Martinique|Mexico|Montserrat|Nicaragua|Panama|Puerto Rico|Sint Maarten|St. Barthélemy|St. Kitts & Nevis|St. Lucia|St. Martin|St. Pierre & Miquelon|St. Vincent & Grenadines|Trinidad & Tobago|Turks & Caicos Islands|U.S. Virgin Islands|United States',
    'South America': 'Argentina|Bolivia|Brazil|Chile|Colombia|Ecuador|Falkland Islands|French Guiana|Guyana|Paraguay|Peru|Suriname|Uruguay|Venezuela',
    'Oceania': 'American Samoa|Australia|Christmas Island|Cocos (Keeling) Islands|Cook Islands|Fiji|French Polynesia|Guam|Kiribati|Marshall Islands|Micronesia|Nauru|New Caledonia|New Zealand|Niue|Norfolk Island|Northern Mariana Islands|Palau|Papua New Guinea|Pitcairn Islands|Samoa|Solomon Islands|Tokelau|Tonga|Tuvalu|Vanuatu|Wallis & Futuna',
    'Antarctica': 'Antarctica|Bouvet Island|French Southern Territories|Heard & McDonald Islands|South Georgia & South Sandwich Islands',
}
COUNTRY_CONTINENT = {country: continent for continent, group in CONTINENT_GROUPS.items() for country in group.split('|')}
COUNTRIES.update({'kosovo':'Kosovo','turkey':'Türkiye'})
PLACE_HINTS = {'antwerp':'Belgium','efteling':'Netherlands','phantasialand':'Germany','london':'United Kingdom','edinburgh':'United Kingdom','dubai':'United Arab Emirates','maastricht':'Netherlands','tokyo':'Japan','kyoto':'Japan','phuket':'Thailand'}

def geography(tags, title='', path=''):
    normalized = [t.strip().casefold() for t in tags]
    continents = {CONTINENTS[t] for t in normalized if t in CONTINENTS}
    countries = {COUNTRIES[t] for t in normalized if t in COUNTRIES and t not in CONTINENTS}
    if not countries:
        # Prefer exact URL segments and explicit tags, then bounded place names.
        segments = [urllib.parse.unquote(t).replace('-', ' ').casefold() for t in path.split('/')]
        countries = {COUNTRIES[t] for t in segments if t in COUNTRIES and t not in CONTINENTS}
        if not countries:
            clues = ' '.join(normalized + [title.casefold(), path.casefold().replace('-', ' ')])
            countries = {country for place, country in PLACE_HINTS.items() if re.search(r'\b'+re.escape(place)+r'\b', clues)}
    result = {}
    if len(countries)==1:
        country = next(iter(countries))
        result['country'] = country
        inferred = COUNTRY_CONTINENT.get(country)
        if not continents and inferred: result['continent'] = inferred
        elif len(continents)==1 and (not inferred or inferred in continents or country in {'Russia','Türkiye','Kazakhstan','Georgia','Azerbaijan','Egypt'}): result['continent'] = next(iter(continents))
    elif len(continents)==1: result['continent'] = next(iter(continents))
    return result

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

def normalize(s):
    import unicodedata
    s=unicodedata.normalize('NFKD',str(s or '').casefold())
    return ' '.join(re.findall(r'[a-z0-9]+',''.join(c for c in s if not unicodedata.combining(c)).replace('&',' and ')))


def search_names(title):
    name=re.split(r'\breview\b',title,maxsplit=1,flags=re.I)[0].strip(' :-')
    if 'castle club' in name.casefold(): name='Disneyland Hotel Paris'
    clean=normalize(name)
    aliases=[]
    for pattern, variants in [
        ('old town chambers',['Old Town Chambers Edinburgh','Cheval Old Town Chambers Edinburgh']),
        ('saint geran',['One & Only Le Saint Geran','Le Saint Geran']),
        ('touessrok',['Shangri-La Le Touessrok','Le Touessrok Resort','Le Touessrok']),
        ('disneyland hotel paris',['Disneyland Hotel Chessy','Disneyland Hotel Marne-la-Vallee']),
    ]:
        if pattern in clean: aliases.extend(variants)
    simplified=re.sub(r'\b(hotel|resort|ryokan)\b',' ',clean)
    simplified=' '.join(simplified.split())
    return list(dict.fromkeys(x for x in [name, *aliases, clean, simplified] if x))


def match_score(name,candidate,country):
    generic={'hotel','resort','ryokan','the','and','a','by','spa','luxury','review','villas','villa','boutique','le','la','les'} | set(normalize(country).split())
    expected=set(normalize(name).split())-generic
    actual=set(normalize(candidate.get('name')).split())-generic
    if not expected or not actual: return 0
    overlap=len(expected & actual)
    return round(2*overlap/(len(expected)+len(actual)),3)


# Country-scoped locality hints; extend naturally with candidate localities.
LOCALITIES = {
 'United Arab Emirates': ['Dubai','Abu Dhabi'], 'France':['Paris','Chessy','Gordes','Provence','Nice','French Riviera','Marne-la-Vallee'],
 'Italy':['Taormina','Lake Como','Tremezzo','Positano','Dolomites','Portofino','Hafling','Avelengo','Merano','South Tyrol'],
 'Switzerland':['Adelboden','Zurich'], 'United Kingdom':['London','Edinburgh','Knightsbridge','Scotland','Auchterarder'],
 'Japan':['Tokyo','Kyoto','Arashiyama','Toranomon','Urayasu','Maihama'], 'Poland':['Warsaw','Warszawa'],
 'Belgium':['Antwerp','Antwerpen'], 'Netherlands':['Maastricht','Kaatsheuvel'], 'Germany':['Brühl'],
 'Sweden':['Stockholm'], 'Thailand':['Phuket'], 'Mauritius':['Trou d Eau Douce','Belle Mare','Pointe de Flacq'], 'Montenegro':['Herceg Novi','Kumbor'], 'Seychelles':['Mahé','Anse Boileau'],
}
LOCALITY_ALIASES = {'warsaw':['warszawa'], 'antwerp':['antwerpen'], 'zurich':['zuerich'],
 'paris':['chessy','marne la vallee','coupvray'], 'tokyo':['urayasu','maihama'],
 'knightsbridge':['london'], 'arashiyama':['kyoto'], 'lake como':['tremezzo','tremezzina']}

def contains_phrase(text, phrase):
    return ' '+normalize(phrase)+' ' in ' '+normalize(text)+' '

def locality_hints(item, candidates=()):
    source=' '.join([item['title'],urllib.parse.unquote(key(item['url'])),*item.get('metadata',[]),item.get('location_excerpt','')])
    places=LOCALITIES.get(item['country'],[])+[c.get('city') or '' for c in candidates if normalize(c.get('city')) != normalize(search_names(item['title'])[0])]
    return sorted(dict.fromkeys(x for x in places if x and len(normalize(x))>=4 and contains_phrase(source,x)),key=lambda x: normalize(x) in {'provence','dolomites','south tyrol','french riviera','scotland'})

def locality_match(c,hints):
    address=' '.join(str(c.get(k) or '') for k in ('city','district','state'))
    return any(contains_phrase(address,v) for h in hints for v in [h,*LOCALITY_ALIASES.get(normalize(h),[])])

def property_score(names,c,country,hints):
    # Strip locality words from the expected name only, not the displayed title.
    generic={'hotel','resort','ryokan','the','and','a','by','spa','luxury','review','villas','villa','boutique','le','la','les'} | set(normalize(country).split())
    geo={w for h in hints for w in normalize(h).split()}
    actual=set(normalize(c.get('name')).split())-generic
    scores=[]
    for n in names:
        expected=set(normalize(n).split())-generic
        for e,a in ((expected,actual),(expected-geo,actual-geo)):
            if e and a:
                scores.append(2*len(e&a)/(len(e)+len(a)))
    return round(max(scores,default=0),3)

def rank_candidates(item,names,candidates):
    hints=locality_hints(item,candidates)
    for c in candidates:
        c['name_score']=property_score(names,c,item['country'],hints)
        c['locality_match']=locality_match(c,hints)
        c['specific_place']=c.get('result_type') in ('amenity','building','point_of_interest') or c['accommodation']
        specific=[h for h in hints if normalize(h) not in {'provence','dolomites','south tyrol','french riviera','scotland'}]
        local=locality_match(c,specific) if specific else c['locality_match']
        conflict=normalize('Scotland') in [normalize(h) for h in hints] and normalize(c.get('state')) in {'england','wales','northern ireland'}
        c['score']=round(.75*c['name_score']+.18*local+.04*c['specific_place']+.03*c['accommodation']-.25*conflict,3)
    return hints,sorted(candidates,key=lambda c:c['score'],reverse=True)

def preview_geocode(items):
    import os, math
    api_key=os.environ.get('GEOAPIFY_API_KEY')
    if not api_key: raise RuntimeError('Missing GEOAPIFY_API_KEY secret')
    for item in items:
        if item['category']!='hotel' or not item.get('country'): continue
        names=search_names(item['title']); country=item['country']; found={}; queries=[]; errors=[]
        hints=locality_hints(item)
        # Prefer specific title clues, but retain the country-only fallback.
        variants=[(n,h) for n in names[:3] for h in hints[:2]]+[(n,'') for n in names]
        for name,hint in variants:
            query=', '.join(dict.fromkeys(x for x in (name,hint,country) if x))
            if query in queries: continue
            queries.append(query)
            params=urllib.parse.urlencode({'text':query,'format':'json','limit':10,'lang':'en','apiKey':api_key})
            try:
                data=json.loads(fetch('https://api.geoapify.com/v1/geocode/search?'+params))
                for r in data.get('results',[]):
                    if normalize(COUNTRIES.get(str(r.get('country','')).casefold(),str(r.get('country',''))))!=normalize(country): continue
                    lat,lon=r.get('lat'),r.get('lon')
                    if not all(isinstance(v,(float,int)) and math.isfinite(v) for v in (lat,lon)) or not (-90<=lat<=90 and -180<=lon<=180): continue
                    c={'name':r.get('name'),'address':r.get('formatted'),'city':r.get('city') or r.get('town') or r.get('village'),'district':r.get('district'),'state':r.get('state'),'coordinates':[lon,lat],'result_type':r.get('result_type'),'category':r.get('category'),'confidence':r.get('rank',{}).get('confidence')}
                    c['accommodation']=any(x in str(c['category'] or '').lower() for x in ('accommodation','hotel','resort','guest_house'))
                    found[(round(lon,5),round(lat,5),normalize(c['name']))]=c
            except Exception as e: errors.append(type(e).__name__)
            finally: time.sleep(.35)
        hints,candidates=rank_candidates(item,names,list(found.values()))
        top=candidates[0] if candidates else None
        def distant(c):
            return math.hypot((c['coordinates'][0]-top['coordinates'][0])*math.cos(math.radians(top['coordinates'][1])),c['coordinates'][1]-top['coordinates'][1])>.005
        ambiguous=bool(top and any(c['score']>=top['score']-.06 and distant(c) for c in candidates[1:]))
        strong=bool(top and top['name_score']>=.9 and top['specific_place'] and (not hints or top['locality_match']) and not ambiguous)
        item['geocoding_preview']={'query':queries[0] if queries else '', 'queries':queries,'locality_hints':hints,'strong_match':strong,'ambiguous':ambiguous,'candidates':candidates[:10],'errors':errors}
    hotels=[i for i in items if i['category']=='hotel']
    print('Hotel searches with candidates:',sum(bool(i.get('geocoding_preview',{}).get('candidates')) for i in hotels),'of',len(hotels))
    print('Hotels with locality clues:',sum(bool(i.get('geocoding_preview',{}).get('locality_hints')) for i in hotels),'of',len(hotels))
    print('Hotels with strong unambiguous matches:',sum(bool(i.get('geocoding_preview',{}).get('strong_match')) for i in hotels),'of',len(hotels))
    print('Hotels with competing locations:',sum(bool(i.get('geocoding_preview',{}).get('ambiguous')) for i in hotels),'of',len(hotels))

# Initial reviewed candidate selections (map-scale accuracy, not survey coordinates).
BOOTSTRAP = {'/home/address-sky-view-dubai-review': {'name': 'Address Sky View', 'region': 'Dubai', 'location': 'Dubai, United Arab Emirates', 'country': 'United Arab Emirates', 'continent': 'Asia', 'coordinates': [55.2706854, 25.2014019]}, '/home/airelles-gordes-hotel-review': {'name': 'Airelles Gordes, La Bastide', 'region': 'Provence', 'location': 'Gordes, France', 'country': 'France', 'continent': 'Europe', 'coordinates': [5.198745, 43.911606]}, '/home/anantara-dubai-review': {'name': 'Anantara The Palm Dubai', 'region': 'Dubai', 'location': 'Dubai, United Arab Emirates', 'country': 'United Arab Emirates', 'continent': 'Asia', 'coordinates': [55.1528873, 25.1296342]}, '/home/anantara-maia-seychelles-hotel-review': {'name': 'Anantara Maia Seychelles', 'region': 'Mahé', 'location': 'Anse Boileau, Seychelles', 'country': 'Seychelles', 'continent': 'Africa', 'coordinates': [55.4798589, -4.7172646]}, '/home/belmond-grand-hotel-timeo-review': {'name': 'Grand Hotel Timeo, A Belmond Hotel', 'region': 'Taormina', 'location': 'Taormina, Italy', 'country': 'Italy', 'continent': 'Europe', 'coordinates': [15.29076, 37.85261]}, '/home/cambrian-adelboden-review': {'name': 'The Cambrian', 'region': 'Adelboden', 'location': 'Adelboden, Switzerland', 'country': 'Switzerland', 'continent': 'Europe', 'coordinates': [7.5611808, 46.4935487]}, '/home/canopy-hilton-london-city': {'name': 'Canopy by Hilton London City', 'region': 'London', 'location': 'London, United Kingdom', 'country': 'United Kingdom', 'continent': 'Europe', 'coordinates': [-0.075287, 51.51293]}, '/home/destinations/japan/disney/tokyo-disneyland-hotel-review': {'name': 'Tokyo Disneyland Hotel', 'region': 'Tokyo Disney Resort', 'location': 'Urayasu, Japan', 'country': 'Japan', 'continent': 'Asia', 'coordinates': [139.8782719, 35.6368248]}, '/home/destinations/japan/disney/tokyo-disneysea-hotel-miracosta-review': {'name': 'Tokyo DisneySea Hotel MiraCosta', 'region': 'Tokyo Disney Resort', 'location': 'Urayasu, Japan', 'country': 'Japan', 'continent': 'Asia', 'coordinates': [139.8879707, 35.6273011]}, '/home/destinations/japan/hotel-reviews/hoshinoya-kyoto': {'name': 'HOSHINOYA Kyoto', 'region': 'Kyoto', 'location': 'Kyoto, Japan', 'country': 'Japan', 'continent': 'Asia', 'coordinates': [135.6666274, 35.0162666]}, '/home/destinations/japan/hotel-reviews/park-hyatt-kyoto': {'name': 'Park Hyatt Kyoto', 'region': 'Kyoto', 'location': 'Kyoto, Japan', 'country': 'Japan', 'continent': 'Asia', 'coordinates': [135.7810481, 34.998989]}, '/home/destinations/japan/hotel-reviews/tokyo-edition-toranomon': {'name': 'The Tokyo EDITION, Toranomon', 'region': 'Tokyo', 'location': 'Tokyo, Japan', 'country': 'Japan', 'continent': 'Asia', 'coordinates': [139.7454448, 35.6647099]}, '/home/disneyland-hotel-paris-review': {'name': 'Disneyland Hotel Paris', 'region': 'Paris & surroundings', 'location': 'Chessy, France', 'country': 'France', 'continent': 'Europe', 'coordinates': [2.7810101, 48.8709272]}, '/home/disneyland-paris-hotel-castle-club-review': {'name': 'Disneyland Hotel Paris – Castle Club', 'region': 'Paris & surroundings', 'location': 'Chessy, France', 'country': 'France', 'continent': 'Europe', 'coordinates': [2.7810101, 48.8709272]}, '/home/glenagles-hotel-review': {'name': 'Gleneagles', 'region': 'Scotland', 'location': 'Auchterarder, United Kingdom', 'country': 'United Kingdom', 'continent': 'Europe', 'coordinates': [-3.7517422, 56.2834115]}, '/home/grand-hotel-tremezzo-review': {'name': 'Grand Hotel Tremezzo', 'region': 'Lake Como', 'location': 'Tremezzina, Italy', 'country': 'Italy', 'continent': 'Europe', 'coordinates': [9.2284382, 45.9848932]}, '/home/hotel-bristol-warsaw-review': {'name': 'Hotel Bristol', 'region': 'Warsaw', 'location': 'Warsaw, Poland', 'country': 'Poland', 'continent': 'Europe', 'coordinates': [21.0157244, 52.2424038]}, '/home/hotel-reviews/botanic-sanctuary-antwerp-review': {'name': 'Botanic Sanctuary Antwerp', 'region': 'Antwerp', 'location': 'Antwerp, Belgium', 'country': 'Belgium', 'continent': 'Europe', 'coordinates': [4.4057049, 51.2136338]}, '/home/hotel-reviews/efteling-grand-hotel-review': {'name': 'Efteling Grand Hotel', 'region': 'Kaatsheuvel', 'location': 'Kaatsheuvel, Netherlands', 'country': 'Netherlands', 'continent': 'Europe', 'coordinates': [5.0450988, 51.6494048]}, '/home/hotel-reviews/kruisheren-hotel-maastricht-review': {'name': 'Kruisherenhotel Maastricht', 'region': 'Maastricht', 'location': 'Maastricht, Netherlands', 'country': 'Netherlands', 'continent': 'Europe', 'coordinates': [5.6838029, 50.8487435]}, '/home/hotel-reviews/phantasialand-hotel-charles-lindbergh': {'name': 'Hotel Charles Lindbergh', 'region': 'Brühl', 'location': 'Brühl, Germany', 'country': 'Germany', 'continent': 'Europe', 'coordinates': [6.8792554, 50.8005076]}, '/home/hotel-rival-stockholm-review': {'name': 'Hotel Rival', 'region': 'Stockholm', 'location': 'Stockholm, Sweden', 'country': 'Sweden', 'continent': 'Europe', 'coordinates': [18.063769, 59.318234]}, '/home/hotel-villa-honegg-review': {'name': 'Hotel Villa Honegg', 'region': 'Lake Lucerne', 'location': 'Ennetbürgen, Switzerland', 'country': 'Switzerland', 'continent': 'Europe', 'coordinates': [8.4029759, 46.9948098]}, '/home/keemala-phuket-hotel-review': {'name': 'Keemala', 'region': 'Phuket', 'location': 'Kamala, Thailand', 'country': 'Thailand', 'continent': 'Asia', 'coordinates': [98.2788779, 7.9431911]}, '/home/le-negresco-hotel-review': {'name': 'Le Negresco', 'region': 'Nice', 'location': 'Nice, France', 'country': 'France', 'continent': 'Europe', 'coordinates': [7.2577521, 43.6947097]}, '/home/le-sirenuse-hotel-review-is-it-the-best-hotel-in-positano': {'name': 'Le Sirenuse', 'region': 'Positano', 'location': 'Positano, Italy', 'country': 'Italy', 'continent': 'Europe', 'coordinates': [14.4876265, 40.6287732]}, '/home/miramonti-boutique-hotel-review': {'name': 'Miramonti Boutique Hotel', 'region': 'South Tyrol', 'location': 'Hafling - Avelengo, Italy', 'country': 'Italy', 'continent': 'Europe', 'coordinates': [11.208877, 46.650047]}, '/home/old-town-chambers-edinburgh-review': {'name': 'Old Town Chambers', 'region': 'Edinburgh', 'location': 'Edinburgh, United Kingdom', 'country': 'United Kingdom', 'continent': 'Europe', 'coordinates': [-3.1908838, 55.9498687]}, '/home/one-and-only-portonovi-review': {'name': 'One&Only Portonovi', 'region': 'Herceg Novi', 'location': 'Kumbor, Montenegro', 'country': 'Montenegro', 'continent': 'Europe', 'coordinates': [18.598953, 42.43529]}, '/home/one-only-le-saint-geran-review': {'name': 'One&Only Le Saint Géran', 'region': 'Pointe de Flacq', 'location': 'Pointe de Flacq, Mauritius', 'country': 'Mauritius', 'continent': 'Africa', 'coordinates': [57.757, -20.16014]}, '/home/qasr-al-sarab-review': {'name': 'Qasr Al Sarab', 'region': 'Abu Dhabi', 'location': 'Al Mirayr, United Arab Emirates', 'country': 'United Arab Emirates', 'continent': 'Asia', 'coordinates': [54.3363345, 22.9003451]}, '/home/shangri-la-le-touessrok-mauritius-review': {'name': 'Shangri-La Le Touessrok', 'region': 'Trou d’Eau Douce', 'location': 'Trou d’Eau Douce VCA, Mauritius', 'country': 'Mauritius', 'continent': 'Africa', 'coordinates': [57.797108, -20.25208]}, '/home/splendido-belmond-review': {'name': 'Splendido, A Belmond Hotel', 'region': 'Portofino', 'location': 'Portofino, Italy', 'country': 'Italy', 'continent': 'Europe', 'coordinates': [9.21056, 44.3064]}, '/home/the-dolder-grand-zurich-review': {'name': 'The Dolder Grand', 'region': 'Zurich', 'location': 'Zurich, Switzerland', 'country': 'Switzerland', 'continent': 'Europe', 'coordinates': [8.5733694, 47.3727936]}, '/home/the-witchery-edinburgh-review': {'name': 'The Witchery by the Castle', 'region': 'Edinburgh', 'location': 'Edinburgh, United Kingdom', 'country': 'United Kingdom', 'continent': 'Europe', 'coordinates': [-3.195626, 55.948807]}, '/home/theme-parks/disney/newport-bay-club': {'name': 'Disney Newport Bay Club', 'region': 'Paris & surroundings', 'location': 'Coupvray, France', 'country': 'France', 'continent': 'Europe', 'coordinates': [2.7884463, 48.8649853]}, '/home/travel-guides/city-trip/london/kimpton-fitzroy-review': {'name': 'Kimpton Fitzroy London', 'region': 'London', 'location': 'London, United Kingdom', 'country': 'United Kingdom', 'continent': 'Europe', 'coordinates': [-0.1250476, 51.5226813]}, '/home/travel-guides/city-trip/london/the-franklin-review': {'name': 'The Franklin London', 'region': 'London', 'location': 'London, United Kingdom', 'country': 'United Kingdom', 'continent': 'Europe', 'coordinates': [-0.1686633, 51.4960516]}, '/home/travel-guides/city-trip/london/the-lanesborough-hotel-review': {'name': 'The Lanesborough', 'region': 'London', 'location': 'London, United Kingdom', 'country': 'United Kingdom', 'continent': 'Europe', 'coordinates': [-0.1526534, 51.5023351]}}

def promote(item):
    p=item.get("geocoding_preview", {}); cs=p.get("candidates", [])
    if not (p.get("strong_match") and not p.get("errors") and cs and item.get("image") and item.get("continent") and item.get("country")): return None
    c=cs[0]
    if not (c.get("accommodation") and c.get("name_score")==1 and c.get("city") and c.get("name")): return None
    # Require a full distinctive name match, not a match obtained by stripping locality words.
    generic={"hotel","resort","ryokan","the","and","a","by","spa","villas","villa","boutique","le","la","les"}
    def tokens(s): return set(normalize(s).split())-generic
    if not any(tokens(n)==tokens(c["name"]) and tokens(n) for n in search_names(item["title"])): return None
    city=c["city"]
    return dict(name=search_names(item["title"])[0],coordinates=c["coordinates"],continent=item["continent"],country=item["country"],region=city,location=city+", "+item["country"],image=item["image"],review=item["url"],category="hotel",linkLabel="Read my review",metadata=item.get("metadata",[]))

# V10: editorial destinations are independent of hotel geocoding.
EDITORIAL_PLACES = {
 'Amsterdam':('Netherlands','Amsterdam'), 'Kasteel de Haar':('Netherlands','Kasteel de Haar'),
 'Keukenhof':('Netherlands','Keukenhof'), 'Efteling':('Netherlands','Kaatsheuvel'),
 'Krakow':('Poland','Kraków'), 'Zakopane':('Poland','Zakopane'), 'Auschwitz':('Poland','Auschwitz'),
 'London':('United Kingdom','London'), 'Paris':('France','Paris & surroundings'),
 'Disneyland Paris':('France','Paris & surroundings'), 'Reims':('France','Reims'),
 'Colmar':('France','Colmar'), 'Strasbourg':('France','Strasbourg'),
 'French Riviera':('France','South of France'), 'South of France':('France','South of France'),
 'Phantasialand':('Germany','Brühl'), 'Santorini':('Greece','Santorini'), 'Puglia':('Italy','Puglia'),
 'Nara':('Japan','Nara'), 'Nintendo Museum':('Japan','Uji'), 'Universal Studios Japan':('Japan','Osaka'), 'Pokemon Cafe':('Japan','Tokyo'), 'Chocholow':('Poland','Zakopane'), 'Athens':('Greece','Athens'), 'Lake Como':('Italy','Lake Como'), 'Amalfi Coast':('Italy','Amalfi Coast'), 'Oktoberfest':('Germany','Munich'),
 'Tokyo':('Japan','Tokyo'), 'Kyoto':('Japan','Kyoto'), 'Osaka':('Japan','Osaka'),
 'Dubai':('United Arab Emirates','Dubai'), 'Abu Dhabi':('United Arab Emirates','Abu Dhabi'),
}

def editorial_destinations(item):
    source=' '.join([item['title'], key(item['url']).replace('-', ' ')])
    tags=item.get('metadata',[])
    countries={COUNTRIES[t.strip().casefold()] for t in tags if t.strip().casefold() in COUNTRIES and t.strip().casefold() not in CONTINENTS}
    # Avoid ambiguous short aliases (us, uk) and country names embedded in other names.
    for country in set(COUNTRIES.values()):
        if contains_phrase(source,country): countries.add(country)
    if item.get('country'): countries.add(item['country'])
    local={}
    for phrase,(country,region) in EDITORIAL_PLACES.items():
        if contains_phrase(source,phrase) or any(normalize(t)==normalize(phrase) for t in tags):
            if not countries or country in countries: local.setdefault(country,set()).add(region)
    if any(contains_phrase(source,x) for x in ('Tokyo Disney','Tokyo Disneyland','Tokyo DisneySea')):
        countries.add('Japan'); local['Japan']={'Tokyo Disney Resort'}
    if contains_phrase(source,'World of Frozen') and not countries:
        countries.add('France'); local['France']={'Paris & surroundings'}
    if contains_phrase(source,'Pokemon Cafe'):
        countries.add('Japan'); local['Japan']={'Osaka' if contains_phrase(source,'Osaka') else 'Tokyo'}
    countries.update(local)
    if countries:
        coords={'Tokyo Disney Resort':[139.88,35.63],'Tokyo':[139.77,35.68],'Osaka':[135.50,34.69],'Uji':[135.79,34.89],'Nara':[135.84,34.68],'Athens':[23.73,37.98],'Lake Como':[9.26,45.99],'Amalfi Coast':[14.60,40.63],'Munich':[11.57,48.14]}
        return [dict(country=c,continent=COUNTRY_CONTINENT.get(c),**({'region':r} if r else {}),**({'coordinates':coords[r]} if r in coords else {})) for c in sorted(countries) for r in sorted(local.get(c,{''}))]
    continents={c for c in CONTINENTS.values() if contains_phrase(source,c)}
    if item.get('continent'): continents.add(item['continent'])
    if continents: return [{'continent':c} for c in sorted(continents)]
    if item['category']=='hotel_roundup' and contains_phrase(source,'around the world'): return [{'scope':'world'}]
    return []

def editorial_category(k,title,tags):
    original=classify(k,title,tags)
    if original in ('hotel','hotel_roundup','destination_guide'): return original
    if not k.startswith('/home/') or re.search(r'/(category|tag)(/|$)',k): return original
    item={'url':BASE+k,'title':title,'metadata':[t.strip() for t in tags.split(';') if t.strip()],'category':'destination_guide'}
    destinations=editorial_destinations(item)
    if re.search(r'\b(vs|versus)\b',normalize(title+' '+k)) and len(destinations)>=2: return 'destination_guide'
    parts=k.strip('/').split('/')
    if any(x in parts for x in ('lifestyle','travel-essentials')): return original
    if original=='hotel_candidate': return original
    if any(x in parts for x in ('travel-guides','theme-parks','disney')): return 'destination_guide'
    if 'destinations' in parts and 'hotel-reviews' not in parts: return 'destination_guide'
    if destinations and re.search(r'\b(tour|afternoon tea|restaurant|thermal baths|cafe|things to know|places to eat|oktoberfest|city break|bucket list)\b',normalize(title+' '+k)): return 'destination_guide'
    return original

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
            p=Meta(); p.feed(fetch(u)); m=p.meta; title=m.get('og:title') or fallback_title; img=image_url(m.get('og:image') or fallback_img); tags='; '.join(p.original_tags)
            h=BOOTSTRAP.get(k,{}).copy(); h.update(by.get(k,{})); h.update(overrides.get(k,{})); category='hotel' if k in by or k in BOOTSTRAP else editorial_category(k,title,tags)
            if category not in ('hotel','hotel_roundup','destination_guide') and fallback_title:
                fallback_category=editorial_category(k,fallback_title,tags)
                if fallback_category: category=fallback_category; title=fallback_title
            if k==roundup: category='hotel_roundup'
            if not category and not h: continue
            category=h.get('category',category)
            if category!='hotel' or not all(h.get(x) for x in ('name','coordinates','continent','country','region','location')):
                item={'url':u,'title':title,'image':img,'category':category,'metadata':p.tags}
                item.update(geography(p.tags, title, k))
                if category=='hotel': item['location_excerpt']=' '.join(' '.join(p.location_text).split())[:2500]
                if k==roundup: item.update(continent='Europe',country='France',region='Paris & surroundings')
                if category in ('hotel_roundup','destination_guide'):
                    item['destinations']=overrides.get(k,{}).get('destinations',editorial_destinations(item))
                pending.append(item); continue
            h.update(review=u,category='hotel',linkLabel=h.get('linkLabel','Read my review'),metadata=p.tags)
            h['image']=image_url(img or h.get('image'))
            if h['image']: by[k]=h
        except Exception as e: errors+=1; print('Skipped',u,str(e))
        finally: time.sleep(.25)
    if errors: raise RuntimeError(f'{errors} fetch errors; preserving previous files')
    result=[h for k,h in by.items() if not (k in overrides and overrides[k] is None)]
    from collections import Counter
    print('Map hotels:',len(result),'Pending:',dict(Counter(h['category'] for h in pending)))
    hotels=[h for h in pending if h['category']=='hotel']
    print('Pending hotels with tags:',sum(bool(h['metadata']) for h in hotels),'of',len(hotels))
    print('Pending hotels with continent and country:',sum(bool(h.get('continent') and h.get('country')) for h in hotels),'of',len(hotels))
    if hotels: preview_geocode(pending)
    remaining=[]
    for item in pending:
        h=promote(item) if item['category']=='hotel' else None
        if h: by[key(h['review'])]=h
        else: remaining.append(item)
    pending=remaining
    result=[h for k,h in by.items() if not (k in overrides and overrides[k] is None)]
    print('V10D final map hotels:',len(result),'Remaining pending hotels:',sum(i['category']=='hotel' for i in pending))
    print('Editorial articles with destinations:',sum(bool(i.get('destinations')) for i in pending),'of',sum(i['category'] in ('hotel_roundup','destination_guide') for i in pending))
    for item in pending:
        if item.get('category') in ('hotel_roundup','destination_guide') and not item.get('destinations'): print('UNASSIGNED EDITORIAL:',item['url'])
    print('Map tag inventory:', dict(Counter(t.casefold() for item in result+pending if item.get('category') in ('hotel','hotel_roundup','destination_guide') for t in item.get('metadata',[]))))
    for item in pending: item.pop('location_excerpt',None)
    for name,data in [('locations.json',result),('pending.json',pending)]: (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
# Permanent Phantasialand destination grouping
BOOTSTRAP['/home/hotel-reviews/phantasialand-hotel-charles-lindbergh']['region'] = 'Phantasialand'

EDITORIAL_PLACES['Phantasialand'] = ('Germany', 'Phantasialand')

if __name__ == '__main__':
    main()
