"""
mavsim_python
    - Chapter 32-R: learning one aircraft's flow behaviour from its first
      spray runs, rerun

    The 2024 Air Tractor 502B replayed from its recorder, as in chapter 32,
    with the three things the rerun varies: HOW MANY spray windows the model
    learns from (1 to 8), WHICH ones (the first, or a later group), and
    whether its prediction is then scaled so that its volume matches the
    reported volume over those windows. The replay starts just after the
    calibration windows.

    Left: the aircraft over the crop; each lane is coloured by reported flow
    over flow asked for. Right: flow asked for (grey), reported (yellow
    dots), the other aircraft's model unchanged (red) and the learned model
    (blue) over the last 30 s; then the learned model's error, ground speed
    and height. The terminal prints the learned model's error and volume
    over all the windows after calibration.

    Result: three runs are enough; which three matters by up to 1.4 points
    for the physical refit and less for a plain table; matching volume on
    the calibration runs does not remove the 1.2 % excess.
    See water_release/chap32R_report.md.
"""
import os, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).parents[2]))
import time, json
import numpy as np
import pyqtgraph as pg
from viewers.spray_replay_viewer import SprayReplayViewer, load_track
from water_release import flow_model as FM, flow_learning as LE, flow_learning_r as LR

METHOD = 'M2_refit'           # 'M1_gain', 'M2_refit', 'M3_table', 'M4_learned_alone', 'M5_hybrid'
CALIBRATION_RUNS = 3          # 1 to 8
FIRST_CALIBRATION_WINDOW = 1  # 1 = the first runs of the flight; 16 gives the group on which the refit did worst
VOLUME_MATCHED = False
REPLAY_SPEED = 3.0            # recorded seconds per wall-clock second
FOLLOW_AIRCRAFT = True


def learned_flow(track, method, k, first=1, matched=False):
    """the unadapted and the learned prediction for every row of a replay track, the time at which calibration ends, and the score over all later windows"""
    root = Path(__file__).resolve().parents[2] / 'water_release'
    prior = json.load(open(root / 'chap28b_results.json'))['refit_on_2018']['parameters']
    log = dict(t=track['t'], on=track['on'].copy(), required_L_min=track['required'], applied_L_min=track['applied'])
    ws = LE.usable(log); cal = ws[first - 1:first - 1 + k]; preds, _ = LE.build(log, cal, prior); p = preds[method]
    if matched: p, _ = LR.volume_matched(log, cal, p)
    a = np.zeros(len(log['t'])); b = np.zeros(len(log['t']))
    for w in FM.windows(log):
        a[w['rows']] = preds['M0_prior'](log, w); b[w['rows']] = p(log, w)
    return a, b, float(log['t'][cal[-1]['rows'][-1]]), LE.score(log, ws[first - 1 + k:], p)


if __name__ == '__main__':
    track = load_track('at502b'); prior, learned, t_cal, sc = learned_flow(track, METHOD, CALIBRATION_RUNS, FIRST_CALIBRATION_WINDOW, VOLUME_MATCHED)
    print(f"{METHOD}, calibrated on windows {FIRST_CALIBRATION_WINDOW} to {FIRST_CALIBRATION_WINDOW + CALIBRATION_RUNS - 1}{', volume matched' if VOLUME_MATCHED else ''}: "
          f"on the {len(sc['n'])} later windows, RMS error {sc['rms_pct']:.2f} % of steady flow, volume {sc['volume_total_pct']:+.2f} %")
    app = pg.QtWidgets.QApplication([])
    viewer = SprayReplayViewer(app, 'at502b', flow_window_s=30.0, pred=learned, pred_label=f'learned from windows {FIRST_CALIBRATION_WINDOW}-{FIRST_CALIBRATION_WINDOW + CALIBRATION_RUNS - 1}: {METHOD}', other=prior, other_label="the other aircraft's model, unchanged")
    T = viewer.T; t = t_cal + 1.0; t_end = T['t'][-1]
    viewer.window.show(); t_wall = time.time()
    while t <= t_end and viewer.window.isVisible():
        viewer.update(t, follow=FOLLOW_AIRCRAFT, chase_distance=230.0)
        app.processEvents()
        now = time.time(); t += REPLAY_SPEED * (now - t_wall); t_wall = now
        time.sleep(0.02)
    if viewer.window.isVisible():
        pg.exec()
