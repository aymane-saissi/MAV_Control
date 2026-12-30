"""Chapter 46: photograph real plant models from several sides, once, for use as cards in the replay.

A tree of two million triangles cannot be drawn a thousand times in a web page. The usual answer in games is to
render the real model from a ring of directions and to draw those pictures on crossed cards. This tool does that
in a headless browser: it downloads a model from Poly Haven (CC0) into a scratch folder, renders it from VIEWS
directions with a see-through background and even light, and stores one strip of pictures per plant in
pilot/static/world/card_<name>.webp, with its size in world.json. The models themselves are not stored.

    python pilot/tools/bake_cards.py [name ...]      (needs the network, node with playwright, Pillow; minutes per plant)
"""
import functools, http.server, json, os, subprocess, sys, tempfile, threading, urllib.request
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent; STATIC = HERE.parent / 'static'; OUT = STATIC / 'world'; API = 'https://api.polyhaven.com'
PLANTS = dict(tree='island_tree_02', tree2='searsia_lucida', fir='fir_sapling', bush='shrub_04', crop='nettle_plant', weed='weed_plant_02')
VIEWS, MOST = 6, 4
SIDE = dict(tree=512, tree2=512, fir=512, bush=512, crop=256, weed=256)
LIFT = dict(tree=1.35, tree2=1.4, fir=1.45, bush=1.6, crop=2.1, weed=1.7)     # the pictures are lit once here and again in the scene: each is lifted, out = 1 - (1 - in) ** LIFT, so that it is not darkened twice

PAGE = """<!doctype html><script type="importmap">{"imports":{"three":"/static/vendor/three.module.min.js","three/addons/utils/BufferGeometryUtils.js":"/tools/utils/BufferGeometryUtils.js"}}</script>
<canvas id="c" width="%d" height="%d"></canvas><script type="module">
import * as THREE from 'three'; import { GLTFLoader } from '/tools/vendor/GLTFLoader.js';
const N = %d, S = %d, MOST = %d, cv = document.getElementById('c'), r = new THREE.WebGLRenderer({ canvas: cv, alpha: true, antialias: true, preserveDrawingBuffer: true }); r.setClearColor(0x000000, 0); r.setScissorTest(true); r.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene(); scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8f7a, 2.4)); const d = new THREE.DirectionalLight(0xffffff, 1.1); d.position.set(0.3, 1, 0.2); scene.add(d);
new GLTFLoader().load('/model/' + new URLSearchParams(location.search).get('m'), (g) => { const m = g.scene; scene.add(m); m.updateMatrixWorld(true);
  m.traverse((o) => { if (o.isMesh) { for (const k of [].concat(o.material)) { k.side = THREE.DoubleSide; if (k.map && (k.transparent || k.alphaMap || k.alphaTest > 0)) { k.alphaTest = 0.4; k.transparent = false; } } } });
  // a file is often several plants laid in a row: each child that holds a mesh is one plant, photographed on its own (the finest level of detail only)
  let kids = m.children.filter((c) => { let has = false; c.traverse((o) => { has = has || o.isMesh; }); return has && !/LOD[1-9]/.test(c.name); }); if (!kids.length) kids = [m];
  kids.sort((a, b) => new THREE.Box3().setFromObject(b).getSize(new THREE.Vector3()).y - new THREE.Box3().setFromObject(a).getSize(new THREE.Vector3()).y); kids = kids.slice(0, MOST); const out = [];
  kids.forEach((kid, row) => { for (const c of m.children) c.visible = kids.length === 1 && kid === m ? true : c === kid; if (kid === m) m.visible = true;
    const b = new THREE.Box3().setFromObject(kid), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()), side = Math.max(s.x, s.z, s.y) * 1.04; let tris = 0; kid.traverse((o) => { if (o.isMesh) tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; });
    const cam = new THREE.OrthographicCamera(-side / 2, side / 2, side / 2, -side / 2, 0.01, 4000 + side * 10), far = 50 + side * 4;
    for (let k = 0; k < N; k++) { const a = k / N * Math.PI * 2; cam.position.set(c.x + Math.sin(a) * far, b.min.y + side / 2 + far * 0.12, c.z + Math.cos(a) * far); cam.lookAt(c.x, b.min.y + side / 2 - 0.0 * side, c.z); cam.updateProjectionMatrix(); const y = (kids.length - 1 - row) * S; r.setViewport(k * S, y, S, S); r.setScissor(k * S, y, S, S); r.render(scene, cam); }
    out.push({ name: kid.name, side_m: side, height_m: s.y, width_m: Math.max(s.x, s.z), triangles: Math.round(tris) }); });
  const crop = document.createElement('canvas'); crop.width = N * S; crop.height = kids.length * S; crop.getContext('2d').drawImage(cv, 0, cv.height - kids.length * S, N * S, kids.length * S, 0, 0, N * S, kids.length * S);
  window.done = { plants: out, png: crop.toDataURL('image/png') }; }, undefined, (e) => { window.done = { error: String(e) }; });
</script>"""
NODE = """const { chromium } = require('playwright'); (async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage(); p.on('pageerror', (e) => console.error(String(e)));
  await p.goto(process.argv[2]); await p.waitForFunction(() => window.done, null, { timeout: 900000 }); console.log(JSON.stringify(await p.evaluate(() => window.done))); await b.close(); })();"""


