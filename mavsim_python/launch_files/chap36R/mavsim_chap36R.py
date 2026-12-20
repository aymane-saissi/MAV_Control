"""
mavsim_python
    - Chapter 36-R: the whole-field map of chapter 36, with draws pooled

    The 2024 Air Tractor 502B replayed from its recorder. Each cell of the
    map is red, pale or blue where at least 90 % of the draws agree on
    its class, grey where they do not, as in chapter 36. The difference:
    the map is pooled from BATCHES batches of 40 draws. Chapter 36 used
    one batch, and its settled share moved from 3 to 17 % with the random
    seed; pooled, it falls to about 2 to 3 % with nothing recorded.

    CASE chooses the level of record and the made-up wind, as named in
    tools/test_field_reliability_r.py:
      'nothing'                      what the log really holds
      'truth1_level2'                wind (3 m/s at 45 degrees, made up) and nozzle setup
      'truth1_level3'                also height, weight and weather
      'truth1_level3_no_allowance'   the same, if the model had no sideways error
    Batches already computed are read from water_release/chap36R_batches
    (or $CHAP36R_CACHE); each missing one takes about half a minute.

    The terminal prints the settled share as each batch is added.
    See water_release/chap36R_report.md.
"""
import os, sys, runpy
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2])); sys.path.insert(0, os.fspath(Path(__file__).parents[2] / 'tools'))
import time
import numpy as np
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import job_report as JR, job_report_h as JH
import test_field_reliability_r as FRR

CASE = 'nothing'          # see above
BATCHES = 4               # batches of 40 draws to pool (up to 16; 32 for 'nothing' and 'truth1_level2')
START_AT_S = 1800.0       # recorded seconds
REPLAY_SPEED = 6.0        # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True
C34 = runpy.run_path(os.fspath(Path(__file__).resolve().parents[1] / 'chap34' / 'mavsim_chap34.py'), run_name='chap34')     # the drawing helpers of chapter 34
COLOURS = np.array([(215, 48, 39, 235), (247, 247, 200, 225), (69, 117, 180, 235), (150, 150, 150, 215)], np.ubyte)


def colours(cls, ok):
    rgba = COLOURS[cls].copy(); rgba[~ok] = 0
    return rgba.transpose(1, 0, 2).copy()


def grid():
    """the job on the grid the batches use: what the drawing helpers need"""
    T = load_track('at502b'); J = JR.Job(T, reach=JH.REACH)
    return T, dict(job=J)


if __name__ == '__main__':
    files = []
    for b in range(BATCHES):
        files.append(FRR.batch(CASE, b)); cls, ok, share = FRR.pooled_map(files); print(f'{40 * (b + 1):5d} draws pooled: settled on {100 * share:.1f} % of the field')
    T, res = grid(); app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, 'at502b', flow_window_s=30.0)
    rgba = colours(cls, ok); when = C34['laid_at'](res); item = C34['add_map'](viewer.view, res, rgba)
    t = max(START_AT_S, T['t'][T['runs'][0][0]] - 5.0); t_end = T['t'][-1]
    viewer.window.show(); t_wall = time.time()
    while t <= t_end and viewer.window.isVisible():
        viewer.update(t, follow=FOLLOW_AIRCRAFT, chase_distance=260.0); viewer.lanes.setVisible(False); C34['show_until'](item, rgba, when, t)
        app.processEvents()
        now = time.time(); t += REPLAY_SPEED * (now - t_wall); t_wall = now
        time.sleep(0.02)
    if viewer.window.isVisible():
        pg.exec()
