"""Chapter 45, marks D1 to D5: the farm world of the site's replay in detail.

    python pilot/check_45.py [folder for screenshots]     (from the top of the repository; about 12 minutes; needs node with playwright and git)

Writes mavsim_python/water_release/chap45_results.json. Plan: chap45_plan.json.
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
(async () => { const out = {}; const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  // D1 and D2: the full review, shadows kept on
  let p = await b.newPage({ viewport: { width: 1600, height: 900 } }); const errors = [], asked = []; p.on('pageerror', (e) => errors.push(String(e))); p.on('request', (r) => asked.push(r.url()));
  await p.goto(base + '/job/sample?full'); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.click('[data-mode="3d"]'); await p.waitForTimeout(4000);
  const clip = { x: 292, y: 46, width: 1004, height: 686 }; out.views = {};
  for (const [name, t, kind] of [['behind', 150, 'follow'], ['side', 152, 'side'], ['high', 300, 'high']]) {
    const pics = [];
    for (const on of [true, false]) { await p.evaluate(([t, kind, on]) => new Promise((ok) => { const V = window.aerisView, a = V.at(t), L = Math.hypot(a.dx, a.dz) || 1, fx = a.dx / L, fz = a.dz / L; if (kind === 'follow') V.follow(); else V.free(); V.seek(t); V.map(on);
        if (kind === 'side') { V.camera.position.set(a.x - 34 * fx, 7, a.z - 34 * fz + 30); V.controls.target.set(a.x - 6 * fx, 2, a.z - 6 * fz); } if (kind === 'high') { V.camera.position.set(-260, 300, 240); V.controls.target.set(718, 0, -481); }
        let n = 40; const f = () => (--n <= 0 ? ok() : requestAnimationFrame(f)); requestAnimationFrame(f); }), [t, kind, on]); pics.push(await p.screenshot({ clip, path: shots && on ? `${shots}/${name}.png` : undefined })); }
    await p.evaluate(() => window.aerisView.map(true));
    out.views[name] = await p.evaluate(async ([a, c]) => { const load = (b64) => new Promise((ok) => { const im = new Image(); im.onload = () => { const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height; const g = cv.getContext('2d'); g.drawImage(im, 0, 0); ok(g.getImageData(0, 0, im.width, im.height).data); }; im.src = 'data:image/png;base64,' + b64; });
      const A = await load(a), C = await load(c); let n = 0; for (let k = 0; k < A.length; k += 4) if (Math.abs(A[k] - C[k]) + Math.abs(A[k + 1] - C[k + 1]) + Math.abs(A[k + 2] - C[k + 2]) > 24) n++; return n / (A.length / 4); }, [pics[0].toString('base64'), pics[1].toString('base64')]); }
  await p.evaluate(() => { window.aerisView.follow(); window.aerisView.seek(40); document.getElementById('play').click(); }); await p.click('[data-mode="split"]'); await p.waitForTimeout(3000);
  out.fps_full = await fps(p, 6); out.errors = errors; out.asked = asked; out.note = await p.locator('.view .note').innerText(); await p.close();
  // D4: as a slow machine gets it (no ?full): wait for the page to lighten itself, then measure
  p = await b.newPage({ viewport: { width: 1280, height: 720 } }); await p.goto(base + '/job/sample'); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(40000); out.fps_lightened = await fps(p, 6); out.lightened = await p.evaluate(() => window.aerisView.light()); await p.close();
  p = await b.newPage({ viewport: { width: 1280, height: 720 } }); await p.goto(base + '/job/sample?full'); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(6000); out.fps_full_1280 = await fps(p, 6); await p.close();
  p = await b.newPage({ viewport: { width: 1600, height: 900 } }); const e2 = []; p.on('pageerror', (e) => e2.push(String(e))); await p.goto(base + slow); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(3000); out.recorder_only = { errors: e2, note: await p.locator('.view .note').innerText(), plume: await p.evaluate(() => !!window.aerisPlume) };
  if (shots) { await p.click('[data-mode="3d"]'); await p.waitForTimeout(3000); await p.screenshot({ path: `${shots}/recorder_only.png` }); } await p.close();
  console.log(JSON.stringify(out)); await b.close(); })();
"""


AGAIN = r"""
const { chromium } = require('playwright'); const base = process.argv[2];
const fps = (p, secs) => p.evaluate((secs) => new Promise((ok) => { let n = 0; const t = performance.now(); const f = () => { n++; if (performance.now() - t > secs * 1000) ok(n / secs); else requestAnimationFrame(f); }; requestAnimationFrame(f); }), secs);
(async () => { const out = {}; const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  let p = await b.newPage({ viewport: { width: 1280, height: 720 } }); await p.goto(base + '/job/sample?full'); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(6000); out.fps = [await fps(p, 6), await fps(p, 6), await fps(p, 6)]; await p.close();
  p = await b.newPage({ viewport: { width: 1600, height: 900 } }); await p.goto(base + '/job/sample?full'); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.click('[data-mode="3d"]'); await p.waitForTimeout(3000); const clip = { x: 292, y: 46, width: 1004, height: 686 }, pics = [];
  const total = await p.evaluate(() => window.aerisView.total);
  for (const on of [true, false]) { await p.evaluate(([t, on]) => new Promise((ok) => { const V = window.aerisView; V.free(); V.seek(t); V.map(on); V.camera.position.set(-260, 300, 240); V.controls.target.set(718, 0, -481); let n = 40; const f = () => (--n <= 0 ? ok() : requestAnimationFrame(f)); requestAnimationFrame(f); }), [total, on]); pics.push(await p.screenshot({ clip })); }
  out.high_when_all_is_painted = await p.evaluate(async ([a, c]) => { const load = (b64) => new Promise((ok) => { const im = new Image(); im.onload = () => { const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height; const g = cv.getContext('2d'); g.drawImage(im, 0, 0); ok(g.getImageData(0, 0, im.width, im.height).data); }; im.src = 'data:image/png;base64,' + b64; });
    const A = await load(a), C = await load(c); let n = 0; for (let k = 0; k < A.length; k += 4) if (Math.abs(A[k] - C[k]) + Math.abs(A[k + 1] - C[k + 1]) + Math.abs(A[k + 2] - C[k + 2]) > 24) n++; return n / (A.length / 4); }, [pics[0].toString('base64'), pics[1].toString('base64')]);
  console.log(JSON.stringify(out)); await b.close(); })();
"""


