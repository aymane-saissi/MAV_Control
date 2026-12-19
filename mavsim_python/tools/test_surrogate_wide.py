"""
test_surrogate_wide
    - chapter 33: fit the wider surrogate (twelve inputs) and judge it on new
      test runs, on runs of chapter 28c-R that were outside the old family,
      on runs with one input pushed outside its range, and on the test runs
      of chapter 29. Plan: water_release/chap33_plan.json. Needs
      water_release/chap33_runs.json (tools/make_surrogate_runs_wide.py).
      Writes chap33_results.json, chap33_surrogate.json and chap33_surrogate.png.

      Inputs are never clipped to the trained ranges here: the surrogate is
      asked at the inputs as they are, and the check says when they are
      outside.

    usage: python tools/test_surrogate_wide.py
"""
import os, sys, json, time, csv
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG
from water_release.spray_boom import rosin_rammler
import test_rotary_patterns as TR

WR = ROOT / 'water_release'
PLAN = json.load(open(WR / 'chap33_plan.json')); P29 = json.load(open(WR / 'chap29_plan.json'))
BOUNDS = [P29['inputs_and_ranges'][k] for k in SG.INPUTS] + [[2.0, 4.5], [6.0, 14.0], [0.60, 0.90]]
OLD_MEDIAN = rosin_rammler(0.5, 1.6)['Dv50']          # chapter 29 set Dv10 and Dv90 from its 'median' input; the true median is this many times it
KING_HALF = 5.0                                       # outermost cage of the King et al. layout, m from the centre line


def old_slice(X9):
    """runs of chapter 29 as points of the twelve-input family: true median, spread 3.2, ten heads, outer head at 0.78"""
    X = np.column_stack((np.asarray(X9, float), np.full(len(X9), 3.2), np.full(len(X9), 10.0), np.full(len(X9), 0.78))); X[:, 6] *= OLD_MEDIAN
    return X


def cdfs():
    C = {}
    for r in csv.DictReader(open(WR / 'agri' / 'au5000' / 'AU5000_water_volume_cdf.csv')):
        C.setdefault(r['case_id'], []).append((float(r['upper_um']), float(r['cumulative_volume_pct'])))
    return {k: SG.describe_spectrum([a for a, _ in v], [b for _, b in v]) for k, v in C.items()}


def flags(X, mismatch=None):
    return [SG.unsupported(x, BOUNDS, spectrum_mismatch=None if mismatch is None else mismatch[i]) for i, x in enumerate(X)]


def against(sur, X, Q, seed):
    """the surrogate against physics rows Q (quantile positions) or widths Q (1-D)"""
    mean, draws = sur.predict(X, 400, seed=seed); w_p, c_p = SG.width_and_centre(mean); w_d = SG.width_and_centre(draws)[0]
    lo, hi = np.quantile(w_d, 0.05, axis=0), np.quantile(w_d, 0.95, axis=0); Q = np.asarray(Q, float)
    w_t, c_t = SG.width_and_centre(Q) if Q.ndim == 2 else (Q, None)
    out = dict(width_true=w_t.tolist(), width_pred=w_p.tolist(), lo=lo.tolist(), hi=hi.tolist(), error_pct=(100 * (w_p / w_t - 1)).tolist(), within_10pct=float(np.mean(np.abs(w_p / w_t - 1) <= 0.10)),
               interval_90_contains=float(np.mean((w_t >= lo) & (w_t <= hi))), interval_90_mean_half_width_m=float(np.mean(hi - lo) / 2), rms_width_m=float(np.sqrt(np.mean((w_p - w_t) ** 2))),
               width_error_pct_median=float(100 * np.median(np.abs(w_p / w_t - 1))))
    if c_t is not None:
        out.update(centre_true=c_t.tolist(), centre_pred=c_p.tolist(), centre_within_1p5m=float(np.mean(np.abs(c_p - c_t) <= 1.5)), centre_error_m_median=float(np.median(np.abs(c_p - c_t))),
                   profile_max_error_median_m=float(np.median(np.abs(mean - Q).max(1))))
    return out


