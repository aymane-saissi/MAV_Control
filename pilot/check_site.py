"""Chapter 37, mark K6: the four repairs to the pilot site, checked on the running site.

    python pilot/check_site.py            (from the top of the repository; needs node with playwright for the browser part)

Writes the 'site' block and the K6 verdict into mavsim_python/water_release/chap37_results.json.
"""
import io, json, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, os.fspath(HERE))
import numpy as np
import engine, app as web
from werkzeug.serving import make_server

OUT = HERE.parent / 'mavsim_python' / 'water_release' / 'chap37_results.json'
SAMPLE = (HERE / 'sample_job.csv').read_text()
BROWSER = r"""
const { chromium } = require('playwright');
(async () => {
  const out = {};
  for (const [name, args] of [['without_3d', ['--disable-3d-apis']], ['with_3d', ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']]]) {
    const b = await chromium.launch({ args }); const p = await b.newPage(); await p.goto(process.argv[2] + '/job/sample'); await p.waitForTimeout(6000);
    out[name] = { ends_on: new URL(p.url()).pathname + new URL(p.url()).search, says_why: (await p.content()).includes('could not start 3D'), findings: await p.locator('.item').count() }; await b.close(); }
  console.log(JSON.stringify(out));
})();
"""


def wait(c, where):
    for _ in range(120):
        d = c.get(where + '/data.json').get_json()
        if d['state'] != 'running': return d
        time.sleep(1)
    raise SystemExit('the job never finished')


def main():
    c = web.app.test_client(); wait(c, '/job/sample'); site = {}
    # 1. a browser with 3D graphics switched off
    srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.NamedTemporaryFile('w', suffix='.js', dir=os.environ.get('TMPDIR'), delete=False) as f: f.write(BROWSER)
    try: b = json.loads(subprocess.run(['node', f.name, f'http://127.0.0.1:{srv.server_port}'], capture_output=True, text=True, check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())).stdout)
    finally: os.unlink(f.name); srv.shutdown()
    site['browser'] = b; ok_3d = b['without_3d']['ends_on'] == '/job/sample/report?no3d=1' and b['without_3d']['says_why'] and b['with_3d']['ends_on'] == '/job/sample' and b['with_3d']['findings'] >= 2
    # 2. a 5 MB upload: is anything moved from memory to a file?
    made = []; real = tempfile.SpooledTemporaryFile.rollover; made_named = []; real_named = tempfile.NamedTemporaryFile
    def rollover(self): made.append(1); return real(self)
    tempfile.SpooledTemporaryFile.rollover = rollover; big = SAMPLE.encode(); big += b'\n' * (5 * 1024 * 1024 - len(big)); before = set(os.listdir(tempfile.gettempdir()))
    try: where = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(big), 'job.csv')), content_type='multipart/form-data').headers['Location']
    finally: tempfile.SpooledTemporaryFile.rollover = real
    new = sorted(set(os.listdir(tempfile.gettempdir())) - before); d = wait(c, where); gone = c.post(where + '/delete').status_code == 302 and c.get(where + '/data.json').status_code == 404
    site['upload_5_MB'] = dict(bytes=len(big), moved_to_disk=len(made), new_files_in_the_temporary_folder=len(new), review_made=d['state'] == 'done', deleted_on_request=gone)
    ok_up = not made and not new and d['state'] == 'done' and gone
    # 3. a field boundary, through the site
    T = engine.read_log(SAMPLE); x0, x1, y0, y1 = T['x'].min(), T['x'].max(), T['y'].min(), T['y'].max()
    bnd = 'x,y\n' + ''.join(f'{x},{y}\n' for x, y in ((x0 - 60, y0), (x1 + 60, y0), (x1 + 60, y1), (x0 - 60, y1))); plain = wait(c, '/job/sample')
    where = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(SAMPLE.encode()), 'job.csv'), boundary=(io.BytesIO(bnd.encode()), 'field.csv')), content_type='multipart/form-data').headers['Location']; d = wait(c, where)
    site['boundary'] = dict(given=d['boundary_given'], area_ha=[round(plain['area_ha'], 2), round(d['area_ha'], 2)], share_under_dosed_middle=[round(plain['share_under'][1], 3), round(d['share_under'][1], 3)], note='the boundary is the rectangle around the whole track, turns included, widened by 60 m on two sides; first figure without the boundary, second with', rectangle_ha=round(float((x1 - x0 + 120) * (y1 - y0)) / 1e4, 2))
    ok_b = d['boundary_given'] and abs(d['area_ha'] - (x1 - x0 + 120) * (y1 - y0) / 1e4) < 0.03 * d['area_ha'] and d['share_under'][1] > plain['share_under'][1]
    # 4. runs flown faster than the model covers: set aside, not mapped
    rows = SAMPLE.strip().split('\n'); fast = []
    for k in (19, 20):                                                                             # runs 20 and 21 flown at 1.5 times the speed: time compressed
        a, e = T['runs'][k]; fast += list(range(a + 1, e + 1))
    out = [rows[0]]; shift = 0.0; prev = None
    for i, line in enumerate(rows[1:], 1):
        cc = line.split(','); t = float(cc[0])
        if prev is not None: shift += (t - prev) * (1 - 1 / 1.5) if i in fast else 0.0
        prev = t; cc[0] = f'{t - shift:.2f}'
        if i in fast: cc[3] = f'{float(cc[3]) * 1.5:.2f}'
        out.append(','.join(cc))
    where = c.post('/run', data=dict(span='15.9', log=(io.BytesIO('\n'.join(out).encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; d = wait(c, where)
    site['speed_outside_the_model'] = dict(runs_flown_fast=[20, 21], speed_m_s=round(float(np.median(T['v'][T['runs'][19][0]:T['runs'][19][1]])) * 1.5, 1), state=d['state'], error=d.get('error'), not_assessed_ha=d.get('not_assessed_ha'), spray_rows_outside=d.get('log', {}).get('spray_rows_outside_speed_range'), map_has_a_not_assessed_layer=bool(d.get('replay', {}).get('not_assessed')))
    ok_s = d['state'] == 'done' and d['not_assessed_ha'] > 0.5 and bool(d['replay'].get('not_assessed'))
    # 5. the pilot's own tests
    t = subprocess.run([sys.executable, '-m', 'pytest', '-q', os.fspath(HERE)], capture_output=True, text=True, cwd=HERE.parent); site['pilot_tests'] = t.stdout.strip().split('\n')[-1]; ok_t = t.returncode == 0
    site['parts'] = dict(no_3d_ends_on_the_report=bool(ok_3d), upload_stays_in_memory=bool(ok_up), boundary_reaches_the_result=bool(ok_b), speed_set_aside_reaches_the_result=bool(ok_s), tests_pass=bool(ok_t))
    R = json.loads(OUT.read_text()); R['site'] = site; R['pass']['K6_the_pilot'] = bool(all(site['parts'].values())); OUT.write_text(json.dumps(R, indent=1))
    print(json.dumps(site, indent=1)); print('K6', R['pass']['K6_the_pilot'])


if __name__ == '__main__': main()
