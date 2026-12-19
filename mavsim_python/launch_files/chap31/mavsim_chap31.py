"""
mavsim_python
    - Chapter 31: which missing measurement to ask for first

    Left: for the target chosen, the median error of the estimate with each
    extra measurement, on 120 simulated passes (blue, with the 90 % range of
    the change) and on 60 passes whose cards came from the spray model
    itself (orange). Dashed: cards only. A bar clearly shorter than the
    dashed line is a measurement that helps; most are not.

    Right: tick measurements and press "one pass" to simulate a single pass
    with a hidden truth and see the error of the estimate with cards only
    and with what you ticked. One pass is one draw: it will jump about.

    Only two results are clear: measuring drop size helps estimate drop
    size, and weight with drop size helps predict the width elsewhere. See
    water_release/chap31_report.md. Needs water_release/chap31_results.json
    (tools/test_measurements.py) and the surrogate of chapter 29.
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import RadioButtons, CheckButtons, Button
from water_release import which_measurement as WM
import test_measurements as TM

RES = json.load(open(ROOT / 'water_release' / 'chap31_results.json'))
LAB = dict(weight='aircraft weight', drop_size='drop size', track='track over the cards', wind_direction='wind direction', second_card_line='second card line', denser_cards='cards twice as dense',
           track_and_wind='track + wind direction', weight_and_drop_size='weight + drop size', all_four_instruments='all four instruments')
TT = {'median drop size (um)': 'T1_drop_size', 'width at another condition (m)': 'T2_width_elsewhere', 'how far the wind carried the spray (m)': 'T3_drift'}
fig = plt.figure(figsize=(15, 8.5)); ax = fig.add_axes([0.20, 0.30, 0.42, 0.60]); axr = fig.add_axes([0.72, 0.30, 0.25, 0.60])
r_t = RadioButtons(fig.add_axes([0.20, 0.05, 0.30, 0.15]), list(TT))
chk = CheckButtons(fig.add_axes([0.72, 0.05, 0.16, 0.18]), ['aircraft weight', 'drop size', 'track over the cards', 'wind direction'], [False, True, False, False])
b_one = Button(fig.add_axes([0.89, 0.10, 0.08, 0.06]), 'one pass'); state = dict(k=0, last=None)


def draw(_=None):
    t = TT[r_t.value_selected]; S, P = RES['simulated'][t]['options'], RES['physics'][t]['options']; opts = list(LAB); y = np.arange(len(opts))[::-1]
    ax.clear(); ax.barh(y + 0.2, [S[o]['median_error'] for o in opts], 0.4, color='tab:blue', label='simulated passes'); ax.barh(y - 0.2, [P[o]['median_error'] for o in opts], 0.4, color='tab:orange', label='cards from the spray model')
    base = S['cards_only']['median_error']
    for yy, o in zip(y, opts):
        lo, hi = base * (1 - S[o]['reduction_90'][1]), base * (1 - S[o]['reduction_90'][0]); ax.plot([lo, hi], [yy + 0.2] * 2, 'k-', lw=1.5)
        if S[o]['reduction_90'][0] > 0: ax.text(hi, yy + 0.2, '  clear', va='center', fontsize=8, color='g')
    ax.axvline(base, color='tab:blue', ls='--'); ax.axvline(P['cards_only']['median_error'], color='tab:orange', ls='--')
    ax.set_yticks(y); ax.set_yticklabels([LAB[o] for o in opts]); ax.set_xlabel('median error of the estimate (shorter is better)'); ax.set_title(r_t.value_selected, fontsize=11); ax.legend(fontsize=8, loc='lower right'); ax.grid(alpha=.3, axis='x')
    axr.clear(); axr.axis('off')
    if state['last']:
        axr.text(0, 1, state['last'], va='top', fontsize=10, family='monospace')
    fig.canvas.draw_idle()


def one(_):
    k = state['k']; state['k'] += 1; rng = np.random.default_rng(5000 + k); name = 'M-18B' if k % 2 == 0 else 'Thrush 510G'; span, U, h, nominal = TM.AIRCRAFT[name]
    known = (span, U, h, float(rng.uniform(1, 4)), float(rng.uniform(60, 92)), float(rng.uniform(6, 15)), nominal)
    truth = dict(d=float(rng.uniform(120, 280)), mass=float(np.clip(nominal * rng.uniform(0.85, 1.15), *WM.MASS_LIM)), angle=float(rng.uniform(-15, 15)), offset=float(np.clip(rng.normal(0, 5), -18, 18)))
    r = WM.one_pass(TM.sur(), known, truth, rng); on = chk.get_status(); key = {(False, False, False, False): 'cards_only', (True, False, False, False): 'weight', (False, True, False, False): 'drop_size',
        (False, False, True, False): 'track', (False, False, False, True): 'wind_direction', (True, True, False, False): 'weight_and_drop_size', (False, False, True, True): 'track_and_wind', (True, True, True, True): 'all_four_instruments'}.get(tuple(on))
    txt = f"{name}, wind {known[3]:.1f} m/s\nhidden truth: {truth['d']:.0f} um, {truth['mass']:.0f} kg,\n  wind {truth['angle']:+.0f} deg, track {truth['offset']:+.1f} m\n\nerror of the estimate\n{'':24s}cards only   with yours\n"
    for lab, t in TT.items():
        txt += f"{lab.split(' (')[0][:24]:24s}{r['cards_only'][t]:8.2f}   " + (f"{r[key][t]:8.2f}\n" if key else '   (this mix was not run)\n')
    state['last'] = txt; draw()


r_t.on_clicked(draw); b_one.on_clicked(one)
if __name__ == '__main__':
    draw(); plt.show()
