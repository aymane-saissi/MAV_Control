"""
mavsim_python
    - Chapter 38: a benchmark of the flow check

    The 2024 Air Tractor 502B replayed from its recorder with one fault
    put into one spray run, to see whether the per-run flow check of
    chapter 37 lists it. Each run is painted by the check's verdict:
      blue learned from, pale nothing to say, amber flow fault,
      red no flow, violet readings missing.
    The plots on the right show the flow with the fault in it.

    FAMILY and SIZE choose the fault (water_release/flow_benchmark.py):
      'low_throughout_pct'            2 to 25      found from about 7.5
      'high_throughout_pct'           2 to 20      found from about 10
      'opens_late_s'                  0.1 to 2     found from about 1
      'shuts_early_s', 'shuts_late_s' 0.1 to 2     found from about 1 to 2
      'dip_to_half_for_s'             0.5 to 4     found from about 1
      'dip_to_zero_for_s'             0.5 to 2     found
      'ramp_down_to_pct_at_the_end'   85, 70, 50   found
      'swings_pct_with_a_2s_period'   10 to 40     NOT found: the rule has
                                                   no measure of unsteadiness
      'readings_blank_share_pct', 'readings_blank_for_s', 'no_flow'   found
    RUN is the spray run it goes into. RUN = 1 puts it into a run the
    usual flow is learned from: the fault is then not listed, and with
    'low_throughout_pct', 10 most of the job is listed instead.

    The terminal prints what the check lists. The replay starts 20 s
    before the run. See water_release/chap38_report.md.
"""
import os, sys, runpy
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import flow_check as FC, flow_benchmark as FB

FAMILY = 'swings_pct_with_a_2s_period'      # see above
SIZE = 40
RUN = 32
REPLAY_SPEED = 3.0        # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True
C37 = runpy.run_path(os.fspath(Path(__file__).resolve().parents[1] / 'chap37' / 'mavsim_chap37.py'), run_name='chap37')     # the painting and printing of chapter 37


def planted(family, size, run):
    """the recorded track with the fault in it, and the check of it"""
    T = FB.plant(load_track('at502b'), run, family, size)
    if T is None: raise SystemExit(f'run {run} is too short for this fault')
    return T, FC.check(T)


if __name__ == '__main__':
    T, c = planted(FAMILY, SIZE, RUN); C37['say'](c); e = next(x for x in c['runs'] if x['run'] == RUN)
    print(f"\nthe fault ({FAMILY} = {SIZE}) is in run {RUN}: " + ('LISTED: ' + '; '.join(e['what']) if e['what'] else 'NOT LISTED' + (' (a run the usual flow is learned from)' if e['learned'] else '')))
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
