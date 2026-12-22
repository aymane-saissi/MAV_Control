"""Chapter 41, marks F1 to F6: the flow-only review for jobs the spray model does not cover.

    python pilot/check_flow_only.py [folder for screenshots]     (from the top of the repository; about 6 minutes; needs node with playwright and git)

Writes mavsim_python/water_release/chap41_results.json. Plan: chap41_plan.json.
"""
import importlib.util, io, json, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent / 'mavsim_python'
sys.path.insert(0, os.fspath(HERE)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import engine, app as web
from water_release import flow_check_r as FR, flow_benchmark as FB
import test_flow_benchmark as TB
from werkzeug.serving import make_server

WR = ROOT / 'water_release'; SAMPLE = (HERE / 'sample_job.csv').read_text(); BEFORE = '4810721'      # the commit that froze this chapter's plan: the site as it was


def slowed(k=2.1):
    """the sample job with every position kept and time stretched: about 30 m/s"""
    rows = SAMPLE.strip().split('\n'); out = [rows[0]]
    for l in rows[1:]:
        c = l.split(','); c[0] = f'{float(c[0]) * k:.3f}'; c[3] = f'{float(c[3]) / k:.3f}'; out.append(','.join(c))
    return '\n'.join(out) + '\n'


def small_slow_job(seed=41, lanes=14, spacing=5.0, length=120.0, speed=5.0, dt=0.2, left_out=6, faulty=9):
    """a made-up job at the scale of a drone: lanes 5 m apart flown at 5 m/s, one lane left out, one run with 3 s at half flow"""
    g = np.random.default_rng(seed); rows = ['t,x,y,speed,spray,flow_asked,flow_reported']; t = 0.0; run = 0; tau = 0.3
    for k in range(lanes + 1):
        if k == left_out: continue
        run += 1; n = int(length / speed / dt); n_turn = int(6.0 / dt); gain = 1 + 0.01 * g.standard_normal(); mid = n // 2
        for i in range(-10, n + 10):
            inside = 0 <= i < n; s = np.clip(i, 0, n - 1) * dt * speed; x = s if run % 2 else length - s; asked = 2.4; since = (i + 0.5) * dt
            flow = gain * asked * (1 - np.exp(-since / tau)) if inside else (gain * asked * np.exp(-(i - n + 0.5) * dt / tau) if i >= n else 0.0)
            if run == faulty and inside and abs(i - mid) * dt <= 1.5: flow *= 0.5
            rows.append(f'{t + i * dt:.2f},{x:.2f},{k * spacing + 0.15 * g.standard_normal():.2f},{speed if inside else 2.0:.2f},{int(inside)},{asked:.2f},{max(flow * (1 + 0.015 * g.standard_normal()), 0):.3f}')
        t += n * dt + n_turn * dt + 10 * dt
    return '\n'.join(rows) + '\n'


def partly_fast():
    T = engine.read_log(SAMPLE); rows = SAMPLE.strip().split('\n'); fast = []
    for k in (19, 20): a, e = T['runs'][k]; fast += list(range(a + 1, e + 1))
    out = [rows[0]]; shift = 0.0; prev = None
    for i, line in enumerate(rows[1:], 1):
        c = line.split(','); t = float(c[0])
        if prev is not None: shift += (t - prev) * (1 - 1 / 1.5) if i in fast else 0.0
        prev = t; c[0] = f'{t - shift:.2f}'
        if i in fast: c[3] = f'{float(c[3]) * 1.5:.2f}'
        out.append(','.join(c))
    return '\n'.join(out) + '\n'


def wait(c, where):
    for _ in range(150):
        d = c.get(where + '/data.json').get_json()
        if d['state'] != 'running': return d
        time.sleep(1)
    raise SystemExit('the job never finished')


BROWSER = r"""
const { chromium } = require('playwright'); const base = process.argv[2], jobs = JSON.parse(process.argv[3]), shots = process.argv[4];
(async () => { const out = {};
  for (const [name, where] of Object.entries(jobs)) {
    const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ viewport: { width: 1600, height: 900 } }); const errors = []; p.on('pageerror', (e) => errors.push(String(e)));
    await p.goto(base + where); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(5000);
    const clock0 = await p.locator('#clock').innerText(); await p.locator('.item').first().click(); await p.waitForTimeout(3500); const clock1 = await p.locator('#clock').innerText();
    if (shots) await p.screenshot({ path: `${shots}/${name}.png` });
    await p.locator('.verdict').first().locator('button[data-v=act]').click(); const rec = await p.evaluate(() => window.aerisPilotRecord());
    const side = await p.locator('.side.right').innerText(), body = await p.locator('body').innerText();
    out[name] = { errors, badge: await p.locator('.sim').innerText(), gauges: await p.locator('#g-under').count(), ledger: await p.locator('#ledger').count(), says_why: /spray model covers/i.test(side), percent_signs_on_the_right: (side.match(/%/g) || []).length, mentions_dosed: /under-dosed|over-dosed/i.test(body),
                  items: await p.locator('.item').count(), selected: await p.locator('.item.sel').count(), view_moved_to_the_finding: clock0 !== clock1, record_flow_only: rec.job.flow_only, record_verdict: rec.findings[0].verdict, canvas: await p.locator('canvas').count() };
    await b.close();
    const b2 = await chromium.launch({ args: ['--disable-3d-apis'] }); const p2 = await b2.newPage(); await p2.goto(base + where); await p2.waitForTimeout(6000); const t = await p2.locator('body').innerText();
    out[name].without_3d = { ends_on: new URL(p2.url()).pathname.replace(/^\/job\/[^/]+/, '/job/…') + new URL(p2.url()).search, says_no_model: /No spray model was used/i.test(t), mentions_dosed: /under-dosed|over-dosed|landing on the field/i.test(t) }; await b2.close(); }
  console.log(JSON.stringify(out)); })();
"""


def main(shots=None):
    out = dict(plan=json.load(open(WR / 'chap41_plan.json'))); listed = lambda r: [(f['run'], f['kind']) for f in (r['flow'] or {}).get('listed', [])]; gaps = lambda r: [g['between_runs'] for g in r['lane_gaps']]
    usual = engine.run(engine.read_log(SAMPLE), 15.9)
    # F1
    a = engine.run(engine.read_log(slowed()), 15.9); f1 = dict(flow_only=a['flow_only'], speed_m_s=a['why']['speed_m_s'], listed=listed(a), listed_at_its_own_speed=listed(usual), gaps=gaps(a), gaps_at_its_own_speed=gaps(usual), lanes=a['lanes'])
    f1['ok'] = bool(a['flow_only'] and f1['listed'] == f1['listed_at_its_own_speed'] == [(15, 'flow fault')] and f1['gaps'] == f1['gaps_at_its_own_speed'] == [[9, 10]])
    # F2
    text = small_slow_job(); T = engine.read_log(text); b = engine.run(T, 15.9); f2 = dict(flow_only=b['flow_only'], runs=b['runs'], lanes=b['lanes'], lane_spacing_m=b['lane_spacing_m'], cell_m=b['cell_m'], listed=listed(b), what=[f['what'] for f in b['flow']['listed']], gaps=gaps(b), gap_m=[g['spacing_m'] for g in b['lane_gaps']])
    f2['ok'] = bool(b['flow_only'] and f2['listed'] == [(9, 'flow fault')] and f2['gaps'] == [[6, 7]] and abs(b['lane_spacing_m'] / 5.0 - 1) <= 0.05)
    # F3 (the result; the pages are looked at in the browser below)
    model_keys = sorted(k for k in ('share_under', 'share_over', 'ledger', 'mean_agreement', 'pattern_width_m') if k in a or k in b); foot = [f['footprint'] for r in (a, b) for f in r['flow']['listed']]
    f3 = dict(model_output_in_the_result=model_keys, maps=[sorted(a['replay']['maps']), sorted(b['replay']['maps'])], footprints=foot)
    # F4
    base, cases = TB.bench(T, [e['run'] for e in FR.check(T)['runs'] if e['run'] != 9], FR.check); clear = TB.clear_by_family(cases); clean = [e['run'] for e in base['listed']]
    f4 = dict(cases=len(cases), clear_found_by_family=clear, listed_with_nothing_planted=clean, runs=len(T['runs']), not_counting='run 9, which carries the fault the job was made with')
    f4['ok'] = bool(min(v for v in clear.values() if v is not None) >= 0.9 and len([k for k in clean if k != 9]) / len(T['runs']) <= 0.05)
    # F6
    src = subprocess.run(['git', 'show', f'{BEFORE}:pilot/engine.py'], capture_output=True, text=True, check=True, cwd=HERE.parent).stdout; tmp = tempfile.mkdtemp(); open(os.path.join(tmp, 'engine_before.py'), 'w').write(src.replace("Path(__file__).resolve().parents[1] / 'mavsim_python'", f"Path({os.fspath(ROOT)!r})"))
    spec = importlib.util.spec_from_file_location('engine_before', os.path.join(tmp, 'engine_before.py')); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old); was = old.run(old.read_log(SAMPLE), 15.9)
    same = {k: bool(np.allclose(np.ravel(list(usual[k].values()) if k == 'ledger' else usual[k]).astype(float), np.ravel(list(was[k].values()) if k == 'ledger' else was[k]).astype(float), rtol=0, atol=1e-12)) for k in ('area_ha', 'lanes', 'lane_spacing_m', 'share_under', 'share_over', 'mean_agreement', 'ledger')}
    same['flow_findings'] = listed(usual) == listed(was) and [f['footprint'] for f in usual['flow']['listed']] == [f['footprint'] for f in was['flow']['listed']]; same['maps'] = usual['replay']['maps'] == was['replay']['maps']
    part = engine.run(engine.read_log(partly_fast()), 15.9); tests = subprocess.run([sys.executable, '-m', 'pytest', '-q', os.fspath(HERE)], capture_output=True, text=True, cwd=HERE.parent)
    f6 = dict(sample_at_its_own_speed_same_as_before=same, compared_with_commit=BEFORE, partly_outside=dict(flow_only=part['flow_only'], not_assessed_ha=part['not_assessed_ha'], has_coverage='share_under' in part), site_tests=tests.stdout.strip().split('\n')[-1])
    f6['ok'] = bool(all(same.values()) and not part['flow_only'] and part['not_assessed_ha'] > 0.5 and 'share_under' in part and tests.returncode == 0)
    # F3 and F5 in a browser
    c = web.app.test_client(); wait(c, '/job/sample'); where = {}
    for name, t in (('slowed_sample', slowed()), ('small_slow_job', text)):
        where[name] = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(t.encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; d = wait(c, where[name]); assert d['state'] == 'done', d
    srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(BROWSER)
    try: br = json.loads(subprocess.run(['node', f.name, f'http://127.0.0.1:{srv.server_port}', json.dumps(where), shots or ''], capture_output=True, text=True, check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())).stdout)
    finally: os.unlink(f.name); srv.shutdown()
    reports = {n: c.get(w + '/report').data.decode() for n, w in where.items()}
    f3['workspace'] = {n: {k: v[k] for k in ('badge', 'gauges', 'ledger', 'says_why', 'percent_signs_on_the_right', 'mentions_dosed')} for n, v in br.items()}; f3['report'] = {n: dict(says_no_model='No spray model was used' in t, mentions_dosed=any(w in t for w in ('under-dosed', 'over-dosed', 'landing on the field'))) for n, t in reports.items()}
    f3['ok'] = bool(not model_keys and f3['maps'] == [['flow'], ['flow']] and not any(foot) and all(v['badge'] == 'RECORDER ONLY' and v['gauges'] == 0 and v['ledger'] == 0 and v['says_why'] and not v['mentions_dosed'] for v in f3['workspace'].values()) and all(v['says_no_model'] and not v['mentions_dosed'] for v in f3['report'].values()))
    f5 = {n: {k: v[k] for k in ('errors', 'canvas', 'items', 'selected', 'view_moved_to_the_finding', 'record_flow_only', 'record_verdict', 'without_3d')} for n, v in br.items()}
    f5_ok = all(not v['errors'] and v['canvas'] >= 1 and v['selected'] == 1 and v['view_moved_to_the_finding'] and v['record_flow_only'] is True and v['record_verdict'] == 'act' and v['without_3d']['ends_on'].endswith('/report?no3d=1') and v['without_3d']['says_no_model'] and not v['without_3d']['mentions_dosed'] for v in f5.values())
    out.update(F1=f1, F2=f2, F3=f3, F4=f4, F5=dict(f5, ok=bool(f5_ok)), F6=f6)
    out['pass'] = dict(F1_reviewed_not_refused=f1['ok'], F2_a_small_slow_job=f2['ok'], F3_no_model_output=f3['ok'], F4_faults_found_as_in_38R=f4['ok'], F5_in_a_browser=bool(f5_ok), F6_nothing_else_changed=f6['ok'])
    json.dump(out, open(WR / 'chap41_results.json', 'w'), indent=1)
    for k in ('F1', 'F2', 'F3', 'F4', 'F5', 'F6'): print(k, json.dumps({a_: b_ for a_, b_ in out[k].items()})[:900])
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else None)
