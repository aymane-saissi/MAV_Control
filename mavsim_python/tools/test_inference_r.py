"""
test_inference_r
    - chapter 30-R: the estimation of chapter 30 with its four repairs (leak
      removed, zero readings as 'below detection', the surrogate's own error
      carried through, intervals recalibrated on separate cases). Plan:
      water_release/chap30R_plan.json. Writes chap30R_results.json and
      chap30R_inference.png. About 40 minutes on 4 cores; each finished
      case is saved in water_release/chap30R_runs/ (or $CHAP30R_CACHE).

    usage: python tools/test_inference_r.py
"""
import os, sys, json, pickle
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG, infer_inputs_r as IR
from water_release.parallel import run_cases
import test_rotary_patterns as TR

WR = ROOT / 'water_release'
PLAN = json.load(open(WR / 'chap30R_plan.json'))
CACHE = Path(os.environ.get('CHAP30R_CACHE', WR / 'chap30R_runs'))
_D = json.load(open(WR / 'chap33_surrogate.json')); SUR = SG.Surrogate.from_json(_D['coverage']); BOUNDS = _D['bounds']
P, S = TR.load(); IDS = list(P); AIRCRAFT = {'M-18B': IDS[:4], 'Thrush 510G': IDS[4:]}
OLD_MEDIAN = 1.0174187314140013                       # chapter 29's 'median' input times this is the true median (chapter 33)
STATIONS = np.arange(-30.0, 39.1, 3.0)
norm = lambda lw: np.exp(lw - logsumexp(lw))
SLICE = (3.2, 10.0, 0.78)                             # spread, heads, outer head: the values chapter 29 fixed


def cached(key, make):
    f = CACHE / f'{key}.pkl'
    if f.exists():
        return pickle.load(open(f, 'rb'))
    out = make(); CACHE.mkdir(exist_ok=True); pickle.dump(out, open(f, 'wb'))
    return out


def synthetic_case(which, k):
    """cards made from one run of the spray model, with a hidden drop size, wind side and offset; estimated alone, three ways"""
    def make():
        if which == 'calibration':
            r = json.load(open(WR / 'chap29_runs.json'))[f'test_{k:03d}']; x = list(r['x']) + list(SLICE); x[6] *= OLD_MEDIAN; seed = 7000 + k
        else:
            r = json.load(open(WR / 'chap33_runs.json'))[f'test_{k:03d}']; x = list(r['x']); seed = 33000 + k
        rng = np.random.default_rng(seed); sign = rng.choice([-1.0, 1.0]); off = float(np.clip(rng.normal(0, 5), -20, 20)); q = np.array(r['q_cov'])
        sh = IR.cell_shares(IR.with_tails(q), STATIONS, sign, off); cards = IR.simulate_cards(sh, 2.0 * len(STATIONS) / max(sh.sum(), 1e-9), 0.5, rng)
        known = [x[0], x[1], x[2], x[3], x[4], x[7], x[8], x[9], x[10], x[11]]; true_c = sign * float(q.mean()) + off
        row = dict(which=which, k=k, true_d=x[6], true_centre=true_c, cards_below_detection=int(np.sum(cards <= IR.DETECT)), unsupported=SG.unsupported(x, BOUNDS))
        def estimate(ps, t):
            J = ps.joint(t); w = norm(J); d = IR.interval(IR.D_GRID, w.sum((1, 2, 3, 4))); cen = ps.centre_grid(); c = IR.interval(cen.ravel(), w.sum((3, 4)).ravel())
            return dict(d=d, c=c, d_inside=bool(d[0] <= x[6] <= d[2]), c_inside=bool(c[0] <= true_c <= c[2]))
        row['as_chapter_30'] = estimate(IR.Pass(SUR, known, STATIONS, cards, draws=0, censor=False, bg=[0.0]), 1.0)
        row['zero_readings_repaired'] = estimate(IR.Pass(SUR, known, STATIONS, cards, draws=0), 1.0)
        ps = IR.Pass(SUR, known, STATIONS, cards, draws=8, seed=seed); row['all_repairs'] = {str(t): estimate(ps, t) for t in IR.T_GRID}
        return row
    return cached(f'{which}_{k:03d}', make)


def known_inputs(pid, mass_scale=1.0, spread=SLICE[0], heads=SLICE[1], outer=SLICE[2]):
    p = P[pid]
    return [float(p['wingspan_m']), TR.MASS[p['aircraft']] * mass_scale, float(p['speed_km_h']) / 3.6, float(p['flight_height_m']) - 0.6, float(p['weather_wind_m_s']), float(p['weather_rh_pct']), float(p['weather_temp_C']), spread, heads, outer]


