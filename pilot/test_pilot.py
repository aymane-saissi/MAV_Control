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


def test_the_site_runs_the_sample_and_refuses_an_empty_form():
    c = web.app.test_client(); assert c.get('/').status_code == 200 and c.get('/healthz').data == b'ok' and c.get('/sample.csv').data.startswith(b't,x,y')
    assert 'error=' in c.post('/run', data={}).headers['Location']
    where = c.post('/run', data=dict(sample='1', span='15.9')).headers['Location']
    for _ in range(90):
        r = c.get(where)
        if b'Report' in r.data: break
        time.sleep(1)
    assert b'Report: the sample job' in r.data and b'stood out' in r.data and c.get('/job/none').status_code == 404
