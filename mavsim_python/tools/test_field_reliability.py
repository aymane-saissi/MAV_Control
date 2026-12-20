"""
test_field_reliability
    - chapter 36, part B: how far a whole-field map can be relied on, on
      the recorded AT-502B job with the family of chapter 35. Plan:
      water_release/chap36_plan.json. Writes the part-B half of
      chap36_results.json and chap36_field.png.

    usage: python tools/test_field_reliability.py
"""
import os, sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import job_report as JR, job_report_h as JH, boom_family as BF
from viewers.spray_replay_viewer import load_track

WR = ROOT / 'water_release'; PLAN = json.load(open(WR / 'chap36_plan.json')); SHIFT = 15.0
LEVELS = ('nothing but track and flow', 'wind', 'wind and nozzle setup', 'wind, nozzles, height, weight and weather')
HALF = [dict(wind_speed_m_s=1.0, wind_blows_towards_deg=20.0), dict(median_drop_size_um=None, spectrum_spread=0.3, boom_share_of_span=0.02, nozzle_pressure_kPa=25.0, nozzle_deflection_deg=5.0), dict(release_height_m=0.5, mass_kg=None, relative_humidity_pct=10.0, temperature_C=3.0)]
TRUTHS = (('1.5 m/s along the lanes', 1.5, 0.0), ('3 m/s at 45 degrees', 3.0, 45.0), ('5 m/s across the lanes', 5.0, 90.0))


def sheet(fam, T, axis_deg, truth=None, level=0):
    """the sheet for one level of record, centred on a made-up truth (wind speed, angle to the lanes)"""
    on = T['on'] == 1; given = dict(wing_span_m=(15.9, 'recorded'), speed_over_the_ground_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))
    if truth is None or level == 0: return JH.sheet(fam, **given)
    mid = {n: 0.5 * (lo + hi) for n, (lo, hi) in zip(BF.INPUTS, fam.bounds)}; mid['wind_speed_m_s'] = truth[1]; mid[JH.WIND] = axis_deg + truth[2]
    for group in HALF[:level]:
        for name, h in group.items():
            h = h if h is not None else 0.10 * mid[name]; given[name] = (mid[name] - h, mid[name] + h, 'recorded')
    return JH.sheet(fam, **given)


def classes(res):
    """per cell: the share of draws in each class (below 70 %, between, above 130 %), and whether one class holds at least 90 %"""
    R = res['summary']['ratio']; f = np.stack([np.mean(R < JR.LOW, 0), np.mean((R >= JR.LOW) & (R <= JR.HIGH), 0), np.mean(R > JR.HIGH, 0)]); settled = (f.max(0) >= 0.90) & res['assessed']
    return f, settled, np.where(settled, f.argmax(0), 3)


def summary(res):
    f, settled, cls = classes(res); ok = res['assessed']
    return dict(settled_share=float(settled.sum() / ok.sum()), settled_as={k: float(np.sum(cls[ok] == j) / ok.sum()) for j, k in enumerate(('under', 'as_asked', 'over'))}, share_under=res['share_under'], share_over=res['share_over'], cut=[c['input'] for c in res['cut']])


