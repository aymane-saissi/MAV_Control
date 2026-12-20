"""
test_measurements_r
    - chapter 31-R: which missing measurement would help most, rerun with an
      independent reference (separate runs of the spray model at the
      reference condition) and matched simulations (the same passes, card
      noise and instrument readings in a surrogate world and a spray-model
      world). Plan: water_release/chap31R_plan.json. Writes
      chap31R_results.json and chap31R_measurements.png. About two hours on
      4 cores; each finished piece is saved in water_release/chap31R_runs/
      (or $CHAP31R_CACHE).

    usage: python tools/test_measurements_r.py
"""
import os, sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG, which_measurement_r as WM
from water_release.parallel import run_cases

WR = ROOT / 'water_release'
PLAN = json.load(open(WR / 'chap31R_plan.json'))
CACHE = Path(os.environ.get('CHAP31R_CACHE', WR / 'chap31R_runs'))
OLD_MEDIAN = 1.0174187314140013; SLICE = [3.2, 10.0, 0.78]; N_REF = 40000
_sur = None; _runs = {}


def sur():
    global _sur
    if _sur is None:
        _sur = SG.Surrogate.from_json(json.load(open(WR / 'chap33_surrogate.json'))['coverage'])
    return _sur


def run_of(which, k):
    """(the twelve true inputs, quantile positions) of one test run of the spray model"""
    if which not in _runs:
        _runs[which] = json.load(open(WR / ('chap29_runs.json' if which == 'c29' else 'chap33_runs.json')))
    r = _runs[which][f'test_{k:03d}']; x = list(r['x'])
    if which == 'c29':
        x = x + SLICE; x[6] *= OLD_MEDIAN
    return x, r['q_cov']


def cached(key, make):
    f = CACHE / f'{key}.json'
    if f.exists():
        return json.load(open(f))
    out = make(); CACHE.mkdir(exist_ok=True); json.dump(out, open(f, 'w'))
    return out


def reference(which, k, seed=1):
    """the independent reference: W80 from a run of the spray model at the reference condition"""
    def make():
        import make_surrogate_runs_wide as MR
        x, _ = run_of(which, k); r = MR.physics(WM.reference_input(x), seed=seed, n=N_REF)
        return dict(w80=float(SG.width_and_centre(np.array(r['q_cov']))[0][0]))
    return cached(f'ref_{which}_{k:03d}_{seed}', make)


def one(which, k):
    def make():
        x, q_phys = run_of(which, k); seed = (31500 if which == 'c29' else 33500) + k; rng = np.random.default_rng(seed + 100000)
        nominal = float(np.clip(x[1] / rng.uniform(0.87, 1.13), *WM.MASS_LIM)); sign = rng.choice([-1.0, 1.0])
        truth = dict(d=x[6], mass=x[1], angle=float(sign * x[5]), offset=float(np.clip(rng.normal(0, 5), -18, 18)))
        q_sur = np.sort(sur().predict(np.array([x]), 1, seed=seed + 200000)[1][0, 0]); w_sur = float(SG.width_and_centre(sur().predict(np.array([WM.reference_input(x)])))[0][0])
        out = WM.one_pass(sur(), x, nominal, truth, dict(surrogate_world=(q_sur, w_sur), spray_model_world=(np.array(q_phys), reference(which, k)['w80'])), seed)
        out.update(which=which, k=k, truth=truth, nominal=nominal, reference_surrogate=w_sur, reference_spray_model=reference(which, k)['w80'])
        return out
    return cached(f'pass_{which}_{k:03d}', make)


