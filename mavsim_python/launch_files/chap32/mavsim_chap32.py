"""
mavsim_python
    - Chapter 32: learning one aircraft's flow behaviour from its first few
      spray runs

    The 2024 Air Tractor 502B replayed from its recorder. The model starts
    with another aircraft's valve behaviour (the 2018 502B) and learns this
    one from its first CALIBRATION_RUNS spray windows by the METHOD chosen
    below. The replay starts just after those, on runs it has not seen.

    Left: the aircraft over the crop; each lane is coloured by reported flow
    over flow asked for. Right: flow asked for (grey), reported (yellow
    dots), the other aircraft's model unchanged (red) and the learned model
    (blue) over the last 30 s; then the learned model's error, ground speed
    and height.

    Result: after three runs every serious method reaches 8.5 to 8.7 % of
    steady flow, against 12.0 % unadapted; the hybrid is not better than
    refitting the physical model. See water_release/chap32_report.md.
"""
import os, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time, json
import numpy as np
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import flow_model as FM, flow_learning as LE

METHOD = 'M2_refit'       # 'M1_gain', 'M2_refit', 'M3_table', 'M4_learned_alone', 'M5_hybrid'
CALIBRATION_RUNS = 3      # 1, 2 or 3
REPLAY_SPEED = 3.0        # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True


def learned_flow(track, method, k):
    """the unadapted and the learned prediction for every row of a replay track, and the time at which calibration ends"""
    root = Path(__file__).resolve().parents[2] / 'water_release'
    prior = json.load(open(root / 'chap28b_results.json'))['refit_on_2018']['parameters']
    log = dict(t=track['t'], on=track['on'].copy(), required_L_min=track['required'], applied_L_min=track['applied'])
    ws = LE.usable(log); preds, _ = LE.build(log, ws[:k], prior); a = np.zeros(len(log['t'])); b = np.zeros(len(log['t']))
    for w in FM.windows(log):
        a[w['rows']] = preds['M0_prior'](log, w); b[w['rows']] = preds[method](log, w)
    return a, b, float(log['t'][ws[k - 1]['rows'][-1]])


if __name__ == '__main__':
    track = load_track('at502b'); prior, learned, t_cal = learned_flow(track, METHOD, CALIBRATION_RUNS)
    app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, 'at502b', flow_window_s=30.0, pred=learned, pred_label=f'learned from {CALIBRATION_RUNS} run(s): {METHOD}', other=prior, other_label="the other aircraft's model, unchanged")
    T = viewer.T; t = t_cal + 1.0; t_end = T['t'][-1]
    viewer.window.show(); t_wall = time.time()
    while t <= t_end and viewer.window.isVisible():
        viewer.update(t, follow=FOLLOW_AIRCRAFT, chase_distance=230.0)
        app.processEvents()
        now = time.time(); t += REPLAY_SPEED * (now - t_wall); t_wall = now
        time.sleep(0.02)
    if viewer.window.isVisible():
        pg.exec()
