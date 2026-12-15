"""Step 2: clean the crawl into .cache/stays.json for build_pages.py.

Usage: python3 scripts/stays/process.py [--names]
- Tidies names into readable form (2BHK not "02 Bhk", no slug hyphens,
  "Victoria's" not "Victoria'S", drops the directory's trailing "Rishikesh").
- Area: from a keyword in the name/address first (site AREAS names where they
  exist), else the nearest area centre within 1.2 km by map position (centres
  are the median position of the keyword-matched stays), else
  "Elsewhere in Rishikesh".
- Types (ks): every type with evidence: the directory's own section plus each
  type word found as a whole word in the name. One stay can be in several.
- Theme tags (t): pet, ganga, luxury, budget, pool (see tags()).
- Bedrooms (bd): from the name only (2BHK, 3 bedroom, 2BR, Studio, 1RK);
  0 = studio, 9 = 8+, left out when unknown or ambiguous (see bedrooms()).
- Drops duplicates (same name within 150 m).
--names prints a sample of raw -> cleaned names for eyeballing.
"""
import json, re, math, statistics, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cities import city_from_argv, cache_dir, CITIES, DEFAULT_CITY
# Names can hold characters a Windows console code page can't encode (Rishīkesh, Devanagari).
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
CITY=city_from_argv()            # --city <key>; default rishikesh
CITY_NAME=CITIES[CITY]['name']
S=cache_dir(CITY)
rows=[json.loads(l) for l in open(f'{S}/props.jsonl',encoding='utf8')]
rows=[r for r in rows if not r.get('error')]
# Google Maps places new to us with a confirmed booking link
# (import_google_stays.py): same row shape, marked with gm (their Maps link)
# The local .cache jsonl when present, else the committed google-stays[-<city>].tsv (google_stays.py), so CI keeps them.
import google_stays
rows+=google_stays.rows(CITY)
# Booking-found stays (import_new_stays.py): the committed registry scripts/stays/booking-stays.tsv, read directly so a
# rebuild on a machine without .cache/google-extra.jsonl keeps them. Ordinary stays: no gm, the booking page's own pin.
# They come after the crawl and Google rows, so the 150 m same-name drop below lets those win a clash.
from booking_stays import registry_rows
rows+=registry_rows(CITY)

SMALL={'in','on','by','the','and','of','at','with','near','to','for','from'}
UPPER={'bhk':'BHK','ac':'AC','ii':'II','iii':'III','iv':'IV','yha':'YHA','gmvn':'GMVN','oyo':'OYO','bnb':'BnB','wifi':'WiFi','tv':'TV','dlx':'Dlx','aiims':'AIIMS','spa':'Spa','nh':'NH','vip':'VIP','b&b':'B&B','bbq':'BBQ'}
def clean(n):
    n=re.sub(r"\s+",' ',n).strip()
    n=re.sub(r"(\w)'S\b",r"\1's",n)
    n=re.sub(r"(?<=\w)(['\")])(?=[A-Z])",r"\1 ",n)          # 'Kedar Residency'Rishikesh -> ' Rishikesh
    n=re.sub(r"\b0?(\d)\s*-?\s*bhk\b",lambda m:m.group(1)+'BHK',n,flags=re.I)
    n=re.sub(r"\s*-\s+|\s+-\s*",' – ',n)                # spaced hyphen -> en dash
    n=re.sub(r"(\w{3,})-(?=[A-Z])",r"\1 – ",n)  # Rishikesh-The -> Rishikesh – The
    n=n.replace('_',' ')
    n=re.sub(r'\bNh\s?(\d+)',r'NH\1',n)
    words=n.split(' '); out=[]
    for i,w in enumerate(words):
        core=w.strip('()\'",.').lower()
        prev=out[-1] if out else ''
        if core in UPPER: w=w.replace(w.strip('()\'",.'),UPPER[core])
        elif i>0 and core in SMALL and prev.isalpha() and prev not in ('–',) and not prev.endswith((',',':')) : w=w.lower()
        out.append(w)
    n=' '.join(out)
    n=re.sub(r"\s*,\s*",', ',n); n=re.sub(r"\s+",' ',n).strip(' ,–-')
    # drop a trailing bare "Rishikesh" the directory appends (keep it when it's most of the name)
    m=re.match(r"^(.*\S)[ ,]+"+CITY_NAME+r"$",n)
    if m and len(m.group(1).split())>=2 and not m.group(1).lower().endswith((' in',' of',' at',' near')): n=m.group(1).rstrip(' ,–')
    return n[0].upper()+n[1:] if n else n

