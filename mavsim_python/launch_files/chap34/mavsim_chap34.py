"""
mavsim_python
    - Chapter 34: from a flight log to a deposit map with its uncertainty
      and a list of discrepancies

    The 2024 Air Tractor 502B replayed from its recorder. Under the
    aircraft, in place of the lanes of chapter 28, the deposit map of
    water_release/job_report.py appears as each lane is flown: the spray
    model's pattern (through the surrogate of chapter 33) laid along the
    recorded track with the recorded flow, for 40 draws of everything the
    log does not record (wind, height, load, drop size, atomizers).

    MAP chooses what is drawn:
      'median'   deposit over the amount asked for, the middle draw
                 (red too little, yellow as asked, green too much)
      'range'    how far apart the 5 % and 95 % draws are (dark = the
                 unrecorded conditions hardly matter there)
      'p_under'  probability of less than 70 % of the amount asked for
      'p_over'   probability of more than 130 %

    The terminal prints each discrepancy when the replay reaches it: a
    spray window whose flow departs from a table learned on the first
    three, and each stretch under- or over-dosed whatever the conditions.
    The whole list is water_release/chap34_report_at502b.md.

    Right: flow asked for, reported and the learned table; ground speed;
    height. See water_release/chap34_report.md.
"""
import os, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time, json
import numpy as np
import pyqtgraph as pg
import pyqtgraph.opengl as gl
from matplotlib import cm
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import job_report as JR, surrogate as SG, flow_model as FM

MAP = 'median'            # 'median', 'range', 'p_under', 'p_over'
START_AT_S = 0.0          # recorded seconds; 2700 starts just before the flow fault of window 30
REPLAY_SPEED = 6.0        # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True
WR = Path(__file__).resolve().parents[2] / 'water_release'


def job():
    """the whole pipeline on the AT-502B track: the result of JR.run_job, and the table's flow for every row"""
    D = json.load(open(WR / 'chap33_surrogate.json')); prior = json.load(open(WR / 'chap28b_results.json'))['refit_on_2018']['parameters']
    T = load_track('at502b'); on = T['on'] == 1
    sh = JR.sheet(D['bounds'], wing_span_m=(15.9, 'recorded'), airspeed_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    res = JR.run_job(T, SG.Surrogate.from_json(D['volume']), D['bounds'], sh, prior)
    lg = JR.flow_log(T); predict, _ = JR.flow_table(lg, prior); table = np.zeros(len(T['t']))
    for w in FM.windows(lg): table[w['rows']] = predict(lg, w)
    return T, res, table


def colours(res, which):
    """the chosen map as colours (cells along x cells across x 4), clear outside the treated area"""
    S = res['summary']
    v, cmap, lo, hi = dict(median=(S['median'], cm.RdYlGn, 0.4, 1.6), range=(S['p95'] - S['p05'], cm.magma, 0.0, 1.2), p_under=(S['p_under'], cm.Reds, 0.0, 1.0), p_over=(S['p_over'], cm.Blues, 0.0, 1.0))[which]
    rgba = cmap(np.clip((np.nan_to_num(v) - lo) / (hi - lo), 0, 1)); rgba[..., 3] = np.where(res['job'].treated, 0.9, 0.0)
    return (255 * rgba).astype(np.ubyte).transpose(1, 0, 2).copy()


def laid_at(res):
    """for each cell, the recorded time at which its lane was flown past it (inf where never)"""
    J = res['job']; T = J.T; out = np.full((J.nw, J.nu), np.inf)
    for j, r in enumerate(J.runs):
        mine = J.lane_of[r['iw'], r['iu']] == j
        out[r['iw'][mine], r['iu'][mine]] = np.interp(r['along'][mine], r['s'] - r['s'][0], T['t'][r['rows']])
    return out.T


def add_map(view, res, rgba, z=0.4):
    J = res['job']; item = gl.GLImageItem(rgba.copy(), glOptions='translucent'); o = J.u0 * J.e + J.w0 * J.n
    tr = pg.Transform3D(); tr.translate(float(o[0]), float(o[1]), z); tr.rotate(float(np.degrees(np.arctan2(J.e[1], J.e[0]))), 0, 0, 1); tr.scale(J.cell, J.cell, 1.0); item.setTransform(tr); view.addItem(item)
    return item


def show_until(item, rgba, when, t):
    a = rgba.copy(); a[..., 3] = np.where(when <= t, a[..., 3], 0); item.setData(a)


def events(res):
    """every discrepancy with the recorded time at which the replay reaches it"""
    J = res['job']; T = J.T; ev = [(m['t_start'], f"flow, window {m['window']}: " + '; '.join(m['flags'])) for m in res['flow']['listed']]
    by_k = {r['k'] + 1: r for r in J.runs}
    for name, st in (('under-dosed', res['under_stretches']), ('over-dosed', res['over_stretches'])):
        for s in st:
            r = by_k[s['run']]; ev.append((float(np.max(T['t'][r['rows']])), f"ground, run {s['run']}, {s['from_m']:.0f} to {s['to_m']:.0f} m along it: {name} whatever the conditions ({s['area_m2']:.0f} m2)"))
    return sorted(ev)


if __name__ == '__main__':
    print('building the map (40 draws of the unrecorded conditions) ...'); T, res, table = job()
    print(f"treated {res['area_ha']:.1f} ha; below 70 % of the amount asked for on {100 * res['share_under'][1]:.0f} % of it (90 % range {100 * res['share_under'][0]:.0f} to {100 * res['share_under'][2]:.0f} %); "
          f"{sum(v[2] == 'assumed' for v in res['sheet'].values())} of 12 inputs assumed, not recorded")
    app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, 'at502b', flow_window_s=30.0, pred=table, pred_label='table learned from the first three windows')
    rgba = colours(res, MAP); when = laid_at(res); item = add_map(viewer.view, res, rgba); ev = events(res)
    t = max(START_AT_S, T['t'][T['runs'][0][0]] - 5.0); t_end = T['t'][-1]; ev = [e for e in ev if e[0] >= t]
    viewer.window.show(); t_wall = time.time()
    while t <= t_end and viewer.window.isVisible():
        viewer.update(t, follow=FOLLOW_AIRCRAFT, chase_distance=260.0); viewer.lanes.setVisible(False); show_until(item, rgba, when, t)
        while ev and ev[0][0] <= t: print('%6.0f s  %s' % ev.pop(0))
        app.processEvents()
        now = time.time(); t += REPLAY_SPEED * (now - t_wall); t_wall = now
        time.sleep(0.02)
    if viewer.window.isVisible():
        pg.exec()
