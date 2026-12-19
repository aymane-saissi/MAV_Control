"""
test_measurements
    - chapter 31: which missing measurement would help most. The estimate of
      chapter 30 is made with and without each candidate measurement on
      simulated passes whose truth is known. Plan:
      water_release/chap31_plan.json. Writes chap31_results.json and
      chap31_measurements.png.

    usage: python tools/test_measurements.py
"""
import os, sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG, which_measurement as WM
from water_release.parallel import run_cases

WR = ROOT / 'water_release'
PLAN = json.load(open(WR / 'chap31_plan.json'))
AIRCRAFT = {'M-18B': (17.7, 50.0, 4.4, 4200.0), 'Thrush 510G': (14.48, 66.7, 3.4, 3500.0)}      # span, speed, height above the cards, nominal weight
_sur = None


def sur():
    global _sur
    if _sur is None:
        _sur = SG.Surrogate.from_json(json.load(open(WR / 'chap29_surrogate.json'))['coverage'])
    return _sur


def simulated(k):
    rng = np.random.default_rng(31000 + k); name = 'M-18B' if k % 2 == 0 else 'Thrush 510G'; span, U, h, nominal = AIRCRAFT[name]
    known = (span, U, h, float(rng.uniform(1.0, 4.0)), float(rng.uniform(60, 92)), float(rng.uniform(6, 15)), nominal)
    truth = dict(d=float(rng.uniform(120, 280)), mass=float(np.clip(nominal * rng.uniform(0.85, 1.15), *WM.MASS_LIM)), angle=float(rng.uniform(-15, 15)), offset=float(np.clip(rng.normal(0, 5), -18, 18)))
    return WM.one_pass(sur(), known, truth, rng)


def from_physics(k):
    rng = np.random.default_rng(32000 + k); r = json.load(open(WR / 'chap29_runs.json'))[f'test_{k:03d}']; x = r['x']
    nominal = float(np.clip(x[1] / rng.uniform(0.87, 1.13), *WM.MASS_LIM)); sign = rng.choice([-1.0, 1.0])
    truth = dict(d=x[6], mass=x[1], angle=float(sign * x[5]), offset=float(np.clip(rng.normal(0, 5), -18, 18)))
    return WM.one_pass(sur(), (x[0], x[2], x[3], x[4], x[7], x[8], nominal), truth, rng, physics_q=r['q_cov'])


def summarise(rows, seed=0):
    """median error for every option and target, the reduction against cards only with a 90 % bootstrap interval, and the order of the six single measurements"""
    rng = np.random.default_rng(seed); n = len(rows); out = {}
    E = {t: {o: np.array([r[o][t] for r in rows]) for o in WM.OPTIONS} for t in WM.TARGETS}
    idx = rng.integers(0, n, (2000, n))
    for t in WM.TARGETS:
        base = E[t]['cards_only']; res = {}
        for o in WM.OPTIONS:
            red = 1 - np.median(E[t][o][idx], axis=1) / np.median(base[idx], axis=1)
            res[o] = dict(median_error=float(np.median(E[t][o])), reduction=float(1 - np.median(E[t][o]) / np.median(base)), reduction_90=[float(np.quantile(red, 0.05)), float(np.quantile(red, 0.95))])
        order = sorted(WM.SINGLE, key=lambda o: res[o]['median_error'])
        out[t] = dict(options=res, order_of_single=order, best_single=order[0])
    return out


def spearman(a, b):
    ra = {k: i for i, k in enumerate(a)}; rb = {k: i for i, k in enumerate(b)}; d = np.array([ra[k] - rb[k] for k in a]); n = len(a)
    return float(1 - 6 * np.sum(d ** 2) / (n * (n ** 2 - 1)))


