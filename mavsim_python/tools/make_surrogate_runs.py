"""
make_surrogate_runs
    - chapter 29: the physics runs the surrogate is trained and tested on.
      Plan: water_release/chap29_plan.json. Each finished run is saved in
      water_release/chap29_runs/ (or $CHAP29_CACHE), so a restart loses
      nothing. Writes water_release/chap29_runs.json when all are done.

    usage: python tools/make_surrogate_runs.py
"""
import os, sys, json, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import physics_config as PC, wsp_cards as CARD, surrogate as SG
from water_release.spray_boom import spray, rosin_rammler
from water_release.parallel import run_cases
import test_rotary_patterns as TR

WR = ROOT / 'water_release'
PLAN = json.load(open(WR / 'chap29_plan.json'))
BOUNDS = [PLAN['inputs_and_ranges'][k] for k in SG.INPUTS]
CACHE = Path(os.environ.get('CHAP29_CACHE', WR / 'chap29_runs'))
N, LEN, BAND = 20000, 100.0, (30.0, 70.0)
EDGES = np.arange(-200.25, 200.3, 0.5); Y = 0.5 * (EDGES[1:] + EDGES[:-1])


def physics(x, seed=1, n=N):
    """one run of the spray model at the nine inputs: quantile positions of coverage and of landed volume, and the landed share"""
    span, mass, U, h, W, ang, dv50, rh, T = x
    head, cross = W * np.cos(np.radians(ang)), W * np.sin(np.radians(ang)); wind = (-head, -cross)
    r = spray(U=U, height_m=h, P_pa=1.0, deflection_deg=0.0, pass_length_m=LEN, wind=wind, T_a=273.15 + T, RH=rh / 100.0, wake=PC.make_model(span, mass, U, wind)[0], solids=0.03, y_stop=-300.0,
              nozzle_y=TR.atomizers(span, 10), span_m=0.78 * span, spectrum=rosin_rammler(0.5 * dv50 * 1e-6, 1.6 * dv50 * 1e-6), flow_m3s=300.0 / 6e4, n_drops=n, seed=seed, **PC.flight_kwargs())
    m = (r['x_release'] >= BAND[0]) & (r['x_release'] <= BAND[1]); d = r['d_land'][m].clip(5e-6); wr, wt = r['w'][m], r['w_tracer'][m]
    cov, _ = np.histogram(-r['y'][m], bins=EDGES, weights=CARD.coverage_weight(wr, d, 'usda')); vol, _ = np.histogram(-r['y'][m], bins=EDGES, weights=wr)
    released = r['applied_m3'] * (BAND[1] - BAND[0]) / LEN
    return dict(q_cov=SG.quantile_positions(Y, cov).tolist(), q_vol=SG.quantile_positions(Y, vol).tolist(), landed_share=float(wt.sum() / released), liquid_left=float(wr.sum() / max(wt.sum(), 1e-30)))


def one(key, x, seed):
    f = CACHE / f'{key}.json'
    if f.exists():
        return json.load(open(f))
    t = time.time(); out = physics(x, seed); out.update(x=list(map(float, x)), seed=seed, seconds=time.time() - t)
    CACHE.mkdir(exist_ok=True); json.dump(out, open(f, 'w'))
    return out


def design():
    train = SG.latin_hypercube(240, BOUNDS, 30); test = SG.latin_hypercube(60, BOUNDS, 3030)
    jobs = [dict(key=f'train_{i:03d}', x=train[i].tolist(), seed=1) for i in range(240)] + [dict(key=f'test_{i:03d}', x=test[i].tolist(), seed=1) for i in range(60)]
    jobs += [dict(key=f'repeat_{i:03d}', x=test[i].tolist(), seed=2) for i in range(12)]
    return jobs


if __name__ == '__main__':
    jobs = design(); print(len(jobs), 'runs', flush=True)
    res = run_cases(one, jobs, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 20 == 0 else None)
    json.dump({j['key']: r for j, r in zip(jobs, res)}, open(WR / 'chap29_runs.json', 'w'))
    print('done; mean seconds per run %.1f' % np.mean([r['seconds'] for r in res]))
