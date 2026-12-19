"""
test_inference
    - chapter 30: what the cards say about the inputs nobody recorded for the
      eight field passes of Zhang et al. (2015), with the surrogate of
      chapter 29 standing in for the spray model. Plan:
      water_release/chap30_plan.json. Writes chap30_results.json and
      chap30_inference.png.

    usage: python tools/test_inference.py
"""
import os, sys, json
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG, infer_inputs as IN
import test_rotary_patterns as TR

WR = ROOT / 'water_release'
PLAN = json.load(open(WR / 'chap30_plan.json'))
SUR = SG.Surrogate.from_json(json.load(open(WR / 'chap29_surrogate.json'))['coverage'])
BOUNDS = np.array(json.load(open(WR / 'chap29_surrogate.json'))['bounds'])
P, S = TR.load(); IDS = list(P); AIRCRAFT = {'M-18B': IDS[:4], 'Thrush 510G': IDS[4:]}
norm = lambda lw: np.exp(lw - logsumexp(lw))


def known_inputs(pid, mass=None):
    p = P[pid]; x = [float(p['wingspan_m']), mass or TR.MASS[p['aircraft']], float(p['speed_km_h']) / 3.6, float(p['flight_height_m']) - 0.6, float(p['weather_wind_m_s']), float(p['weather_rh_pct']), float(p['weather_temp_C'])]
    lo, hi = BOUNDS[[0, 1, 2, 3, 4, 7, 8]].T
    return np.clip(x, lo, hi).tolist()


def build(mass_scale=1.0, sur=SUR):
    return {i: IN.Pass(sur, known_inputs(i, TR.MASS[P[i]['aircraft']] * mass_scale), S[i][:, 0], S[i][:, 1]) for i in IDS}


def drop_size_posterior(passes, use):
    """log posterior over (drop size of the M-18B, of the Thrush, scatter), from the passes listed in `use`"""
    lm = sum(passes[i].M for i in AIRCRAFT['M-18B'] if i in use) if any(i in use for i in AIRCRAFT['M-18B']) else np.zeros((len(IN.D_GRID), len(IN.SIG)))
    lt = sum(passes[i].M for i in AIRCRAFT['Thrush 510G'] if i in use) if any(i in use for i in AIRCRAFT['Thrush 510G']) else np.zeros((len(IN.D_GRID), len(IN.SIG)))
    return lm[:, None, :] + lt[None, :, :]


def synthetic(n=60, seed=7):
    """B1: cards made from runs of the spray model itself, with a hidden drop size, angle sign and offset"""
    runs = json.load(open(WR / 'chap29_runs.json')); rng = np.random.default_rng(seed); st = np.arange(-30.0, 39.1, 3.0); rows = []
    for k in range(n):
        r = runs[f'test_{k:03d}']; x = r['x']; sign = rng.choice([-1.0, 1.0]); off = float(np.clip(rng.normal(0, 5), -20, 20))
        Pt = IN.with_tails(np.array(r['q_cov'])); sh = IN.cell_shares(Pt, st, sign, off); A = 2.0 * len(st) / max(sh.sum(), 1e-9)
        cards = IN.simulate_cards(sh, A, 0.5, rng)
        ps = IN.Pass(SUR, [x[0], x[1], x[2], x[3], x[4], x[7], x[8]], st, cards)
        wd = norm(ps.M).sum(1); d = IN.interval(IN.D_GRID, wd)
        w = norm(ps.joint); cen = ps.centre_grid(); c = IN.interval(np.repeat(cen[..., None], len(IN.SIG), -1).ravel(), w.ravel())
        true_c = sign * float(np.array(r['q_cov']).mean()) + off
        rows.append(dict(true_d=x[6], d_lo=d[0], d_med=d[1], d_hi=d[2], d_inside=bool(d[0] <= x[6] <= d[2]), true_centre=true_c, c_lo=c[0], c_med=c[1], c_hi=c[2], c_inside=bool(c[0] <= true_c <= c[2])))
    return rows


