"""
mavsim_python
    - Chapter 31-R: which measurement to ask for first, rerun

    Left: for the target chosen, how much each extra measurement reduces
    the median error of the estimate against cards only, with its 90 %
    range, on the same passes in two worlds: blue, the cards come from the
    surrogate; orange, the cards come from the spray model itself and the
    width elsewhere is judged against an independent run of the spray
    model. A bar whose range stays right of zero is a measurement that
    clearly helps.

    Right: each dot is one pass. Across: the width the surrogate gives at
    the reference condition. Up: the width an independent run of the spray
    model gives there. Chapter 31 judged against the first; this chapter
    judges against the second.

    See water_release/chap31R_report.md. Needs
    water_release/chap31R_results.json (tools/test_measurements_r.py).
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import RadioButtons

RES = json.load(open(ROOT / 'water_release' / 'chap31R_results.json'))
LAB = dict(weight='aircraft weight', drop_size='drop size', track='track over the cards', wind_direction='wind direction', second_card_line='second card line', denser_cards='cards twice as dense',
           track_and_wind='track + wind direction', weight_and_drop_size='weight + drop size', all_four_instruments='all four instruments')
TT = {'median drop size (um)': 'T1_drop_size', 'width at another condition (m)': 'T2_width_elsewhere', 'how far the wind carried the spray (m)': 'T3_drift'}
fig = plt.figure(figsize=(15, 8.5)); ax = fig.add_axes([0.20, 0.30, 0.42, 0.60]); axr = fig.add_axes([0.70, 0.30, 0.27, 0.60])
r_t = RadioButtons(fig.add_axes([0.20, 0.05, 0.30, 0.15]), list(TT)); note = fig.text(0.55, 0.12, '', fontsize=10)


def draw(_=None):
    t = TT[r_t.value_selected]; opts = list(LAB); y = np.arange(len(opts))[::-1]; ax.clear()
    for world, col, dy, lab in (('surrogate_world', 'tab:blue', 0.2, 'cards from the surrogate'), ('spray_model_world', 'tab:orange', -0.2, 'cards from the spray model')):
        S = RES[world][t]['options']; m = np.array([S[o]['reduction'] for o in opts]); lo = np.array([S[o]['reduction_90'][0] for o in opts]); hi = np.array([S[o]['reduction_90'][1] for o in opts])
        ax.barh(y + dy, 100 * m, 0.4, color=col, label=lab, xerr=[100 * (m - lo), 100 * (hi - m)], error_kw=dict(lw=0.8, capsize=2))
        for yy, l_, h_ in zip(y, lo, hi):
            if l_ > 0: ax.text(100 * h_ + 1, yy + dy, 'clear', va='center', fontsize=8, color='g')
    ax.axvline(0, color='k', lw=0.8); ax.set_yticks(y); ax.set_yticklabels([LAB[o] for o in opts]); ax.set_xlabel('reduction of the median error against cards only (%); right is better')
    a, b = RES['surrogate_world'][t]['options']['cards_only']['median_error'], RES['spray_model_world'][t]['options']['cards_only']['median_error']
    ax.set_title(f'{r_t.value_selected}: cards only leave an error of {a:.2f} (surrogate world) and {b:.2f} (spray-model world)', fontsize=10, loc='left'); ax.legend(fontsize=8, loc='lower right', bbox_to_anchor=(1.0, 1.045), ncol=2, frameon=False); ax.grid(alpha=.3, axis='x')
    axr.clear(); xs = [r['reference_surrogate'] for r in RES['rows']]; ys = [r['reference_spray_model'] for r in RES['rows']]; lim = [min(xs + ys) - 1, max(xs + ys) + 1]
    axr.plot(xs, ys, 'o', ms=3, color='tab:purple'); axr.plot(lim, lim, 'k-', lw=0.8); axr.set_xlabel('width at the reference condition: surrogate (m)'); axr.set_ylabel('independent run of the spray model (m)'); axr.grid(alpha=.3)
    ref = RES['reference']; axr.set_title(f"the two references differ by {ref['surrogate_minus_spray_model_m']['rms']:.2f} m (RMS)\nrun-to-run noise of the spray model: {ref['rms_between_seeds_m']:.2f} m", fontsize=9)
    p = RES['pass']; note.set_text('marks: ' + ', '.join(f"{k.split('_')[0]} {'met' if v else 'not met'}" for k, v in p.items())); fig.canvas.draw_idle()


r_t.on_clicked(draw)
if __name__ == '__main__':
    draw(); plt.show()
