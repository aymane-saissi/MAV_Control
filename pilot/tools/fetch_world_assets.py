"""Chapter 46: fetch, once, the scanned materials and the photographed sky the replay's world is made of,
and store them small enough for a web page in pilot/static/world/. Run by hand; the site never fetches anything.

Everything comes from Poly Haven (polyhaven.com) and is CC0 (public domain). What was taken is listed in
pilot/static/world/ASSETS.md. What is sent: the names of the assets asked for, and a generic client name.

    python pilot/tools/fetch_world_assets.py            (needs the network and Pillow; about 40 MB down, 12 MB kept)
"""
import io, json, time, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
OUT = Path(__file__).resolve().parents[1] / 'static' / 'world'; API = 'https://api.polyhaven.com'
SKY = 'kloofendal_48d_partly_cloudy_puresky'
MATERIALS = dict(soil='farm_soil', grass='leafy_grass', gravel='gravel_road', asphalt='asphalt_02', planks='weathered_planks', white='white_planks_clean', iron='corrugated_iron', tiles='clay_roof_tiles_02')


def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-fetch-script'}), timeout=180) as r: b = r.read()
    return b if raw else json.loads(b)


def main():
    OUT.mkdir(parents=True, exist_ok=True); rows = []
    f = get(f'{API}/files/{SKY}'); hdr = get(f['hdri']['1k']['hdr']['url'], raw=True); (OUT / 'sky_1k.hdr').write_bytes(hdr)                       # lights the scene
    im = Image.open(io.BytesIO(get(f['tonemapped']['url'], raw=True))).convert('RGB').resize((4096, 2048), Image.LANCZOS); im.save(OUT / 'sky.jpg', quality=86)   # is seen
    a = np.asarray(im.resize((1024, 512)), float).sum(axis=2); a[300:] = 0; i, j = np.unravel_index(int(np.argmax(a)), a.shape)                     # where the sun is in the photograph
    rows.append((SKY, 'sky_1k.hdr, sky.jpg', 'the sky and the light')); meta = dict(sky=SKY, sun_uv=[(j + 0.5) / 1024, (i + 0.5) / 512], materials={})
    for key, name in MATERIALS.items():
        f = get(f'{API}/files/{name}'); kinds = dict(diff=('Diffuse', 84), nor=('nor_gl', 86), arm=('arm', 78)); got = []
        for short, (kind, q) in kinds.items():
            if kind not in f: continue
            Image.open(io.BytesIO(get(f[kind]['1k']['jpg']['url'], raw=True))).convert('RGB').save(OUT / f'{key}_{short}.jpg', quality=q, optimize=True); got.append(f'{key}_{short}.jpg')
        info = get(f'{API}/info/{name}'); meta['materials'][key] = dict(source=name, size_m=float((info.get('dimensions') or [2000, 2000])[0]) / 1000.0, maps=[g.split('_')[-1][:-4] for g in got]); rows.append((name, ', '.join(got), f'material: {key}')); time.sleep(0.5)
    json.dump(meta, open(OUT / 'world.json', 'w'), indent=1)
    with open(OUT / 'ASSETS.md', 'w') as h:
        h.write('# What the replay\'s world is made of (chapter 46)\n\nEvery file here comes from Poly Haven (https://polyhaven.com) and is **CC0** (public domain, https://polyhaven.com/license).\n'
                'Fetched once by `pilot/tools/fetch_world_assets.py` and `pilot/tools/bake_cards.py`, made smaller, and stored. The site fetches nothing.\n\n| Poly Haven asset | files here | used as | licence |\n|---|---|---|---|\n')
        for name, files, use in rows: h.write(f'| [{name}](https://polyhaven.com/a/{name}) | {files} | {use} | CC0 |\n')
    print(json.dumps(meta)); print('kept', round(sum(p.stat().st_size for p in OUT.iterdir()) / 1e6, 1), 'MB')


if __name__ == '__main__': main()
