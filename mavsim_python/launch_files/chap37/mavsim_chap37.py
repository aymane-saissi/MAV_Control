"""
mavsim_python
    - Chapter 37: the flow check, made for every spray run

    The 2024 Air Tractor 502B replayed from its recorder. Each spray run
    is painted on the ground by what the check says of it:
      blue     one of the three runs the usual flow is learned from
      pale     nothing to say
      amber    flow fault (volume, start-up, shut-off or a steady stretch)
      red      spray switch on, no flow reported
      violet   flow readings missing
    The check is water_release/flow_check.py. Until this chapter the
    check worked on "windows" of several runs and dropped any window
    that was mostly zero flow, so a fault carried the wrong number and a
    run with no flow at all was never listed.

    PLANT puts a fault into run PLANT_RUN before the check, to see it
    found: None, or one of 'low_10pct', 'opens_1s_late', 'shuts_1s_late',
    'half_flow_3s', 'no_flow', 'readings_missing'.
    AS_PLANNED = True uses the shut-off rule as the plan had it, which
    lists 30 runs of this job (mark K4, not met); False uses the rule
    repaired after that result, which lists four.

    The terminal prints every run listed. START_AT_S = 2700 begins just
    before run 42 (the fault); 3520 before runs 43 to 45 (no flow), which
    runs 46 to 48 then fly again.
    See water_release/chap37_report.md.
"""
import os, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time
import numpy as np
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import flow_check as FC

PLANT = None              # see above
PLANT_RUN = 30
AS_PLANNED = False
START_AT_S = 2700.0       # recorded seconds
REPLAY_SPEED = 6.0        # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True
COLOURS = {'learned': (0.35, 0.62, 1.0), None: (0.93, 0.96, 0.86), 'flow fault': (1.0, 0.70, 0.14), 'no flow': (0.90, 0.16, 0.12), 'readings missing': (0.66, 0.42, 0.92)}


def checked(plant=None, plant_run=30, as_planned=False):
    """the track (with a fault planted if asked) and the check of it"""
    T = load_track('at502b')
    if plant: T = FC.inject(T, plant_run, plant)
    return T, FC.check(T, as_planned=as_planned)


def paint(viewer, c):
    """recolour the lanes the viewer lays: one colour per run, by the check's verdict"""
    T = viewer.T; run_of = np.zeros(len(T['t']), int)
    for k, (a, b) in enumerate(T['runs']): run_of[a:b + 1] = k + 1
    col = np.array([COLOURS['learned' if e['learned'] else e['kind']] for e in c['runs']]); quad = col[run_of[viewer.q_row] - 1]
    viewer.q_col = np.column_stack((np.repeat(quad, 2, axis=0), np.full(2 * len(quad), 0.85))); viewer.q_vcol = np.repeat(viewer.q_col[:, None, :], 3, axis=1)


def say(c):
    print(f"usual flow learned from runs {', '.join(map(str, c['learned_from']))}; {c['checked']} runs checked; {len(c['listed'])} listed")
    for e in c['listed']:
        again = '' if e.get('flown_again') is None else ('; flown again by run ' + ', '.join(map(str, e['flown_again_by'])) if e['flown_again'] else '; not flown again')
        print(f"  run {e['run']:2d} at {e['t_start']:5.0f} s: {e['kind']}: {'; '.join(e['what'])}{again}")


if __name__ == '__main__':
    T, c = checked(PLANT, PLANT_RUN, AS_PLANNED); say(c)
    app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, 'at502b', flow_window_s=30.0); paint(viewer, c)
    t = max(START_AT_S, T['t'][T['runs'][0][0]] - 5.0); t_end = T['t'][-1]
    viewer.window.show(); t_wall = time.time()
    while t <= t_end and viewer.window.isVisible():
        viewer.update(t, follow=FOLLOW_AIRCRAFT, chase_distance=260.0)
        app.processEvents()
        now = time.time(); t += REPLAY_SPEED * (now - t_wall); t_wall = now
        time.sleep(0.02)
    if viewer.window.isVisible():
        pg.exec()
