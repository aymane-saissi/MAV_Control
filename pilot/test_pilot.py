"""Tests of the pilot. Run from the top of the repository: python -m pytest -q pilot"""
import os, sys, time
from pathlib import Path
import pytest
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, os.fspath(HERE))
import engine, app as web

SAMPLE = (HERE / 'sample_job.csv').read_text()


def test_sample_job_finds_the_flow_fault_and_the_lane_left_out():
    T = engine.read_log(SAMPLE); r = engine.run(T, 15.9)
    assert r['lanes'] == 23 and 19.0 < r['lane_spacing_m'] < 21.5 and r['assumed'] == 11 and not r['cut']
    assert [(f['run'], f['kind']) for f in r['flow']['listed']] == [(15, 'flow fault')] and r['flow']['usual_from'] == 23 and r['flow']['listed'][0]['footprint']['draws_with_more'] >= 38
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


def with_run(change, run=12):
    """the sample job with the flow readings of one run changed"""
    T = engine.read_log(SAMPLE); a, b = T['runs'][run - 1]; rows = SAMPLE.strip().split('\n')
    for i in range(a + 1, b + 1): c = rows[i].split(','); c[6] = change; rows[i] = ','.join(c)
    return '\n'.join(rows)


def test_a_run_with_no_flow_and_a_run_with_no_readings_are_both_listed_by_their_run_number():
    r = engine.run(engine.read_log(with_run('0')), 15.9); got = {f['run']: f for f in r['flow']['listed']}
    assert set(got) == {12, 15} and got[12]['kind'] == 'no flow' and not got[12]['flown_again'] and got[12]['footprint']['extra_m2'][1] > 5000 and got[15]['kind'] == 'flow fault'
    assert {e['run']: e['kind'] for e in r['replay']['events']} == {12: 'no flow', 15: 'flow fault'}
    r = engine.run(engine.read_log(with_run('')), 15.9); got = {f['run']: f for f in r['flow']['listed']}
    assert set(got) == {12, 15} and got[12]['kind'] == 'readings missing' and got[12]['footprint'] is None and None in r['replay']['track']['reported']
    import json; json.dumps(r['replay'], allow_nan=False)                                          # a missing reading reaches the page as null, never as NaN


def test_a_field_boundary_adds_the_ground_inside_it_that_was_never_flown():
    T = engine.read_log(SAMPLE); x0, x1, y0, y1 = T['x'].min(), T['x'].max(), T['y'].min(), T['y'].max()
    text = 'x,y\n' + ''.join(f'{x},{y}\n' for x, y in ((x0 - 60, y0), (x1 + 60, y0), (x1 + 60, y1), (x0 - 60, y1)))
    plain = engine.run(T, 15.9); r = engine.run(T, 15.9, boundary=engine.read_boundary(text, T))
    assert r['boundary_given'] and not plain['boundary_given'] and r['area_ha'] > plain['area_ha'] + 0.5 and r['share_under'][1] > plain['share_under'][1]
    for bad, word in (('x,y\n1,2\n3,4\n', 'three corners'), ('a,b\n1,2\n', 'x'), ('x,y\n1,2\nq,4\n5,6\n', 'not a number')):
        with pytest.raises(engine.LogError, match=word): engine.read_boundary(bad, T)


def test_an_upload_stays_in_memory_and_a_review_can_be_deleted_at_once():
    import io, tempfile
    c = web.app.test_client(); made = []; real = tempfile.SpooledTemporaryFile.rollover
    def rollover(self): made.append(1); return real(self)                                        # called when an upload is moved from memory to a file on disk
    tempfile.SpooledTemporaryFile.rollover = rollover
    try:
        big = SAMPLE.encode(); big = big + b'\n' * (5 * 1024 * 1024 - len(big))                 # 5 MB: ten times the size at which the default would write a file
        where = c.post('/run', data=dict(span='15.9', log=(io.BytesIO(big), 'job.csv')), content_type='multipart/form-data').headers['Location']
    finally: tempfile.SpooledTemporaryFile.rollover = real
    assert not made and '/job/' in where and 'error' not in where; d = wait_for(c, where); assert d['state'] == 'done' and d['lanes'] == 23
    assert c.post(where + '/delete').status_code == 302 and c.get(where + '/data.json').status_code == 404 and c.get(where).status_code == 404
    assert c.post('/job/sample/delete').status_code == 302 and c.get('/job/sample').status_code == 200            # the sample job is not anyone's to delete


