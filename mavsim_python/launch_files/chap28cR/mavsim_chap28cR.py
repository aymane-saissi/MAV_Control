"""
mavsim_python
    - Chapter 28c-R: the card stain worked out properly

    Card coverage across the flight line for the eight passes of Zhang et
    al. (2015), M-18B and Thrush 510G with rotary atomizers. Grey bars: the
    cards. Blue: the model with the stain worked out from the drops as they
    land, moved to the cards' centre. Dotted: the same where it was
    simulated. Red: the stand-in of chapter 28c (original volume over
    landed diameter), which made the pattern look two to three times too
    wide.

    Choose the pass, the inputs (the assumed spectrum of 28c with only the
    stain rule repaired, or the atomizer spectra measured by USDA, wind
    angle, number of heads) and the stain rule. Everything is read from
    water_release/chap28cR_results.json (run tools/test_rotary_patterns_r.py
    first; about three hours).

    No document gives the drop sizes or the head layout of these flights:
    see water_release/chap28cR_report.md for how far that moves the answer.
"""
import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import RadioButtons

RES = json.load(open(ROOT / 'water_release' / 'chap28cR_results.json'))
IDS = list(RES['passes'])
CASES = {'repair only: inputs of 28c': 'rr28c|7.5|10|1', 'measured spectrum': 'primary|7.5|10|1', 'measured, straight into the wind': 'primary|0|10|1', 'measured, 15 deg off the wind': 'primary|15|10|1',
         'measured, next finer': 'finer|7.5|10|1', 'measured, eight heads': 'primary|7.5|8|1', 'measured, fourteen heads': 'primary|7.5|14|1'}
RULES = {'USDA-ARS stain formula': 'cov_usda', 'Hill and Inaba (none under 53 um)': 'cov_hill', 'plain landed volume': 'vol_remaining'}

fig = plt.figure(figsize=(15, 8.5))
ax = fig.add_axes([0.25, 0.14, 0.72, 0.76])
r_pass = RadioButtons(fig.add_axes([0.02, 0.58, 0.19, 0.32]), [i.replace('_', ' pass ') for i in IDS])
r_case = RadioButtons(fig.add_axes([0.02, 0.26, 0.21, 0.28]), list(CASES))
r_rule = RadioButtons(fig.add_axes([0.02, 0.08, 0.21, 0.14]), list(RULES))
note = fig.text(0.25, 0.04, '', fontsize=10)


def draw(_=None):
    pid = IDS[[i.replace('_', ' pass ') for i in IDS].index(r_pass.value_selected)]; R = RES['passes'][pid]
    case, kind = CASES[r_case.value_selected], RULES[r_rule.value_selected]
    y = np.array(R['stations']); cov = np.array(R['coverage']); M = R['model'][case]; q = M[kind]; old = M['cov_legacy']
    ax.clear(); ax.bar(y, cov, width=2.2, color='0.75', label='cards: coverage (% of card area)')
    ax.plot(y, q['aligned']['at_stations'], 'o-', color='tab:blue', label="model, stains from the drops as they land (moved to the cards' centre)")
    ax.plot(y, q['unaligned']['at_stations'], ':', color='tab:blue', label='the same, where it was simulated')
    ax.plot(y, old['aligned']['at_stations'], '-', lw=1, color='tab:red', label='the stand-in of chapter 28c')
    ax.axvline(R['measured']['centroid_m'], color='k', ls='--', lw=0.8)
    ax.set_xlabel('across the flight line (m)'); ax.set_ylabel('coverage (%); model scaled to the same total'); ax.grid(alpha=.3); ax.legend(fontsize=9)
    ax.set_title(f"{R['aircraft']}, wind {R['wind_m_s']} m/s: width holding the middle 80 % of the coverage {R['measured']['w80_m']:.0f} m on the cards, {q['w80_m']:.0f} m in the model "
                 f"({old['w80_m']:.0f} m with the stand-in of 28c)", fontsize=10)
    note.set_text(f"cards' centre {R['measured']['centroid_m']:+.1f} m from the flight line; model's {q['centroid_m']:+.1f} m. Shape correlation {q['aligned']['r']:.2f} centred, {q['unaligned']['r']:.2f} as simulated. "
                  f"Liquid left at landing {100 * M['liquid_left_share']:.0f} % of what was released.")
    fig.canvas.draw_idle()


for r in (r_pass, r_case, r_rule):
    r.on_clicked(draw)
if __name__ == '__main__':
    draw(); plt.show()