if __name__ == '__main__':
    print('120 simulated passes', flush=True); sim = run_cases(simulated, [dict(k=k) for k in range(120)], progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 30 == 0 else None)
    print('60 passes with cards from the spray model', flush=True); phy = run_cases(from_physics, [dict(k=k) for k in range(60)])
    S, Ph = summarise(sim), summarise(phy, 1)
    out = dict(plan=PLAN, simulated=S, physics=Ph, rows_simulated=sim, rows_physics=phy)
    v1 = {t: dict(same_best=bool(S[t]['best_single'] == Ph[t]['best_single']), rank_correlation=spearman(S[t]['order_of_single'], Ph[t]['order_of_single'])) for t in WM.TARGETS}
    v2 = {t: bool(S[t]['options'][S[t]['best_single']]['reduction_90'][0] > 0) for t in WM.TARGETS}
    worse = [(t, o) for t in WM.TARGETS for o in WM.OPTIONS if S[t]['options'][o]['reduction_90'][1] < 0]
    all_ok = {t: bool(S[t]['options']['all_four_instruments']['median_error'] <= S[t]['options'][S[t]['best_single']]['median_error'] * 1.10) for t in WM.TARGETS}
    out['checks'] = dict(V1=v1, V2=v2, V3=dict(clearly_worse=worse, all_four_at_least_as_good=all_ok))
    out['pass'] = dict(V1_holds_on_the_spray_model=bool(sum(v['same_best'] for v in v1.values()) >= 2 and all(v['rank_correlation'] >= 0.7 for v in v1.values())),
                       V2_the_winner_is_clear=bool(all(v2.values())), V3_no_nonsense=bool(not worse and all(all_ok.values())))
    json.dump(out, open(WR / 'chap31_results.json', 'w'), indent=1)
    for t in WM.TARGETS:
        print(t, '| cards only %.2f' % S[t]['options']['cards_only']['median_error'])
        for o in WM.OPTIONS[1:]:
            a, b = S[t]['options'][o], Ph[t]['options'][o]
            print('   %-22s simulated %6.2f  (%+3.0f %%, %+3.0f to %+3.0f)   spray model %6.2f (%+3.0f %%)' % (o, a['median_error'], -100 * a['reduction'], -100 * a['reduction_90'][1], -100 * a['reduction_90'][0], b['median_error'], -100 * b['reduction']))
        print('   order: simulated', S[t]['order_of_single'], '\n          spray model', Ph[t]['order_of_single'])
    print(out['checks']); print('pass', out['pass'])

    LAB = dict(weight='aircraft weight', drop_size='drop size', track='track over the cards', wind_direction='wind direction', second_card_line='second card line', denser_cards='cards twice as dense',
               track_and_wind='track + wind direction', weight_and_drop_size='weight + drop size', all_four_instruments='all four instruments')
    TT = dict(T1_drop_size='median drop size (um)', T2_width_elsewhere='width at another condition (m)', T3_drift='how far the wind carried the spray (m)')
    fig, ax = plt.subplots(1, 3, figsize=(20, 6))
    for a, t in zip(ax, WM.TARGETS):
        opts = list(WM.OPTIONS[1:]); y = np.arange(len(opts))[::-1]; base = S[t]['options']['cards_only']['median_error']
        a.barh(y + 0.2, [S[t]['options'][o]['median_error'] for o in opts], 0.4, color='tab:blue', label='simulated passes (120)')
        a.barh(y - 0.2, [Ph[t]['options'][o]['median_error'] for o in opts], 0.4, color='tab:orange', label='cards from the spray model (60)')
        a.axvline(base, color='tab:blue', ls='--', lw=1); a.axvline(Ph[t]['options']['cards_only']['median_error'], color='tab:orange', ls='--', lw=1)
        a.set_yticks(y); a.set_yticklabels([LAB[o] for o in opts], fontsize=9); a.set_xlabel('median error of the estimate'); a.set_title(f'{TT[t]}\ndashed: cards only', fontsize=10); a.grid(alpha=.3, axis='x')
        if t == WM.TARGETS[0]: a.legend(fontsize=8)
    fig.suptitle('Chapter 31: how much each extra measurement reduces the error of the estimate (shorter bar = better)', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap31_measurements.png', dpi=105)
