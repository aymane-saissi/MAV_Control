"""Tests of the pilot. Run from the top of the repository: python -m pytest -q pilot"""
import os, sys, time
from pathlib import Path
import pytest
HERE = Path(__file__).resolve().parent
sys.path.insert(0, os.fspath(HERE))
import engine, app as web

SAMPLE = (HERE / 'sample_job.csv').read_text()


def test_sample_job_finds_the_flow_fault_and_the_lane_left_out():
    T = engine.read_log(SAMPLE); r = engine.run(T, 15.9)
    assert r['lanes'] == 23 and 19.0 < r['lane_spacing_m'] < 21.5 and r['assumed'] == 11 and not r['cut']
    assert [f['window'] for f in r['flow']['listed']] == [15] and r['flow']['listed'][0]['footprint']['draws_with_more'] >= 38
    assert len(r['lane_gaps']) == 1 and 38 < r['lane_gaps'][0]['spacing_m'] < 43
    assert 0.0 < r['share_under'][0] <= r['share_under'][1] <= r['share_under'][2] < 0.6 and all(p.startswith('data:image/png;base64,') for p in r['pictures'].values())


def test_latitude_and_longitude_give_the_same_job_and_what_is_known_narrows_it():
    rows = SAMPLE.strip().split('\n'); out = ['t,lat,lon,spray,flow_asked,flow_reported']
    for line in rows[1:]:
        t, x, y, v, on, fa, fr = line.split(','); out.append(f'{t},{45.0 + float(y) / 111194.9:.8f},{3.0 + float(x) / (111194.9 * 0.70710678):.8f},{on},{fa},{fr}')
    T = engine.read_log('\n'.join(out)); assert T['north_up'] and len(T['runs']) == 23
    wide = engine.run(T, 15.9); known = engine.run(T, 15.9, known=dict(wind_speed_m_s=(1.5, 2.5), median_drop_size_um=(280, 320), release_height_m=(2.8, 3.2), boom_share_of_span=(0.74, 0.76)), wind_from_deg=270.0)
    assert known['assumed'] < wide['assumed'] and known['share_under'][2] - known['share_under'][0] < wide['share_under'][2] - wide['share_under'][0]


@pytest.mark.parametrize('text, word', [('', 'no rows'), ('t,spray,x\n1,1,2\n', 'positions'), ('t,x,y\n1,1,2\n', "'spray'"), ('t,x,y,spray\n1,a,2,1\n', 'not a number'), ('t,x,y,spray\n' + '1,1,2,0\n' * 30, 'Fewer than 20')])
def test_a_bad_file_is_refused_with_a_reason(text, word):
    with pytest.raises(engine.LogError, match=word): engine.read_log(text)


def wait_for(c, where):
    for _ in range(90):
        d = c.get(where + '/data.json').get_json()
        if d['state'] != 'running': return d
        time.sleep(1)
    raise AssertionError('the job never finished')


def test_the_workspace_opens_on_the_sample_job():
    c = web.app.test_client(); m = c.get('/')
    assert m.status_code == 200 and b'Open the demo' in m.data and b'/job/sample' in m.data and b'Do not rely on' in m.data and c.get('/demo').headers['Location'].endswith('/job/sample')
    for f in ('main.css', 'shot-workspace.jpg', 'shot-gap.jpg'): assert c.get('/static/' + f).status_code == 200, f
    r = c.get('/job/sample'); assert b'o();' not in r.data and b'o();' in c.get('/job/sample?open=1').data
    assert r.status_code == 200 and b'id="app"' in r.data and b'SIMULATION' in r.data and c.get('/healthz').data == b'ok' and c.get('/sample.csv').data.startswith(b't,x,y')
    for f in ('workspace.js', 'workspace.css', 'vendor/three.module.min.js', 'vendor/OrbitControls.js'): assert c.get('/static/' + f).status_code == 200, f
    d = wait_for(c, '/job/sample'); t = d['replay']['track']; n = len(t['p'])
    assert d['state'] == 'done' and d['sample'] and 'pictures' not in d and n > 1000 and all(len(t[k]) == n for k in ('u', 'w', 'on', 'v', 'run', 'asked', 'reported')) and t['p'] == sorted(t['p'])
    assert set(d['replay']['maps']) == {'dose', 'under', 'agreement'} and d['replay']['laid'].startswith('data:image/png')
    e, g = d['replay']['events'], d['replay']['gaps']
    assert len(e) == 1 and e[0]['run'] == 15 and 0 < e[0]['t'] < d['replay']['total_s'] and e[0]['footprint']['extra_m2'][1] > 500 and len(g) == 1 and g[0]['u1'] > g[0]['u0']
    rep = c.get('/job/sample/report'); assert rep.status_code == 200 and b'The sample job' in rep.data and b'stood out' in rep.data
    assert c.get('/job/none').status_code == 404 and c.get('/job/none/data.json').status_code == 404


def test_an_upload_gets_its_own_workspace_and_a_bad_one_is_sent_back_with_a_reason():
    import io
    c = web.app.test_client(); assert 'error=' in c.post('/run', data={}).headers['Location']
    where = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(SAMPLE.encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']
    assert '/job/' in where and c.get(where).status_code == 200; d = wait_for(c, where); assert d['state'] == 'done' and not d['sample'] and d['lanes'] == 23
    bad = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(b't,spray,x\n1,1,2\n'), 'bad.csv')), content_type='multipart/form-data').headers['Location']
    d = wait_for(c, bad); assert d['state'] == 'error' and 'positions' in d['error']


def test_the_replay_skips_what_is_missing_from_the_file_and_times_every_lane():
    import base64, io
    import numpy as np, matplotlib.pyplot as plt
    T = engine.read_log(SAMPLE); d = engine.run(T, 15.9)['replay']
    assert d['total_s'] < T['t'][-1] - T['t'][0] - 300                                            # the 25 s turns left out of the file are played in 1.5 s each
    img = plt.imread(io.BytesIO(base64.b64decode(d['laid'].split(',')[1]))); when = (np.round(img[..., 0] * 255) * 256 + np.round(img[..., 1] * 255)) / 65535
    assert img.shape[:2] == (d['nw'], d['nu']) and 0.0 < when.min() < 0.1 and np.mean(when < 0.999) > 0.2
