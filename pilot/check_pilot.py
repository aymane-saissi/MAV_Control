"""Chapter 40, the software marks C1 to C5: is the site ready for a pilot to be run and measured?

    python pilot/check_pilot.py        (from the top of the repository; about 6 minutes; needs node with playwright)

Writes mavsim_python/water_release/chap40_results.json. Plan and protocol: chap40_plan.json.
"""
import io, json, os, re, subprocess, sys, tempfile, threading, time
from datetime import datetime, timedelta
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, os.fspath(HERE))
import numpy as np
import engine, importer, summarise_records as SR, app as web
from werkzeug.serving import make_server

WR = HERE.parent / 'mavsim_python' / 'water_release'; SAMPLE = (HERE / 'sample_job.csv').read_text(); ROWS = [l.split(',') for l in SAMPLE.strip().split('\n')][1:]      # t, x, y, speed, spray, flow_asked, flow_reported
F = lambda v, n=3: f'{v:.{n}f}'


def layout(header, row, sep=',', comma=False, pre=''):
    lines = [sep.join(header)]
    for r in ROWS:
        cells = [str(c) for c in row(*[float(v) if v != '' else None for v in r])]
        lines.append(sep.join(c.replace('.', ',') if comma else c for c in cells))
    return pre + '\n'.join(lines) + '\n'


def layouts():
    g = lambda v: '' if v is None else F(v); start = datetime(2001, 1, 1, 23, 58, 0)
    lat = lambda y: f'{45.0 + y / 111194.9:.8f}'; lon = lambda x: f'{3.0 + x / (111194.9 * 0.70710678):.8f}'
    return {
     'semicolons_decimal_comma': layout(['t', 'x', 'y', 'speed', 'spray', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x), F(y), F(v), int(on), g(a), g(r)], ';', True),
     'tabs': layout(['t', 'x', 'y', 'speed', 'spray', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x), F(y), F(v), int(on), g(a), g(r)], '\t'),
     'other_names': layout(['Time', 'Easting', 'Northing', 'Ground Speed', 'Boom', 'Target Flow', 'Flow'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x), F(y), F(v), int(on), g(a), g(r)]),
     'speed_in_mph': layout(['time', 'x', 'y', 'Ground Speed (mph)', 'spray', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x), F(y), F(v / 0.44704, 4), int(on), g(a), g(r)]),
     'speed_in_knots': layout(['t', 'x', 'y', 'speed_kts', 'spray', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x), F(y), F(v / 0.514444, 4), int(on), g(a), g(r)]),
     'flow_in_gallons': layout(['t', 'x', 'y', 'speed', 'spray', 'Flow Target [gal/min]', 'Flow Actual [gal/min]'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x), F(y), F(v), int(on), '' if a is None else F(a / 3.785411784, 5), '' if r is None else F(r / 3.785411784, 5)]),
     'position_in_feet': layout(['t', 'x (ft)', 'y (ft)', 'speed', 'spray', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x / 0.3048), F(y / 0.3048), F(v), int(on), g(a), g(r)]),
     'clock_times_past_midnight': layout(['UTC', 'x', 'y', 'speed', 'spray', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [(start + timedelta(seconds=t)).strftime('%H:%M:%S.%f')[:-4], F(x), F(y), F(v), int(on), g(a), g(r)]),
     'date_times_latitude_longitude': layout(['timestamp', 'Latitude', 'Longitude', 'spray', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [(start + timedelta(seconds=t)).isoformat(timespec='milliseconds'), lat(y), lon(x), int(on), g(a), g(r)]),
     'on_off_words': layout(['t', 'x', 'y', 'speed', 'Boom State', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x), F(y), F(v), 'ON' if on else 'off', g(a), g(r)]),
     'no_spray_column': layout(['t', 'x', 'y', 'speed', 'flow_asked', 'flow_reported'], lambda t, x, y, v, on, a, r: [F(t, 2), F(x), F(y), F(v), g(a if on else 0.0), g(r)]),
     'extra_columns_other_order_no_speed': layout(['Flow', 'pilot', 'y', 'altitude_ft', 'Spray On', 'x', 'heading', 'Set Flow', 'time'], lambda t, x, y, v, on, a, r: [g(r), 'A', F(y), '12', int(on), F(x), '90', g(a), F(t, 2)], pre='\ufeff')}


