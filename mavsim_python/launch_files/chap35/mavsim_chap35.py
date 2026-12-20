"""
mavsim_python
    - Chapter 35: the job report for aircraft with a boom of hydraulic
      nozzles, in any wind direction

    A recorded spray job replayed, with the deposit map of
    water_release/job_report_h.py appearing as each lane is flown. The map
    comes from the fast copy of the spray model made in this chapter
    (water_release/boom_family.py): booms of hydraulic nozzles, aircraft
    from 1.4 to 7.5 t, any wind direction. Nothing about the wind is in
    the logs, so its direction is drawn all round the compass with
    everything else that was not recorded, and every run gets the pattern
    for its own heading.

    JOB chooses the flight: 'at502b' (flow recorded), 'at402b' or 'at802'
    (spray flag only: amounts are relative).
    MAP chooses what is drawn: 'median', 'range', 'p_under' or 'p_over',
    as in chapter 34.

    The terminal prints where the product went, what is not supported, and
    each discrepancy when the replay reaches it. See
    water_release/chap35_report.md.
"""
import os, sys, runpy
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time, json
import numpy as np
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import job_report as JR, job_report_h as JH, boom_family as BF, flow_model as FM

JOB = 'at502b'            # 'at502b', 'at402b', 'at802'
MAP = 'median'            # 'median', 'range', 'p_under', 'p_over'
START_AT_S = 0.0          # recorded seconds
REPLAY_SPEED = 6.0        # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True
WR = Path(__file__).resolve().parents[2] / 'water_release'
SPAN_AND_CELL = dict(at502b=(15.9, 3.0), at402b=(15.5, 3.0), at802=(18.1, 8.0))
C34 = runpy.run_path(os.fspath(Path(__file__).resolve().parents[1] / 'chap34' / 'mavsim_chap34.py'), run_name='chap34')     # the drawing helpers of chapter 34


def job(name):
    """the pipeline on one replay track, and the flow table's prediction for every row (None without a flow channel)"""
    fam = BF.load(WR / 'chap35_surrogate.json'); prior = json.load(open(WR / 'chap28b_results.json'))['refit_on_2018']['parameters']; shift = json.load(open(WR / 'chap34R_results.json'))['cards']['chosen_on_all_eight']['shift_half_m']
    T = load_track(name); on = T['on'] == 1; span, cell = SPAN_AND_CELL[name]
    sh = JH.sheet(fam, wing_span_m=(span, 'recorded'), speed_over_the_ground_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    res = JH.run_job(T, fam, sh, prior, shift_half=shift, cell=cell); table = None
    if res['flow']:
        lg = JR.flow_log(T); predict, _ = JR.flow_table(lg, prior); table = np.zeros(len(T['t']))
        for w in FM.windows(lg): table[w['rows']] = predict(lg, w)
    return T, res, table


def events(res):
    """every discrepancy with the recorded time at which the replay reaches it"""
    J = res['job']; T = J.T; ev = [(m['t_start'], f"flow, window {m['window']}: " + '; '.join(m['flags'])) for m in res['flow']['listed']] if res['flow'] else []; by_k = {r['k'] + 1: r for r in J.runs}
    for name, st in (('under-dosed', res['under_stretches']), ('over-dosed', res['over_stretches'])):
        for s in st: ev.append((float(np.max(T['t'][by_k[s['run']]['rows']])), f"ground, run {s['run']}, {s['from_m']:.0f} to {s['to_m']:.0f} m along it: {name} whatever the conditions ({s['area_m2']:.0f} m2)"))
    return sorted(ev)


if __name__ == '__main__':
    print('building the map (40 draws of the unrecorded conditions) ...'); T, res, table = job(JOB); rel = res['ledger'][0]['released']; q = lambda k: 100 * np.median([l[k] for l in res['ledger']]) / rel
    print(f"of the product released: {q('product_on_the_treated_area'):.0f} % on the {res['area_ha']:.1f} ha treated, {q('within_250_m_outside_it'):.0f} % within 250 m outside it, {q('not_landed_within_600_m'):.0f} % not landed within 600 m (medians over the draws)")
    for c in res['cut']: print(f"NOT SUPPORTED: {c['input']} {c['asked'][0]:.1f} to {c['asked'][1]:.1f}; the fast model covers {c['supported'][0]:g} to {c['supported'][1]:g}")
    app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, JOB, flow_window_s=30.0, pred=table, pred_label='table learned from the first three windows')
    rgba = C34['colours'](res, MAP); when = C34['laid_at'](res); item = C34['add_map'](viewer.view, res, rgba); ev = events(res)
    t = max(START_AT_S, T['t'][T['runs'][0][0]] - 5.0); t_end = T['t'][-1]; ev = [e for e in ev if e[0] >= t]
    viewer.window.show(); t_wall = time.time()
    while t <= t_end and viewer.window.isVisible():
        viewer.update(t, follow=FOLLOW_AIRCRAFT, chase_distance=260.0); viewer.lanes.setVisible(False); C34['show_until'](item, rgba, when, t)
        while ev and ev[0][0] <= t: print('%6.0f s  %s' % ev.pop(0))
        app.processEvents()
        now = time.time(); t += REPLAY_SPEED * (now - t_wall); t_wall = now
        time.sleep(0.02)
    if viewer.window.isVisible():
        pg.exec()
