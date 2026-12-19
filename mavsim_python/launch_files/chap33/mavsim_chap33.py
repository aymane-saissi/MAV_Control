"""
mavsim_python
    - Chapter 33: a wider surrogate that says when it is asked too much

    Twelve sliders: the nine of chapter 29 and three new ones (how wide the
    drop-size spectrum is, how many rotary heads, how far out the outermost
    head sits). The sliders reach beyond what the surrogate was trained on.
    Inside, the title is green. Outside, a red banner names the input that
    is outside and the profile is drawn in red: the number is still shown,
    but it is not supported.

    The buttons on the right load one of the nine measured wind-tunnel
    spectra (AU5000, water) as a median and a spread; if the measured curve
    is not close to any curve of the family the banner says so.
    "check with the physics model" runs the spray model once at the sliders'
    values (20,000 drops, up to a minute or two) and draws it in black.

    The surrogate is a copy of the physics model, faults included; it says
    nothing about the field. water_release/chap33_report.md. Needs
    water_release/chap33_surrogate.json (tools/test_surrogate_wide.py).
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, Button, RadioButtons
from water_release import surrogate as SG

D = json.load(open(ROOT / 'water_release' / 'chap33_surrogate.json'))
SUR = SG.Surrogate.from_json(D['coverage']); BOUNDS = D['bounds']; LEV = np.array(D['levels'])
SPECTRA = json.load(open(ROOT / 'water_release' / 'chap33_results.json'))['wind_tunnel_spectra']
LABELS = ['wing span (m)', 'mass (kg)', 'airspeed (m/s)', 'height above the cards (m)', 'wind speed (m/s)', 'angle to the wind (deg)', 'median drop size (um)', 'relative humidity (%)', 'temperature (C)',
          'spectrum spread Dv90/Dv10', 'rotary heads', 'outer head (share of half span)']
START = [17.7, 4200, 50, 4.4, 1.1, 7.5, 200, 85, 12, 3.2, 10, 0.78]
REACH = 0.35                                          # the sliders go this share of each range beyond it
PHYSICAL = {4: (0.0, None), 6: (40.0, None), 7: (20.0, 99.0), 9: (1.4, None), 10: (4.0, 18.0), 11: (0.3, 0.98)}


def slider_range(k):
    lo, hi = BOUNDS[k]; a, b = lo - REACH * (hi - lo), hi + REACH * (hi - lo); p = PHYSICAL.get(k, (None, None))
    return (a if p[0] is None else max(a, p[0])), (b if p[1] is None else min(b, p[1]))


fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([0.06, 0.50, 0.74, 0.40])
sl = []
for k in range(12):
    a = fig.add_axes([0.20 + 0.30 * (k % 2), 0.40 - 0.05 * (k // 2), 0.17, 0.022]); lo, hi = slider_range(k)
    s = Slider(a, LABELS[k], lo, hi, valinit=START[k], valstep=2 if k == 10 else None); a.axvspan(BOUNDS[k][0], BOUNDS[k][1], color='tab:green', alpha=0.25); sl.append(s)
pick = RadioButtons(fig.add_axes([0.83, 0.50, 0.15, 0.40]), ['family curve'] + [f'measured {k}' for k in SPECTRA]); fig.text(0.83, 0.91, 'drop-size spectrum', fontsize=10)
b_run = Button(fig.add_axes([0.76, 0.14, 0.20, 0.05]), 'check with the physics model')
banner = fig.text(0.06, 0.945, '', fontsize=11, weight='bold'); note = fig.text(0.06, 0.03, '', fontsize=10); state = dict(mismatch=None, physics=None)


def density(q):
    """a profile from quantile positions: the share between two neighbouring positions spread evenly between them"""
    return 0.5 * (q[1:] + q[:-1]), np.diff(LEV) / np.clip(np.diff(q), 1e-6, None)


def draw(_=None):
    x = np.array([s.val for s in sl]); why = SG.unsupported(x, BOUNDS, spectrum_mismatch=state['mismatch']); col = 'tab:red' if why else 'tab:blue'
    mean, draws = SUR.predict(x, 300, seed=1); q = mean[0]; w, c = SG.width_and_centre(mean); wd = SG.width_and_centre(draws)[0][:, 0]
    i10, i90 = int(np.argmin(np.abs(LEV - 0.1))), int(np.argmin(np.abs(LEV - 0.9)))
    ax.clear(); xm, dm = density(np.maximum.accumulate(q)); ax.plot(xm, 100 * dm, 'o-', ms=3, color=col, label='surrogate: share of the coverage per metre (%)')
    ax.axvspan(q[i10], q[i90], color=col, alpha=0.10, label='middle 80 % of the coverage (W80)')
    for i in (i10, i90):
        lo, hi = np.quantile(draws[:, 0, i], [0.05, 0.95]); ax.axvspan(lo, hi, color=col, alpha=0.22)
    p = state['physics']
    if p is not None and np.allclose(p['x'], x):
        xp, dp = density(np.array(p['q'])); ax.plot(xp, 100 * dp, 's-', ms=3, color='k', label='physics model at these values')
    ax.axvline(0, color='0.5', lw=0.8); ax.set_xlim(-45, 90); ax.set_ylim(0, None); ax.grid(alpha=.3); ax.legend(fontsize=9, loc='upper right')
    ax.set_xlabel('across the flight line (m); the crosswind carries towards +'); ax.set_ylabel('% of the coverage per metre')
    ax.set_title(f'width W80 {w[0]:.1f} m (90 % interval {np.quantile(wd, 0.05):.1f} to {np.quantile(wd, 0.95):.1f} m)   centre {c[0]:+.1f} m', fontsize=11, color='tab:red' if why else 'tab:green')
    banner.set_text('NOT SUPPORTED: ' + '; '.join(why) if why else 'supported: every input is inside what the surrogate was trained on'); banner.set_color('tab:red' if why else 'tab:green')
    note.set_text('Green on each slider: the trained range. Darker bands: where the surrogate puts each edge of W80, 90 % of the time. It copies the physics model; it is not evidence about the field.')
    fig.canvas.draw_idle()


def choose(label):
    if label == 'family curve':
        state['mismatch'] = None
    else:
        d = SPECTRA[label.split()[-1]]; state['mismatch'] = d['mismatch']
        sl[6].eventson = sl[9].eventson = False; sl[6].set_val(d['median_um']); sl[9].set_val(d['spread']); sl[6].eventson = sl[9].eventson = True
    draw()


def run(_):
    import make_surrogate_runs_wide as MR
    note.set_text('running the physics model...'); fig.canvas.draw(); fig.canvas.flush_events()
    x = np.array([s.val for s in sl]); state['physics'] = dict(x=x, q=MR.physics(x)['q_cov']); draw()


for s in sl:
    s.on_changed(draw)
pick.on_clicked(choose); b_run.on_clicked(run)
if __name__ == '__main__':
    draw(); plt.show()