AREAS_BY_CITY={}
AREAS_BY_CITY['haridwar']=[  # specific first
 ('Har Ki Pauri',['har ki pauri','har ki paudi','harkipauri','hari ki pauri','har-ki-pauri','brahmakund']),
 ('Upper Road & Mayapur',['upper road','mayapur','moti bazar','vishnu ghat','subhash ghat','birla ghat']),
 ('Kankhal',['kankhal','daksh','daksha']),
 ('Bhupatwala',['bhupatwala','bhupat wala','bhopatwala']),
 ('Shantikunj & Saptrishi',['shantikunj','shanti kunj','saptrishi','sapt rishi','saptarishi','sapta rishi','bharat mata']),
 ('Kharkhari',['kharkhari','khadkhadi','khar khari']),
 ('Railway Station',['railway station','station road','haridwar junction','rly station']),
 ('Jwalapur',['jwalapur','jawalapur']),
 ('Ranipur & BHEL',['bhel','ranipur','shivalik nagar','govindpuri','sector 1','sector 2','sector 4']),
 ('SIDCUL',['sidcul','roshnabad']),
 ('Delhi Road',['delhi road','delhi haridwar','bahadrabad','delhi highway','roorkee road']),
 ('Rishikesh Road & Motichur',['rishikesh road','motichur','raiwala','haridwar rishikesh road','dudhadhari','chandi']),
]
AREAS=[  # Rishikesh (default) — specific first; names match the site's AREAS where they exist
 ('Tapovan',['tapovan','tapoban']),
 ('Laxman Jhula',['laxman jhula','lakshman jhula','laxmanjhula','lakshmanjhula']),
 ('Swarg Ashram',['swarg ashram','swargashram','swargashram']),
 ('Ram Jhula',['ram jhula','ramjhula']),
 ('Muni Ki Reti',['muni ki reti','munikireti','muni-ki-reti']),
 ('Neelkanth Road',['neelkanth','mohanchatti','mohan chatti','phoolchatti','phool chatti']),
 ('Shivpuri & rafting belt',['shivpuri','byasi','kaudiyala','marine drive','brahmapuri','singtali','ghattu','gular']),
 ('Nirmal Bagh near Ganges',['nirmal bagh']),
 ('Triveni Ghat',['triveni']),
 ('AIIMS Rishikesh',['aiims']),
 ('Veerbhadra Temple',['virbhadra','veerbhadra','virbhadhra']),
 ('Ganga Barrage',['barrage','pashulok']),
 ('Nepali Farm',['nepali farm']),
 ('Raiwala & Shyampur',['raiwala','shyampur','khadri']),
 ('Dehradun Road',['dehradun road','jolly grant','bhaniyawala','doiwala']),
 ('Bypass Road',['bypass','by-pass','by pass']),
 ('Haridwar Road',['haridwar road']),
]
AREAS_BY_CITY['dehradun']=[  # specific first; keywords from the directory's own addresses (Dehradun, 2026-10)
 ('Sahastradhara Road',['sahastradhara','sahastra dhara','sahasradhara']),
 ('Mussoorie Road & Malsi',['mussoorie road','mussoorie diversion','mussoorie rd','malsi','kishanpur','purkul','purukul','salan gaon','bhagwantpur','bhagwant pur','gangol','panditwari','gajiawala','gajiyawala','sinola','bisht gaon','birpur','ghanghora']),
 ('Rajpur Road',['rajpur road','rajpur rd','rajpur','jakhan']),
 ('Dalanwala & Survey Chowk',['dalanwala','dilaram','astley hall','hathibarkala','old survey','survey chowk','kalidas','municipal road','chander lok','chanderlok','cantonment','cantt']),
 ('Clock Tower & Paltan Bazaar',['clock tower','ghanta ghar','paltan','dhamawala','tilak road','moti bazar']),
 ('Railway Station & Tyagi Road',['railway station','station road','tyagi road','race course','dehradun junction']),
 ('ISBT & Majra',['isbt','majra','shimla bypass','haridwar bypass','bus terminal']),
 ('Saharanpur Road & Patel Nagar',['saharanpur','patel nagar']),
 ('Haridwar Road & Rispana',['haridwar road','rispana','nehru colony','araghar','badripur','kargi','banjarawala','banjara wala','mothrowala','vidya vihar']),
 ('Clement Town & Mindrolling',['clement town','mindrolling']),
 ('FRI, Ballupur & Kaulagarh',['forest research','ballupur','new forest','kaulagarh','kolagarh','ongc']),
 ('Vasant Vihar & Indira Nagar',['vasant vihar','vasantvihar','indira nagar','indiranagar']),
 ('Chakrata Road & Premnagar',['chakrata road','chakrata rd','premnagar','prem nagar','nanda ki chowki','sudhowala','jhajra','selaqui','vikasnagar','vikas nagar']),
 ('Raipur & Maldevta',['raipur','maldevta','ladpur','nagal','aamwala']),
 ('Jolly Grant & Doiwala',['jolly grant','doiwala','bhaniyawala','thano','airport']),
]
AREAS_BY_CITY['mussoorie']=[  # west to east along the ridge, then the roads out; keywords from the directory's own addresses (2026-10)
 ('Landour & Char Dukan',['landour','char dukan','chardukan','sisters bazaar','woodstock','jabarkhet','pari tibba','tehri road','tehri rd']),
 ('Library Chowk & Charleville',['library','gandhi chowk','charleville','vincent hill']),
 ('Camel\'s Back Road & Gun Hill',['camel','gun hill','gunhill']),
 ('Mall Road & Kulri',['mall road','kulri','picture palace','clock tower','kalsia']),
 ('Happy Valley & Hathipaon',['happy valley','george everest','hathipaon','hathi paon']),
 ('Barlowganj & Jharipani',['barlow','jharipani','gharipani','dhobi']),
 ('Kempty Road',['kempty','kyarkuli','suwakholi']),
 ('Mussoorie Lake & Dehradun Road',['mussoorie lake','dehradun road','kolti']),
]
AREAS_BY_CITY['rishikesh']=AREAS
AREAS=AREAS_BY_CITY[CITY]
CENTER=CITIES[CITY]['center']
def km(a,b):
    R=6371; p=math.radians
    dlat=p(b[0]-a[0]); dlng=p(b[1]-a[1])
    h=math.sin(dlat/2)**2+math.cos(p(a[0]))*math.cos(p(b[0]))*math.sin(dlng/2)**2
    return 2*R*math.asin(math.sqrt(h))
