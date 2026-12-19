"""
mavsim_python
    - Chapter 30-R: the estimation of chapter 30, repaired

    Choose one of the eight field passes. Black dots: cards with a reading.
    Hollow dots: cards below detection, which now count as "read nothing
    here" and no longer as an exact zero. Blue band: 90 % of what cards
    would read under the repaired estimate. Orange: what the sliders' own
    setting predicts (median drop size, angle between flight and wind,
    offset of the flight line from the middle card), with how well it fits
    the cards under the old rule and under the repaired one.

    Right: what the cards say about the aircraft's median drop size, in
    chapter 30 (grey line) and after the repairs (blue). The repaired
    intervals held the truth on made-up cards they were not tuned on; see
    water_release/chap30R_report.md. Needs water_release/chap30R_results.json
    (tools/test_inference_r.py) and the surrogate of chapter 33.
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, RadioButtons
from water_release import infer_inputs_r as IR
import test_inference_r as TI

RES = json.load(open(ROOT / 'water_release' / 'chap30R_results.json')); OLD = json.load(open(ROOT / 'water_release' / 'chap30_results.json'))
IDS = list(RES['passes']); NAMES = [i.replace('M18B_', 'M-18B pass ').replace('T510G_', 'Thrush pass ') for i in IDS]
fig = plt.figure(figsize=(15, 8.5))
ax = fig.add_axes([0.20, 0.34, 0.50, 0.56]); axd = fig.add_axes([0.76, 0.34, 0.21, 0.56])
r_pass = RadioButtons(fig.add_axes([0.02, 0.50, 0.14, 0.40]), NAMES)
s_d = Slider(fig.add_axes([0.26, 0.22, 0.40, 0.025]), 'median drop size (um)', 100, 300, valinit=200)
s_a = Slider(fig.add_axes([0.26, 0.17, 0.40, 0.025]), 'angle to the wind (deg)', -15, 15, valinit=7.0, valstep=1.0)
s_o = Slider(fig.add_axes([0.26, 0.12, 0.40, 0.025]), 'flight-line offset (m)', -20, 20, valinit=0)
note = fig.text(0.20, 0.04, '', fontsize=10); cache = {}


def draw(_=None):
    pid = IDS[NAMES.index(r_pass.value_selected)]; v = RES['passes'][pid]; y = np.array(v['stations']); cards = np.array(v['cards']); low = cards <= IR.DETECT
    if pid not in cache:
        cache[pid] = IR.quantile_grids(TI.SUR, TI.known_inputs(pid))[0]
    PG = cache[pid]; i = int(np.argmin(np.abs(IR.D_GRID - s_d.val))); j = int(round(abs(s_a.val)))
    sh = IR.cell_shares(PG[i, j], y, -1.0 if s_a.val < 0 else 1.0, s_o.val); sig = RES['scatter']['median']; bg = float(IR.BG[np.argmin(np.abs(IR.BG - v['background']))])
    new, A = IR.loglik(cards, sh[None], sig, bg); old, _ = IR.loglik(cards, sh[None], sig, 0.0, censor=False)
    ax.clear(); ax.fill_between(y, v['band_lo'], v['band_hi'], color='tab:blue', alpha=.22, label='repaired estimate: 90 % of what cards would read')
    ax.plot(y, A[0] * sh + bg, 'o-', ms=3, color='tab:orange', label='your setting'); ax.plot(y[~low], cards[~low], 'ko', ms=4, label='cards')
    ax.plot(y[low], cards[low], 'o', ms=5, mfc='w', mec='k', label='cards below detection')
    ax.set_xlabel('across the flight line (m)'); ax.set_ylabel('coverage (%)'); ax.grid(alpha=.3); ax.legend(fontsize=9)
    ax.set_title(f"{r_pass.value_selected}: the estimate has the angle at {v['angle_deg'][1]:+.0f} deg and the offset at {v['offset_m'][1]:+.1f} m; they trade against each other", fontsize=10)
    ac = 'M-18B' if pid.startswith('M18B') else 'Thrush 510G'; d = RES['drop_size'][ac]; o = OLD['drop_size'][ac]
    axd.clear(); axd.fill_between(IR.D_GRID, d['density'], color='tab:blue', alpha=.5, label='repaired'); axd.plot(OLD['grids']['drop_size_um'], o['density'], color='0.35', lw=1.2, label='chapter 30')
    axd.axvline(s_d.val, color='tab:orange'); axd.axhline(1 / len(IR.D_GRID), color='0.5', ls=':'); axd.legend(fontsize=8)
    axd.set_title(f"{ac}: median drop size {d['median']:.0f} um\n90 %: {d['lo']:.0f} to {d['hi']:.0f} (chapter 30: {o['lo']:.0f} to {o['hi']:.0f})", fontsize=9); axd.set_xlabel('median drop size (um)'); axd.set_yticks([])
    note.set_text(f"fit of your setting (log-likelihood, higher is better): repaired rule {new[0]:.1f}; chapter 30's rule {old[0]:.1f}. Everything here assumes the spray model is right.")
    fig.canvas.draw_idle()


def pick(_):
    pid = IDS[NAMES.index(r_pass.value_selected)]; v = RES['passes'][pid]; ac = 'M-18B' if pid.startswith('M18B') else 'Thrush 510G'
    for s, val in ((s_d, RES['drop_size'][ac]['median']), (s_a, v['angle_deg'][1]), (s_o, v['offset_m'][1])):
        s.eventson = False; s.set_val(val); s.eventson = True
    draw()


r_pass.on_clicked(pick)
for s in (s_d, s_a, s_o): s.on_changed(draw)
if __name__ == '__main__':
    pick(None); plt.show()
