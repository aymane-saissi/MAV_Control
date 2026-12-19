"""
mavsim_python
    - Chapter 30: a fast surrogate of the spray model

    Move any slider and the deposit across the flight line is redrawn at
    once: the surrogate answers in well under a millisecond where the spray
    model takes from a quarter of a minute to several minutes. Blue: the
    surrogate's profile of card coverage. Shaded: the band holding the middle
    80 % of it (W80), with the surrogate's own 90 % interval on each edge.
    "check with the physics model" runs the spray model once at the sliders'
    values (20,000 drops, up to a minute or two) and draws it in black.

    The surrogate is a copy of the physics model, faults included; it says
    nothing about the field. It was trained on 240 runs and judged on 60 it
    never saw: water_release/chap30_report.md. Needs
    water_release/chap30_surrogate.json (tools/test_surrogate.py).
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, Button
from water_release import surrogate as SG

D = json.load(open(ROOT / 'water_release' / 'chap30_surrogate.json'))
SUR = SG.Surrogate.from_json(D['coverage']); BOUNDS = D['bounds']; LEV = np.array(D['levels'])
LABELS = ['wing span (m)', 'mass (kg)', 'airspeed (m/s)', 'height above the cards (m)', 'wind speed (m/s)', 'angle to the wind (deg)', 'median drop size (um)', 'relative humidity (%)', 'temperature (C)']
START = [17.7, 4200, 50, 4.4, 1.1, 7.5, 200, 85, 12]

fig = plt.figure(figsize=(15, 8.5)); ax = fig.add_axes([0.07, 0.47, 0.88, 0.46])
sl = [Slider(fig.add_axes([0.22 + 0.42 * (k % 2), 0.36 - 0.055 * (k // 2), 0.26, 0.025]), LABELS[k], BOUNDS[k][0], BOUNDS[k][1], valinit=START[k]) for k in range(9)]
b_run = Button(fig.add_axes([0.66, 0.10, 0.24, 0.05]), 'check with the physics model')
note = fig.text(0.07, 0.03, '', fontsize=10); physics = {}


def density(q):
    """a profile from quantile positions: the share between two neighbouring positions spread evenly between them"""
    return 0.5 * (q[1:] + q[:-1]), np.diff(LEV) / np.clip(np.diff(q), 1e-6, None)


def draw(_=None):
    x = np.array([s.val for s in sl]); mean, draws = SUR.predict(x, 300, seed=1); q = mean[0]
    w, c = SG.width_and_centre(mean); wd = SG.width_and_centre(draws)[0][:, 0]
    i10, i90 = int(np.argmin(np.abs(LEV - 0.1))), int(np.argmin(np.abs(LEV - 0.9)))
    ax.clear(); xm, dm = density(q); ax.plot(xm, 100 * dm, 'o-', ms=3, color='tab:blue', label='surrogate: share of the coverage per metre (%)')
    ax.axvspan(q[i10], q[i90], color='tab:blue', alpha=0.10, label='middle 80 % of the coverage (W80)')
    for i in (i10, i90):
        lo, hi = np.quantile(draws[:, 0, i], [0.05, 0.95]); ax.axvspan(lo, hi, color='tab:blue', alpha=0.22)
    if physics.get('x') is not None and np.allclose(physics['x'], x):
        xp, dp = density(np.array(physics['q'])); ax.plot(xp, 100 * dp, 's-', ms=3, color='k', label='physics model at these values')
    ax.axvline(0, color='0.5', lw=0.8); ax.set_xlim(-45, 90); ax.set_ylim(0, None); ax.grid(alpha=.3); ax.legend(fontsize=9, loc='upper right')
    ax.set_xlabel('across the flight line (m); the crosswind carries towards +'); ax.set_ylabel('% of the coverage per metre')
    ax.set_title(f'width W80 {w[0]:.1f} m (90 % interval {np.quantile(wd, 0.05):.1f} to {np.quantile(wd, 0.95):.1f} m)   centre {c[0]:+.1f} m', fontsize=11)
    note.set_text('Darker bands: where the surrogate puts each edge of W80, 90 % of the time. The surrogate copies the physics model; it is not evidence about the field.')
    fig.canvas.draw_idle()


def run(_):
    import make_surrogate_runs as MR
    note.set_text('running the physics model...'); fig.canvas.draw(); fig.canvas.flush_events()
    x = np.array([s.val for s in sl]); physics.update(x=x, q=MR.physics(x)['q_cov']); draw()


for s in sl:
    s.on_changed(draw)
b_run.on_clicked(run)
if __name__ == '__main__':
    draw(); plt.show()