def summarise(rows, world, seed=0, t2_against=None):
    """median error for every option and target, the reduction against cards only with a 90 % interval (passes resampled whole), and the order of the six single measurements"""
    rng = np.random.default_rng(seed); n = len(rows); out = {}; idx = rng.integers(0, n, (2000, n))
    def err(r, o, t):
        if t == 'T2_width_elsewhere' and t2_against is not None:
            return abs(r[world][o]['estimate_T2'] - r[t2_against])
        return r[world][o][t]
    for t in WM.TARGETS:
        E = {o: np.array([err(r, o, t) for r in rows]) for o in WM.OPTIONS}; base = E['cards_only']; res = {}
        for o in WM.OPTIONS:
            red = 1 - np.median(E[o][idx], axis=1) / np.median(base[idx], axis=1)
            res[o] = dict(median_error=float(np.median(E[o])), reduction=float(1 - np.median(E[o]) / np.median(base)), reduction_90=[float(np.quantile(red, 0.05)), float(np.quantile(red, 0.95))])
        order = sorted(WM.SINGLE, key=lambda o: res[o]['median_error'])
        out[t] = dict(options=res, order_of_single=order, best_single=order[0])
    return out


def spearman(a, b):
    ra = {k: i for i, k in enumerate(a)}; rb = {k: i for i, k in enumerate(b)}; d = np.array([ra[k] - rb[k] for k in a]); n = len(a)
    return float(1 - 6 * np.sum(d ** 2) / (n * (n ** 2 - 1)))


