"""Chapter 41-R, marks Q1 to Q8: six failures found by review, and the review made complete without 3D graphics.

    python pilot/check_41r.py        (from the top of the repository; about 8 minutes; needs node with playwright and git)

Writes mavsim_python/water_release/chap41R_results.json. Plan: chap41R_plan.json.
"""
import importlib.util, io, json, os, subprocess, sys, tempfile, threading
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent / 'mavsim_python'
sys.path.insert(0, os.fspath(HERE)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import engine, summarise_records as SR, check_flow_only as CF, check_pilot as CP, app as web
from water_release import flow_check_r as FR, flow_benchmark as FB
from viewers.spray_replay_viewer import load_track
from werkzeug.serving import make_server

WR = ROOT / 'water_release'; SAMPLE = CF.SAMPLE; ROWS = [l.split(',') for l in SAMPLE.strip().split('\n')]; HEAD, BODY = ROWS[0], ROWS[1:]; BEFORE = '884f5ef'      # the commit that froze this chapter's plan
text = lambda rows: '\n'.join([','.join(HEAD)] + [','.join(r) for r in rows]) + '\n'
slow = lambda rows: [[f'{float(r[0]) * 2.1:.3f}'] + r[1:3] + [f'{float(r[3]) / 2.1:.3f}'] + r[4:] for r in rows]
listed = lambda r: [(f['run'], f['kind']) for f in (r['flow'] or {}).get('listed', [])]


def before():
    """the site's engine and the repaired check as they were when the plan was frozen"""
    tmp = tempfile.mkdtemp(); out = {}
    for name, path, fix in (('engine_before', 'pilot/engine.py', lambda s: s.replace("Path(__file__).resolve().parents[1] / 'mavsim_python'", f"Path({os.fspath(ROOT)!r})")), ('fr_before', 'mavsim_python/water_release/flow_check_r.py', lambda s: s.replace('from . import flight_log as FL, flow_check as FC', 'from water_release import flight_log as FL, flow_check as FC'))):
        src = subprocess.run(['git', 'show', f'{BEFORE}:{path}'], capture_output=True, text=True, check=True, cwd=HERE.parent).stdout; f = os.path.join(tmp, name + '.py'); open(f, 'w').write(fix(src))
        spec = importlib.util.spec_from_file_location(name, f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); out[name] = m
    return out['engine_before'], out['fr_before']


BROWSER = r"""
const { chromium } = require('playwright'); const base = process.argv[2], file = process.argv[3];
(async () => { const b = await chromium.launch({ args: ['--disable-3d-apis'] }); const p = await b.newPage({ acceptDownloads: true, viewport: { width: 1440, height: 900 } }); const errors = []; p.on('pageerror', (e) => errors.push(String(e)));
  await p.goto(base + '/'); await p.locator('a:has-text("Review your own log")').first().click(); await p.waitForURL('**/upload**', { timeout: 60000 }); const form = await p.locator('form input[type=file][name=log]').count();
  await p.setInputFiles('input[name=log]', file); await Promise.all([p.waitForNavigation(), p.click('button[type=submit]')]);
  await p.waitForSelector('#verdicts', { timeout: 120000 }); const where = new URL(p.url()); const title = await p.locator('h1').innerText();
  let requests = 0; p.on('request', () => { requests += 1; });
  const rows = await p.locator('.vrow').count(); for (let i = 0; i < rows; i++) await p.locator('.vrow').nth(i).locator(`button[data-v=${['act', 'not_real'][i % 2]}]`).click();
  await p.fill('#rec-without', '25'); await p.fill('#rec-way', 'the recorder map'); const [dl] = await Promise.all([p.waitForEvent('download'), p.click('#rec-save')]); const rec = JSON.parse(require('fs').readFileSync(await dl.path(), 'utf8')); await p.waitForTimeout(600);
  console.log(JSON.stringify({ errors, upload_form: form, ends_on: where.pathname.replace(/^\/job\/[^/]+/, '/job/…') + where.search, is_sample: /sample/i.test(title), rows, requests, record: rec, file_offered_as: dl.suggestedFilename() })); await b.close(); })();
"""


def main():
    out = dict(plan=json.load(open(WR / 'chap41R_plan.json'))); run = lambda t: engine.run(engine.read_log(t), 15.9)
    zero = [r[:6] + ['0'] for r in BODY]; blank = [r[:6] + [''] for r in BODY]
    # Q1, Q2
    q = {}
    for name, rows, kind in (('Q1', zero, 'no flow'), ('Q2', blank, 'readings missing')):
        a, b = run(text(rows)), run(text(slow(rows))); fa, fb = a['flow'], b['flow']
        q[name] = dict(full_review=dict(has_flow=a['has_flow'], said_at_the_head=fa and fa['whole_job'], runs_listed=len(fa['listed']) + fa['more'], kinds=sorted({f['kind'] for f in fa['listed']}), released_L=a['released_L']),
                       flow_only_review=dict(flow_only=b['flow_only'], said_at_the_head=fb and fb['whole_job'], runs_listed=len(fb['listed']) + fb['more'], kinds=sorted({f['kind'] for f in fb['listed']}), released_L=b['released_L']))
        q[name]['ok'] = bool(all(v['said_at_the_head'] == kind and v['runs_listed'] == 23 and v['kinds'] == [kind] and v['released_L'] is None for v in (q[name]['full_review'], q[name]['flow_only_review'])) and a['has_flow'] and b['flow_only'])
    # Q3
    T = engine.read_log(SAMPLE); R = T['runs']; three = [(r[:6] + ['0']) if R[1][0] <= i <= R[1][1] else r for i, r in enumerate(BODY) if i <= R[2][1] + 10]; two = [(r[:6] + ['']) if R[1][0] <= i <= R[1][1] else r for i, r in enumerate(BODY) if i <= R[1][1] + 10]
    a, b = run(text(three)), run(text(two)); q3 = dict(three_runs_one_zero=dict(listed=listed(a), could_not_learn=a['flow']['could_not_learn'], says=a['flow']['cautions'][:1]), two_runs_one_blank=dict(listed=listed(b), could_not_learn=b['flow']['could_not_learn'], says=b['flow']['cautions'][:1]))
    q3['ok'] = bool(listed(a) == [(2, 'no flow')] and listed(b) == [(2, 'readings missing')] and a['flow']['could_not_learn'] and b['flow']['could_not_learn'] and 'too few to learn' in a['flow']['cautions'][0] and 'too few to learn' in b['flow']['cautions'][0])
    # Q4
    only = [r for r in BODY if r[4] == '1']; v = dict(full=[run(SAMPLE)['released_L'], run(text(only))['released_L']], flow_only=[run(text(slow(BODY)))['released_L'], run(text(slow(only)))['released_L']])
    q4 = dict(released_L_whole_file_and_spraying_rows_only=v, off_pct={k: round(100 * abs(b_ / a_ - 1), 3) for k, (a_, b_) in v.items()}); q4['ok'] = bool(max(q4['off_pct'].values()) <= 1.0)
    # Q5
    whole, part = run(SAMPLE), run(CF.partly_fast()); L = part['ledger']; total = sum(L[k][1] for k in ('on_field', 'outside', 'not_landed', 'not_assessed'))
    q5 = dict(fully_mapped={k: round(x[1], 4) for k, x in whole['ledger'].items()}, two_runs_too_fast={k: round(x[1], 4) for k, x in L.items()}, medians_add_to=round(total, 4), not_assessed_ha=round(part['not_assessed_ha'], 2))
    q5['ok'] = bool(abs(L['outside'][1] - whole['ledger']['outside'][1]) <= 0.01 and 0.05 <= L['not_assessed'][1] <= 0.12 and 0.97 <= total <= 1.0 and whole['ledger']['not_assessed'][1] == 0.0)
    # Q6
    rec = lambda wo: dict(aeris_pilot_record=1, job=dict(sample=False), findings=[dict(id='f0', type='flow', kind='flow fault', what=[], verdict='act')], minutes_with_aeris=2.0, minutes_without_stated=wo)
    one = SR.summarise({f'op{k}': [rec(30.0 if (k == 0 and j == 0) else None) for j in range(6)] for k in range(5)}); twenty = SR.summarise({f'op{k}': [rec(30.0 if j < 4 else None) for j in range(6)] for k in range(5)}); nineteen = SR.summarise({f'op{k}': [rec(30.0 if j < 4 and not (k == 0 and j == 0) else None) for j in range(6)] for k in range(5)})
    q6 = dict(one_timing_in_30=dict(P1=one['marks']['P1_time'], why=one['why_P1_is_not_judged']), twenty_in_30=dict(P1=twenty['marks']['P1_time']), nineteen_in_30=dict(P1=nineteen['marks']['P1_time']), other_marks_still_judged=one['marks']['P2_real'])
    q6['ok'] = bool(one['marks']['P1_time'] is None and one['why_P1_is_not_judged'] and twenty['marks']['P1_time'] is True and nineteen['marks']['P1_time'] is None and one['marks']['P2_real'] is True)
    # Q8
    old_engine, old_fr = before(); was = old_engine.run(old_engine.read_log(SAMPLE), 15.9); flat = lambda r, k: np.ravel([r[k][x] for x in ('on_field', 'outside', 'not_landed')] if k == 'ledger' else r[k]).astype(float)
    same = {k: bool(np.allclose(flat(whole, k), flat(was, k), rtol=0, atol=1e-12)) for k in ('area_ha', 'lanes', 'lane_spacing_m', 'share_under', 'share_over', 'mean_agreement', 'ledger', 'released_L')}; same['maps'] = whole['replay']['maps'] == was['replay']['maps']; same['flow'] = [dict(f) for f in whole['flow']['listed']] == [dict(f) for f in was['flow']['listed']]
    sig = lambda c: [(e['run'], e['kind'], tuple(e['what'])) for e in c['runs']]; cases = agree = 0
    jobs = [load_track('at502b'), load_track('at502b_2018')] + [FB.made_up_job(s) for s in range(40, 48)]
    for J in jobs:
        cases += 1; agree += sig(FR.check(J)) == sig(old_fr.check(J)); g = np.random.default_rng(len(J['t'])); ks = [e['run'] for e in FR.check(J)['runs']]
        for fam, sizes in FB.CLEAR.items():
            for _ in range(8):
                P = FB.plant(J, int(g.choice(ks)), fam, sizes[-1])
                if P is not None: cases += 1; agree += sig(FR.check(P)) == sig(old_fr.check(P)); break
    tests = subprocess.run([sys.executable, '-m', 'pytest', '-q', os.fspath(HERE)], capture_output=True, text=True, cwd=HERE.parent); failed = [l.split('::')[1].split(' ')[0] for l in tests.stdout.split('\n') if l.startswith('FAILED')]
    q8 = dict(sample_job_same_as_before=same, compared_with_commit=BEFORE, check_listings_compared=cases, check_listings_same=agree, site_tests=tests.stdout.strip().split('\n')[-1], site_tests_failed=failed)
    q8['ok'] = bool(all(same.values()) and agree == cases and tests.returncode == 0)
    # Q7, in a browser with 3D switched off
    c = web.app.test_client(); CP.wait(c, '/job/sample'); srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start(); tmp = tempfile.mkdtemp(); f = os.path.join(tmp, 'job.csv'); open(f, 'w').write(CP.layouts()['flow_in_gallons']); js = os.path.join(tmp, 'b.js'); open(js, 'w').write(BROWSER)
    try: br = json.loads(subprocess.run(['node', js, f'http://127.0.0.1:{srv.server_port}', f], capture_output=True, text=True, check=True, env=dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())).stdout)
    finally: srv.shutdown()
    rec = br['record']; layout = set(rec) == set(CP.LAYOUT) and set(rec['job']) == set(CP.JOB) | {'flow_only'} and all(isinstance(rec.get(k), t) for k, t in CP.LAYOUT.items())
    q7 = dict(upload_form_reached=br['upload_form'], ends_on=br['ends_on'], on_its_own_job=not br['is_sample'], findings_to_judge=br['rows'], verdicts=[x['verdict'] for x in rec['findings']], record_layout_as_the_workspace=bool(layout), minutes_without=rec['minutes_without_stated'], requests_made_by_verdicts_and_the_record=br['requests'], script_errors=br['errors'], file_offered_as=br['file_offered_as'])
    q7['ok'] = bool(br['upload_form'] == 1 and br['ends_on'].endswith('/report?no3d=1') and not br['is_sample'] and br['rows'] == 2 and q7['verdicts'] == ['act', 'not_real'] and layout and rec['minutes_without_stated'] == 25 and br['requests'] == 0 and not br['errors'])
    out.update(Q1=q['Q1'], Q2=q['Q2'], Q3=q3, Q4=q4, Q5=q5, Q6=q6, Q7=q7, Q8=q8)
    out['pass'] = dict(Q1_whole_recording_zero=q['Q1']['ok'], Q2_whole_recording_blank=q['Q2']['ok'], Q3_few_runs=q3['ok'], Q4_volume=q4['ok'], Q5_ledger=q5['ok'], Q6_time_mark=q6['ok'], Q7_without_3d=q7['ok'], Q8_nothing_else_changed=q8['ok'])
    json.dump(out, open(WR / 'chap41R_results.json', 'w'), indent=1)
    for k in ('Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7', 'Q8'): print(k, json.dumps(out[k])[:700])
    for k, v in out['pass'].items(): print(('met     ' if v else 'NOT MET ') + k)


if __name__ == '__main__': main()
