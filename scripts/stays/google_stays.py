"""Committed registry of the Google Maps stays (RH-CHORE-6), so a rebuild without .cache (the CI refresh) keeps them.

<cache>/google-extra.jsonl (import_google_stays.py, git-ignored) -> scripts/stays/google-stays[-<city>].tsv with only
what process.py needs: slug, name, type, gtype_word, lat, lng, gm (the Google Maps link). No phone, address, rating or
other Places data (BigQuery places_lodging stays internal). Rows keep the jsonl's order (import_google_stays.py sorts
by place id), because process.py's same-name drop keeps the first row; the other row fields are constants.

Usage: node scripts/py.mjs scripts/stays/google_stays.py   (export every city; import_google_stays.py runs it too)
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cities import cache_dir, CITIES, DEFAULT_CITY

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ['slug', 'name', 'type', 'gtype_word', 'lat', 'lng', 'gm']


def tsv_path(city):
    return os.path.join(HERE, 'google-stays.tsv' if city == DEFAULT_CITY else f'google-stays-{city}.tsv')


def jsonl_path(city):
    return os.path.join(cache_dir(city), 'google-extra.jsonl')


def export(city):
    src = jsonl_path(city)
    if not os.path.exists(src):
        return None
    rows = [json.loads(l) for l in open(src, encoding='utf-8') if l.strip()]
    with open(tsv_path(city), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\t'.join(COLS) + '\n')
        for r in rows:
            vals = [r['url'].split('//')[1].split('.')[0], r['name'], r.get('type') or '', r.get('gtype_word') or '',
                    repr(r['lat']), repr(r['lng']), r['gm']]
            assert not any(('\t' in v or '\n' in v) for v in vals), vals
            fh.write('\t'.join(vals) + '\n')
    return len(rows)


def rows(city):
    """process.py's Google rows: the local jsonl when present, else the committed TSV (same rows)."""
    src = jsonl_path(city)
    if os.path.exists(src):
        return [json.loads(l) for l in open(src, encoding='utf-8') if l.strip()]
    f = tsv_path(city)
    if not os.path.exists(f):
        return []
    lines = open(f, encoding='utf-8').read().split('\n')
    head = lines[0].split('\t')
    out = []
    for line in lines[1:]:
        if not line:
            continue
        d = dict(zip(head, line.split('\t')))
        out.append({'url': f"https://{d['slug']}.gmaps/en/", 'gm': d['gm'], 'listName': d['name'], 'name': d['name'],
                    'type': d['type'], 'gtype_word': d['gtype_word'] or None, 'schemaType': 'Hotel', 'stars': 0,
                    'lat': float(d['lat']), 'lng': float(d['lng']), 'facilities': [], 'address': '', 'price': None})
    return out


if __name__ == '__main__':
    print({c: export(c) for c in CITIES}, 'Google stays exported')
