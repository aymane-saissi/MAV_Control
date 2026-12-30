"""Chapter 43, marks V1 to V7: the spray drawn in the 3D replay is the spray model's own.

    python pilot/check_43.py [folder for screenshots]     (from the top of the repository; about 4 minutes; needs node with playwright and git)

Writes mavsim_python/water_release/chap43_results.json. Plan: chap43_plan.json.
"""
import importlib.util, io, json, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent / 'mavsim_python'
sys.path.insert(0, os.fspath(HERE)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import engine, app as web
import make_surrogate_runs_boom as MB
from water_release import boom_family as BF, job_report as JR
from check_flow_only import wait, slowed
from werkzeug.serving import make_server

WR = ROOT / 'water_release'; SAMPLE = (HERE / 'sample_job.csv').read_text(); BEFORE = '902679b'      # the commit that froze this chapter's plan: the site as it was
TIMES = engine.PLUME_TIMES


def no_flow_on(k):
    """the sample job with nothing reported by the flow meter on run k (counted from 1)"""
    T = engine.read_log(SAMPLE); a, e = T['runs'][k - 1]; rows = SAMPLE.strip().split('\n'); out = [rows[0]]
    for i, l in enumerate(rows[1:]):
        c = l.split(',')
        if a - 5 <= i <= e + 25: c[6] = '0.0'
        out.append(','.join(c))
    return '\n'.join(out) + '\n'


def north_south():
    """the sample job turned so that its lanes run north and south, given in latitude and longitude (a made-up place: 0 N, 0 E)"""
    rows = SAMPLE.strip().split('\n'); out = ['t,lat,lon,speed,spray,flow_asked,flow_reported']
    for l in rows[1:]:
        c = l.split(','); x, y = float(c[1]), float(c[2]); east, north = -y, x
        out.append(','.join([c[0], f'{np.degrees(north / 6371000.0):.8f}', f'{np.degrees(east / 6371000.0):.8f}'] + c[3:]))
    return '\n'.join(out) + '\n'


def track_at(T, p):
    """where the replay's track is at replay time p, and which way it points: the same reading of the track as the page makes, written again here"""
    P = np.asarray(T['p']); hi = int(np.clip(np.searchsorted(P, p, side='right'), 1, len(P) - 1)); lo = hi - 1; f = (p - P[lo]) / (P[hi] - P[lo]) if P[hi] > P[lo] else 0.0
    u = T['u'][lo] + f * (T['u'][hi] - T['u'][lo]); w = T['w'][lo] + f * (T['w'][hi] - T['w'][lo]); d = np.array([T['u'][hi] - T['u'][lo], -(T['w'][hi] - T['w'][lo])]); return u, -w, d / (np.hypot(*d) or 1.0)


def windows(T, run, seconds=2.0, low=None):
    """replay times of a stretch of a spray run: where the reported flow is below `low` of what was asked, or the middle `seconds` of the run"""
    p, on, r, asked, rep = (np.asarray(T[k], float) for k in ('p', 'on', 'run', 'asked', 'reported')); m = (r == run) & (on == 1)
    if low is not None: m &= (rep < low * asked) & (p > p[m].min() + 2.0) & (p < p[m].max() - 2.0); return float(p[m].min()), float(p[m].max())      # not the 2 s at each end of the run, where the flow is rising or falling as it always does
    mid = 0.5 * (p[m].min() + p[m].max()); return float(mid - seconds / 2), float(mid + seconds / 2)


BROWSER = r"""
const { chromium } = require('playwright'); const base = process.argv[2], ask = JSON.parse(process.argv[3]), shots = process.argv[4];
(async () => { const out = {};
  for (const [name, a] of Object.entries(ask)) {
    const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ viewport: { width: 1600, height: 900 } }); const errors = []; p.on('pageerror', (e) => errors.push(String(e)));
    await p.goto(base + a.where); await p.waitForSelector('.app.ready', { timeout: 120000 }); await p.waitForTimeout(3000);
    const o = { errors, note: await p.locator('.view .note').innerText(), has_plume: await p.evaluate(() => !!window.aerisPlume), canvas: await p.locator('canvas').count() };
    if (o.has_plume) {
      o.count = await p.evaluate((cs) => { const A = window.aerisPlume, r = {}; for (const [k, c] of Object.entries(cs)) { let n = 0; for (const when of c.whens) for (let i = 0; i < A.n; i++) { const d = A.drop(i, when); if (d && d.tau >= c.lo && d.tau <= c.hi && (c.max_age === null || (!d.landed && d.age <= c.max_age))) n++; } r[k] = n; } return r; }, a.counts || {});
      o.drops = await p.evaluate((ws) => { const A = window.aerisPlume, r = {}; for (const [k, when] of Object.entries(ws)) { r[k] = []; for (let i = 0; i < A.n && r[k].length < 400; i++) { const d = A.drop(i, when); if (d && !d.landed) r[k].push([i, d.x, d.y, d.z, d.tau, d.age, d.j, d.way]); } } return r; }, a.drops || {}); }
    if (shots) { await p.click('[data-mode="3d"]'); await p.waitForTimeout(4000); await p.screenshot({ path: `${shots}/${name}.png` }); }
    out[name] = o; await b.close(); }
  console.log(JSON.stringify(out)); })();
"""


def main(shots=None):
    out = dict(plan=json.load(open(WR / 'chap43_plan.json'))); fam = engine.family()[0]
    t0 = time.time(); usual = engine.run(engine.read_log(SAMPLE), 15.9); t_now = time.time() - t0; PL = usual['replay']['plume']; x = PL['runs'][0]['inputs']
    # V1: the same model, called the same way
    r = engine.spray_model(x, n=2000, seed=1); m = (r['x_release'] >= MB.BAND[0]) & (r['x_release'] <= MB.BAND[1]); mine = float(r['w_tracer'][m].sum() / (r['applied_m3'] * (MB.BAND[1] - MB.BAND[0]) / MB.LEN)); theirs = MB.physics(x, seed=1, n=2000)['landed_share']
    v1 = dict(inputs=dict(zip(BF.INPUTS, x)), landed_share_from_the_site=mine, landed_share_from_the_training_code=theirs, difference=abs(mine - theirs), ok=bool(abs(mine - theirs) < 1e-12))
    # V3: the plume's drops land where the fast model's pattern is
    paths, info = engine.plume_paths(x); R = info['model']; y = -R['y']; o = np.argsort(y); cum = np.cumsum(R['w'][o]) / R['w'].sum(); q = lambda c: float(np.interp(c, cum, y[o])); w80f, cf = BF.w80_centre(fam.quantiles(np.array([x]), 'q_vol'))
    v3 = dict(plume=dict(centre_m=q(0.5), width_80_m=q(0.9) - q(0.1), drops=int(len(y))), fast_model=dict(centre_m=float(cf[0]), width_80_m=float(w80f[0]))); v3['centre_apart_m'] = abs(v3['plume']['centre_m'] - v3['fast_model']['centre_m']); v3['width_ratio'] = v3['plume']['width_80_m'] / v3['fast_model']['width_80_m']
    v3['ok'] = bool(v3['centre_apart_m'] <= 3.0 and abs(v3['width_ratio'] - 1) <= 0.25)
    # V4: it follows the wind and the height
    j3 = int(np.argmin(np.abs(TIMES - 3.0))); change = lambda i, v: [v if k == i else c for k, c in enumerate(x)]; side = []; half = []
    for W in (1.0, 3.25, 6.0): P = engine.plume_paths(change(4, W))[0]; up = ~np.isnan(P[:, j3, 2]); side.append(dict(wind_m_s=W, sideways_at_3_s_m=float(np.median(P[up, j3, 1])), share_airborne=float(up.mean())))
    for h in (2.0, 6.0): P = engine.plume_paths(change(3, h))[0]; air = (~np.isnan(P[:, :, 2])).mean(axis=0); half.append(dict(height_m=h, half_landed_by_s=float(TIMES[np.argmax(air < 0.5)])))
    v4 = dict(wind=side, height=half, ok=bool(side[0]['sideways_at_3_s_m'] < side[1]['sideways_at_3_s_m'] < side[2]['sideways_at_3_s_m'] and half[0]['half_landed_by_s'] < half[1]['half_landed_by_s']))
    # the browser: V2, V5, V6, V7
    c = web.app.test_client(); wait(c, '/job/sample'); T = usual['replay']['track']; post = lambda text, **more: c.post('/run', data=dict(span='15.9', log=(io.BytesIO(text.encode()), 'job.csv'), **more), content_type='multipart/form-data').headers['Location']
    where, data = {}, {}
    for n, text, more in (('no_flow', no_flow_on(5), {}), ('north_south', north_south(), dict(wind_from='270', wind_from_pm='5')), ('recorder_only', slowed(), {})):      # one at a time: the site runs two reviews at once and no more
        where[n] = post(text, **more); data[n] = wait(c, where[n]); assert data[n]['state'] == 'done', data[n]
    cnt = lambda lo, hi, max_age=0.5: dict(whens=[float(v) for v in np.arange(lo + (max_age or 0) + 0.05, hi + 1e-9, 0.1)], lo=lo, hi=hi, max_age=max_age)
    fa, fb = windows(T, 15, low=0.5); oa, ob = windows(T, 14, seconds=fb - fa); out_run, back_run = windows(T, 3, seconds=1.0), windows(T, 4, seconds=1.0); Tn = data['no_flow']['replay']['track']; na, nb = windows(Tn, 5, seconds=6.0); ga, gb = windows(Tn, 6, seconds=6.0)
    Tl = data['north_south']['replay']['track']; la = windows(Tl, 3, seconds=1.0)
    ask = dict(sample=dict(where='/job/sample', counts=dict(fault=cnt(fa, fb), ordinary=cnt(oa, ob)), drops=dict(out=out_run[1], back=back_run[1])),
               no_flow=dict(where=where['no_flow'], counts=dict(dead_run=dict(whens=[float(v) for v in np.arange(na, nb + 12, 0.5)], lo=na, hi=nb, max_age=None), next_run=dict(whens=[float(v) for v in np.arange(ga, gb + 12, 0.5)], lo=ga, hi=gb, max_age=None))),
               north_south=dict(where=where['north_south'], drops=dict(run=la[1])), recorder_only=dict(where=where['recorder_only']))
    srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(BROWSER)
    try: br = json.loads(subprocess.run(['node', f.name, f'http://127.0.0.1:{srv.server_port}', json.dumps(ask), shots or ''], capture_output=True, text=True, check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())).stdout)
    finally: os.unlink(f.name); srv.shutdown()
    # V2: every drop drawn is where the model put it. The model is run again here and its positions used unrounded; the track is read again here.
    def apart(drops, T, P, sgn):
        e = []
        for i, X, Y, Z, tau, age, j, way in drops:
            u, z, d = track_at(T, tau); pos = np.array([np.interp(age, TIMES, P[int(j), :, k]) for k in range(3)]); e.append(np.hypot(np.hypot(X - (u + pos[0] * d[0]), Z - (z + pos[0] * d[1] - pos[1] * sgn)), Y - pos[2]))
        return np.array(e)
    S = br['sample']; e = np.concatenate([apart(S['drops'][k][:200], T, paths, PL['side']) for k in ('out', 'back')]); e = e[~np.isnan(e)]
    v2 = dict(drops_compared=int(len(e)), furthest_apart_m=float(e.max()), median_apart_m=float(np.median(e)), ok=bool(len(e) >= 200 and e.max() <= 0.1))
    # V5: the number of drops follows the flow reported
    ratio = S['count']['fault'] / max(S['count']['ordinary'], 1); N = br['no_flow']
    v5 = dict(drops_let_go_in_the_2_s_at_30_pct=S['count']['fault'], in_the_same_time_on_run_14=S['count']['ordinary'], ratio=ratio, reported_over_asked_there=float(np.mean([r / a for p, r, a, o in zip(T['p'], T['reported'], T['asked'], T['on']) if fa <= p <= fb and o == 1])),
              run_with_no_flow=dict(drops=N['count']['dead_run'], on_the_next_run=N['count']['next_run'], listed=[f['kind'] for f in data['no_flow']['flow']['listed'] if f['run'] == 5]), recorder_only=dict(plume_in_the_result='plume' in data['recorder_only']['replay'], plume_in_the_page=br['recorder_only']['has_plume'], flow_only=data['recorder_only']['flow_only']))
    v5['ok'] = bool(0.2 <= ratio <= 0.4 and N['count']['dead_run'] == 0 and N['count']['next_run'] > 100 and not v5['recorder_only']['plume_in_the_result'] and not br['recorder_only']['has_plume'])
    # V6: the right side
    def drift(drops, T):
        v = [(X - track_at(T, tau)[0], Z - track_at(T, tau)[1]) for i, X, Y, Z, tau, age, j, way in drops if age >= 2.0]; return np.mean(v, axis=0), len(v)
    (do, no), (db, nb_) = drift(S['drops']['out'], T), drift(S['drops']['back'], T); heading = lambda k, w: [float(v) for v in track_at(T, w)[2]]; L = br['north_south']; PLl = data['north_south']['replay']['plume']; (dl, nl) = drift(L['drops']['run'], Tl)
    east_north = dl[0] * np.array(PLl['lanes_along']) - dl[1] * np.array(PLl['lanes_across'])
    v6 = dict(run_flown_out=dict(heading=heading(3, out_run[1]), drift_across_the_lanes_m=float(-do[1]), drops=no), run_flown_back=dict(heading=heading(4, back_run[1]), drift_across_the_lanes_m=float(-db[1]), drops=nb_),
              wind_from_the_west=dict(wind_known=PLl['drawn_for']['wind_direction_known'], drift_east_m=float(east_north[0]), drift_north_m=float(east_north[1]), drops=nl))
    v6['ok'] = bool(v6['run_flown_out']['heading'][0] * v6['run_flown_back']['heading'][0] < 0 and v6['run_flown_out']['drift_across_the_lanes_m'] * v6['run_flown_back']['drift_across_the_lanes_m'] > 0 and min(no, nb_, nl) >= 20 and PLl['drawn_for']['wind_direction_known'] and east_north[0] > 3 * abs(east_north[1]) and east_north[0] > 2.0)
    # V7: what it costs
    src = subprocess.run(['git', 'show', f'{BEFORE}:pilot/engine.py'], capture_output=True, text=True, check=True, cwd=HERE.parent).stdout; tmp = tempfile.mkdtemp(); open(os.path.join(tmp, 'engine_before.py'), 'w').write(src.replace("Path(__file__).resolve().parents[1] / 'mavsim_python'", f"Path({os.fspath(ROOT)!r})"))
    spec = importlib.util.spec_from_file_location('engine_before', os.path.join(tmp, 'engine_before.py')); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old); was = old.run(old.read_log(SAMPLE), 15.9); t0 = time.time(); old.run(old.read_log(SAMPLE), 15.9); t_was = time.time() - t0      # both timed on a second run, with everything loaded
    t0 = time.time(); engine.run(engine.read_log(SAMPLE), 15.9); t_now = time.time() - t0; tests = subprocess.run([sys.executable, '-m', 'pytest', '-q', os.fspath(HERE)], capture_output=True, text=True, cwd=HERE.parent)
    same = bool(usual['share_under'] == was['share_under'] and usual['replay']['maps'] == was['replay']['maps'] and usual['ledger'] == was['ledger'])
    v7 = dict(review_s=dict(before=t_was, now=t_now, longer_by=t_now - t_was), plume_kB=round(len(json.dumps(PL)) / 1000), script_errors={n: v['errors'] for n, v in br.items()}, caption=S['note'], caption_recorder_only=br['recorder_only']['note'], site_tests=tests.stdout.strip().split('\n')[-1], numbers_of_the_review_unchanged=same)
    v7['ok'] = bool(t_now - t_was <= 15 and not any(v['errors'] for v in br.values()) and tests.returncode == 0 and 'surroundings invented' in S['note'] and 'wind' in S['note'] and 'invented' in br['recorder_only']['note'])
    out.update(V1=v1, V2=v2, V3=v3, V4=v4, V5=v5, V6=v6, V7=v7)
    out['pass'] = dict(V1_the_same_model=v1['ok'], V2_drawn_where_computed=v2['ok'], V3_lands_where_the_map_says=v3['ok'], V4_follows_the_conditions=v4['ok'], V5_follows_the_flow=v5['ok'], V6_the_right_side=v6['ok'], V7_what_it_costs=v7['ok'])
    json.dump(out, open(WR / 'chap43_results.json', 'w'), indent=1)
    for k in ('V1', 'V2', 'V3', 'V4', 'V5', 'V6', 'V7'): print(k, json.dumps(out[k])[:1100])
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else None)
