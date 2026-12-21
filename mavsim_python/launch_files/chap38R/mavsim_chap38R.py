"""
mavsim_python
    - Chapter 38-R: the flow check repaired against the benchmark

    The 2024 Air Tractor 502B replayed with one fault put into one spray
    run, as in chapter 38, checked by the rule of chapter 37 or by the
    repaired rule (water_release/flow_check_r.py). Each run is painted
    by the verdict: pale nothing to say, amber flow fault, red no flow,
    violet readings missing (blue, old rule only: learned from).

    RULE     'repaired' or 'chapter 37'
    FAMILY, SIZE, RUN   the fault, as in launch_files/chap38
    As delivered: flow swinging by 40 % in run 32. The old rule says
    nothing; the repaired rule lists it as unsteady. Try RUN = 1 with
    'low_throughout_pct', 10: the old rule lists 54 good runs and not
    run 1; the repaired rule lists run 1 alone.

    The terminal prints what the check lists. The replay starts 20 s
    before the run. See water_release/chap38R_report.md.
"""
import os, sys, runpy
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import flow_check as FC, flow_check_r as FR, flow_benchmark as FB

RULE = 'repaired'         # or 'chapter 37'
FAMILY = 'swings_pct_with_a_2s_period'
SIZE = 40
RUN = 32
REPLAY_SPEED = 3.0        # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True
C37 = runpy.run_path(os.fspath(Path(__file__).resolve().parents[1] / 'chap37' / 'mavsim_chap37.py'), run_name='chap37')     # the painting and printing of chapter 37


def planted(family, size, run, rule='repaired'):
    """the recorded track with the fault in it, and the check of it by the rule named"""
    T = FB.plant(load_track('at502b'), run, family, size)
    if T is None: raise SystemExit(f'run {run} is too short for this fault')
    return T, (FR.check(T) if rule == 'repaired' else FC.check(T))


if __name__ == '__main__':
    T, c = planted(FAMILY, SIZE, RUN, RULE); print(f'rule: {RULE}'); C37['say'](c); e = next(x for x in c['runs'] if x['run'] == RUN)
    print(f"\nthe fault ({FAMILY} = {SIZE}) is in run {RUN}: " + ('LISTED: ' + '; '.join(e['what']) if e['what'] else 'NOT LISTED'))
    app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, 'at502b', flow_window_s=30.0, pred=T['required'], pred_label='flow asked for'); viewer.T['applied'] = T['applied']; C37['paint'](viewer, c)
    t = max(T['t'][T['runs'][RUN - 1][0]] - 20.0, T['t'][0]); t_end = T['t'][-1]
    viewer.window.show(); t_wall = time.time()
    while t <= t_end and viewer.window.isVisible():
        viewer.update(t, follow=FOLLOW_AIRCRAFT, chase_distance=260.0)
        app.processEvents()
        now = time.time(); t += REPLAY_SPEED * (now - t_wall); t_wall = now
        time.sleep(0.02)
    if viewer.window.isVisible():
        pg.exec()
