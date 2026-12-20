"""
mavsim_python
    - Chapter 36: how far a whole-field map can be relied on

    The 2024 Air Tractor 502B replayed from its recorder. On the ground,
    each cell of the deposit map (chapter 35's fast model) is coloured by
    what can be said of it over 40 draws of everything not known:
      red    below 70 % of the dose asked for in at least 90 % of draws
      pale   between 70 and 130 % in at least 90 % of draws
      blue   above 130 % in at least 90 % of draws
      grey   not settled: the draws disagree

    RECORDED sets how much is taken as known:
      0  nothing but track and flow (what the log really holds)
      1  wind speed within 1 m/s and direction within 20 degrees
      2  also the nozzle setup
      3  also height, weight, humidity and temperature
    For 1 to 3 the log has no such record, so a truth is made up
    (MADE_UP_WIND: speed in m/s and angle to the lanes in degrees) and
    the ranges are centred on it. The picture then shows how much such a
    record would settle, not what happened on this flight.

    SIDEWAYS_ALLOWANCE_M is the sideways error of the spray model allowed
    for: 15 m either way (found on field cards, chapter 34-R) or 0 to see
    what the map would be worth without it.

    The terminal prints the settled share. The companion
    mavsim_chap36_shift.py shows the card lines the 15 m comes from.
    See water_release/chap36_report.md.
"""
import os, sys, runpy
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2])); sys.path.insert(0, os.fspath(Path(__file__).parents[2] / 'tools'))
import time
import numpy as np
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import job_report as JR, job_report_h as JH, boom_family as BF
import test_field_reliability as FR

RECORDED = 0                    # 0, 1, 2 or 3
MADE_UP_WIND = (3.0, 45.0)      # m/s, degrees from the lanes; used when RECORDED is 1 to 3
SIDEWAYS_ALLOWANCE_M = 15.0     # 15 or 0
START_AT_S = 1800.0             # recorded seconds
REPLAY_SPEED = 6.0              # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True
C34 = runpy.run_path(os.fspath(Path(__file__).resolve().parents[1] / 'chap34' / 'mavsim_chap34.py'), run_name='chap34')     # the drawing helpers of chapter 34
COLOURS = np.array([(215, 48, 39, 235), (247, 247, 200, 225), (69, 117, 180, 235), (150, 150, 150, 215)], np.ubyte)


def job(level, wind, shift):
    """the map at one level of record; returns the track, the result and each cell's class (0 under, 1 as asked, 2 over, 3 not settled)"""
    fam = BF.load(FR.WR / 'chap35_surrogate.json'); T = load_track('at502b'); J0 = JR.Job(T, reach=10.0); axis = float(np.degrees(np.arctan2(J0.e[1], J0.e[0])))
    res = JH.run_job(T, fam, FR.sheet(fam, T, axis, ('made up', wind[0], wind[1]), level), shift_half=shift); _, settled, cls = FR.classes(res)
    return T, res, cls, float(settled.sum() / res['assessed'].sum())


def colours(res, cls):
    rgba = COLOURS[cls]; rgba = rgba.copy(); rgba[~res['assessed']] = 0
    return rgba.transpose(1, 0, 2).copy()


if __name__ == '__main__':
    print('building the map (40 draws) ...'); T, res, cls, share = job(RECORDED, MADE_UP_WIND, SIDEWAYS_ALLOWANCE_M)
    print(f"recorded: {FR.LEVELS[RECORDED]}; sideways allowance {SIDEWAYS_ALLOWANCE_M:g} m: settled on {100 * share:.0f} % of the treated area; "
          f"below 70 % of the dose on {100 * res['share_under'][1]:.0f} % ({100 * res['share_under'][0]:.0f} to {100 * res['share_under'][2]:.0f} %)")
    app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, 'at502b', flow_window_s=30.0)
    rgba = colours(res, cls); when = C34['laid_at'](res); item = C34['add_map'](viewer.view, res, rgba)
    t = max(START_AT_S, T['t'][T['runs'][0][0]] - 5.0); t_end = T['t'][-1]
    viewer.window.show(); t_wall = time.time()
    while t <= t_end and viewer.window.isVisible():
        viewer.update(t, follow=FOLLOW_AIRCRAFT, chase_distance=260.0); viewer.lanes.setVisible(False); C34['show_until'](item, rgba, when, t)
        app.processEvents()
        now = time.time(); t += REPLAY_SPEED * (now - t_wall); t_wall = now
        time.sleep(0.02)
    if viewer.window.isVisible():
        pg.exec()