def real_pass(pid, label, mass_scale=1.0, spread=SLICE[0], outer=SLICE[2], full=False):
    """one field pass: the whole Pass (full) or only its (drop size, scatter) marginal at every tempering factor"""
    def make():
        ps = IR.Pass(SUR, known_inputs(pid, mass_scale, spread, SLICE[1], outer), S[pid][:, 0], S[pid][:, 1], draws=8, seed=IDS.index(pid))
        return ps if full else {t: ps.M(t) for t in IR.T_GRID}
    return cached(f'{pid}_{label}', make)


def drop_size_posterior(Ms, use):
    """log posterior over (drop size of the M-18B, of the Thrush, scatter) from the passes listed in `use`; Ms = pass id -> (drop size, scatter) marginal"""
    z = np.zeros((len(IR.D_GRID), len(IR.SIG)))
    lm = sum((Ms[i] for i in AIRCRAFT['M-18B'] if i in use), z); lt = sum((Ms[i] for i in AIRCRAFT['Thrush 510G'] if i in use), z)
    return lm[:, None, :] + lt[None, :, :]


def coverage(rows, stage, t=None):
    g = lambda r: r[stage] if t is None else r[stage][str(t)]
    return dict(drop_size_inside=float(np.mean([g(r)['d_inside'] for r in rows])), centre_inside=float(np.mean([g(r)['c_inside'] for r in rows])),
                drop_size_interval_width_median_um=float(np.median([g(r)['d'][2] - g(r)['d'][0] for r in rows])), drop_size_error_median_um=float(np.median([abs(g(r)['d'][1] - r['true_d']) for r in rows])),
                centre_interval_width_median_m=float(np.median([g(r)['c'][2] - g(r)['c'][0] for r in rows])), centre_error_median_m=float(np.median([abs(g(r)['c'][1] - r['true_centre']) for r in rows])))