def bad_files():
    ok = 't,x,y,spray,flow_asked,flow_reported\n' + ''.join(f'{i * 0.2:.1f},{i * 12.0:.1f},0,1,300,300\n' for i in range(60))
    return {'no_position': ('t,spray,flow_asked\n' + '1,1,300\n' * 30, 'positions'), 'two_time_columns': (ok.replace('t,x,y', 'time,x,y').replace('spray,', 'spray,utc,', 1).replace(',1,300,300', ',1,5,300,300'), 'both be time'),
            'text_in_a_number_column': (ok.replace('24.0,0,1', 'abc,0,1', 1), "'x'"), 'time_going_backwards': (ok.replace('\n2.0,', '\n0.1,', 1), 'backwards'),
            'unknown_speed_unit': (ok.replace('t,x,y,', 't,x,y,speed_furlongs,').replace(',0,1,300', ',0,3,1,300'), 'furlongs'), 'no_spraying': (ok.replace(',1,300,300', ',0,300,300'), 'spray'),
            'position_partly_blank': (ok.replace('\n2.0,120.0,', '\n2.0,,', 1), 'every row'), 'empty_file': ('', 'no rows')}


def wait(c, where):
    for _ in range(150):
        d = c.get(where + '/data.json').get_json()
        if d['state'] != 'running': return d
        time.sleep(1)
    raise SystemExit('the job never finished')