if __name__ == '__main__':
    cases = [dict(which='c29', k=k) for k in range(60) if run_of('c29', k)[0][6] <= 300.0] + [dict(which='c33', k=k) for k in range(80)]
    print(len(cases), 'reference runs of the spray model, and 20 repeats', flush=True)
    refs = run_cases(reference, cases + [dict(seed=2, **c) for c in cases[::7]], progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 20 == 0 else None)
    rep = np.array([refs[len(cases) + j]['w80'] - refs[7 * j]['w80'] for j in range(len(cases[::7]))])
    print('the passes, in both worlds', flush=True)
    rows = run_cases(one, cases, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 20 == 0 else None)
    A, B = summarise(rows, 'surrogate_world'), summarise(rows, 'spray_model_world', 1); Bc = summarise(rows, 'spray_model_world', 1, t2_against='reference_surrogate')
    out = dict(plan=PLAN, passes=len(rows), surrogate_world=A, spray_model_world=B, spray_model_world_scored_on_the_surrogate_reference=Bc['T2_width_elsewhere'],
               reference=dict(drops=N_REF, repeats=len(rep), rms_between_seeds_m=float(np.sqrt(np.mean(rep ** 2)) / np.sqrt(2)), surrogate_minus_spray_model_m=dict(median=float(np.median([r['reference_surrogate'] - r['reference_spray_model'] for r in rows])),
                              rms=float(np.sqrt(np.mean([(r['reference_surrogate'] - r['reference_spray_model']) ** 2 for r in rows])))), widths_m=[float(np.min([r['reference_spray_model'] for r in rows])), float(np.max([r['reference_spray_model'] for r in rows]))]), rows=rows)
    JT = ('T1_drop_size', 'T2_width_elsewhere'); bo = B
    w1 = {t: dict(best_surrogate_world=A[t]['best_single'], best_spray_model_world=B[t]['best_single'], rank_correlation=spearman(A[t]['order_of_single'], B[t]['order_of_single'])) for t in WM.TARGETS}
    w2 = {t: bool(bo[t]['options'][bo[t]['best_single']]['reduction_90'][0] > 0) for t in JT}
    pair = bo['T2_width_elsewhere']['options']['weight_and_drop_size']
    worse = [(t, o) for t in JT for o in WM.OPTIONS if bo[t]['options'][o]['reduction_90'][1] < 0]
    all_ok = {t: bool(bo[t]['options']['all_four_instruments']['median_error'] <= bo[t]['options'][bo[t]['best_single']]['median_error'] * 1.10) for t in JT}
    out['checks'] = dict(W1=w1, W2=w2, W3=pair, W4=dict(clearly_worse=worse, all_four_within_10pct_of_best_single=all_ok))
    out['chapter_31'] = {k: json.load(open(WR / 'chap31_results.json'))[k] for k in ('pass',)}
    out['pass'] = dict(W1_same_answer_in_both_worlds=bool(all(w1[t]['best_surrogate_world'] == w1[t]['best_spray_model_world'] and w1[t]['rank_correlation'] >= 0.7 for t in JT)), W2_a_clear_winner_on_the_spray_model=bool(all(w2.values())),
                       W3_weight_and_drop_size_together=bool(pair['reduction'] >= 0.20 and pair['reduction_90'][0] > 0), W4_no_nonsense=bool(not worse and all(all_ok.values())))
    json.dump(out, open(WR / 'chap31R_results.json', 'w'), indent=1)
    for t in WM.TARGETS:
        print(t, '| cards only: surrogate world %.2f, spray-model world %.2f' % (A[t]['options']['cards_only']['median_error'], B[t]['options']['cards_only']['median_error']))
        for o in WM.OPTIONS[1:]:
            a, b = A[t]['options'][o], B[t]['options'][o]
            print('   %-22s surrogate world %6.2f (%+3.0f %%, %+3.0f to %+3.0f)   spray-model world %6.2f (%+3.0f %%, %+3.0f to %+3.0f)' % (o, a['median_error'], -100 * a['reduction'], -100 * a['reduction_90'][1], -100 * a['reduction_90'][0], b['median_error'], -100 * b['reduction'], -100 * b['reduction_90'][1], -100 * b['reduction_90'][0]))
        print('   order: surrogate world', A[t]['order_of_single'], '\n          spray-model world', B[t]['order_of_single'])
    print('T2 in the spray-model world scored on the surrogate reference:', {o: (round(v['median_error'], 2), round(-100 * v['reduction'])) for o, v in Bc['T2_width_elsewhere']['options'].items()})
    print('reference', {k: v for k, v in out['reference'].items()}); print(out['checks']); print('pass', out['pass'])

    LAB = dict(weight='aircraft weight', drop_size='drop size', track='track over the cards', wind_direction='wind direction', second_card_line='second card line', denser_cards='cards twice as dense',
               track_and_wind='track + wind direction', weight_and_drop_size='weight + drop size', all_four_instruments='all four instruments')
    TT = dict(T1_drop_size='median drop size (um)', T2_width_elsewhere='width at another condition (m)', T3_drift='how far the wind carried the spray (m), no mark')
    fig, ax = plt.subplots(1, 3, figsize=(20, 6))
    for a, t in zip(ax, WM.TARGETS):
        opts = list(WM.OPTIONS[1:]); y = np.arange(len(opts))[::-1]
        for world, S_, col, dy, lab in ((A, A, 'tab:blue', 0.2, 'cards from the surrogate'), (B, B, 'tab:orange', -0.2, 'cards from the spray model, independent reference')):
            m = np.array([S_[t]['options'][o]['reduction'] for o in opts]); lo = np.array([S_[t]['options'][o]['reduction_90'][0] for o in opts]); hi = np.array([S_[t]['options'][o]['reduction_90'][1] for o in opts])
            a.barh(y + dy, 100 * m, 0.4, color=col, label=lab, xerr=[100 * (m - lo), 100 * (hi - m)], error_kw=dict(lw=0.8, capsize=2))
        a.axvline(0, color='k', lw=0.8); a.set_yticks(y); a.set_yticklabels([LAB[o] for o in opts], fontsize=9); a.set_xlabel('reduction of the median error against cards only (%), with its 90 % interval')
        a.set_title(f"{TT[t]}\ncards only: {A[t]['options']['cards_only']['median_error']:.2f} and {B[t]['options']['cards_only']['median_error']:.2f}", fontsize=10); a.grid(alpha=.3, axis='x')
        if t == WM.TARGETS[0]: a.legend(fontsize=8, loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=2)
    fig.suptitle(f'Chapter 31-R: how much each extra measurement reduces the error, the same {len(rows)} passes in two worlds (longer bar to the right = better)', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap31R_measurements.png', dpi=105)
