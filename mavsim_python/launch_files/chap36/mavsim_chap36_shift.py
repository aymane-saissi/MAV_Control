"""
mavsim_python
    - Chapter 36: the sideways error on the field cards

    One of the eight field passes of Zhang et al. (2015). Grey bars: each
    card's share of the line's coverage. Dashed: the cards' centre. Lines:
    the spray model as stated (wind 7.5 degrees off the flight line), and
    the spray model with the wind turned by the slider, on the side
    chosen, with the pattern moved sideways by the second slider.

    Try M18B_3: even with the wind fully across the track (90 degrees) at
    the stated speed the model's centre stays short of the cards'.

    Needs water_release/chap36_runs.json (tools/test_lateral_shift.py).
    See water_release/chap36_report.md.
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, RadioButtons
import test_lateral_shift as LS

RUNS = json.load(open(ROOT / 'water_release' / 'chap36_runs.json')); P = {pid: LS.Pass(pid, RUNS) for pid in LS.IDS}


def draw(_=None):
    p = P[r_pass.value_selected]; side = 1.0 if r_side.value_selected.startswith('one') else -1.0; row = LS.ROWS[LS.IDS.index(p.pid)]
    ax.clear(); ax.bar(p.st, 100 * p.share, 2.4, color='0.82', label='cards'); ax.axvline(p.centre, color='k', ls='--', lw=1)
    n = p.shares('N', 0.0); ax.plot(p.st, 100 * n, '-', color='0.45', lw=1.5, label=f'model as stated: centre {LS.centre(n, p.st):+.1f} m')
    s = p._between(LS.ANGLES, p.by_angle, s_angle.val, side, s_off.val); ax.plot(p.st, 100 * s, '-', color='tab:blue', lw=2.2, label=f'model, wind {s_angle.val:.0f} degrees off the flight line, moved {s_off.val:+.0f} m: centre {LS.centre(s, p.st):+.1f} m')
    ax.set_title(f"{p.pid}: wind {row['weather_wind_m_s']} m/s from {row['weather_wind_from']} ({row['weather_wind_behavior']}); flight '{row['flight_path_note']}'; cards' centre {p.centre:+.1f} m; shape correlation {np.corrcoef(s, p.share)[0, 1]:.2f}", fontsize=10)
    ax.set_xlabel('card position along the south-north line (m)'); ax.set_ylabel("share of the line's coverage (%)"); ax.legend(fontsize=9, loc='upper left'); ax.grid(alpha=.3); fig.canvas.draw_idle()


if __name__ == '__main__':
    fig = plt.figure(figsize=(14, 8)); ax = fig.add_axes([0.07, 0.36, 0.90, 0.57])
    r_pass = RadioButtons(fig.add_axes([0.07, 0.03, 0.13, 0.25]), LS.IDS, active=2); r_side = RadioButtons(fig.add_axes([0.23, 0.14, 0.15, 0.10]), ('one side', 'the other side'))
    s_angle = Slider(fig.add_axes([0.58, 0.20, 0.36, 0.03]), 'wind off the flight line (deg)', 0.0, 90.0, valinit=7.5); s_off = Slider(fig.add_axes([0.58, 0.12, 0.36, 0.03]), 'pattern moved sideways (m)', -25.0, 25.0, valinit=0.0)
    for w in (r_pass, r_side): w.on_clicked(draw)
    for w in (s_angle, s_off): w.on_changed(draw)
    draw(); plt.show()