BROWSER = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage({ acceptDownloads: true });
  await p.goto(process.argv[2]); await p.waitForSelector('.verdict', { timeout: 60000 }); await p.waitForTimeout(1500);
  let requests = 0; p.on('request', () => { requests += 1; });
  const rows = await p.locator('.verdict').count(); const pick = ['act', 'not_real', 'minor', 'cannot_tell'];
  for (let i = 0; i < rows; i++) await p.locator('.verdict').nth(i).locator(`button[data-v=${pick[i % 4]}]`).click();
  await p.click('#record'); await p.fill('#rec-without', '25'); await p.fill('#rec-way', 'the recorder map on a laptop'); await p.click('#rec-show');
  const [dl] = await Promise.all([p.waitForEvent('download'), p.click('#rec-save')]); const path = await dl.path(); const text = require('fs').readFileSync(path, 'utf8');
  await p.waitForTimeout(800);
  console.log(JSON.stringify({ rows, requests, name: dl.suggestedFilename(), record: JSON.parse(text), text })); await b.close();
})();
"""
LAYOUT = dict(aeris_pilot_record=int, job=dict, findings=list, minutes_with_aeris=(int, float), minutes_without_stated=(int, float, type(None)), usual_way=str, note=str)
JOB = dict(sample=bool, area_ha=(int, float), lanes=int, spray_runs=int, recorder_interval_s=(int, float), has_flow=bool, inputs_recorded=int, inputs=int, flow_findings_not_shown=int)


def main():
    out = dict(plan=json.load(open(WR / 'chap40_plan.json'))); base = engine.read_log(SAMPLE); fb = engine.FR.check(base); want = [(e['run'], e['kind']) for e in fb['listed']]
    vol = lambda T: float(np.nansum(np.where(T['on'][:-1] == 1, np.nan_to_num(T['applied'][:-1]) * np.diff(T['t']), 0.0)))
    # C1
    c1 = {}
    for name, text in layouts().items():
        try:
            T = engine.read_log(text); got = [(e['run'], e['kind']) for e in engine.FR.check(T)['listed']]
            c1[name] = dict(same_runs=T['runs'] == base['runs'], same_findings=got == want, lane_spacing_off_pct=round(100 * abs(T['width'] / base['width'] - 1), 3), volume_off_pct=round(100 * abs(vol(T) / vol(base) - 1), 3), read_as=T['read_as'])
            c1[name]['ok'] = bool(c1[name]['same_runs'] and c1[name]['same_findings'] and c1[name]['lane_spacing_off_pct'] <= 1.0 and c1[name]['volume_off_pct'] <= 0.5)
        except engine.LogError as e: c1[name] = dict(ok=False, refused=str(e))
    # C2
    c2 = {}
    for name, (text, word) in bad_files().items():
        try: engine.read_log(text); c2[name] = dict(ok=False, message=None, note='read without complaint')
        except engine.LogError as e: c2[name] = dict(ok=word.lower() in str(e).lower(), message=str(e), must_name=word)
    # C3 and C5, in a browser
    c = web.app.test_client(); wait(c, '/job/sample'); geo = layouts()['date_times_latitude_longitude']
    where = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(geo.encode()), 'Smith_Farm_North_2001-01-01.csv')), content_type='multipart/form-data').headers['Location']; d = wait(c, where); assert d['state'] == 'done', d
    srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(BROWSER)
    try: b = json.loads(subprocess.run(['node', f.name, f'http://127.0.0.1:{srv.server_port}{where}'], capture_output=True, text=True, check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())).stdout)
    finally: os.unlink(f.name); srv.shutdown()
    rec, text = b['record'], b['text']; nums = [float(x) for x in re.findall(r'-?\d+\.\d+|-?\d+', text)]; lats = [45.0 + float(r[2]) / 111194.9 for r in ROWS]; lons = [3.0 + float(r[1]) / (111194.9 * 0.70710678) for r in ROWS]
    near = [v for v in nums if min(lats) - 0.01 <= v <= max(lats) + 0.01 or min(lons) - 0.01 <= v <= max(lons) + 0.01]
    shape = all(isinstance(rec.get(k), t) for k, t in LAYOUT.items()) and all(isinstance(rec['job'].get(k), t) for k, t in JOB.items()) and set(rec) == set(LAYOUT) and set(rec['job']) == set(JOB) and all(set(x) <= {'id', 'type', 'run', 'kind', 'what', 'flown_again', 'between_runs', 'verdict'} for x in rec['findings'])
    c3 = dict(numbers_in_the_record=len(nums), numbers_near_a_latitude_or_longitude=near, holds_a_date=bool(re.search(r'\d{4}-\d{2}-\d{2}|2001', text)), holds_a_clock_time=bool(re.search(r'\d{1,2}:\d{2}', text)), holds_the_file_name=bool(re.search(r'(?i)smith|farm|\.csv', text)),
              follows_the_written_layout=bool(shape), findings=len(rec['findings']), verdicts=[x['verdict'] for x in rec['findings']], minutes_without_stated=rec['minutes_without_stated'], file_offered_as=b['name'])
    c3['ok'] = bool(not near and not c3['holds_a_date'] and not c3['holds_a_clock_time'] and not c3['holds_the_file_name'] and shape and all(c3['verdicts']) and rec['minutes_without_stated'] == 25)
    # C4
    g = np.random.default_rng(40); ops = {}; truth = dict(act=0, minor=0, not_real=0, cannot_tell=0, none=0); ratios = []; jobs = 0
    for k in range(30):
        op = f'operator_{k % 6}'; n = int(g.integers(0, 5)); vs = [str(g.choice(['act', 'minor', 'not_real', 'cannot_tell', 'none'], p=[.3, .3, .15, .15, .1])) for _ in range(n)]; w, wo = float(g.uniform(2, 9)), (float(g.uniform(8, 40)) if k % 5 else None); sample = k == 7
        ops.setdefault(op, []).append(dict(aeris_pilot_record=1, job=dict(sample=sample), findings=[dict(id=f'f{i}', type='flow', kind='flow fault', what=[], verdict=None if v == 'none' else v) for i, v in enumerate(vs)], minutes_with_aeris=w, minutes_without_stated=wo))
        if sample: continue
        jobs += 1
        for v in vs: truth[v] += 1
        if wo: ratios.append(w / wo)
    s = SR.summarise(ops); n = sum(truth.values()); judged = truth['act'] + truth['minor'] + truth['not_real']; said = judged + truth['cannot_tell']
    exp = dict(operators=6, jobs=jobs, findings=n, time_ratio_median=float(np.median(ratios)), real_share=(truth['act'] + truth['minor']) / judged, actionable_share=truth['act'] / said, actionable_per_10_jobs=10 * truth['act'] / jobs, not_real_share=truth['not_real'] / judged, judged_share=judged / n)
    c4 = dict(expected=exp, got={k: s[k] for k in exp}, enough_for_a_verdict=s['enough_for_a_verdict'], marks=s['marks'], few_records_give_no_verdict=SR.summarise({'a': ops['operator_0']})['marks']['P1_time'] is None)
    c4['ok'] = bool(all(abs(s[k] - v) <= (0 if isinstance(v, int) else 0.01) for k, v in exp.items()) and c4['few_records_give_no_verdict'] and s['enough_for_a_verdict'] is False)       # 29 jobs counted: one short of 30
    # C5
    made = []; real = tempfile.SpooledTemporaryFile.rollover
    def rollover(self): made.append(1); return real(self)
    tempfile.SpooledTemporaryFile.rollover = rollover; big = layouts()['semicolons_decimal_comma'].encode(); big += b'\n' * (5 * 1024 * 1024 - len(big)); before = set(os.listdir(tempfile.gettempdir()))
    try: w5 = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(big), 'job.csv')), content_type='multipart/form-data').headers['Location']
    finally: tempfile.SpooledTemporaryFile.rollover = real
    d5 = wait(c, w5); new = set(os.listdir(tempfile.gettempdir())) - before; t = subprocess.run([sys.executable, '-m', 'pytest', '-q', os.fspath(HERE)], capture_output=True, text=True, cwd=HERE.parent)
    c5 = dict(requests_made_by_verdicts_and_the_record=b['requests'], verdict_rows_clicked=b['rows'], upload_5_MB_foreign_layout=dict(state=d5['state'], lanes=d5.get('lanes'), moved_to_disk=len(made), new_temporary_files=len(new)), site_tests=t.stdout.strip().split('\n')[-1])
    c5['ok'] = bool(b['requests'] == 0 and b['rows'] >= 2 and d5['state'] == 'done' and not made and not new and t.returncode == 0)
    out.update(C1_layouts=c1, C2_refusals=c2, C3_record=c3, C4_summary=c4, C5_promises=c5, example_record=rec)
    out['pass'] = dict(C1_importer_same_job=all(v['ok'] for v in c1.values()), C2_importer_refuses_with_a_reason=all(v['ok'] for v in c2.values()), C3_record_holds_no_location=c3['ok'], C4_summary_is_right=c4['ok'], C5_site_keeps_its_promises=c5['ok'])
    out['the_pilot'] = dict(records_received=0, P1_time=None, P2_real=None, P3_actionable=None, P4_not_real=None, P5_judged=None, note='not run: no operator has taken part')
    json.dump(out, open(WR / 'chap40_results.json', 'w'), indent=1)
    for k, v in c1.items(): print('C1', 'ok ' if v['ok'] else 'NO ', k, {a: b_ for a, b_ in v.items() if a not in ('read_as', 'ok')})
    for k, v in c2.items(): print('C2', 'ok ' if v['ok'] else 'NO ', k, '|', v['message'])
    print('C3', {k: v for k, v in c3.items()}); print('C4', c4['ok'], c4['got']); print('C5', c5)
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)


if __name__ == '__main__': main()