# Dehradun and Mussoorie sit in big districts (Chakrata, Vikasnagar, Dhanaulti...): a stay far from the centre is "Outside",
# whatever its address says (an address saying "Chakrata Road" 60 km away is not on Dehradun's Chakrata Road).
HERE_CACHE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'.cache')
FAR_KM={'dehradun':30,'mussoorie':30}
MAP_KM={'dehradun':2.0,'mussoorie':1.5}   # how far from an area's centre an address-less stay still counts as in it (default 1.2 km)
for r in rows:
    r['clean']=clean(r.get('name') or r['listName'])
    hay=' '.join([r.get('name') or '',r['listName'],r.get('address') or '',r['url']]).lower().replace('-',' ')
    far=CITY in FAR_KM and r.get('lat') and km((r['lat'],r['lng']),CENTER)>FAR_KM[CITY]
    r['area']=None if far else next((a for a,kws in AREAS if any(k.replace('-',' ') in hay for k in kws)),None)
    r['how']='text' if r['area'] else None
# area centres from properties whose text names the area
cent={}
for a,_ in AREAS:
    pts=[(r['lat'],r['lng']) for r in rows if r['area']==a and r.get('lat')]
    if len(pts)>=3: cent[a]=(statistics.median(p[0] for p in pts),statistics.median(p[1] for p in pts))
for r in rows:
    if r['area'] or not r.get('lat'): continue
    p=(r['lat'],r['lng'])
    if km(p,CENTER)>30: r['area']=f'Outside {CITY_NAME}'; r['how']='map'; continue
    best=min(cent.items(),key=lambda kv:km(p,kv[1]),default=None)
    if best and km(p,best[1])<=MAP_KM.get(CITY,1.2): r['area']=best[0]; r['how']='map'