def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-fetch-script'}), timeout=600) as r: b = r.read()
    return b if raw else json.loads(b)


def bake(key, name, tmp):
    f = get(f'{API}/files/{name}')['gltf']['1k']['gltf']; folder = Path(tmp) / name; folder.mkdir(exist_ok=True); main = f['url'].split('/')[-1]
    for rel, url in [(main, f['url'])] + [(k, v['url']) for k, v in f.get('include', {}).items()]:
        p = folder / rel; p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists(): p.write_bytes(get(url, raw=True))

    class H(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            path = path.split('?')[0]
            if path.startswith('/model/'): return os.fspath(folder / path[7:])
            if path.startswith('/static/'): return os.fspath(STATIC / path[8:])
            if path.startswith('/tools/'): return os.fspath(HERE / path[7:])
            return os.fspath(Path(tmp) / 'bake.html')
        def log_message(self, *a): pass
    S = SIDE.get(key, 256); (Path(tmp) / 'bake.html').write_text(PAGE % (VIEWS * S, MOST * S, VIEWS, S, MOST)); (Path(tmp) / 'bake.js').write_text(NODE)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try: r = subprocess.run(['node', os.fspath(Path(tmp) / 'bake.js'), f'http://127.0.0.1:{srv.server_port}/bake.html?m={main}'], capture_output=True, text=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()))
    finally: srv.shutdown()
    d = json.loads(r.stdout.strip().split('\n')[-1]) if r.stdout.strip() else dict(error=r.stderr[-500:])
    if 'error' in d: raise SystemExit(f'{name}: {d["error"]}')
    import base64, io
    import numpy as np
    im = np.asarray(Image.open(io.BytesIO(base64.b64decode(d['png'].split(',')[1]))).convert('RGBA'), float) / 255.0; im[..., :3] = 1.0 - (1.0 - im[..., :3]) ** LIFT.get(key, 1.0)
    Image.fromarray((im * 255).round().astype('uint8'), 'RGBA').save(OUT / f'card_{key}.webp', quality=88, method=6)
    return dict(source=name, views=VIEWS, plants=[dict(side_m=round(q['side_m'], 3), height_m=round(q['height_m'], 3), width_m=round(q['width_m'], 3)) for q in d['plants']], model_triangles=sum(q['triangles'] for q in d['plants']))


def main(names):
    meta = json.load(open(OUT / 'world.json')); meta.setdefault('cards', {}); tmp = os.environ.get('BAKE_SCRATCH') or tempfile.mkdtemp()
    for key in names or PLANTS:
        meta['cards'][key] = bake(key, PLANTS[key], tmp); print(key, meta['cards'][key], round((OUT / f'card_{key}.webp').stat().st_size / 1e3), 'kB'); json.dump(meta, open(OUT / 'world.json', 'w'), indent=1)
    lines = (OUT / 'ASSETS.md').read_text().rstrip('\n').split('\n'); lines = [l for l in lines if 'card_' not in l]
    for key, c in meta['cards'].items(): lines.append(f"| [{c['source']}](https://polyhaven.com/a/{c['source']}) | card_{key}.webp | pictures of the model from {c['views']} sides, drawn on cards ({c['model_triangles']:,} triangles in the model, which is not stored) | CC0 |")
    (OUT / 'ASSETS.md').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__': main(sys.argv[1:])
