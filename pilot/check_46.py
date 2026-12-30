"""Chapter 46, marks R1 to R7: a replay world made of scanned materials, a photographed sky and real plants.

    python pilot/check_46.py [folder for screenshots]     (from the top of the repository; about 15 minutes; needs node with playwright and git)

Writes mavsim_python/water_release/chap46_results.json. Plan: chap46_plan.json.
"""
import io, json, os, subprocess, sys, tempfile, threading
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent / 'mavsim_python'
sys.path.insert(0, os.fspath(HERE))
import app as web
from check_flow_only import wait, slowed
from werkzeug.serving import make_server

WR = ROOT / 'water_release'
BROWSER = r"""
const { chromium } = require('playwright'); const base = process.argv[2], slow = process.argv[3], shots = process.argv[4];
const fps = (p, secs) => p.evaluate((secs) => new Promise((ok) => { let n = 0; const t = performance.now(); const f = () => { n++; if (performance.now() - t > secs * 1000) ok(n / secs); else requestAnimationFrame(f); }; requestAnimationFrame(f); }), secs);
const world = (p) => p.waitForFunction(() => document.documentElement.dataset.world, null, { timeout: 180000 }).then(() => p.evaluate(() => document.documentElement.dataset.world));
(async () => { const out = {}; const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  let p = await b.newPage({ viewport: { width: 1600, height: 900 } }); const errors = [], asked = []; p.on('pageerror', (e) => errors.push(String(e))); p.on('request', (r) => asked.push(r.url())); let bytes = 0; p.on('response', async (r) => { if (r.url().includes('/static/world/')) { try { bytes += (await r.body()).length; } catch (e) {} } });
  let t0 = Date.now(); await p.goto(base + '/job/sample?full'); await p.waitForSelector('.app.ready', { timeout: 120000 }); out.ready_ms = Date.now() - t0; out.world = await world(p); out.world_ms = Date.now() - t0; await p.waitForTimeout(3000); out.world_bytes = bytes;
  // R2: the colours of the map, straight from above in the map pane, against the map's own picture
  await p.click('[data-mode="map"]'); await p.evaluate(() => new Promise((ok) => { const V = window.aerisView; V.seek(V.total); V.marks(false); let n = 40; const f = () => (--n <= 0 ? ok() : requestAnimationFrame(f)); requestAnimationFrame(f); }));
  const box = await p.locator('#view canvas').first().boundingBox(); const shot = (await p.screenshot({ clip: box })).toString('base64');
  out.colours = await p.evaluate(async ([shot, w, h]) => { const V = window.aerisView, load = (src) => new Promise((ok) => { const im = new Image(); im.onload = () => { const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height; const g = cv.getContext('2d'); g.drawImage(im, 0, 0); ok({ d: g.getImageData(0, 0, im.width, im.height).data, w: im.width, h: im.height }); }; im.src = src; });
    const S = await load('data:image/png;base64,' + shot), M = await load(V.mapPicture()), L = V.mapOnScreen(w, h); let n = 0, worst = 0, bad = 0, seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    let tries = 0; while (n < 200 && tries++ < 400000) { const cx = Math.floor(rnd() * M.w), cy = Math.floor(rnd() * M.h), k = (cy * M.w + cx) * 4; if (M.d[k + 3] < 200) continue; let flat = true; for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const q = ((cy + dy) * M.w + cx + dx) * 4; if (cx + dx < 0 || cx + dx >= M.w || cy + dy < 0 || cy + dy >= M.h || M.d[q + 3] < 200 || Math.max(Math.abs(M.d[q] - M.d[k]), Math.abs(M.d[q + 1] - M.d[k + 1]), Math.abs(M.d[q + 2] - M.d[k + 2])) > 3) flat = false; }      // only cells whose four neighbours have nearly their colour: a pixel that falls one cell off is then still a fair comparison if (!flat) continue;
      const [sx, sy] = L((cx + 0.5) / M.w, (cy + 0.5) / M.h); const q = (Math.round(sy) * S.w + Math.round(sx)) * 4; const e = Math.max(Math.abs(S.d[q] - M.d[k]), Math.abs(S.d[q + 1] - M.d[k + 1]), Math.abs(S.d[q + 2] - M.d[k + 2])); worst = Math.max(worst, e); if (e > 6) bad++; n++; }
    return { points: n, worst_difference_of_255: worst, points_more_than_6_apart: bad }; }, [shot, box.width, box.height]); await p.evaluate(() => window.aerisView.marks(true));
  // R3: the map is seen in the 3D view
  await p.click('[data-mode="3d"]'); await p.waitForTimeout(1500); const clip = { x: 292, y: 46, width: 1004, height: 686 }; out.views = {};
  for (const [name, t, kind] of [['behind', 150, 'follow'], ['side', 152, 'side'], ['high', 300, 'high']]) { const pics = [];
    for (const on of [true, false]) { await p.evaluate(([t, kind, on]) => new Promise((ok) => { const V = window.aerisView, a = V.at(t), L = Math.hypot(a.dx, a.dz) || 1, fx = a.dx / L, fz = a.dz / L; if (kind === 'follow') V.follow(); else V.free(); V.seek(t); V.map(on);
        if (kind === 'side') { V.camera.position.set(a.x - 34 * fx, 7, a.z - 34 * fz + 30); V.controls.target.set(a.x - 6 * fx, 2, a.z - 6 * fz); } if (kind === 'high') { V.camera.position.set(-260, 300, 240); V.controls.target.set(718, 0, -481); }
        let n = 40; const f = () => (--n <= 0 ? ok() : requestAnimationFrame(f)); requestAnimationFrame(f); }), [t, kind, on]); pics.push(await p.screenshot({ clip, path: shots && on ? `${shots}/${name}.png` : undefined })); }
    await p.evaluate(() => window.aerisView.map(true));
    out.views[name] = await p.evaluate(async ([a, c]) => { const load = (b64) => new Promise((ok) => { const im = new Image(); im.onload = () => { const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height; const g = cv.getContext('2d'); g.drawImage(im, 0, 0); ok(g.getImageData(0, 0, im.width, im.height).data); }; im.src = 'data:image/png;base64,' + b64; });
      const A = await load(a), C = await load(c); let n = 0; for (let k = 0; k < A.length; k += 4) if (Math.abs(A[k] - C[k]) + Math.abs(A[k + 1] - C[k + 1]) + Math.abs(A[k + 2] - C[k + 2]) > 24) n++; return n / (A.length / 4); }, [pics[0].toString('base64'), pics[1].toString('base64')]); }
  if (shots) { await p.evaluate(() => new Promise((ok) => { const V = window.aerisView, a = V.at(152), L = Math.hypot(a.dx, a.dz) || 1, fx = a.dx / L, fz = a.dz / L; V.free(); V.seek(152); V.camera.position.set(a.x - 16 * fx, 3.2, a.z - 16 * fz + 13); V.controls.target.set(a.x - 2 * fx, 2.2, a.z - 2 * fz); let n = 40; const f = () => (--n <= 0 ? ok() : requestAnimationFrame(f)); requestAnimationFrame(f); })); await p.screenshot({ clip, path: `${shots}/low.png` });
    await p.evaluate(() => new Promise((ok) => { const V = window.aerisView; V.camera.position.set(1330, 9, 60); V.controls.target.set(1410, 4, 150); let n = 40; const f = () => (--n <= 0 ? ok() : requestAnimationFrame(f)); requestAnimationFrame(f); })); await p.screenshot({ clip, path: `${shots}/yard.png` }); }
  out.fps_full = await fps(p, 6); out.errors = errors; out.asked = asked; out.note = await p.locator('.view .note').innerText(); await p.close();
  // R5: how soon the workspace is ready with the scanned world refused (as before) and with it
  for (const [k, q] of [['plain', '?plain'], ['real', '?full'], ['plain2', '?plain'], ['real2', '?full']]) { p = await b.newPage({ viewport: { width: 1280, height: 720 } }); t0 = Date.now(); await p.goto(base + '/job/sample' + q); await p.waitForSelector('.app.ready', { timeout: 120000 }); out['ready_' + k] = Date.now() - t0; await p.close(); }
  // R6: as a slow machine gets it
  p = await b.newPage({ viewport: { width: 1280, height: 720 } }); await p.goto(base + '/job/sample'); await p.waitForSelector('.app.ready', { timeout: 120000 }); out.world_on_a_slow_machine = await world(p); await p.waitForTimeout(40000); out.fps_lightened = await fps(p, 6); out.lightened = await p.evaluate(() => window.aerisView.light()); await p.close();
  p = await b.newPage({ viewport: { width: 1600, height: 900 } }); const e2 = []; p.on('pageerror', (e) => e2.push(String(e))); await p.goto(base + slow + '?full'); await p.waitForSelector('.app.ready', { timeout: 120000 }); const w2 = await world(p); await p.waitForTimeout(3000); out.recorder_only = { errors: e2, world: w2, note: await p.locator('.view .note').innerText(), plume: await p.evaluate(() => !!window.aerisPlume) };
  if (shots) { await p.click('[data-mode="3d"]'); await p.waitForTimeout(3000); await p.screenshot({ path: `${shots}/recorder_only.png` }); } await p.close();
  console.log(JSON.stringify(out)); await b.close(); })();
"""