if __name__ == '__main__':
    RUNS = json.load(open(WR / 'chap33_runs.json')); R29 = json.load(open(WR / 'chap29_runs.json'))
    get = lambda R, pre, k: np.array([R[n][k] for n in sorted(R) if n.startswith(pre)])
    Xtr = np.vstack((get(RUNS, 'train', 'x'), old_slice(get(R29, 'train', 'x')))); Xte = get(RUNS, 'test', 'x'); Xout = get(RUNS, 'outside', 'x'); X29 = old_slice(get(R29, 'test', 'x'))
    pushed = [RUNS[n]['pushed'] for n in sorted(RUNS) if n.startswith('outside')]
    out = dict(plan=PLAN, bounds=BOUNDS, n_train=len(Xtr), n_train_new=int(len(get(RUNS, 'train', 'x'))), n_test=len(Xte), n_outside=len(Xout), old_median_factor=OLD_MEDIAN,
               physics_seconds_total=float(sum(r['seconds'] for r in RUNS.values())), physics_seconds_mean_test=float(np.mean(get(RUNS, 'test', 'seconds'))))
    sur = {}
    for kind in ('q_cov', 'q_vol'):
        t = time.time(); sur[kind] = SG.Surrogate(BOUNDS).fit(Xtr, np.vstack((get(RUNS, 'train', kind), get(R29, 'train', kind)))); out[f'fit_seconds_{kind}'] = time.time() - t; print(kind, 'fitted in %.0f s' % out[f'fit_seconds_{kind}'], flush=True)
    S = sur['q_cov']
    json.dump(dict(coverage=S.to_json(), volume=sur['q_vol'].to_json(), bounds=BOUNDS, inputs=SG.INPUTS_WIDE, levels=SG.LEVELS.tolist()), open(WR / 'chap33_surrogate.json', 'w'))
    out['components'] = len(S.gps); out['length_scales'] = dict(zip(SG.INPUTS_WIDE, S.length_scales().tolist()))
    out['test'] = against(S, Xte, get(RUNS, 'test', 'q_cov'), 1); out['test_volume'] = {k: v for k, v in against(sur['q_vol'], Xte, get(RUNS, 'test', 'q_vol'), 1).items() if not isinstance(v, list)}
    out['old_test_runs'] = against(S, X29, get(R29, 'test', 'q_cov'), 3)
    # one input pushed outside
    o = against(S, Xout, get(RUNS, 'outside', 'q_cov'), 2); f_out = flags(Xout); f_te = flags(Xte); o['pushed'] = pushed; o['flagged'] = [bool(f) for f in f_out]; o['reasons'] = f_out
    lo_, hi_ = np.array(BOUNDS, float).T; oc = against(S, np.clip(Xout, lo_, hi_), get(RUNS, 'outside', 'q_cov'), 2)
    o['if_inputs_were_clipped_instead'] = {k: v for k, v in oc.items() if not isinstance(v, list)}
    e = np.abs(np.array(o['error_pct'])); wt, lo, hi = np.array(o['width_true']), np.array(o['lo']), np.array(o['hi'])
    o['by_input'] = {n: dict(runs=int(sum(p == n for p in pushed)), error_pct_median=float(np.median(e[[p == n for p in pushed]])), interval_contains=int(np.sum(((wt >= lo) & (wt <= hi))[[p == n for p in pushed]]))) for n in SG.INPUTS_WIDE}
    out['outside'] = o; out['flags'] = dict(outside_flagged=int(sum(map(bool, f_out))), test_flagged=int(sum(map(bool, f_te))))
    # runs of chapter 28c-R outside the old family: measured spectra, and the King layout
    R = json.load(open(WR / 'chap28cR_results.json')); P, _ = TR.load(); ids = list(P); D = cdfs(); out['wind_tunnel_spectra'] = D
    base = lambda i: [float(P[i]['wingspan_m']), TR.MASS[P[i]['aircraft']], float(P[i]['speed_km_h']) / 3.6, float(P[i]['flight_height_m']) - 0.6, float(P[i]['weather_wind_m_s']), 7.5, 0.0,
                      float(P[i]['weather_rh_pct']), float(P[i]['weather_temp_C'])]
    rr = rosin_rammler(100e-6, 320e-6); RR = dict(median_um=rr['Dv50'] * 1e6, spread=3.2, mismatch=0.0)
    def group(rows):
        X = []; mm = []; wt = []; names = []
        for i, sp, heads, outer, key in rows:
            d = RR if sp == 'rr28c' else D[sp]; x = base(i); x[6] = d['median_um']; X.append(x + [d['spread'], heads, outer]); mm.append(d['mismatch']); wt.append(R['passes'][i]['model'][key]['cov_usda']['w80_m']); names.append(f'{i} {sp}')
        X = np.array(X); g = against(S, X, np.array(wt), 4); g.update(names=names, inputs=X.tolist(), spectrum_mismatch=mm, reasons=flags(X, mm), count_within_10pct=int(round(g['within_10pct'] * len(wt)))); return g
    out['measured_spectra'] = group([(i, R['passes'][i]['spectra']['primary'], 10.0, 0.78, 'primary|7.5|10|1') for i in ids])
    thr = [i for i in ids if i.startswith('T510G')]
    out['king_layout'] = group([(i, R['passes'][i]['spectra']['primary'] if c == 'primary' else 'rr28c', 10.0, KING_HALF / (float(P[i]['wingspan_m']) / 2), f'{c}|7.5|king|1') for i in thr for c in ('primary', 'rr28c')])
    out['head_count_runs'] = group([(i, R['passes'][i]['spectra']['primary'], float(h), 0.78, f'primary|7.5|{h}|1') for i in ids for h in (8, 14)])        # also reported, not a mark
    t = time.time(); S.predict(np.repeat(Xte, 20, axis=0)); out['seconds_per_prediction'] = (time.time() - t) / (20 * len(Xte)); out['speed_up'] = out['physics_seconds_mean_test'] / out['seconds_per_prediction']
    T = out['test']
    out['pass'] = dict(X1_width=bool(T['within_10pct'] >= 0.80), X2_centre=bool(T['centre_within_1p5m'] >= 0.80), X3_error_bars=bool(0.80 <= T['interval_90_contains'] <= 0.97),
                       X4_measured_spectra_and_layouts=bool(out['measured_spectra']['count_within_10pct'] >= 6 and out['king_layout']['count_within_10pct'] >= 6),
                       X5_flags=bool(out['flags']['outside_flagged'] == len(Xout) and out['flags']['test_flagged'] <= 0.05 * len(Xte)), X6_error_bars_outside=bool(o['interval_90_contains'] >= 0.70),
                       X7_nothing_lost=bool(out['old_test_runs']['within_10pct'] >= 0.80))
    json.dump(out, open(WR / 'chap33_results.json', 'w'), indent=1)
    short = lambda d: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items() if not isinstance(v, (list, dict))}
    for k in ('test', 'test_volume', 'old_test_runs', 'outside', 'measured_spectra', 'king_layout', 'head_count_runs'): print(k, short(out[k]))
    print('outside if clipped', short(o['if_inputs_were_clipped_instead'])); print('by input', o['by_input']); print('flags', out['flags'])
    print('length scales', {k: round(v, 2) for k, v in out['length_scales'].items()}); print('spectra', {k: {a: round(b, 2) for a, b in v.items()} for k, v in D.items()})
    for k in ('measured_spectra', 'king_layout'): print(k, [(n, round(e_), bool(r)) for n, e_, r in zip(out[k]['names'], out[k]['error_pct'], out[k]['reasons'])])
    print('speed x%.0f' % out['speed_up']); print('pass', out['pass'])

    fig, ax = plt.subplots(1, 4, figsize=(21, 4.9))
    def scatter(a, d, colour, title):
        wt, wp = np.array(d['width_true']), np.array(d['width_pred']); a.errorbar(wt, wp, yerr=[np.clip(wp - np.array(d['lo']), 0, None), np.clip(np.array(d['hi']) - wp, 0, None)], fmt='o', ms=3, lw=0.6, color=colour)
        lim = [min(wt.min(), wp.min()) - 2, max(wt.max(), wp.max()) + 2]; a.plot(lim, lim, 'k-', lw=0.8); a.plot(lim, 1.1 * np.array(lim), 'k:', lw=0.6); a.plot(lim, 0.9 * np.array(lim), 'k:', lw=0.6)
        a.set_xlabel('physics run: width W80 (m)'); a.set_ylabel('surrogate, with its 90 % interval'); a.set_title(title, fontsize=9); a.grid(alpha=.3)
    scatter(ax[0], T, 'tab:blue', f"80 new test runs: within 10 % on {100 * T['within_10pct']:.0f} %; interval holds {100 * T['interval_90_contains']:.0f} %")
    scatter(ax[1], o, 'tab:red', f"40 runs with one input outside its range: within 10 % on {100 * o['within_10pct']:.0f} %; interval holds {100 * o['interval_90_contains']:.0f} %; flagged {out['flags']['outside_flagged']}/40")
    a = ax[2]; m, k = out['measured_spectra'], out['king_layout']; n = len(m['names']) + len(k['names']); x = np.arange(n); wt = np.array(m['width_true'] + k['width_true']); wp = np.array(m['width_pred'] + k['width_pred'])
    a.bar(x - 0.2, wt, 0.4, color='tab:orange', label='physics, 80,000 drops'); a.bar(x + 0.2, wp, 0.4, color='tab:blue', label='surrogate'); a.axvline(len(m['names']) - 0.5, color='k', lw=0.6)
    a.set_xticks(x); a.set_xticklabels([s.replace('M18B_', 'M-18B ').replace('T510G_', 'Thrush ') for s in m['names'] + k['names']], rotation=60, fontsize=6, ha='right'); a.set_ylabel('W80 (m)'); a.legend(fontsize=7)
    a.set_title(f"measured spectra ({m['count_within_10pct']}/8 within 10 %) | King layout ({k['count_within_10pct']}/8)", fontsize=9); a.grid(alpha=.3, axis='y')
    a = ax[3]; ls = out['length_scales']; a.barh(range(12), [1 / ls[n_] for n_ in SG.INPUTS_WIDE], color=['tab:blue'] * 9 + ['tab:green'] * 3); a.set_yticks(range(12)); a.set_yticklabels([n_.replace('_', ' ') for n_ in SG.INPUTS_WIDE], fontsize=7); a.invert_yaxis()
    a.set_xlabel('1 / length scale (larger = matters more)'); a.set_title('which inputs matter; the three new ones in green', fontsize=9); a.grid(alpha=.3, axis='x')
    fig.suptitle('Chapter 33: a wider surrogate against physics runs it never saw, inside and outside what it was trained on', fontsize=11); fig.tight_layout(); fig.savefig(WR / 'chap33_surrogate.png', dpi=110)