def test_the_site_says_what_is_kept_and_offers_a_pilot():
    c = web.app.test_client(); wait_for(c, '/job/sample')
    for where in ('/', '/job/sample', '/job/sample/report'):
        page = c.get(where).data.decode(); assert 'never stored' not in page.lower() and 'nothing is stored' not in page.lower() and '30 minutes' in page, where
    assert 'Request a pilot' in c.get('/').data.decode() and 'Request a pilot' in c.get('/job/sample').data.decode() and web.CONTACT in c.get('/').data.decode()
    assert 'could not start 3D' in c.get('/job/sample/report?no3d=1').data.decode() and 'could not start 3D' not in c.get('/job/sample/report').data.decode()


def test_the_flow_findings_come_with_the_cautions_the_benchmark_calls_for():
    T = engine.read_log(SAMPLE); fc = engine.FR.check(T); c = engine.flow_cautions(T, fc); assert len(c) == 1 and 'most runs' in c[0]
    keep = np.arange(0, len(T['t']), 6); slow = {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(T['t']) else v) for k, v in T.items()}
    edge = np.flatnonzero(np.diff(np.concatenate(([0.0], slow['on'], [0.0])))); slow['runs'] = [(int(a), int(b) - 1) for a, b in zip(edge[::2], edge[1::2])]; assert any('every 1.2 s' in x for x in engine.flow_cautions(slow, fc))


def test_a_fault_on_the_first_run_is_listed_and_does_not_make_good_runs_look_wrong():
    r = engine.run(engine.read_log(with_run('180', run=1)), 15.9); got = {f['run']: f['kind'] for f in r['flow']['listed']}; assert got == {1: 'flow fault', 15: 'flow fault'}


def test_common_layouts_read_as_the_same_job_and_say_how_they_were_read():
    import importer
    rows = [l.split(',') for l in SAMPLE.strip().split('\n')][1:]; base = engine.read_log(SAMPLE)
    text = 'Time;Easting (ft);Northing (ft);Ground Speed (mph);Boom State;Flow Target [gal/min];Flow Actual [gal/min]\n' + ''.join(';'.join([f'{float(t):.2f}', f'{float(x) / 0.3048:.3f}', f'{float(y) / 0.3048:.3f}', f'{float(v) / 0.44704:.4f}', 'on' if on == '1' else 'off', f'{float(a) / 3.785411784:.5f}', f'{float(r) / 3.785411784:.5f}']).replace('.', ',') + '\n' for t, x, y, v, on, a, r in rows)
    T = engine.read_log(text); assert T['runs'] == base['runs'] and np.allclose(T['v'], base['v'], atol=1e-3) and np.allclose(T['applied'], base['applied'], atol=1e-2) and abs(T['width'] / base['width'] - 1) < 0.01
    said = ' | '.join(T['read_as']); assert 'converted from mph' in said and 'converted from gal/min' in said and 'converted from ft' in said and 'decimal mark' in said
    cols, notes = importer.read('timestamp,lat,lon,spray\n2001-01-01T23:59:59.5,45,3,1\n2001-01-02T00:00:00.5,45,3,1\n'); assert np.allclose(cols['t'], [0, 1]) and 'date is not kept' in notes[0]
    assert np.allclose(importer.read('utc,x,y,spray\n23:59:59,0,0,1\n00:00:01,0,0,1\n')[0]['t'], [0, 2])                       # a clock time passing midnight
    for bad, word in (('time,utc,x,y,spray\n1,1,0,0,1\n', 'both be time'), ('t,x,y,spray,speed_furlongs\n1,0,0,1,3\n', 'furlongs'), ('x,y,spray\n0,0,1\n', 'time column'), ('t,x,y,spray\nnoon,0,0,1\n', 'neither seconds')):
        with pytest.raises(engine.LogError, match=word): engine.read_log(bad)