for r in rows:
    if not r['area']: r['area']=f'Elsewhere in {CITY_NAME}'
TYPE_WORDS=[('Dharamshalas',['dharamshala','dharmshala','dharmashala','dharamsala','dharmsala','yatri niwas','yatri nivas']),('Camps & tents',['camp','tent','glamp','campsite']),('Hostels',['hostel','zostel','backpacker']),('Resorts',['resort']),('Homestays',['homestay','home stay']),
 ('Guest houses',['guest house','guesthouse']),('Cottages',['cottage','chalet','farm stay','country house']),('Ashrams',['ashram']),('Villas',['villa']),('Aparthotels',['aparthotel']),
 ('Apartments',['apartment','bhk','flat','condo']),('Lodges',['lodge']),('Hotels',['hotel','inn','residency','palace'])]
TYPE_MAP={'Villas':'Villas','Apartments':'Apartments','Hostels':'Hostels','Bed and breakfasts':'B&Bs','Holiday rentals':'Holiday rentals'}
# The directory's own type/theme pages (.cache/official, saved by crawl.py).
OFFICIAL_TYPE={'hotels':'Hotels','apartments':'Apartments','hostels':'Hostels','guest-houses':'Guest houses','homestays':'Homestays','resorts':'Resorts',
 'bed-and-breakfasts':'B&Bs','villas':'Villas','aparthotels':'Aparthotels','holiday-homes':'Holiday rentals','campsites':'Camps & tents','luxury-tents':'Camps & tents',
 'lodges':'Lodges','condos':'Apartments','country-houses':'Cottages','farm-stays':'Cottages','chalets':'Cottages','inns':'Hotels','capsule-hotels':'Hotels','economy-hotels':'Hotels'}
OFFICIAL_THEME={'family-hotels':'family','spa-hotels':'spa','boutique-hotels':'boutique','business-hotels':'business','jacuzzi':'jacuzzi','pets-allowed':'pet',
 'pool-hotels':'pool','luxury-hotels':'luxury','luxury-accommodations':'luxury','small-luxury-hotels':'luxury','cheap-and-budget-hotels':'budget','extended-stay':'kitchen'}
SLUG_TYPE={'resort':'Resorts','hotel':'Hotels','hostel':'Hostels','apt':'Apartments','villa':'Villas','bnb':'B&Bs'}
official_types={}; official_themes={}
odir=f'{S}/official'
if os.path.isdir(odir):
    for fn in os.listdir(odir):
        m=re.match(r'(type|theme)_([a-z-]+?)-\d+\.html$',fn)
        if not m: continue
        key=m.group(2); target=(OFFICIAL_TYPE if m.group(1)=='type' else OFFICIAL_THEME).get(key)
        if not target: continue
        for u in set(re.findall(r'href="(https://[a-z0-9-]+\.uttarakhand-hotels\.com/en/)"',open(f'{odir}/{fn}',encoding='utf8').read())):
            (official_types if m.group(1)=='type' else official_themes).setdefault(u,set()).add(target)
for r in rows:
    # Every type with evidence: the directory's own section and type pages,
    # the type word it appends to the name / its URL prefix, then each type
    # word found as a whole word in the name. Weak hotel words (inn,
    # residency...) only count when nothing else is known.
    n=r['clean'].lower(); ks=[]
    def add(t):
        if t and t not in ks: ks.append(t)
    if r['type'] in TYPE_MAP: add(TYPE_MAP[r['type']])
    if r.get('gtype_word'):  # Google's type, for places without type words in the name
        n=n+' '+r['gtype_word'].lower()
    for t in sorted(official_types.get(r['url'],())): add(t)
    add(SLUG_TYPE.get(r['url'].split('//')[1].split('-')[0].split('.')[0]))
    for t,kws in TYPE_WORDS:
        words=['hotel'] if (t=='Hotels' and ks) else kws
        if t not in ks and any(re.search(r'\b'+re.escape(k)+r's?\b',n) for k in words): add(t)
    r['ks']=ks or ['Other stays']; r['kind']=r['ks'][0]