def main(shots=None):
    out = dict(plan=json.load(open(WR / 'chap46_plan.json'))); c = web.app.test_client(); wait(c, '/job/sample'); world = HERE / 'static' / 'world'
    slow = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(slowed().encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; assert wait(c, slow)['state'] == 'done'
    srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f'http://127.0.0.1:{srv.server_port}'
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(BROWSER)
    try: br = json.loads(subprocess.run(['node', f.name, base, slow, shots or ''], capture_output=True, text=True, check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())).stdout)
    finally: os.unlink(f.name); srv.shutdown()
    elsewhere = sorted({u.split('?')[0] for u in br['asked'] if not (u.startswith(base) or u.startswith('data:') or u.startswith('blob:'))}); listed = (world / 'ASSETS.md').read_text(); files = sorted(p.name for p in world.iterdir() if p.suffix in ('.jpg', '.webp', '.hdr'))
    unlisted = [f for f in files if f not in listed]; rows = [l for l in listed.split('\n') if l.startswith('| [')]
    r1 = dict(requests=len(br['asked']), to_other_addresses=elsewhere, files_stored=len(files), files_not_listed=unlisted, assets_listed=len(rows), not_cc0=[l for l in rows if not l.rstrip().endswith('| CC0 |')], world_loaded=br['world'], ok=bool(br['world'] == 'real' and not elsewhere and not unlisted and rows and all(l.rstrip().endswith('| CC0 |') for l in rows)))
    r2 = dict(br['colours'], ok=bool(br['colours']['points'] >= 200 and br['colours']['worst_difference_of_255'] <= 6))
    r3 = dict(share_of_the_3d_view_that_changes_when_the_map_is_switched_off={k: round(v, 4) for k, v in br['views'].items()}, ok=bool(br['views']['behind'] >= 0.02 and br['views']['side'] >= 0.02 and br['views']['high'] >= 0.03))
    r43 = subprocess.run([sys.executable, os.fspath(HERE / 'check_43.py')], capture_output=True, text=True, cwd=HERE.parent); p43 = json.load(open(WR / 'chap43_results.json'))['pass']
    r4 = dict(chapter_43_marks=p43, ran=r43.returncode == 0, ok=bool(r43.returncode == 0 and all(p43.values()) and len(p43) == 7))
    stored = sum(p.stat().st_size for p in world.iterdir() if p.suffix in ('.jpg', '.webp', '.hdr', '.json')); later = min(br['ready_real'], br['ready_real2']) - min(br['ready_plain'], br['ready_plain2'])
    r5 = dict(stored_MB=round(stored / 1e6, 2), loaded_by_the_page_MB=round(br['world_bytes'] / 1e6, 2), ready_ms=dict(without=[br['ready_plain'], br['ready_plain2']], with_it=[br['ready_real'], br['ready_real2']], later_by=later), scenery_arrived_after_ms=br['world_ms'], ok=bool(stored <= 25e6 and later <= 2000))
    r6 = dict(frames_a_second=dict(as_a_slow_machine_gets_it=round(br['fps_lightened'], 1), the_full_picture_reported_not_marked=round(br['fps_full'], 1)), world_a_slow_machine_gets=br['world_on_a_slow_machine'], what_the_page_dropped=br['lightened'], ok=bool(br['fps_lightened'] >= 10))
    tests = subprocess.run([sys.executable, '-m', 'pytest', '-q', os.fspath(HERE)], capture_output=True, text=True, cwd=HERE.parent)
    r7 = dict(caption=br['note'], caption_recorder_only=br['recorder_only']['note'], recorder_only_world=br['recorder_only']['world'], script_errors=br['errors'] + br['recorder_only']['errors'], site_tests=tests.stdout.strip().split('\n')[-1])
    r7['ok'] = bool('surroundings invented' in br['note'] and 'surroundings invented' in br['recorder_only']['note'] and not r7['script_errors'] and tests.returncode == 0 and not br['recorder_only']['plume'])
    out.update(R1=r1, R2=r2, R3=r3, R4=r4, R5=r5, R6=r6, R7=r7); out['pass'] = dict(R1_nothing_from_elsewhere=r1['ok'], R2_the_colours_of_the_data_are_untouched=r2['ok'], R3_the_map_is_seen=r3['ok'], R4_the_spray_is_still_the_models=r4['ok'], R5_what_it_weighs=r5['ok'], R6_a_slow_machine_still_gets_a_replay=r6['ok'], R7_says_what_it_is=r7['ok'])
    json.dump(out, open(WR / 'chap46_results.json', 'w'), indent=1)
    for k in ('R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7'): print(k, json.dumps(out[k])[:900])
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else None)
