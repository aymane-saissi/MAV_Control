"""
test_surrogate
    - chapter 30: fit the surrogate on the training runs and judge it on the
      test runs, on the higher-fidelity runs of chapter 28c-R and on speed.
      Plan: water_release/chap30_plan.json. Needs water_release/chap30_runs.json
      (tools/make_surrogate_runs.py). Writes chap30_results.json,
      chap30_surrogate.json (the fitted surrogate) and chap30_surrogate.png.

    usage: python tools/test_surrogate.py
"""
import os, sys, json, time
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG
import test_rotary_patterns as TR

WR = ROOT / 'water_release'
PLAN = json.load(open(WR / 'chap30_plan.json')); BOUNDS = [PLAN['inputs_and_ranges'][k] for k in SG.INPUTS]
RUNS = json.load(open(WR / 'chap30_runs.json'))
get = lambda pre, k: np.array([RUNS[n][k] for n in sorted(RUNS) if n.startswith(pre)])
Xtr, Xte = get('train', 'x'), get('test', 'x')


def simple(Xtr, Ytr, Xte):
    """the two comparators: nearest training run, and ridge regression on the scaled inputs"""
    lo, hi = np.array(BOUNDS, float).T; A, B = (Xtr - lo) / (hi - lo), (Xte - lo) / (hi - lo)
    near = Ytr[np.argmin(((B[:, None, :] - A[None]) ** 2).sum(-1), axis=1)]
    P = np.column_stack((np.ones(len(A)), A)); Pt = np.column_stack((np.ones(len(B)), B))
    ridge = Pt @ np.linalg.solve(P.T @ P + 1e-3 * np.eye(P.shape[1]), P.T @ Ytr)
    return near, ridge


def judge(kind):
    Ytr, Yte = get('train', kind), get('test', kind)
    sur = SG.Surrogate(BOUNDS).fit(Xtr, Ytr)
    mean, draws = sur.predict(Xte, 400, seed=1)
    w_t, c_t = SG.width_and_centre(Yte); w_p, c_p = SG.width_and_centre(mean); w_d, c_d = SG.width_and_centre(draws)
    lo, hi = np.quantile(w_d, 0.05, axis=0), np.quantile(w_d, 0.95, axis=0)
    near, ridge = simple(Xtr, Ytr, Xte); rms = lambda a: float(np.sqrt(np.mean((a - w_t) ** 2)))
    rep = get('repeat', kind); w_r, c_r = SG.width_and_centre(rep); k = len(rep)
    out = dict(components=len(sur.gps), width_within_10pct=float(np.mean(np.abs(w_p / w_t - 1) <= 0.10)), centre_within_1p5m=float(np.mean(np.abs(c_p - c_t) <= 1.5)),
               profile_max_error_median_m=float(np.median(np.abs(mean - Yte).max(1))), interval_90_contains=float(np.mean((w_t >= lo) & (w_t <= hi))), interval_90_mean_half_width_m=float(np.mean(hi - lo) / 2),
               rms_width_m=dict(surrogate=rms(w_p), nearest_run=rms(SG.width_and_centre(near)[0]), ridge=rms(SG.width_and_centre(ridge)[0])),
               width_error_pct_median=float(100 * np.median(np.abs(w_p / w_t - 1))), centre_error_m_median=float(np.median(np.abs(c_p - c_t))),
               physics_scatter_between_seeds=dict(width_pct_median=float(100 * np.median(np.abs(w_r / w_t[:k] - 1))), width_rms_m=float(np.sqrt(np.mean((w_r - w_t[:k]) ** 2))),
                                                  centre_m_median=float(np.median(np.abs(c_r - c_t[:k]))), profile_max_m_median=float(np.median(np.abs(rep - Yte[:k]).max(1)))),
               length_scales=dict(zip(SG.INPUTS, sur.length_scales().tolist())), test=dict(width_true=w_t.tolist(), width_pred=w_p.tolist(), lo=lo.tolist(), hi=hi.tolist(), centre_true=c_t.tolist(), centre_pred=c_p.tolist()))
    return sur, out