def _reattach_dup_links(city,dup_merges,id_of):
    """A registry row dropped as a duplicate (below) already has a verified ota-links.tsv row of its own, keyed to the
    slug that just lost its listing_id: import_new_stays.py writes one for every 'listed' registry row before process.py
    ever runs its own (stricter, freshly-crawled) same-name/150 m check. Left alone that row is dead weight -- nothing
    will ever build a page for its key -- and the real booking link it carries never reaches the stay that survives.
    Re-keys it onto the survivor instead of leaving the link lost. Conservative: never overwrites a survivor's existing
    verified link to a *different* URL on the same platform (prints instead, for a human to look at); only removes the
    orphan row once the link is safely attached (or was already identical) there, and only for a slug that isn't a live
    id anywhere in this city's own data (so a wrong guess can never delete a real stay's link)."""
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)),'ota-links.tsv')
    if not os.path.exists(path) or not dup_merges: return
    lines=open(path,encoding='utf8').read().splitlines()
    if not lines: return
    header=lines[0]
    by_key={}
    for ln in lines[1:]:
        if not ln.strip(): continue
        c=ln.split('\t')
        by_key.setdefault(c[0],[]).append(c)
    live_ids={x['id'] for x in data}
    changed=False; recovered=0
    for dropped_slug,survivor_obj in dup_merges:
        sid=id_of.get(id(survivor_obj))
        if not sid or sid==dropped_slug or dropped_slug not in by_key: continue
        for orig in list(by_key[dropped_slug]):
            c=(orig+['']*6)[:6]
            if c[1]!='verified' or not c[3]: continue
            ota,url=c[2],c[3]
            srows=by_key.get(sid,[])
            already=any(s[2]==ota and s[3]==url for s in srows)
            conflict=any(s[2]==ota and s[3]!=url for s in srows)
            if conflict:
                print(f'dedup: NOT re-attaching {ota} link of dropped {dropped_slug} to {sid}: {sid} already has a different {ota} link -- leaving both rows for a human to check')
                continue
            if not already:
                note=(c[4]+'; ' if c[4] else '')+f'recovered from duplicate registry row {dropped_slug} (process.py dedup)'
                by_key.setdefault(sid,[]).append([sid,'verified',ota,url,note,c[5]])
                recovered+=1; changed=True
                print(f'dedup: re-attached {ota} link of dropped {dropped_slug} to surviving stay {sid}')
            if dropped_slug not in live_ids:
                by_key[dropped_slug]=[x for x in by_key[dropped_slug] if x is not orig]
                changed=True
        if dropped_slug in by_key and not by_key[dropped_slug]:
            del by_key[dropped_slug]
    if not changed: return
    with open(path,'w',encoding='utf8',newline='\n') as f:
        f.write(header+'\n')
        for k in sorted(by_key):
            for c in by_key[k]:
                f.write('\t'.join(c)+'\n')
    print(f'dedup: ota-links.tsv updated for {city}: {recovered} link(s) recovered for surviving stays')
# de-duplicate: same clean name within 150 m
def _src(r):
    u=r.get('url') or ''
    if u.endswith('.booking/en/'): return 'registry'
    if r.get('gm'): return 'google'
    return 'crawl'
def _slug_of(r):
    return r['url'].split('//')[1].split('.')[0]
seen=[]; out=[]; dup_merges=[]   # (dropped registry slug, survivor row object) for every registry row dropped as a dup
for r in sorted(rows,key=lambda r:-(r.get('reviews') or 0)):
    match=None
    for s in seen:
        if s['clean'].lower()==r['clean'].lower() and r.get('lat') and s.get('lat') and km((s['lat'],s['lng']),(r['lat'],r['lng']))<0.15:
            match=s; break
    if match:
        # same visibility as the cross-city "already listed in" drop below: never silent.
        print('dedup:',_src(r),_slug_of(r),f"({r['clean']})",'is a duplicate of',_src(match),_slug_of(match),f"({match['clean']})",'in',CITY,'-- dropped')
        if _src(r)=='registry':
            dup_merges.append((_slug_of(r),match))
        continue
    seen.append(r); out.append(r)