def test_a_job_flown_wholly_outside_the_speed_range_gets_a_review_without_the_spray_model():
    import check_flow_only as CF
    r = engine.run(engine.read_log(CF.slowed()), 15.9); assert r['flow_only'] and 29 < r['why']['speed_m_s'][0] < 31 and r['why']['model_covers_m_s'] == [45.0, 75.0]
    assert [(f['run'], f['kind'], f['footprint']) for f in r['flow']['listed']] == [(15, 'flow fault', None)] and [g['between_runs'] for g in r['lane_gaps']] == [[9, 10]]
    assert not any(k in r for k in ('share_under', 'share_over', 'ledger', 'mean_agreement')) and list(r['replay']['maps']) == ['flow'] and r['replay']['maps']['flow'].startswith('data:image/png')
    c = web.app.test_client(); where = c.post('/run', data=dict(span='15.9', log=(__import__('io').BytesIO(CF.small_slow_job().encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; d = wait_for(c, where)
    assert d['state'] == 'done' and d['flow_only'] and d['lanes'] == 14 and abs(d['lane_spacing_m'] - 5.0) < 0.25 and [(f['run'], f['kind']) for f in d['flow']['listed']] == [(9, 'flow fault')] and [g['between_runs'] for g in d['replay']['gaps']] == [[6, 7]]
    assert max(d['replay']['track']['asked']) == 2.4                                                 # a few litres a minute are not rounded away
    page = c.get(where + '/report').data.decode(); assert 'No spray model was used' in page and 'under-dosed' not in page and 'estimate from the spray model' not in page and 'the spray model was not used' in page
    assert not engine.run(engine.read_log(SAMPLE), 15.9)['flow_only']


def test_the_pilot_page_the_verdict_buttons_and_the_summary_of_records():
    import summarise_records as SR
    c = web.app.test_client(); page = c.get('/').data.decode(); assert 'id="pilot"' in page and 'What we will count' in page and 'No position' in page and 'href="#pilot"' in page and c.get('/pilot').headers['Location'].endswith('/#pilot')
    work = c.get('/job/sample').data.decode(); assert 'id="record"' in work and 'id="rec-save"' in work; js = c.get('/static/workspace.js').data.decode(); assert 'aeris_pilot_record' in js and 'fetch(' not in js.split('// ---- the pilot')[1].split('function select')[0]
    rec = lambda vs, w, wo, sample=False: dict(aeris_pilot_record=1, job=dict(sample=sample), findings=[dict(id=f'f{i}', type='flow', kind='flow fault', what=[], verdict=v) for i, v in enumerate(vs)], minutes_with_aeris=w, minutes_without_stated=wo)
    few = SR.summarise({'a': [rec(['act', 'not_real'], 4, 20), rec(['minor'], 3, None), rec(['act'], 1, 1, sample=True)]})
    assert few['jobs'] == 2 and few['findings'] == 3 and few['time_ratio_median'] == 0.2 and abs(few['real_share'] - 2 / 3) < 1e-9 and few['actionable_per_10_jobs'] == 5.0 and not few['enough_for_a_verdict'] and few['marks']['P1_time'] is None
    many = SR.summarise({f'op{k}': [rec(['act', 'minor', 'minor', 'not_real', None], 5, 20) for _ in range(6)] for k in range(5)})
    assert many['enough_for_a_verdict'] and many['marks'] == dict(P1_time=True, P2_real=True, P3_actionable=True, P4_not_real=False, P5_judged=True)


def test_request_a_pilot_is_a_form_that_sends_one_e_mail_and_keeps_nothing(monkeypatch):
    c = web.app.test_client(); assert c.get('/request').status_code == 302                         # with nowhere to send it, the button leads to the contact address
    for k, v in (('AERIS_REQUEST_TO', 'owner@example.org'), ('AERIS_SMTP_USER', 'sender@example.org'), ('AERIS_SMTP_PASSWORD', 'x')): monkeypatch.setenv(k, v)
    sent = []; monkeypatch.setattr(web, 'send_request', lambda f: sent.append(dict(f))); web.ASKED.clear()
    page = c.get('/request').data.decode(); assert 'Tell us about your operation' in page and 'main.css' in page and 'owner@example.org' not in page
    good = dict(name='Ana  Ruiz', email='ana@farm.example', company='Ruiz Aerial', region='Spain', aircraft='AT-502B', recorder='', message='40 jobs a season\nflow checks please')
    r = c.post('/request', data=good); assert r.status_code == 302 and 'sent=1' in r.headers['Location'] and len(sent) == 1 and sent[0]['name'] == 'Ana Ruiz' and 'flow checks' in sent[0]['message']
    assert 'on its way' in c.get('/request?sent=1').data.decode()
    assert c.post('/request', data=dict(good, email='not-an-address')).status_code == 400 and c.post('/request', data=dict(good, name='')).status_code == 400 and len(sent) == 1
    assert c.post('/request', data=dict(good, website='http://spam')).status_code == 302 and len(sent) == 1                              # the hidden field filled in: thanked, nothing sent
    injected = c.post('/request', data=dict(good, name='x\r\nBcc: other@example.org')); assert injected.status_code == 302 and '\n' not in sent[-1]['name'] and '\r' not in sent[-1]['name']
    c.post('/request', data=good); assert len(sent) == 3 and c.post('/request', data=good).status_code == 400 and len(sent) == 3          # a fourth within the hour from one place is refused
    def fails(f): raise OSError('no route')
    web.ASKED.clear(); monkeypatch.setattr(web, 'send_request', fails); r = c.post('/request', data=good); assert r.status_code == 400 and b'could not be sent' in r.data and b'Ana Ruiz' in r.data


def test_the_e_mail_itself_is_addressed_as_configured(monkeypatch):
    import smtplib
    for k, v in (('AERIS_REQUEST_TO', 'owner@example.org'), ('AERIS_SMTP_USER', 'sender@example.org'), ('AERIS_SMTP_PASSWORD', 'abcd efgh\u00a0ijkl mnop\n')): monkeypatch.setenv(k, v)
    seen = {}
    class Fake:
        def __init__(self, host, port, timeout=None): seen.update(host=host, port=port)
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self): seen['tls'] = True
        def login(self, u, p): seen.update(user=u, password=p)
        def send_message(self, m): seen['m'] = m
    monkeypatch.setattr(smtplib, 'SMTP', Fake)
    web.send_request(dict(name='Ana Ruiz', email='ana@farm.example', company='Ruiz Aerial', region='Spain', aircraft='AT-502B', recorder='', message='hello'))
    m = seen['m']; assert m['To'] == 'owner@example.org' and m['From'] == 'sender@example.org' and m['Reply-To'] == 'ana@farm.example' and 'Ana Ruiz' in m['Subject'] and seen['tls'] and seen['password'] == 'abcdefghijklmnop' and seen['host'] == 'smtp.gmail.com' and 'hello' in m.get_content()


def test_every_page_of_the_site_is_in_the_one_aeris_style(monkeypatch):
    for k, v in (('AERIS_REQUEST_TO', 'owner@example.org'), ('AERIS_SMTP_USER', 'sender@example.org'), ('AERIS_SMTP_PASSWORD', 'x')): monkeypatch.setenv(k, v)
    c = web.app.test_client(); wait_for(c, '/job/sample'); css = {f: c.get('/static/' + f).data.decode() for f in ('main.css', 'workspace.css')}
    for where in ('/', '/request', '/request?sent=1', '/job/sample', '/job/sample/report', '/job/sample/report?no3d=1'):
        page = c.get(where).data.decode(); sheet = page + ''.join(t for f, t in css.items() if f in page)
        assert '#ffb224' in sheet and '#0d1014' in sheet, where                                    # the amber and the graphite of the console
        for old in ('#145c3c', '#f6f7f3', '#1f7a4d', 'prefers-color-scheme', '<small>pilot</small>'): assert old not in sheet, (where, old)      # the light green pages of the first version
        assert 'M5 25L16 6l11 19' in page or 'M5 23L16 7l11 16' in page, where                      # the Aeris mark


def with_all(change):
    rows = SAMPLE.strip().split('\n'); return '\n'.join([rows[0]] + [','.join(l.split(',')[:6] + [change]) for l in rows[1:]]) + '\n'


def test_a_whole_recording_without_flow_or_without_readings_is_said_at_the_head():
    for change, kind in (('0', 'no flow'), ('', 'readings missing')):
        r = engine.run(engine.read_log(with_all(change)), 15.9); f = r['flow']
        assert r['has_flow'] and f['whole_job'] == kind and len(f['listed']) + f['more'] == 23 and {x['kind'] for x in f['listed']} == {kind} and r['released_L'] is None and all(x['footprint'] is None for x in f['listed'])
    c = web.app.test_client(); where = c.post('/run', data=dict(span='15.9', plain='1', log=(__import__('io').BytesIO(with_all('0').encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']
    assert where.endswith('/report?no3d=1'); wait_for(c, where.split('/report')[0]); page = c.get(where).data.decode(); assert 'No spray run in this file reports any flow' in page and 'cannot tell which' in page


def test_a_dead_run_is_listed_however_few_runs_there_are():
    T = engine.read_log(SAMPLE); R = T['runs']; rows = SAMPLE.strip().split('\n'); body = rows[1:]
    three = '\n'.join([rows[0]] + [(','.join(l.split(',')[:6] + ['0']) if R[1][0] <= i <= R[1][1] else l) for i, l in enumerate(body) if i <= R[2][1] + 10]) + '\n'
    r = engine.run(engine.read_log(three), 15.9); assert [(f['run'], f['kind']) for f in r['flow']['listed']] == [(2, 'no flow')] and r['flow']['could_not_learn'] and 'too few to learn' in r['flow']['cautions'][0]


def test_volume_is_not_taken_across_gaps_and_ground_set_aside_is_not_outside_the_field():
    import check_flow_only as CF
    rows = SAMPLE.strip().split('\n'); only = '\n'.join([rows[0]] + [l for l in rows[1:] if l.split(',')[4] == '1']) + '\n'; slow = lambda t: '\n'.join([t.split('\n')[0]] + [','.join([f'{float(c[0]) * 2.1:.3f}'] + c[1:3] + [f'{float(c[3]) / 2.1:.3f}'] + c[4:]) for c in (l.split(',') for l in t.strip().split('\n')[1:])]) + '\n'
    a, b = engine.run(engine.read_log(slow(SAMPLE)), 15.9), engine.run(engine.read_log(slow(only)), 15.9); assert a['flow_only'] and b['flow_only'] and abs(b['released_L'] / a['released_L'] - 1) < 0.01
    whole, part = engine.run(engine.read_log(SAMPLE), 15.9)['ledger'], engine.run(engine.read_log(CF.partly_fast()), 15.9)['ledger']
    assert whole['not_assessed'][1] == 0 and 0.05 < part['not_assessed'][1] < 0.12 and abs(part['outside'][1] - whole['outside'][1]) < 0.01


def test_the_time_mark_needs_most_jobs_to_state_both_times():
    import summarise_records as SR
    rec = lambda wo: dict(aeris_pilot_record=1, job=dict(sample=False), findings=[dict(id='f0', type='flow', kind='flow fault', what=[], verdict='act')], minutes_with_aeris=2.0, minutes_without_stated=wo)
    one = SR.summarise({f'op{k}': [rec(30.0 if (k == 0 and j == 0) else None) for j in range(6)] for k in range(5)}); most = SR.summarise({f'op{k}': [rec(30.0 if j < 4 else None) for j in range(6)] for k in range(5)})
    assert one['marks']['P1_time'] is None and '1 of 30' in one['why_P1_is_not_judged'] and one['marks']['P2_real'] is True and most['marks']['P1_time'] is True and most['why_P1_is_not_judged'] is None


def test_without_3d_a_log_can_be_uploaded_and_judged_on_the_written_report():
    c = web.app.test_client(); up = c.get('/upload').data.decode(); assert 'name="plain" value="1"' in up and 'main.css' in up and 'Without the 3D replay' in up
    assert "'/upload'" in c.get('/static/workspace.js').data.decode() and 'error=' in c.post('/run', data=dict(plain='1')).headers['Location'] and '/upload' in c.post('/run', data=dict(plain='1')).headers['Location']
    where = c.post('/run', data=dict(span='15.9', plain='1', log=(__import__('io').BytesIO(SAMPLE.encode()), 'job.csv')), content_type='multipart/form-data').headers['Location']; assert where.endswith('/report?no3d=1')
    first = c.get(where); assert first.status_code == 200 and (b'http-equiv="refresh"' in first.data or b'id="verdicts"' in first.data)                # waits without script
    wait_for(c, where.split('/report')[0]); page = c.get(where).data.decode(); assert 'id="verdicts"' in page and page.count('class="vrow"') == 2 and 'aeris_pilot_record' in page and 'Review your own log' in page
    rec = web.record_base(web.JOBS['sample']['result'], True); assert rec['job']['sample'] and rec['job']['spray_runs'] == 23 and [f['id'] for f in rec['findings']] == ['f0', 'g0'] and all(f['verdict'] is None for f in rec['findings'])


def test_a_model_estimate_is_never_labelled_as_coming_from_the_recorder_and_the_sideways_error_is_stated_one_way():
    c = web.app.test_client(); wait_for(c, '/job/sample'); js = c.get('/static/workspace.js').data.decode(); assert 'ESTIMATE · FROM THE SPRAY MODEL' in js and js.index('FROM THE RECORDER · ${clock(e.t)}') < js.index('${cost}`')
    rep = c.get('/job/sample/report').data.decode(); assert 'an estimate from the spray model, not from the recorder' in rep
    for where in ('/', '/job/sample', '/job/sample/report'):
        page = c.get(where).data.decode(); assert '4 to 18 m' in page and 'up to 15 m to one side of the truth' not in page, where


def test_the_hosts_own_address_is_sent_to_the_sites_one_address(monkeypatch):
    c = web.app.test_client(); old = dict(base_url='https://aeris-pilot.onrender.com'); assert c.get('/', **old).status_code == 200                     # with no address set, nothing is redirected
    monkeypatch.setenv('AERIS_CANONICAL_HOST', 'aeris.saysen.org')
    r = c.get('/job/sample/report?no3d=1', **old); assert r.status_code == 301 and r.headers['Location'] == 'https://aeris.saysen.org/job/sample/report?no3d=1'
    assert c.get('/', **old).headers['Location'] == 'https://aeris.saysen.org/' and c.get('/healthz', **old).data == b'ok'                                 # the health check is answered where it is asked
    assert c.get('/', base_url='https://aeris.saysen.org').status_code == 200 and c.get('/', base_url='http://localhost:8000').status_code == 200
    assert c.post('/run', data={}, **old).status_code == 302 and 'saysen' not in c.post('/run', data={}, **old).headers['Location']                        # a form already on its way is not turned round


def test_the_spray_in_the_replay_is_the_spray_models_own_and_nothing_is_drawn_at_random():
    """chapter 43: the drops behind the aircraft are paths out of one run of the spray model; a recorder-only review has none"""
    import base64, check_flow_only as CF
    r = engine.run(engine.read_log(SAMPLE), 15.9); P = r['replay']['plume']; n, nt = P['drops'], len(P['times'])
    assert n == engine.PLUME_DROPS and P['ways'] == [0, 0] and not P['drawn_for']['wind_direction_known'] and abs(P['runs'][0]['angle_deg'] - 90) < 1e-6 and abs(P['drawn_for']['wind_m_s'] - 3.25) < 1e-9
    q = np.frombuffer(base64.b64decode(P['runs'][0]['paths']), '<i2').reshape(n, nt, 3); up = q[:, :, 2] > -32768
    assert up[:, 0].all() and 0.02 < up[:, -1].mean() < 0.3 and (np.diff(up.astype(int), axis=1) <= 0).all()                     # every drop starts in the air; once down it stays down; a few fine ones are still up at the end
    assert 3.0 < q[:, 0, 2].mean() / 100 < 4.0 and np.median(q[up[:, 40], 40, 1]) > np.median(q[:, 5, 1]) > 0                   # they start just under the boom at 4 m and are carried downwind
    x = P['runs'][0]['inputs']; a, b = engine.plume_paths(x)[0], engine.plume_paths(x)[0]; assert np.array_equal(a, b, equal_nan=True)   # the same review draws the same drops
    assert 'plume' not in engine.run(engine.read_log(CF.slowed()), 15.9)['replay']
    js = (HERE / 'static' / 'workspace.js').read_text(); assert 'Math.random' not in js and 'window.aerisPlume' in js and 'surroundings invented' in js
    known = engine.run(engine.read_log(SAMPLE), 15.9, known={'wind_speed_m_s': (5.0, 5.0)})['replay']['plume']; assert abs(known['drawn_for']['wind_m_s'] - 5.0) < 1e-9


def test_the_workspace_runs_in_a_real_browser_without_a_script_error():
    """the page's script is not otherwise run by these tests; skipped where there is no node with playwright"""
    import shutil, subprocess, tempfile, threading
    from werkzeug.serving import make_server
    node = shutil.which('node'); root = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip() if shutil.which('npm') else ''
    if not node or not os.path.isdir(os.path.join(root, 'playwright')): pytest.skip('no node with playwright')
    wait_for(web.app.test_client(), '/job/sample'); srv = make_server('127.0.0.1', 0, web.app, threaded=True); threading.Thread(target=srv.serve_forever, daemon=True).start()
    js = """const { chromium } = require('playwright'); (async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage(); const e = []; p.on('pageerror', (x) => e.push(String(x)));
      await p.goto(process.argv[2]); let ready = true; try { await p.waitForSelector('.app.ready', { timeout: 60000 }); } catch (x) { ready = false; } await p.waitForTimeout(1500);
      const shot = async (on) => { await p.evaluate((on) => new Promise((ok) => { const V = window.aerisView; V.free(); V.seek(V.total); V.map(on); V.camera.position.set(-260, 300, 240); V.controls.target.set(718, 0, -481); let n = 30; const f = () => (--n <= 0 ? ok() : requestAnimationFrame(f)); requestAnimationFrame(f); }), on); return (await p.screenshot()).toString('base64'); };
      const A = await shot(true), C = await shot(false);                                   // from far off and high up, the dose map must still be in the picture (chapter 45)
      const far = await p.evaluate(async ([a, c]) => { const load = (s) => new Promise((ok) => { const im = new Image(); im.onload = () => { const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height; const g = cv.getContext('2d'); g.drawImage(im, 0, 0); ok(g.getImageData(0, 0, im.width, im.height).data); }; im.src = 'data:image/png;base64,' + s; });
        const x = await load(a), y = await load(c); let n = 0; for (let k = 0; k < x.length; k += 4) if (Math.abs(x[k] - y[k]) + Math.abs(x[k + 1] - y[k + 1]) + Math.abs(x[k + 2] - y[k + 2]) > 24) n++; return n / (x.length / 4); }, [A, C]);
      console.log(JSON.stringify({ e, ready, plume: await p.evaluate(() => !!window.aerisPlume && !!window.aerisView && window.aerisView.camera.isCamera), far })); await b.close(); })();"""
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(js)
    try: got = __import__('json').loads(subprocess.run([node, f.name, f'http://127.0.0.1:{srv.server_port}/job/sample'], capture_output=True, text=True, timeout=150, env=dict(os.environ, NODE_PATH=root)).stdout)
    finally: os.unlink(f.name); srv.shutdown()
    far = got.pop('far'); assert got == dict(e=[], ready=True, plume=True), got; assert far > 0.005, far


def test_the_scanned_world_is_stored_with_the_site_listed_and_free_and_the_map_is_opaque():
    """chapter 46: nothing the replay's world is made of is fetched from elsewhere; every file is listed with its source and is CC0; the dose map is drawn opaque"""
    import json
    world = HERE / 'static' / 'world'; meta = json.loads((world / 'world.json').read_text()); listed = (world / 'ASSETS.md').read_text(); files = [p.name for p in world.iterdir() if p.suffix in ('.jpg', '.webp', '.hdr')]
    assert len(files) >= 20 and all(f in listed for f in files) and all(l.rstrip().endswith('| CC0 |') for l in listed.split('\n') if l.startswith('| ['))
    assert all((world / f'{k}_{m}.jpg').exists() for k, v in meta['materials'].items() for m in v['maps']) and all((world / f'card_{k}.webp').exists() for k in meta['cards'])
    assert sum(p.stat().st_size for p in world.iterdir()) < 25e6
    js = (HERE / 'static' / 'workspace.js').read_text(); assert 'gl_FragColor = vec4(c.rgb, 1.0);' in js and 'http://' not in js and 'https://' not in js and "new URL('./world/', import.meta.url)" in js
    c = web.app.test_client(); assert c.get('/static/world/world.json').status_code == 200 and 'RGBELoader' in c.get('/job/sample').data.decode()