def again():
    """added afterwards, no mark: the speed after the repair, and the high view once every lane is painted. Written beside the first verdicts, which stand."""
    out = json.load(open(WR / 'chap45_results.json')); c = web.app.test_client(); wait(c, '/job/sample'); srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(AGAIN)
    try: br = json.loads(subprocess.run(['node', f.name, f'http://127.0.0.1:{srv.server_port}'], capture_output=True, text=True, check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())).stdout)
    finally: os.unlink(f.name); srv.shutdown()
    out['added_afterwards_no_mark'] = dict(frames_a_second_with_shadows_after_the_repair=[round(v, 1) for v in br['fps']], the_repair='the fine grain of the soil and crop is worked out only where it can be seen; one fewer layer of unevenness; simpler crowns; 1,200 trees for 1,500; hedges cast shadows but take none',
                                           high_view_share_when_every_lane_is_painted=round(br['high_when_all_is_painted'], 4)); json.dump(out, open(WR / 'chap45_results.json', 'w'), indent=1); print(json.dumps(out['added_afterwards_no_mark']))


def main(shots=None):
    out = dict(plan=json.load(open(WR / 'chap45_plan.json'))); c = web.app.test_client(); wait(c, '/job/sample')
    slow = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(slowed().encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; assert wait(c, slow)['state'] == 'done'
    srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f'http://127.0.0.1:{srv.server_port}'
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(BROWSER)
    try: br = json.loads(subprocess.run(['node', f.name, base, slow, shots or ''], capture_output=True, text=True, check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())).stdout)
    finally: os.unlink(f.name); srv.shutdown()
    elsewhere = sorted({u.split('?')[0] for u in br['asked'] if not (u.startswith(base) or u.startswith('data:') or u.startswith('blob:'))})
    d1 = dict(requests=len(br['asked']), to_other_addresses=elsewhere, ok=bool(len(br['asked']) > 5 and not elsewhere))
    d2 = dict(share_of_the_3d_view_that_changes_when_the_map_is_switched_off={k: round(v, 4) for k, v in br['views'].items()}, ok=bool(all(v >= 0.02 for v in br['views'].values()) and br['views']['high'] >= 0.08))
    r43 = subprocess.run([sys.executable, os.fspath(HERE / 'check_43.py')], capture_output=True, text=True, cwd=HERE.parent); p43 = json.load(open(WR / 'chap43_results.json'))['pass']
    d3 = dict(chapter_43_marks=p43, ran=r43.returncode == 0, ok=bool(r43.returncode == 0 and all(p43.values()) and len(p43) == 7))
    d4 = dict(frames_a_second=dict(shadows_on=round(br['fps_full_1280'], 1), shadows_on_at_1600_by_900=round(br['fps_full'], 1), as_a_slow_machine_gets_it=round(br['fps_lightened'], 1)), before=13, what_the_page_dropped=br['lightened'], ok=bool(br['fps_full_1280'] >= 9 and br['fps_lightened'] >= 13))
    tests = subprocess.run([sys.executable, '-m', 'pytest', '-q', os.fspath(HERE)], capture_output=True, text=True, cwd=HERE.parent)
    d5 = dict(caption=br['note'], caption_recorder_only=br['recorder_only']['note'], script_errors=br['errors'] + br['recorder_only']['errors'], drops_in_the_recorder_only_review=br['recorder_only']['plume'], site_tests=tests.stdout.strip().split('\n')[-1])
    d5['ok'] = bool('surroundings invented' in br['note'] and 'surroundings invented' in br['recorder_only']['note'] and not d5['script_errors'] and tests.returncode == 0 and not br['recorder_only']['plume'])
    out.update(D1=d1, D2=d2, D3=d3, D4=d4, D5=d5); out['pass'] = dict(D1_nothing_fetched=d1['ok'], D2_the_map_is_seen=d2['ok'], D3_the_spray_is_still_the_models=d3['ok'], D4_not_slower_than_it_can_bear=d4['ok'], D5_says_what_it_is=d5['ok'])
    json.dump(out, open(WR / 'chap45_results.json', 'w'), indent=1)
    for k in ('D1', 'D2', 'D3', 'D4', 'D5'): print(k, json.dumps(out[k])[:900])
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)


if __name__ == '__main__': again() if '--again' in sys.argv else main(sys.argv[1] if len(sys.argv) > 1 else None)
