"""
mavsim_python
    - Chapter 34-R: the job report of chapter 34, corrected

    The 2024 Air Tractor 502B replayed from its recorder, with the deposit
    map of water_release/job_report_r.py appearing as each lane is flown.
    What changed from chapter 34: the map is the dose of product (released
    times the share the spray model says lands); head counts are whole
    numbers; a sideways shift of the pattern of up to 15 m, the size found
    necessary on field cards, is drawn with everything else; and the two
    runs flown across the lanes, with the ground they feed, are grey: not
    assessed.

    MAP chooses what is drawn: 'median', 'range', 'p_under' or 'p_over',
    as in chapter 34.

    The terminal prints where the released liquid went, and each
    discrepancy when the replay reaches it. The whole list is
    water_release/chap34R_report_at502b.md.

    See water_release/chap34R_report.md.
"""
import os, sys, runpy
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time, json
import numpy as np
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import job_report as JR, job_report_r as JRR, surrogate as SG, flow_model as FM

MAP = 'median'            # 'median', 'range', 'p_under', 'p_over'
START_AT_S = 0.0          # recorded seconds; 2700 starts just before the flow fault of window 30
REPLAY_SPEED = 6.0        # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True
WR = Path(__file__).resolve().parents[2] / 'water_release'
C34 = runpy.run_path(os.fspath(Path(__file__).resolve().parents[1] / 'chap34' / 'mavsim_chap34.py'), run_name='chap34')     # the drawing helpers of chapter 34


def job():
    """the corrected pipeline on the AT-502B track, and the table's flow for every row"""
    D = json.load(open(WR / 'chap33_surrogate.json')); prior = json.load(open(WR / 'chap28b_results.json'))['refit_on_2018']['parameters']; shift = json.load(open(WR / 'chap34R_results.json'))['cards']['chosen_on_all_eight']['shift_half_m']
    T = load_track('at502b'); on = T['on'] == 1
    sh = JR.sheet(D['bounds'], wing_span_m=(15.9, 'recorded'), airspeed_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    res = JRR.run_job(T, SG.Surrogate.from_json(D['volume']), JRR.Shares.from_json(json.load(open(WR / 'chap34R_shares.json'))), D['bounds'], sh, prior, shift_half=shift)
    lg = JR.flow_log(T); predict, _ = JR.flow_table(lg, prior); table = np.zeros(len(T['t']))
    for w in FM.windows(lg): table[w['rows']] = predict(lg, w)
    return T, res, table


def colours(res, which):
    """chapter 34's colours, with the not-assessed ground in grey"""
    rgba = C34['colours'](res, which); na = res['not_assessed'].T
    rgba[na] = (150, 150, 150, 230)
    return rgba


if __name__ == '__main__':
    print('building the map (40 draws of the unrecorded conditions) ...'); T, res, table = job(); q = lambda k: np.median([l[k] for l in res['ledger']])
    print(f"released {res['ledger'][0]['released_L']:.0f} L: {q('product_on_assessed_area'):.0f} L of product on the {res['area_assessed_ha']:.1f} ha assessed, {q('on_not_assessed_area'):.0f} L on the {res['area_not_assessed_ha']:.1f} ha not assessed, "
          f"{q('outside_the_treated_area'):.0f} L outside the treated area, {q('not_landed'):.0f} L not landed (medians over the draws)")
    app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, 'at502b', flow_window_s=30.0, pred=table, pred_label='table learned from the first three windows')
    rgba = colours(res, MAP); when = C34['laid_at'](res); item = C34['add_map'](viewer.view, res, rgba); ev = C34['events'](res)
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
