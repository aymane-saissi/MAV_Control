"""
make_surrogate_runs_wide
    - chapter 33: the physics runs for the wider surrogate (spectrum spread,
      head count, outer head position added to the nine inputs of chapter
      29). Plan: water_release/chap33_plan.json. Each finished run is saved
      in water_release/chap33_runs/ (or $CHAP33_CACHE). Writes
      water_release/chap33_runs.json.

    usage: python tools/make_surrogate_runs_wide.py
"""
import os, sys, json, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import physics_config as PC, wsp_cards as CARD, surrogate as SG
from water_release.spray_boom import spray
from water_release.parallel import run_cases

WR = ROOT / 'water_release'
P29 = json.load(open(WR / 'chap29_plan.json'))
BOUNDS = [P29['inputs_and_ranges'][k] for k in SG.INPUTS] + [[2.0, 4.5], [6.0, 14.0], [0.60, 0.90]]
CACHE = Path(os.environ.get('CHAP33_CACHE', WR / 'chap33_runs'))
N, LEN, BAND = 20000, 100.0, (30.0, 70.0)
EDGES = np.arange(-200.25, 200.3, 0.5); Y = 0.5 * (EDGES[1:] + EDGES[:-1])


def physics(x, seed=1, n=N, spectrum=None, nozzle_y=None):
    """one run of the spray model at the twelve inputs (or with a given spectrum or head positions in their place)"""
    span, mass, U, h, W, ang, dv50, rh, T, spread, heads, outer = x
    head, cross = W * np.cos(np.radians(ang)), W * np.sin(np.radians(ang)); wind = (-head, -cross)
    r = spray(U=U, height_m=h, P_pa=1.0, deflection_deg=0.0, pass_length_m=LEN, wind=wind, T_a=273.15 + T, RH=rh / 100.0, wake=PC.make_model(span, mass, U, wind)[0], solids=0.03, y_stop=-300.0,
              nozzle_y=SG.head_positions(span, heads, outer) if nozzle_y is None else nozzle_y, span_m=0.78 * span, spectrum=spectrum or SG.spectrum(dv50, spread), flow_m3s=300.0 / 6e4, n_drops=n, seed=seed, **PC.flight_kwargs())
    m = (r['x_release'] >= BAND[0]) & (r['x_release'] <= BAND[1]); d = r['d_land'][m].clip(5e-6); wr, wt = r['w'][m], r['w_tracer'][m]
    cov, _ = np.histogram(-r['y'][m], bins=EDGES, weights=CARD.coverage_weight(wr, d, 'usda')); vol, _ = np.histogram(-r['y'][m], bins=EDGES, weights=wr)
    return dict(q_cov=SG.quantile_positions(Y, cov).tolist(), q_vol=SG.quantile_positions(Y, vol).tolist(), landed_share=float(wt.sum() / (r['applied_m3'] * (BAND[1] - BAND[0]) / LEN)), liquid_left=float(wr.sum() / max(wt.sum(), 1e-30)))


def one(key, x, seed):
    f = CACHE / f'{key}.json'
    if f.exists():
        return json.load(open(f))
    t = time.time(); out = physics(x, seed); out.update(x=list(map(float, x)), seed=seed, seconds=time.time() - t)
    CACHE.mkdir(exist_ok=True); json.dump(out, open(f, 'w'))
    return out


def snap(X):
    X = X.copy(); X[:, 10] = np.clip(2 * np.round(X[:, 10] / 2), 6, 14)          # an even number of heads
    return X


def outside(n=40, seed=333):
    """runs with one input pushed outside its trained range by 10 to 60 % of that range, the others drawn inside"""
    rng = np.random.default_rng(seed); B = np.array(BOUNDS); X = snap(SG.latin_hypercube(n, BOUNDS, seed + 1)); which = []
    for i in range(n):
        k = i % 12; side = rng.choice([-1, 1]); step = rng.uniform(0.10, 0.60) * (B[k, 1] - B[k, 0])
        if k == 10:                                                           # heads: 4, or 16 to 18
            X[i, k] = 4.0 if side < 0 else float(rng.choice([16.0, 18.0]))
        else:
            v = B[k, 0] - step if side < 0 else B[k, 1] + step
            if k == 5 and side < 0: v = B[k, 1] + step                         # an angle below zero is the mirror image, not a new case
            if k == 7: v = min(v, 99.0) if side > 0 else max(v, 20.0)          # humidity stays physical
            if k == 11: v = min(v, 0.98)
            if k == 4: v = max(v, 0.0)                                         # no negative wind speed
            if k == 9: v = max(v, 1.4)                                         # a spread must stay above 1
            if k == 6: v = max(v, 40.0)
            if k in (0, 1, 2, 3): v = max(v, 0.3 * B[k, 0])
            X[i, k] = v
        which.append(SG.INPUTS_WIDE[k])
    return X, which


def design():
    train = snap(SG.latin_hypercube(360, BOUNDS, 33)); test = snap(SG.latin_hypercube(80, BOUNDS, 3333)); out_x, which = outside()
    jobs = [dict(key=f'train_{i:03d}', x=train[i].tolist(), seed=1) for i in range(360)] + [dict(key=f'test_{i:03d}', x=test[i].tolist(), seed=1) for i in range(80)]
    jobs += [dict(key=f'outside_{i:03d}', x=out_x[i].tolist(), seed=1) for i in range(40)]
    return jobs, which


if __name__ == '__main__':
    jobs, which = design(); print(len(jobs), 'runs', flush=True)
    res = run_cases(one, jobs, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 20 == 0 else None)
    out = {j['key']: r for j, r in zip(jobs, res)}
    for i, w in enumerate(which): out[f'outside_{i:03d}']['pushed'] = w
    json.dump(out, open(WR / 'chap33_runs.json', 'w'))
    print('done; mean seconds per run %.1f' % np.mean([r['seconds'] for r in res]))