def predict_w80(passes, pid, logw, A, n=3000, seed=0, fixed_d=None):
    """the W80 a card line would show for pass pid, drop size and scatter drawn from logw (which did not use this pass); angle and offset from their priors"""
    rng = np.random.default_rng(seed); ps = passes[pid]; ac = 0 if pid in AIRCRAFT['M-18B'] else 1
    w = norm(logw).sum(1 - ac) if True else None                                  # (this aircraft's drop size, scatter)
    flat = rng.choice(w.size, n, p=w.ravel()); i, m = np.unravel_index(flat, w.shape)
    if fixed_d is not None: i[:] = int(np.argmin(np.abs(IN.D_GRID - fixed_d)))
    j = rng.integers(0, len(IN.ANG), n); k = rng.choice(len(IN.OFF), n, p=np.exp(IN.LOG_PRIOR_OFF))
    out = np.array([IN.w80_cards(ps.stations, IN.simulate_cards(ps.S[i[t], j[t], k[t]], A / max(ps.S[i[t], j[t], k[t]].mean(), 1e-9), IN.SIG[m[t]], rng)) for t in range(n)])
    return out


if __name__ == '__main__':
    out = dict(plan=PLAN, grids=dict(drop_size_um=IN.D_GRID.tolist(), signed_angle_deg=IN.ANG.tolist(), offset_m=IN.OFF.tolist(), scatter=IN.SIG.tolist()))
    print('B1: synthetic cards from the spray model', flush=True)
    syn = synthetic(); out['B1_synthetic'] = dict(rows=syn, drop_size_inside=float(np.mean([r['d_inside'] for r in syn])), centre_inside=float(np.mean([r['c_inside'] for r in syn])),
                                                 drop_size_interval_width_median_um=float(np.median([r['d_hi'] - r['d_lo'] for r in syn])), drop_size_error_median_um=float(np.median([abs(r['d_med'] - r['true_d']) for r in syn])),
                                                 centre_interval_width_median_m=float(np.median([r['c_hi'] - r['c_lo'] for r in syn])), centre_error_median_m=float(np.median([abs(r['c_med'] - r['true_centre']) for r in syn])))
    print('the eight passes', flush=True)
    passes = build(); full = drop_size_posterior(passes, IDS); wf = norm(full)
    post = {}
    for a, (name, ids) in enumerate(AIRCRAFT.items()):
        w = wf.sum((1 - a, 2)); lo, med, hi = IN.interval(IN.D_GRID, w)
        each = {i: IN.interval(IN.D_GRID, norm(passes[i].M).sum(1)) for i in ids}
        post[name] = dict(lo=lo, median=med, hi=hi, density=w.tolist(), narrowing=float((hi - lo) / 180.0), each_pass_alone=each)
    sig = wf.sum((0, 1)); out['drop_size'] = post; out['scatter'] = dict(posterior=sig.tolist(), median=float(IN.SIG[np.searchsorted(np.cumsum(sig), 0.5)]))
    # per pass, given everything: angle, offset, their sum (the shift), and the fit to the cards
    rng = np.random.default_rng(1); per = {}; inside_all = []
    for i in IDS:
        ps = passes[i]; ac = 0 if i in AIRCRAFT['M-18B'] else 1; w_ds = np.log(np.clip(wf.sum(1 - ac), 1e-300, None))
        di, aj, ok, sm = ps.sample(w_ds, 3000, rng); cen = ps.centre_grid()[di, aj, ok]; one = np.ones(len(di))
        sim = np.array([IN.simulate_cards(ps.S[di[t], aj[t], ok[t]], ps.A[di[t], aj[t], ok[t], sm[t]], IN.SIG[sm[t]], rng) for t in range(len(di))])
        lo, hi = np.quantile(sim, 0.05, 0), np.quantile(sim, 0.95, 0); ins = (ps.cards >= lo) & (ps.cards <= hi); inside_all += ins.tolist()
        per[i] = dict(angle_deg=IN.interval(IN.ANG[aj], one), offset_m=IN.interval(IN.OFF[ok], one), centre_m=IN.interval(cen, one), measured_centre_m=TR.centroid(ps.stations, ps.cards),
                      angle_offset_correlation=float(np.corrcoef(IN.ANG[aj], IN.OFF[ok])[0, 1]), cards_inside_90=float(ins.mean()), band_lo=lo.tolist(), band_hi=hi.tolist(), band_median=np.median(sim, 0).tolist(),
                      stations=ps.stations.tolist(), cards=ps.cards.tolist(), amount=float(np.median(ps.A[di, aj, ok, sm] * ps.S[di, aj, ok].mean(-1))))
    out['passes'] = per; out['B4_cards_inside'] = float(np.mean(inside_all))
    # B2, B3: each pass predicted from the other three of its aircraft
    R = json.load(open(WR / 'chap28cR_results.json')); loo = {}
    for i in IDS:
        ids = AIRCRAFT[P[i]['aircraft']]; others = [j for j in ids if j != i]
        logw = drop_size_posterior(passes, others); A = float(np.mean([per[j]['amount'] for j in others]))
        w = predict_w80(passes, i, logw, A, seed=3); w200 = predict_w80(passes, i, logw, A, seed=3, fixed_d=200.0)
        meas = TR.w80(S[i][:, 0], S[i][:, 1], 3.0); ac = 0 if i in AIRCRAFT['M-18B'] else 1; dpost = IN.interval(IN.D_GRID, norm(logw).sum((1 - ac, 2)))
        loo[i] = dict(measured_w80=meas, predicted=[float(np.quantile(w, q)) for q in (0.05, 0.5, 0.95)], inside=bool(np.quantile(w, 0.05) <= meas <= np.quantile(w, 0.95)), drop_size_from_others=dpost,
                      assumed_200_same_machinery=float(np.median(w200)), repair_only_28cR=R['passes'][i]['model']['rr28c|7.5|10|1']['cov_usda']['w80_m'])
    e_loo = [abs(v['predicted'][1] - v['measured_w80']) for v in loo.values()]; e_28 = [abs(v['repair_only_28cR'] - v['measured_w80']) for v in loo.values()]; e_200 = [abs(v['assumed_200_same_machinery'] - v['measured_w80']) for v in loo.values()]
    out['leave_one_out'] = dict(passes=loo, inside=int(sum(v['inside'] for v in loo.values())), median_error_m=float(np.median(e_loo)), median_error_repair_only_28cR_m=float(np.median(e_28)),
                                median_error_assumed_200_same_machinery_m=float(np.median(e_200)), interval_width_median_m=float(np.median([v['predicted'][2] - v['predicted'][0] for v in loo.values()])))
    # sensitivities: mass, and the surrogate's own error
    sens = {}
    for label, ms in (('mass_minus_15pct', 0.857), ('mass_plus_15pct', 1.143)):
        pf = norm(drop_size_posterior(build(ms), IDS)); sens[label] = {name: IN.interval(IN.D_GRID, pf.sum((1 - a, 2))) for a, name in enumerate(AIRCRAFT)}
    acc = 0
    for s_ in range(8):                                                             # eight draws of the surrogate's components, shifted by their spread
        rng2 = np.random.default_rng(100 + s_)
        class Shifted:
            def __init__(self, z): self.z = z
            def predict(self, X):
                m, d = SUR.predict(X, 1, seed=int(self.z)); return d[0]
        acc = acc + norm(drop_size_posterior(build(1.0, Shifted(rng2.integers(1 << 30))), IDS))
    acc = acc / 8; sens['surrogate_error_included'] = {name: IN.interval(IN.D_GRID, acc.sum((1 - a, 2))) for a, name in enumerate(AIRCRAFT)}
    out['sensitivity'] = sens
    out['wind_tunnel_cases_um'] = {k: 1e6 * v['Dv50'] for k, v in R['spectra'].items()}
    b1 = out['B1_synthetic']; lo_ = out['leave_one_out']
    out['pass'] = dict(B1_method_recovers_known_inputs=bool(0.80 <= b1['drop_size_inside'] <= 1.0 and 0.80 <= b1['centre_inside'] <= 1.0), B2_predicts_a_pass_it_did_not_use=bool(lo_['inside'] >= 6),
                       B3_better_than_an_assumed_spectrum=bool(lo_['median_error_m'] <= lo_['median_error_repair_only_28cR_m']), B4_cards_fit_the_estimate=bool(out['B4_cards_inside'] >= 0.80))
    json.dump(out, open(WR / 'chap30_results.json', 'w'), indent=1)
    print('B1', {k: round(v, 2) for k, v in b1.items() if k != 'rows'})
    for name, v in post.items(): print(name, 'drop size 90 %%: %.0f - %.0f - %.0f um   width of interval / prior %.2f   each pass alone' % (v['lo'], v['median'], v['hi'], v['narrowing']), {k: tuple(round(x) for x in e) for k, e in v['each_pass_alone'].items()})
    print('scatter', np.round(sig, 2).tolist())
    for i, v in per.items(): print(i, 'angle', v['angle_deg'], 'offset', v['offset_m'], 'centre', tuple(round(x, 1) for x in v['centre_m']), 'measured %.1f' % v['measured_centre_m'], 'corr %.2f' % v['angle_offset_correlation'], 'cards inside %.2f' % v['cards_inside_90'])
    for i, v in loo.items(): print(i, 'LOO measured %.1f predicted %.1f (%.1f-%.1f) %s | D from others %s | assumed 200: %.1f | 28c-R %.1f' % (v['measured_w80'], v['predicted'][1], v['predicted'][0], v['predicted'][2], v['inside'], tuple(round(x) for x in v['drop_size_from_others']), v['assumed_200_same_machinery'], v['repair_only_28cR']))
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in lo_.items() if k != 'passes'}); print('B4', out['B4_cards_inside']); print('sens', sens); print('pass', out['pass'])

    fig = plt.figure(figsize=(20, 9)); gs = fig.add_gridspec(2, 5)
    for a, (name, v) in enumerate(post.items()):
        ax = fig.add_subplot(gs[a, 0]); ax.fill_between(IN.D_GRID, v['density'], color='tab:blue', alpha=.5, label='all four passes'); ax.axhline(1 / len(IN.D_GRID), color='0.5', ls=':', label='prior')
        for k, x in out['wind_tunnel_cases_um'].items():
            if 100 <= x <= 300: ax.axvline(x, color='tab:red', lw=0.8); ax.text(x, ax.get_ylim()[1] * 0.92, k, color='tab:red', fontsize=7, rotation=90, va='top')
        ax.set_title(f"{name}: median drop size {v['median']:.0f} um (90 %: {v['lo']:.0f} to {v['hi']:.0f})", fontsize=9); ax.set_xlabel('median drop size (um)'); ax.legend(fontsize=7)
    for n_, i in enumerate(IDS):
        v = per[i]; ax = fig.add_subplot(gs[n_ // 4, 1 + n_ % 4]); y = np.array(v['stations'])
        ax.fill_between(y, v['band_lo'], v['band_hi'], color='tab:blue', alpha=.25, label='90 % of what cards would read'); ax.plot(y, v['band_median'], color='tab:blue', lw=1.2)
        ax.plot(y, v['cards'], 'ko', ms=3, label='cards'); L = loo[i]
        ax.set_title(f"{i.replace('_', ' pass ')}: offset {v['offset_m'][1]:+.0f} m, angle {v['angle_deg'][1]:+.0f} deg; W80 {L['measured_w80']:.0f} m, predicted from the others {L['predicted'][1]:.0f} ({L['predicted'][0]:.0f}-{L['predicted'][2]:.0f})", fontsize=7.5)
        ax.grid(alpha=.3)
        if n_ == 0: ax.legend(fontsize=7)
    fig.suptitle('Chapter 30: what the cards say about the inputs nobody recorded (conditional on the spray model, through its surrogate)', fontsize=11); fig.tight_layout(); fig.savefig(WR / 'chap30_inference.png', dpi=105)