if __name__ == '__main__':
    fam = BF.load(WR / 'chap35_surrogate.json'); T = load_track('at502b'); J0 = JR.Job(T, reach=10.0); axis = float(np.degrees(np.arctan2(J0.e[1], J0.e[0]))); out = {}
    base = JH.run_job(T, fam, sheet(fam, T, axis), shift_half=SHIFT); none = JH.run_job(T, fam, sheet(fam, T, axis), shift_half=0.0)
    out['common_shift'] = dict(with_15_m=dict(share_under=base['share_under'], share_over=base['share_over'], sure_under_ha=base['sure_under_ha']), without=dict(share_under=none['share_under'], share_over=none['share_over'], sure_under_ha=none['sure_under_ha']))
    print('shift: under %s with, %s without' % (np.round(base['share_under'], 3), np.round(none['share_under'], 3)), flush=True)
    D = base['draws']; cross = D['wind_speed_m_s'] * np.abs(np.sin(np.radians(D[JH.WIND] - axis))); outside = np.array([l['within_250_m_outside_it'] / l['released'] for l in base['ledger']]); notl = np.array([l['not_landed_within_600_m'] / l['released'] for l in base['ledger']])
    out['off_field'] = dict(crosswind_m_s=cross.tolist(), share_landing_outside=outside.tolist(), share_not_landed=notl.tolist(), correlation=float(np.corrcoef(cross, outside)[0, 1]),
                            by_crosswind={f'{a:g} to {b:g} m/s': float(np.mean(outside[(cross >= a) & (cross < b)])) for a, b in ((0, 1), (1, 2.5), (2.5, 6.1)) if np.any((cross >= a) & (cross < b))})
    print('off field', out['off_field']['by_crosswind'], 'r', round(out['off_field']['correlation'], 2), flush=True)
    lev = {LEVELS[0]: summary(base)}; keep = {0: base}; table = {}
    for name, w, ang in TRUTHS:
        table[name] = {LEVELS[0]: lev[LEVELS[0]]['settled_share']}
        for level in (1, 2, 3):
            res = JH.run_job(T, fam, sheet(fam, T, axis, (name, w, ang), level), shift_half=SHIFT); s = summary(res); table[name][LEVELS[level]] = s['settled_share']; lev[f'{name} | {LEVELS[level]}'] = s
            if name == TRUTHS[1][0]: keep[level] = res
            print('%-26s %-45s settled %.1f %%  under %s' % (name, LEVELS[level], 100 * s['settled_share'], np.round(s['share_under'], 3)), flush=True)
    mean = {L: float(np.mean([table[n][L] for n, _, _ in TRUTHS])) for L in LEVELS}; out['settled_share'] = dict(by_truth=table, mean=mean, detail=lev)
    d_under = abs(base['share_under'][1] - none['share_under'][1]); out['checks'] = dict(F1_points=float(100 * d_under), F2_nothing=mean[LEVELS[0]], F2_wind_and_nozzles=mean[LEVELS[2]], F2_ratio=mean[LEVELS[2]] / max(mean[LEVELS[0]], 1e-9))
    out['pass'] = dict(F1_a_common_shift_moves_the_map_but_not_the_amounts=bool(100 * d_under < 3.0), F2_recording_wind_and_nozzles_doubles_what_is_settled=bool(out['checks']['F2_ratio'] >= 2.0))
    f = WR / 'chap36_results.json'; R = json.load(open(f)) if f.exists() else dict(plan=PLAN); R['part_B'] = out; R.setdefault('pass', {}).update(out['pass']); json.dump(R, open(f, 'w'), indent=1); print('mean settled', {k: round(v, 3) for k, v in mean.items()}); print(out['checks']); print('pass', out['pass'])

    cmap = ListedColormap(['#d73027', '#f7f7c8', '#4575b4', '#9a9a9a']); fig, ax = plt.subplots(1, 4, figsize=(24, 5.6)); J = base['job']; ext = [0, J.nu * J.cell, 0, J.nw * J.cell]
    for a, level in zip(ax[:2], (0, 2)):
        _, settled, cls = classes(keep[level]); a.imshow(np.where(keep[level]['assessed'], cls, np.nan), origin='lower', extent=ext, cmap=cmap, vmin=0, vmax=3, aspect='equal', interpolation='nearest'); a.set_xlim(200, ext[1] - 200); a.set_ylim(200, ext[3] - 200)
        a.set_title(f"recorded: {LEVELS[level]}" + ('' if level == 0 else f" (truth made up: {TRUTHS[1][0]})") + f"\nsettled on {100 * settled.sum() / keep[level]['assessed'].sum():.0f} % of the area (red under, pale as asked, blue over, grey not settled)", fontsize=9); a.set_xlabel('along the lanes (m)'); a.set_ylabel('across the lanes (m)')
    a = ax[2]; x = np.arange(len(LEVELS))
    for k, (name, _, _) in enumerate(TRUTHS): a.bar(x + 0.27 * (k - 1), [100 * table[name][L] for L in LEVELS], 0.27, label='truth made up: ' + name)
    a.set_xticks(x); a.set_xticklabels(['track and flow\nonly', '+ wind', '+ nozzle setup', '+ height, weight,\nweather'], fontsize=8); a.set_ylabel('share of the treated area that is settled, %'); a.set_title('what recording more would buy', fontsize=10); a.legend(fontsize=8); a.grid(alpha=.3, axis='y')
    a = ax[3]; a.plot(cross, 100 * outside, 'o', color='tab:orange', label='lands outside the treated area, within 250 m'); a.plot(cross, 100 * notl, 's', color='tab:red', ms=4, label='not landed within 600 m'); a.set_xlabel('crosswind in the draw (m/s)'); a.set_ylabel('% of the product released'); a.set_title('product leaving the field, draw by draw (nothing recorded)', fontsize=10); a.legend(fontsize=8); a.grid(alpha=.3)
    fig.suptitle('Chapter 36: how far the whole-field map of the recorded AT-502B job can be relied on', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap36_field.png', dpi=95)