if __name__ == '__main__':
    out = dict(plan=PLAN, grids=dict(drop_size_um=IR.D_GRID.tolist(), signed_angle_deg=IR.ANG.tolist(), offset_m=IR.OFF.tolist(), scatter=IR.SIG.tolist(), background=IR.BG.tolist(), t=list(IR.T_GRID)))
    print('made-up cards from the spray model', flush=True)
    jobs = [dict(which='calibration', k=k) for k in range(60)] + [dict(which='held_out', k=k) for k in range(80)]
    rows = run_cases(synthetic_case, jobs, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 10 == 0 else None)
    cal = [r for r in rows if r['which'] == 'calibration' and r['true_d'] <= 300.0]; held = [r for r in rows if r['which'] == 'held_out']
    by_t = {t: coverage(cal, 'all_repairs', t) for t in IR.T_GRID}; T = IR.choose_t({t: (v['drop_size_inside'], v['centre_inside']) for t, v in by_t.items()})
    out['calibration'] = dict(cases=len(cal), left_out_above_300um=60 - len(cal), as_chapter_30=coverage(cal, 'as_chapter_30'), zero_readings_repaired=coverage(cal, 'zero_readings_repaired'), all_repairs_by_t={str(t): v for t, v in by_t.items()}, t_chosen=T)
    out['held_out'] = dict(cases=len(held), as_chapter_30=coverage(held, 'as_chapter_30'), zero_readings_repaired=coverage(held, 'zero_readings_repaired'), all_repairs_t1=coverage(held, 'all_repairs', 1.0), all_repairs_recalibrated=coverage(held, 'all_repairs', T),
                           all_repairs_by_t_for_the_record={str(t): coverage(held, 'all_repairs', t) for t in IR.T_GRID}, rows=[dict(true_d=r['true_d'], true_centre=r['true_centre'], d=r['all_repairs'][str(T)]['d'], c=r['all_repairs'][str(T)]['c'], d_old=r['as_chapter_30']['d']) for r in held])
    print('t chosen', T, '| calibration', {str(t): (round(v['drop_size_inside'], 2), round(v['centre_inside'], 2)) for t, v in by_t.items()}, flush=True)
    print('the eight passes and their sensitivities', flush=True)
    SENS = dict(mass_minus_15pct=dict(mass_scale=0.857), mass_plus_15pct=dict(mass_scale=1.143), outer_head_0p65=dict(outer=0.65), outer_head_0p90=dict(outer=0.90), spread_2p2=dict(spread=2.2), spread_4p2=dict(spread=4.2))
    jobs = [dict(pid=i, label='main', full=True) for i in IDS] + [dict(pid=i, label=lab, **kw) for lab, kw in SENS.items() for i in IDS]
    res = run_cases(real_pass, jobs, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 8 == 0 else None)
    passes = dict(zip(IDS, res[:8])); Ms = {i: passes[i].M(T) for i in IDS}; wf = norm(drop_size_posterior(Ms, IDS)); post = {}
    for a, (name, ids) in enumerate(AIRCRAFT.items()):
        w = wf.sum((1 - a, 2)); lo, med, hi = IR.interval(IR.D_GRID, w); w1 = norm(drop_size_posterior({i: passes[i].M(1.0) for i in IDS}, IDS)).sum((1 - a, 2))
        post[name] = dict(lo=lo, median=med, hi=hi, density=w.tolist(), without_recalibration=IR.interval(IR.D_GRID, w1), each_pass_alone={i: IR.interval(IR.D_GRID, norm(Ms[i]).sum(1)) for i in ids})
    sig = wf.sum((0, 1)); out['drop_size'] = post; out['scatter'] = dict(posterior=sig.tolist(), median=float(IR.SIG[np.searchsorted(np.cumsum(sig), 0.5)]))
    out['unsupported_inputs'] = {i: SG.unsupported(IR.grid_inputs(known_inputs(i))[0], BOUNDS) for i in IDS}

    def given(pid, logw_ds, rng, n=3000):
        """draws for one pass given weights over (its aircraft's drop size, scatter): settings, simulated cards, the level of coverage"""
        ps = passes[pid]; di, aj, ok, sm, bb = ps.sample(logw_ds, n, rng, T); A = ps.A[di, aj, ok, sm, bb]
        sim = np.array([IR.simulate_cards(ps.S[di[t], aj[t], ok[t]], A[t], IR.SIG[sm[t]], rng, ps.bg[bb[t]]) for t in range(n)])
        return di, aj, ok, sm, bb, sim, float(np.median(A * ps.S[di, aj, ok].mean(-1)))

    rng = np.random.default_rng(1); per = {}; inside_all = []
    for i in IDS:
        ps = passes[i]; ac = 0 if i in AIRCRAFT['M-18B'] else 1; di, aj, ok, sm, bb, sim, amount = given(i, np.log(np.clip(wf.sum(1 - ac), 1e-300, None)), rng)
        cen = ps.centre_grid()[di, aj, ok]; one = np.ones(len(di)); lo, hi = np.quantile(sim, 0.05, 0), np.quantile(sim, 0.95, 0); ins = (ps.cards >= lo) & (ps.cards <= hi); inside_all += ins.tolist()
        per[i] = dict(angle_deg=IR.interval(IR.ANG[aj], one), offset_m=IR.interval(IR.OFF[ok], one), centre_m=IR.interval(cen, one), measured_centre_m=TR.centroid(ps.stations, ps.cards), background=float(np.mean(ps.bg[bb])),
                      cards_inside_90=float(ins.mean()), band_lo=lo.tolist(), band_hi=hi.tolist(), band_median=np.median(sim, 0).tolist(), stations=ps.stations.tolist(), cards=ps.cards.tolist(), amount=amount)
    out['passes'] = per; out['cards_inside'] = float(np.mean(inside_all))
    # leave one out: drop size, scatter and the level of coverage from the other three passes of the aircraft only
    R = json.load(open(WR / 'chap28cR_results.json')); loo = {}
    for n_, i in enumerate(IDS):
        ids = AIRCRAFT[P[i]['aircraft']]; others = [j for j in ids if j != i]; ac = 0 if i in AIRCRAFT['M-18B'] else 1; rng = np.random.default_rng(300 + n_)
        w = norm(drop_size_posterior(Ms, others)).sum(1 - ac); logw = np.log(np.clip(w, 1e-300, None))                    # (this aircraft's drop size, scatter), from the others only
        A = float(np.mean([given(j, logw, rng, 1500)[-1] for j in others])); ps = passes[i]; n = 3000
        flat = rng.choice(w.size, n, p=w.ravel()); di, sm = np.unravel_index(flat, w.shape); aj = rng.integers(0, len(IR.ANG), n); ok = rng.choice(len(IR.OFF), n, p=np.exp(IR.LOG_PRIOR_OFF)); bb = rng.integers(0, len(ps.bg), n)
        w80 = np.array([IR.w80_cards(ps.stations, IR.simulate_cards(ps.S[di[t], aj[t], ok[t]], A / max(ps.S[di[t], aj[t], ok[t]].mean(), 1e-9), IR.SIG[sm[t]], rng, ps.bg[bb[t]])) for t in range(n)])
        meas = TR.w80(S[i][:, 0], S[i][:, 1], 3.0); q = [float(np.quantile(w80, v)) for v in (0.05, 0.5, 0.95)]
        loo[i] = dict(measured_w80=meas, predicted=q, inside=bool(q[0] <= meas <= q[2]), drop_size_from_others=IR.interval(IR.D_GRID, w.sum(1)), level_from_others=A, repair_only_28cR=R['passes'][i]['model']['rr28c|7.5|10|1']['cov_usda']['w80_m'])
    e_loo = [abs(v['predicted'][1] - v['measured_w80']) for v in loo.values()]; e_28 = [abs(v['repair_only_28cR'] - v['measured_w80']) for v in loo.values()]
    out['leave_one_out'] = dict(passes=loo, inside=int(sum(v['inside'] for v in loo.values())), median_error_m=float(np.median(e_loo)), median_error_repair_only_28cR_m=float(np.median(e_28)),
                                interval_width_median_m=float(np.median([v['predicted'][2] - v['predicted'][0] for v in loo.values()])))
    sens = {}
    for n_, lab in enumerate(SENS):
        pf = norm(drop_size_posterior({i: res[8 + 8 * n_ + k][T] for k, i in enumerate(IDS)}, IDS)); sens[lab] = {name: IR.interval(IR.D_GRID, pf.sum((1 - a, 2))) for a, name in enumerate(AIRCRAFT)}
    out['sensitivity'] = sens; out['chapter_30'] = {k: json.load(open(WR / 'chap30_results.json'))[k] for k in ('pass',)}
    c30 = json.load(open(WR / 'chap30_results.json')); out['chapter_30'].update(drop_size={k: (v['lo'], v['median'], v['hi']) for k, v in c30['drop_size'].items()}, leave_one_out_inside=c30['leave_one_out']['inside'], leave_one_out_median_error_m=c30['leave_one_out']['median_error_m'])
    h = out['held_out']; hr = h['all_repairs_recalibrated']; lo_ = out['leave_one_out']
    out['pass'] = dict(R1_intervals_hold_on_cases_not_used_to_set_them=bool(0.80 <= hr['drop_size_inside'] <= 0.97 and 0.80 <= hr['centre_inside'] <= 0.97),
                       R2_intervals_still_say_something=bool(hr['drop_size_interval_width_median_um'] <= 150.0 and hr['drop_size_error_median_um'] <= 40.0),
                       R3_repairs_help_before_recalibration=bool(h['all_repairs_t1']['drop_size_inside'] - h['as_chapter_30']['drop_size_inside'] >= 0.10),
                       R4_predicts_a_pass_it_did_not_use=bool(lo_['inside'] >= 6), R5_better_than_an_assumed_spectrum=bool(lo_['median_error_m'] <= lo_['median_error_repair_only_28cR_m']),
                       R6_cards_fit_the_estimate=bool(0.80 <= out['cards_inside'] <= 0.97))
    json.dump(out, open(WR / 'chap30R_results.json', 'w'), indent=1)
    r2 = lambda d: {k: round(v, 2) for k, v in d.items() if isinstance(v, float)}
    for k in ('as_chapter_30', 'zero_readings_repaired', 'all_repairs_t1', 'all_repairs_recalibrated'): print('held out', k, r2(h[k]))
    for k in ('as_chapter_30', 'zero_readings_repaired'): print('calibration', k, r2(out['calibration'][k]))
    for name, v in post.items(): print(name, 'drop size %.0f - %.0f - %.0f um; without recalibration' % (v['lo'], v['median'], v['hi']), v['without_recalibration'], 'chapter 30', out['chapter_30']['drop_size'][name])
    for i, v in per.items(): print(i, 'angle', v['angle_deg'], 'offset', v['offset_m'], 'centre', tuple(round(x, 1) for x in v['centre_m']), 'measured %.1f' % v['measured_centre_m'], 'cards inside %.2f' % v['cards_inside_90'], 'bg %.2f' % v['background'])
    for i, v in loo.items(): print(i, 'LOO measured %.1f predicted %.1f (%.1f-%.1f) %s | D from others %s | 28c-R %.1f' % (v['measured_w80'], v['predicted'][1], v['predicted'][0], v['predicted'][2], v['inside'], tuple(round(x) for x in v['drop_size_from_others']), v['repair_only_28cR']))
    print(r2(lo_), 'inside', lo_['inside']); print('cards inside', out['cards_inside']); print('scatter', np.round(sig, 2).tolist()); print('sens', sens); print('unsupported', out['unsupported_inputs']); print('pass', out['pass'])

    fig = plt.figure(figsize=(21, 9)); gs = fig.add_gridspec(2, 6)
    ax = fig.add_subplot(gs[0, 0]); stages = ['as_chapter_30', 'zero_readings_repaired', 'all_repairs_t1', 'all_repairs_recalibrated']; x = np.arange(4)
    ax.bar(x - 0.2, [100 * h[s]['drop_size_inside'] for s in stages], 0.4, label='drop size'); ax.bar(x + 0.2, [100 * h[s]['centre_inside'] for s in stages], 0.4, label='centre'); ax.axhline(90, color='k', ls='--', lw=0.8); ax.axhspan(80, 97, color='g', alpha=0.08)
    ax.set_xticks(x); ax.set_xticklabels(['chapter 30', '+ zero\nreadings', '+ surrogate\nerror', f'+ recalibrated\n(t = {T})'], fontsize=7); ax.set_ylabel('truth inside the 90 % interval (%)'); ax.set_ylim(0, 100); ax.legend(fontsize=7); ax.set_title('80 held-out made-up card lines', fontsize=9)
    ax = fig.add_subplot(gs[1, 0]); td = np.array([r['true_d'] for r in h['rows']]); o = np.argsort(td)
    for n_, k in enumerate(o):
        r = h['rows'][k]; ax.plot([n_, n_], [r['d'][0], r['d'][2]], color='tab:blue' if r['d'][0] <= r['true_d'] <= r['d'][2] else 'tab:red', lw=1.2)
    ax.plot(range(len(o)), td[o], 'k.', ms=3); ax.set_xlabel('held-out case, sorted by true drop size'); ax.set_ylabel('median drop size (um)'); ax.set_title('90 % intervals (red: truth outside) and the truth', fontsize=9)
    for a, (name, v) in enumerate(post.items()):
        ax = fig.add_subplot(gs[a, 1]); ax.fill_between(IR.D_GRID, v['density'], color='tab:blue', alpha=.5, label='30-R'); ax.plot(IR.D_GRID, c30['drop_size'][name]['density'], color='0.3', lw=1, label='chapter 30'); ax.axhline(1 / len(IR.D_GRID), color='0.5', ls=':')
        ax.set_title(f"{name}: {v['median']:.0f} um (90 %: {v['lo']:.0f} to {v['hi']:.0f}); chapter 30: {c30['drop_size'][name]['lo']:.0f} to {c30['drop_size'][name]['hi']:.0f}", fontsize=8); ax.set_xlabel('median drop size (um)'); ax.legend(fontsize=7)
    for n_, i in enumerate(IDS):
        v = per[i]; ax = fig.add_subplot(gs[n_ // 4, 2 + n_ % 4]); y = np.array(v['stations'])
        ax.fill_between(y, v['band_lo'], v['band_hi'], color='tab:blue', alpha=.25, label='90 % of what cards would read'); ax.plot(y, v['band_median'], color='tab:blue', lw=1.2); c = np.array(v['cards'])
        ax.plot(y[c > IR.DETECT], c[c > IR.DETECT], 'ko', ms=3, label='cards'); ax.plot(y[c <= IR.DETECT], c[c <= IR.DETECT], 'o', ms=4, mfc='w', mec='k', label='below detection'); L = loo[i]
        ax.set_title(f"{i.replace('_', ' pass ')}: W80 {L['measured_w80']:.0f} m, predicted from the others {L['predicted'][1]:.0f} ({L['predicted'][0]:.0f}-{L['predicted'][2]:.0f})", fontsize=7.5, color='k' if L['inside'] else 'tab:red'); ax.grid(alpha=.3)
        if n_ == 0: ax.legend(fontsize=6)
    fig.suptitle('Chapter 30-R: the estimation of chapter 30 with its repairs (conditional on the spray model, through its surrogate)', fontsize=11); fig.tight_layout(); fig.savefig(WR / 'chap30R_inference.png', dpi=105)