def tags(r):
    t=[]; n=r['clean'].lower(); f=[x.lower() for x in (r.get('facilities') or [])]
    price=int(re.sub(r'\D','',r['price'])) if r.get('price') and re.search(r'\d',r['price']) else None
    if 'pets allowed' in f: t.append('pet')
    if CITY not in FAR_KM and re.search(r'ganga|ganges|river ?view|riverside|river side|ghat',n): t.append('ganga')   # Dehradun and Mussoorie are not on the Ganga
    if (r.get('stars') or 0)>=4 or (price and price>=8000): t.append('luxury')
    if price and price<=1500: t.append('budget')
    if any('pool' in x for x in f): t.append('pool')
    if any(x.startswith('spa') or 'massage' in x for x in f): t.append('spa')
    if 'jacuzzi' in f: t.append('jacuzzi')
    if any('kitchen' in x for x in f): t.append('kitchen')
    if any('business centre' in x or 'meeting' in x for x in f): t.append('business')
    if 'yoga class' in f or re.search(r'\byoga\b',n): t.append('yoga')
    if any('airport shuttle' in x for x in f): t.append('airport')
    if re.search(r'\bfamily\b',n): t.append('family')
    if 'Hostels' in r.get('ks',[]) or re.search(r'backpack|\bdorms?\b|\bbunks?\b|zostel|hosteller|gostops|moustache|madpackers',n): t.append('backpacker')
    for th in sorted(official_themes.get(r['url'],())):
        if th not in t: t.append(th)
    return t
NUM_WORDS={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10}
BD_NUM=r'(\d{1,2}|'+'|'.join(NUM_WORDS)+r')'
def bedrooms(r):
    """bd: bedrooms stated in the name. 0 = studio / 1RK, 1-8, 9 = 8+.
    None (field left out) when the name doesn't say, or says two different
    sizes ("1 & 2 BHK"): never guessed. The crawled facilities never state
    a bedroom count, so the name is the only evidence."""
    n=r['clean'].lower(); found=set()
    for pat in (BD_NUM+r'\s*-?\s*bhk\b', BD_NUM+r"\s*-?\s*bed\s?rooms?\b(?:'s)?", r'\b(\d)\s*-?\s*br\b'):
        for m in re.finditer(pat,n):
            v=m.group(1); found.add(NUM_WORDS.get(v) or int(v))
    for m in re.finditer(r'\b(\d)\s*(?:&|and|or|/|,)\s*\d\s*-?\s*(?:bhk|bed\s?rooms?)\b',n): found.add(int(m.group(1)))  # "1 & 2BHK": mixed
    if re.search(r'\b1\s*-?\s*rk\b',n): found.add(0)
    # "Studio" as the unit, not a "pottery/yoga studio" on site
    if not found and re.search(r'(?<!pottery )(?<!yoga )(?<!art )(?<!dance )(?<!music )(?<!photo )\bstudio\b',n): found.add(0)
    if len(found)!=1: return None
    v=found.pop()
    return 9 if v>8 else v
# A property the directory lists in two cities (a Jolly Grant stay in both Rishikesh's and Dehradun's list) is listed once, in
# the city that already has it; a different property with the same slug gets the city name added. Only for the cities
# added after Rishikesh and Haridwar, whose data is already settled.
if CITY in FAR_KM:
    import json as _json
    taken={}
    for other in CITIES:
        f=os.path.join(HERE_CACHE,'stays.json') if other==DEFAULT_CITY else os.path.join(HERE_CACHE,other,'stays.json')
        if other!=CITY and os.path.exists(f):
            for x in _json.load(open(f,encoding='utf8')): taken.setdefault(x['id'],(other,x.get('ll')))
    keep=[]
    for r in out:
        slug=r['url'].split('//')[1].split('.')[0]
        if slug in taken:
            oc,oll=taken[slug]
            if oll and r.get('lat') and km((r['lat'],r['lng']),tuple(oll))<1.0:
                print('already listed in',oc,':',slug); continue
            r['url_slug']=slug+'-'+CITY
        keep.append(r)
    out=keep
# Two different properties can share one slug (a crawled stay and a Google Maps one of another place: the Dec 2026 CI run
# crashed on this). The first, with the most reviews, keeps the slug; the next gets -2, -3 ... and, like any new slug, its own
# listing_id. Never silent.
_used=set()
for r in out:
    _s=r.get('url_slug') or r['url'].split('//')[1].split('.')[0]
    if _s in _used:
        _n=2
        while f'{_s}-{_n}' in _used: _n+=1
        print('slug clash:',_s,f"({r['clean']})",'->',f'{_s}-{_n}')
        r['url_slug']=f'{_s}-{_n}'; _s=r['url_slug']
    _used.add(_s)
