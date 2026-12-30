"""
make_real_city
    - chapter 44: the building footprints of a district of a real city, from
      OpenStreetMap, as a small file the simulation reads. Run once; at run
      time nothing is fetched.

    What is sent: a bounding box (four numbers) in a public query. Nothing else.
    What comes back: (c) OpenStreetMap contributors, Open Database Licence
    (https://www.openstreetmap.org/copyright). The files written carry that credit.

    A building's height is its `height` tag; failing that its `building:levels`
    times 3.2 m; failing that 12 m. Which of the three is kept for each building
    (0, 1, 2). Where a building is drawn in parts (`building:part`), the parts
    are used and the outline is dropped. Courtyards (holes) are filled in.

    usage: python tools/make_real_city.py [paris_la_defense london_city tokyo_shinjuku]
"""
import json, os, sys, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / 'worlds'
MIRRORS = ('https://overpass.openstreetmap.fr/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass-api.de/api/interpreter')
HALF = 1200.0                     # m: the district is 2.4 km on a side
FLOOR_M, DEFAULT_M = 3.2, 12.0
CITIES = dict(paris_la_defense=dict(name='La Défense, Paris', centre=(48.8915, 2.2400)),
              london_city=dict(name='City of London', centre=(51.5120, -0.0850)),
              tokyo_shinjuku=dict(name='Nishi-Shinjuku, Tokyo', centre=(35.6895, 139.6935)))
CREDIT = '© OpenStreetMap contributors. Open Database Licence (ODbL), https://www.openstreetmap.org/copyright'


def ask(query):
    for attempt in range(8):
        url = MIRRORS[attempt % len(MIRRORS)]
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=urllib.parse.urlencode({'data': query}).encode(), headers={'User-Agent': 'city-footprints-script'}), timeout=180) as r:
                text = r.read().decode()
            if text.lstrip().startswith('{'): return json.loads(text)['elements']
        except Exception as e: print('  ', url.split('/')[2], type(e).__name__)
        time.sleep(6 + 4 * attempt)
    raise SystemExit('no mirror answered')


def rings(el):
    """the outer rings of a way or a multipolygon relation, as lists of (lat, lon)"""
    if el['type'] == 'way': return [[(p['lat'], p['lon']) for p in el.get('geometry', [])]]
    parts = [[(p['lat'], p['lon']) for p in m.get('geometry', [])] for m in el.get('members', []) if m.get('type') == 'way' and m.get('role', 'outer') != 'inner' and m.get('geometry')]
    out = []                                              # join ways that share end points into closed rings
    while parts:
        ring = parts.pop(0)
        while ring[0] != ring[-1]:
            for k, p in enumerate(parts):
                if p[0] == ring[-1]: ring += p[1:]; parts.pop(k); break
                if p[-1] == ring[-1]: ring += p[::-1][1:]; parts.pop(k); break
            else: break
        out.append(ring)
    return out


def number(text):
    try: v = float(str(text).lower().replace('m', '').replace(',', '.').strip()); return v if 0 < v < 900 else None
    except ValueError: return None


def inside(pt, poly):
    x, y = pt; px, py = poly[:, 0], poly[:, 1]; qx, qy = np.roll(px, -1), np.roll(py, -1)
    with np.errstate(divide='ignore', invalid='ignore'): c = ((py > y) != (qy > y)) & (x < (qx - px) * (y - py) / (qy - py) + px)
    return bool(c.sum() % 2)


