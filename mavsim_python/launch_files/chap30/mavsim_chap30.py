"""
mavsim_python
    - Chapter 30: estimating the inputs nobody recorded

    Choose one of the eight field passes. Black dots: the cards. Blue band:
    90 % of what cards would read under the estimate. Orange: what the
    sliders' own setting predicts (median drop size, angle between flight
    and wind, offset of the flight line from the middle card), with how
    well it fits the cards. Try pushing the angle up and the offset down
    together: the fit hardly changes, because one card line cannot tell a
    crosswind from a flight line off the middle card.

    Right: what the cards say about the aircraft's median drop size. Read
    it with care: the method's 90 % intervals held the truth only 65 % of
    the time on test cards, and the answer moves with the assumed weight of
    the aircraft. See water_release/chap30_report.md. Needs
    water_release/chap30_results.json (tools/test_inference.py) and the
    surrogate of chapter 29.
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, RadioButtons
from water_release import surrogate as SG, infer_inputs as IN
import test_inference as TI

RES = json.load(open(ROOT / 'water_release' / 'chap30_results.json'))
IDS = list(RES['passes']); NAMES = [i.replace('M18B_', 'M-18B pass ').replace('T510G_', 'Thrush pass ') for i in IDS]
fig = plt.figure(figsize=(15, 8.5))
ax = fig.add_axes([0.20, 0.34, 0.50, 0.56]); axd = fig.add_axes([0.76, 0.34, 0.21, 0.56])
r_pass = RadioButtons(fig.add_axes([0.02, 0.50, 0.14, 0.40]), NAMES)
s_d = Slider(fig.add_axes([0.26, 0.22, 0.40, 0.025]), 'median drop size (um)', 100, 300, valinit=200)
s_a = Slider(fig.add_axes([0.26, 0.17, 0.40, 0.025]), 'angle to the wind (deg)', -15, 15, valinit=7.5)
s_o = Slider(fig.add_axes([0.26, 0.12, 0.40, 0.025]), 'flight-line offset (m)', -20, 20, valinit=0)
note = fig.text(0.20, 0.04, '', fontsize=10); cache = {}


def draw(_=None):
    pid = IDS[NAMES.index(r_pass.value_selected)]; v = RES['passes'][pid]; y = np.array(v['stations']); cards = np.array(v['cards'])
    if pid not in cache:
        cache[pid] = IN.quantile_grid(TI.SUR, TI.known_inputs(pid))
    PG = cache[pid]; i = int(np.argmin(np.abs(IN.D_GRID - s_d.val))); j = int(round(abs(s_a.val) / 0.5))
    sh = IN.cell_shares(PG[i, j], y, -1.0 if s_a.val < 0 else 1.0, s_o.val); sig = RES['scatter']['median']
    ll, A = IN.loglik(cards, sh[None], sig); best = IN.loglik(cards, np.array(v['band_median'])[None] / max(np.sum(v['band_median']), 1e-9), sig)[0][0]
    ax.clear(); ax.fill_between(y, v['band_lo'], v['band_hi'], color='tab:blue', alpha=.22, label='estimate: 90 % of what cards would read')
    ax.plot(y, A[0] * sh, 'o-', ms=3, color='tab:orange', label='your setting'); ax.plot(y, cards, 'ko', ms=4, label='cards')
    ax.set_xlabel('across the flight line (m)'); ax.set_ylabel('coverage (%)'); ax.grid(alpha=.3); ax.legend(fontsize=9)
    ax.set_title(f"{r_pass.value_selected}: estimate has the angle at {v['angle_deg'][1]:+.1f} deg and the offset at {v['offset_m'][1]:+.1f} m (they trade: correlation {v['angle_offset_correlation']:+.2f})", fontsize=10)
    ac = 'M-18B' if pid.startswith('M18B') else 'Thrush 510G'; d = RES['drop_size'][ac]
    axd.clear(); axd.fill_between(IN.D_GRID, d['density'], color='tab:blue', alpha=.5); axd.axvline(s_d.val, color='tab:orange'); axd.axhline(1 / len(IN.D_GRID), color='0.5', ls=':')
    axd.set_title(f"{ac}: median drop size {d['median']:.0f} um\n(as computed: {d['lo']:.0f} to {d['hi']:.0f}; too narrow)", fontsize=9); axd.set_xlabel('median drop size (um)'); axd.set_yticks([])
    note.set_text(f"fit of your setting: log-likelihood {ll[0]:.1f} (the estimate's middle: {best:.1f}; higher is better). Everything here assumes the spray model is right.")
    fig.canvas.draw_idle()


def pick(_):
    v = RES['passes'][IDS[NAMES.index(r_pass.value_selected)]]; ac = 'M-18B' if IDS[NAMES.index(r_pass.value_selected)].startswith('M18B') else 'Thrush 510G'
    for s, val in ((s_d, RES['drop_size'][ac]['median']), (s_a, v['angle_deg'][1]), (s_o, v['offset_m'][1])):
        s.eventson = False; s.set_val(val); s.eventson = True
    draw()


r_pass.on_clicked(pick)
for s in (s_d, s_a, s_o): s.on_changed(draw)
if __name__ == '__main__':
    pick(None); plt.show()