if __name__ == '__main__':
    out = dict(plan=PLAN, n_train=len(Xtr), n_test=len(Xte), physics_seconds_mean_test=float(np.mean(get('test', 'seconds'))), physics_seconds_total=float(sum(r['seconds'] for r in RUNS.values())))
    sur, out['coverage'] = judge('q_cov'); sur_v, out['volume'] = judge('q_vol')
    json.dump(dict(coverage=sur.to_json(), volume=sur_v.to_json(), bounds=BOUNDS, inputs=SG.INPUTS, levels=SG.LEVELS.tolist()), open(WR / 'chap30_surrogate.json', 'w'))
    # landed share, as a scalar process
    g = SG.GP((Xtr - np.array(BOUNDS)[:, 0]) / np.ptp(np.array(BOUNDS), axis=1), get('train', 'liquid_left')); m, s = g.predict((Xte - np.array(BOUNDS)[:, 0]) / np.ptp(np.array(BOUNDS), axis=1))
    out['liquid_left'] = dict(rms=float(np.sqrt(np.mean((m - get('test', 'liquid_left')) ** 2))), range=[float(get('test', 'liquid_left').min()), float(get('test', 'liquid_left').max())])
    # speed
    t = time.time(); sur.predict(np.repeat(Xte, 50, axis=0)); per = (time.time() - t) / (50 * len(Xte)); out['seconds_per_prediction'] = per; out['speed_up'] = out['physics_seconds_mean_test'] / per
    # the higher-fidelity runs of chapter 28c-R: the eight field passes
    R = json.load(open(WR / 'chap28cR_results.json')); P, S = TR.load(); ids = list(P)
    X8 = np.array([[float(P[i]['wingspan_m']), TR.MASS[P[i]['aircraft']], float(P[i]['speed_km_h']) / 3.6, float(P[i]['flight_height_m']) - 0.6, float(P[i]['weather_wind_m_s']), 7.5, 200.0,
                    float(P[i]['weather_rh_pct']), float(P[i]['weather_temp_C'])] for i in ids])
    inside = [bool(np.all((x >= np.array(BOUNDS)[:, 0]) & (x <= np.array(BOUNDS)[:, 1]))) for x in X8]
    m8, d8 = sur.predict(np.clip(X8, np.array(BOUNDS)[:, 0], np.array(BOUNDS)[:, 1]), 400, seed=2); w8, c8 = SG.width_and_centre(m8); w8d = SG.width_and_centre(d8)[0]
    cards = np.array([R['passes'][i]['measured']['w80_m'] for i in ids])
    hf = {}
    for seed in ('1', '2'):
        w_phys = np.array([R['passes'][i]['model'][f'rr28c|7.5|10|{seed}']['cov_usda']['w80_m'] for i in ids])
        hf[seed] = dict(physics_w80=w_phys.tolist(), within_10pct=int(np.sum(np.abs(w8 / w_phys - 1) <= 0.10)), error_pct=(100 * (w8 / w_phys - 1)).tolist(),
                        physics_count_within_30pct_of_cards=int(np.sum(np.abs(w_phys / cards - 1) <= 0.30)))
    out['field_passes'] = dict(ids=ids, inside_ranges=inside, surrogate_w80=w8.tolist(), surrogate_w80_90=[np.quantile(w8d, 0.05, 0).tolist(), np.quantile(w8d, 0.95, 0).tolist()], cards_w80=cards.tolist(),
                               against_physics=hf, surrogate_count_within_30pct_of_cards=int(np.sum(np.abs(w8 / cards - 1) <= 0.30)))
    # outside the family: the measured (tabulated) spectra of 28c-R, entered by their median alone
    spec = R['spectra']; rows = []
    for i, x in zip(ids, X8):
        case = R['passes'][i]['spectra']['primary']; xx = x.copy(); xx[6] = spec[case]['Dv50'] * 1e6
        wp = float(SG.width_and_centre(sur.predict(np.clip(xx, np.array(BOUNDS)[:, 0], np.array(BOUNDS)[:, 1])))[0][0]); wt = R['passes'][i]['model']['primary|7.5|10|1']['cov_usda']['w80_m']
        rows.append(dict(pass_id=i, spectrum=case, median_um=xx[6], physics_w80=wt, surrogate_w80=wp, error_pct=100 * (wp / wt - 1)))
    out['outside_the_family'] = rows
    c = out['coverage']; f = out['field_passes']
    out['pass'] = dict(E1_width=bool(c['width_within_10pct'] >= 0.80), E2_centre=bool(c['centre_within_1p5m'] >= 0.80), E3_profile=bool(c['profile_max_error_median_m'] <= 2.0),
                       E4_honest_error_bars=bool(0.80 <= c['interval_90_contains'] <= 0.97), E5_better_than_simple=bool(c['rms_width_m']['surrogate'] < min(c['rms_width_m']['nearest_run'], c['rms_width_m']['ridge'])),
                       E6_higher_fidelity=bool(min(hf['1']['within_10pct'], hf['2']['within_10pct']) >= 6),
                       E7_same_conclusion=bool(abs(f['surrogate_count_within_30pct_of_cards'] - hf['1']['physics_count_within_30pct_of_cards']) <= 1), E8_speed=bool(out['speed_up'] >= 1e4))
    json.dump(out, open(WR / 'chap30_results.json', 'w'), indent=1)
    for kind in ('coverage', 'volume'):
        k = out[kind]; print(kind, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in k.items() if a not in ('test', 'length_scales')}); print('   length scales', {a: round(b, 2) for a, b in k['length_scales'].items()})
    print('liquid left', out['liquid_left']); print('speed: physics %.1f s, surrogate %.2e s, x%.0f' % (out['physics_seconds_mean_test'], per, out['speed_up']))
    print('field passes: surrogate', np.round(w8, 1).tolist(), 'physics seed 1', np.round(hf['1']['physics_w80'], 1).tolist(), 'within 10 %:', hf['1']['within_10pct'], hf['2']['within_10pct'], 'inside', inside,
          'count vs cards: surrogate', f['surrogate_count_within_30pct_of_cards'], 'physics', hf['1']['physics_count_within_30pct_of_cards'])
    print('outside family', [(r['pass_id'], r['spectrum'], round(r['error_pct'])) for r in rows]); print('pass', out['pass'])

    fig, ax = plt.subplots(1, 4, figsize=(20, 4.8)); t = c['test']
    a = ax[0]; wt, wp = np.array(t['width_true']), np.array(t['width_pred'])
    a.errorbar(wt, wp, yerr=[wp - np.array(t['lo']), np.array(t['hi']) - wp], fmt='o', ms=3, lw=0.6, color='tab:blue'); lim = [min(wt.min(), wp.min()) - 2, max(wt.max(), wp.max()) + 2]
    a.plot(lim, lim, 'k-', lw=0.8); a.plot(lim, 1.1 * np.array(lim), 'k:', lw=0.6); a.plot(lim, 0.9 * np.array(lim), 'k:', lw=0.6)
    a.set_xlabel('physics run: width W80 (m)'); a.set_ylabel('surrogate, with its 90 % interval'); a.set_title(f"60 test runs: within 10 % on {100 * c['width_within_10pct']:.0f} %; interval holds {100 * c['interval_90_contains']:.0f} %", fontsize=9); a.grid(alpha=.3)
    a = ax[1]; a.plot(t['centre_true'], t['centre_pred'], 'o', ms=3, color='tab:green'); lim = [min(t['centre_true']) - 1, max(t['centre_true']) + 1]; a.plot(lim, lim, 'k-', lw=0.8)
    a.set_xlabel('physics run: centre (m)'); a.set_ylabel('surrogate'); a.set_title(f"centre within 1.5 m on {100 * c['centre_within_1p5m']:.0f} %", fontsize=9); a.grid(alpha=.3)
    a = ax[2]; names = ['surrogate', 'nearest_run', 'ridge']; a.bar(range(3), [c['rms_width_m'][n] for n in names], color=['tab:blue', '0.6', '0.6']); a.axhline(c['physics_scatter_between_seeds']['width_rms_m'], color='r', ls='--', lw=1)
    a.text(2.4, c['physics_scatter_between_seeds']['width_rms_m'], ' physics run to run', color='r', fontsize=7, ha='right', va='bottom'); a.set_xticks(range(3)); a.set_xticklabels(['surrogate', 'nearest run', 'ridge'])
    a.set_ylabel('RMS error of W80 (m)'); a.set_title('against two simple predictors', fontsize=9); a.grid(alpha=.3, axis='y')
    a = ax[3]; x = np.arange(8); a.bar(x - 0.27, cards, 0.27, color='0.8', label='cards'); a.bar(x, hf['1']['physics_w80'], 0.27, color='tab:orange', label='physics, 80,000 drops')
    a.bar(x + 0.27, w8, 0.27, color='tab:blue', label='surrogate'); a.set_xticks(x); a.set_xticklabels([i.replace('M18B_', 'M-18B ').replace('T510G_', 'Thrush ') for i in ids], rotation=30, fontsize=7)
    a.set_ylabel('W80 (m)'); a.legend(fontsize=7); a.set_title('the eight field passes of 28c-R (stain rule repaired)', fontsize=9); a.grid(alpha=.3, axis='y')
    fig.suptitle('Chapter 30: a surrogate of the spray model against physics runs it never saw', fontsize=11); fig.tight_layout(); fig.savefig(WR / 'chap30_surrogate.png', dpi=110)