data=[{'id':r.get('url_slug') or r['url'].split('//')[1].split('.')[0],'ad':r.get('address') or '','ll':[r['lat'],r['lng']] if r.get('lat') else None,'t':tags(r),'n':r['clean'],'u':r['url'],'s':int(r['stars'] or 0),'a':r['area'],'k':r['kind'],'ks':r['ks'],'g':r.get('guestRating'),'c':r.get('reviews'),'f':r.get('facilities') or [],'p':(int(re.sub(r'\D','',r['price'])) if r.get('price') and re.search(r'\d',r['price']) else None)} for r in out]
assert len({x['id'] for x in data})==len(data), 'two stays share one id (a Google/registry slug clash would map them to one listing_id)'
# A registry row process.py's own dedup (above) drops as a duplicate already has a verified ota-links.tsv row of its own
# (import_new_stays.py writes one for every 'listed' registry row), keyed to the slug that just lost its listing_id.
# Left alone, that row is dead: it names a key nothing will ever build a page for, and the real booking link it carries
# is lost for the stay that actually survives. Re-key it onto the survivor so the link reaches a live stay.
if dup_merges:
    id_of={id(r):x['id'] for x,r in zip(data,out)}
    _reattach_dup_links(CITY,dup_merges,id_of)
for x,r in zip(data,out):
    if r.get('gm'): x['gm']=r['gm']
    b=bedrooms(r)
    if b is not None: x['bd']=b
# Stable numeric listing_id (primary key) per stay, kept in the committed
# registry listing-ids.tsv: existing ids never change or get reused; new
# stays get the next number; our own 3 stays are 1-3.
REG=os.path.join(os.path.dirname(os.path.abspath(__file__)),'listing-ids.tsv')
OWN_KEYS=['advaitam-ganga-hill-view-homestay-by-the-ganges-ghat','villa-elysium-the-himalayan-ganges-view-yoga-retreat','villa-yoga-retreat-at-the-ganges-in']
reg={}; reg_city={}; reg_active={}
if os.path.exists(REG):
    for line in open(REG,encoding='utf8').read().splitlines()[1:]:
        c=line.split('\t'); lid,slug=c[0],c[1]
        reg[slug]=int(lid); reg_active[slug]=c[2] if len(c)>2 else '1'
        reg_city[slug]=c[3] if len(c)>3 else DEFAULT_CITY
nxt=max(reg.values(),default=3)+1
if CITY==DEFAULT_CITY:
    for k in OWN_KEYS:
        if k not in reg and k in {x['id'] for x in data}: reg[k]=OWN_KEYS.index(k)+1; reg_city[k]=CITY
for x in sorted(data,key=lambda x:x['id']):
    if x['id'] not in reg: reg[x['id']]=nxt; reg_city[x['id']]=CITY; nxt+=1
for x in data: x['lid']=reg[x['id']]; x['cy']=CITY
live={x['id'] for x in data}
for slug in reg:
    if reg_city.get(slug)==CITY: reg_active[slug]='1' if slug in live else '0'
with open(REG,'w',encoding='utf8',newline='\n') as fh:
    fh.write('listing_id\tslug\tactive\tcity\n')
    for slug,lid in sorted(reg.items(),key=lambda kv:kv[1]): fh.write(f"{lid}\t{slug}\t{reg_active.get(slug,'1')}\t{reg_city.get(slug,DEFAULT_CITY)}\n")
data.sort(key=lambda d:d['n'].lower())
with open(f'{S}/stays.json','w',encoding='utf8',newline='\n') as fh: json.dump(data,fh,ensure_ascii=False,separators=(',',':'))
from collections import Counter
print('rows',len(rows),'kept',len(data))
print('stars',sorted(Counter(d['s'] for d in data).items()))
print('areas',Counter(d['a'] for d in data).most_common())
print('kinds',Counter(d['k'] for d in data).most_common())
print('bedrooms',sorted(Counter(d['bd'] for d in data if 'bd' in d).items()),'unknown',sum('bd' not in d for d in data))
print('area by text/map/none',Counter(r['how'] for r in rows))
if '--names' in sys.argv:
    for r in rows[:: max(1,len(rows)//40)]: print(f"{r['listName'][:60]:60} -> {r['clean']}")