def make(key):
    c = CITIES[key]; lat0, lon0 = c['centre']; dlat = np.degrees(HALF / 6371000.0); dlon = dlat / np.cos(np.radians(lat0)); box = f'({lat0 - dlat:.5f},{lon0 - dlon:.5f},{lat0 + dlat:.5f},{lon0 + dlon:.5f})'
    to_ne = lambda ring: np.array([[6371000.0 * np.radians(la - (lat0 - dlat)), 6371000.0 * np.radians(lo - (lon0 - dlon)) * np.cos(np.radians(lat0))] for la, lo in ring])      # north, east from the south-west corner (m)
    print(key, box)
    B = ask(f'[out:json][timeout:170];(way["building"]{box};relation["building"]{box};way["building:part"]{box};relation["building:part"]{box};);out geom;')
    G = ask(f'[out:json][timeout:170];(way["natural"="water"]{box};relation["natural"="water"]{box};way["leisure"~"^(park|garden|pitch)$"]{box};relation["leisure"~"^(park|garden)$"]{box};way["landuse"~"^(grass|recreation_ground|cemetery)$"]{box};);out geom;')
    L = ask(f'[out:json][timeout:170];(way["natural"="coastline"]{box};way["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified|motorway_link|trunk_link|primary_link|pedestrian|living_street)$"]{box};way["railway"~"^(rail|subway|light_rail)$"][!"tunnel"]{box};);out geom;')
    polys = []
    for el in B:
        t = el.get('tags', {}); part = 'building:part' in t and t.get('building:part') != 'no'; h = number(t.get('height')); src = 0
        if h is None: lv = number(t.get('building:levels')); h, src = (lv * FLOOR_M, 1) if lv else (DEFAULT_M, 2)
        for ring in rings(el):
            if len(ring) < 4: continue
            p = to_ne(ring[:-1] if ring[0] == ring[-1] else ring)
            if len(p) >= 3 and p[:, 0].max() > 0 and p[:, 1].max() > 0 and p[:, 0].min() < 2 * HALF and p[:, 1].min() < 2 * HALF: polys.append(dict(p=p, h=float(h), src=src, part=part, name=t.get('name', '')))
    outlines = [b for b in polys if not b['part']]; parts = [b for b in polys if b['part']]; cents = np.array([b['p'].mean(axis=0) for b in parts]) if parts else np.zeros((0, 2)); kept, dropped = [], 0
    for b in outlines:                                    # an outline drawn again in parts: keep the parts
        lo, hi = b['p'].min(axis=0), b['p'].max(axis=0); near = np.where(np.all((cents >= lo) & (cents <= hi), axis=1))[0] if len(cents) else []
        if any(inside(cents[k], b['p']) for k in near): dropped += 1
        else: kept.append(b)
    kept += parts
    # the ground, for the picture only, as 1 m grids: 1 water, 2 green, 3 road, 4 main road, 5 railway
    from PIL import Image, ImageDraw
    from scipy import ndimage
    N = int(2 * HALF); im = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(im); xy = lambda p: [(float(e), float(n)) for n, e in p]
    for want in (2, 1):                                   # green first, water over it
        for el in G:
            t = el.get('tags', {}); kind = 1 if t.get('natural') == 'water' else 2
            if kind != want: continue
            for ring in rings(el):
                if len(ring) >= 4: dr.polygon(xy(to_ne(ring)), fill=kind)
    ground = np.array(im)
    coast = [to_ne([(p['lat'], p['lon']) for p in el['geometry']]) for el in L if el.get('tags', {}).get('natural') == 'coastline']
    if coast:                                             # tidal water is mapped by its shore line, water on the right of it: fill from there
        wall = Image.new('L', (N, N), 0); wd = ImageDraw.Draw(wall); seeds = []
        for c_ in coast:
            wd.line(xy(c_), fill=1, width=2); d = np.diff(c_, axis=0); m = 0.5 * (c_[1:] + c_[:-1]); L_ = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)
            seeds += list(m + 4.0 * np.column_stack((-d[:, 1], d[:, 0])) / L_[:, None])              # 4 m to the right of the way (north, east axes)
        lab, _ = ndimage.label(np.array(wall) == 0); ids = {int(lab[int(n_), int(e_)]) for n_, e_ in seeds if 0 <= n_ < N and 0 <= e_ < N} - {0}
        sizes = ndimage.sum(np.ones_like(lab), lab, list(ids)) if ids else []
        for i_, sz in zip(ids, sizes):
            if sz < 0.5 * N * N: ground[lab == i_] = 1     # never more than half the district: a guard against a broken shore line
    rd = Image.new('L', (N, N), 0); rr = ImageDraw.Draw(rd); roads = rail = 0
    for el in L:
        t = el.get('tags', {}); p = to_ne([(q['lat'], q['lon']) for q in el.get('geometry', [])])
        if len(p) < 2 or t.get('tunnel') in ('yes', 'building_passage'): continue
        if 'railway' in t: rr.line(xy(p), fill=5, width=4); rail += 1
        elif 'highway' in t:
            main = t['highway'] in ('motorway', 'trunk', 'primary', 'secondary', 'motorway_link', 'trunk_link', 'primary_link'); rr.line(xy(p), fill=4 if main else 3, width=14 if main else 8); roads += 1
    rd = np.array(rd); ground = np.where((rd > 0) & (ground != 1), rd, ground).astype(np.uint8)
    n = np.array([len(b['p']) for b in kept]); meta = dict(key=key, name=c['name'], credit=CREDIT, fetched=time.strftime('%Y-%m-%d'), centre_lat_lon=c['centre'], side_m=2 * HALF, buildings=len(kept), outlines_replaced_by_their_parts=dropped,
                                                           height_from=dict(height_tag=int(sum(b['src'] == 0 for b in kept)), floors_times_3_2_m=int(sum(b['src'] == 1 for b in kept)), default_12_m=int(sum(b['src'] == 2 for b in kept))),
                                                           ground_share=dict(water=round(float((ground == 1).mean()), 3), green=round(float((ground == 2).mean()), 3), roads=round(float(((ground == 3) | (ground == 4)).mean()), 3), railway=round(float((ground == 5).mean()), 3)), tallest=sorted([(round(b['h'], 1), b['name']) for b in kept if b['src'] == 0], reverse=True)[:6], rule='height tag; else floors x 3.2 m; else 12 m. Parts replace outlines. Courtyards filled. Flat roofs. Flat ground.')
    np.savez_compressed(OUT / f'{key}.npz', xy=np.vstack([b['p'] for b in kept]).astype(np.float32), n=n.astype(np.int32), h=np.array([b['h'] for b in kept], np.float32), src=np.array([b['src'] for b in kept], np.int8),
                        water=np.packbits(ground == 1), green=np.packbits(ground == 2), road=np.packbits(ground == 3), main_road=np.packbits(ground == 4), rail=np.packbits(ground == 5))
    json.dump(meta, open(OUT / f'{key}.json', 'w'), indent=1, ensure_ascii=False); print('  ', json.dumps(meta, ensure_ascii=False)[:600])


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for k in (sys.argv[1:] or list(CITIES)): make(k)
