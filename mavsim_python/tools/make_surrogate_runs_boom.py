"""
make_surrogate_runs_boom
    - chapter 35: the physics runs for a surrogate of aircraft with a boom
      of hydraulic nozzles, in any wind direction. Plan:
      water_release/chap35_plan.json. Each finished run is saved in
      water_release/chap35_runs/ (or $CHAP35_CACHE). Writes
      water_release/chap35_runs.json.

    usage: python tools/make_surrogate_runs_boom.py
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
INPUTS = ('wing_span_m', 'mass_kg', 'speed_over_the_ground_m_s', 'release_height_m', 'wind_speed_m_s', 'angle_between_flight_and_wind_deg', 'median_drop_size_um', 'spectrum_spread',
          'boom_share_of_span', 'nozzle_pressure_kPa', 'nozzle_deflection_deg', 'relative_humidity_pct', 'temperature_C')
BOUNDS = [[11.0, 18.5], [1400.0, 7500.0], [45.0, 75.0], [2.0, 6.0], [0.5, 6.0], [0.0, 90.0], [150.0, 500.0], [2.5, 5.5], [0.60, 0.80], [150.0, 400.0], [0.0, 60.0], [30.0, 95.0], [5.0, 35.0]]
CACHE = Path(os.environ.get('CHAP35_CACHE', WR / 'chap35_runs'))
N, LEN, BAND, NOZZLES, SOLIDS, Y_STOP = 20000, 100.0, (30.0, 70.0), 40, 0.01, -600.0
EDGES = np.arange(-100.25, 600.3, 0.5); Y = 0.5 * (EDGES[1:] + EDGES[:-1])          # across the track, positive downwind


def physics(x, seed=1, n=N):
    """one run of the spray model at the thirteen inputs. An angle above 90 degrees is a wind from behind."""
    span, mass, U, h, W, ang, dv50, spread, boom, P, defl, rh, T = x
    head, cross = W * np.cos(np.radians(ang)), W * np.sin(np.radians(ang)); wind = (-head, -cross)
    r = spray(U=U, height_m=h, n_nozzles=NOZZLES, span_m=boom * span, P_pa=P * 1e3, deflection_deg=defl, pass_length_m=LEN, wind=wind, T_a=273.15 + T, RH=rh / 100.0, wake=PC.make_model(span, mass, U, wind)[0], solids=SOLIDS, y_stop=Y_STOP,
              spectrum=SG.spectrum(dv50, spread), flow_m3s=30.0e-7 * (0.75 * span * 1.3) * U, n_drops=n, seed=seed, **PC.flight_kwargs())
    m = (r['x_release'] >= BAND[0]) & (r['x_release'] <= BAND[1]); d = r['d_land'][m].clip(5e-6); wr, wt = r['w'][m], r['w_tracer'][m]; q = lambda wts: SG.quantile_positions(Y, np.histogram(-r['y'][m], bins=EDGES, weights=wts)[0]).tolist()
    return dict(q_vol=q(wr), q_product=q(wt), q_cov=q(CARD.coverage_weight(wr, d, 'usda')), landed_share=float(wt.sum() / (r['applied_m3'] * (BAND[1] - BAND[0]) / LEN)), liquid_left=float(wr.sum() / max(wt.sum(), 1e-30)))


def one(key, x, seed):
    f = CACHE / f'{key}.json'
    if f.exists():
        return json.load(open(f))
    t = time.time(); out = physics(x, seed); out.update(x=list(map(float, x)), seed=seed, seconds=time.time() - t)
    CACHE.mkdir(exist_ok=True); json.dump(out, open(f, 'w'))
    return out


def outside(n=40, seed=355):
    """runs with one input pushed outside its trained range by 10 to 60 % of that range, the others drawn inside; kept physical"""
    rng = np.random.default_rng(seed); B = np.array(BOUNDS); X = SG.latin_hypercube(n, BOUNDS, seed + 1); which = []
    allowed = [j for j in range(len(BOUNDS)) if INPUTS[j] != 'angle_between_flight_and_wind_deg']        # the angle covers every direction already
    for i in range(n):
        j = allowed[i % len(allowed)]; up = bool(rng.integers(0, 2)); d = rng.uniform(0.1, 0.6) * (B[j, 1] - B[j, 0])
        if INPUTS[j] in ('relative_humidity_pct',): up = False                                           # above 95 % would pass 100 %
        if INPUTS[j] in ('wind_speed_m_s', 'nozzle_deflection_deg'): up = True                           # below would be negative
        if INPUTS[j] == 'boom_share_of_span': d = min(d, 0.15)
        X[i, j] = B[j, 1] + d if up else max(B[j, 0] - d, 0.05 * B[j, 0]); which.append(INPUTS[j])
    return X, which


def design():
    train = SG.latin_hypercube(600, BOUNDS, 35); test = SG.latin_hypercube(80, BOUNDS, 3535); out_x, which = outside()
    jobs = [dict(key=f'train_{i:03d}', x=train[i].tolist(), seed=1) for i in range(600)] + [dict(key=f'test_{i:03d}', x=test[i].tolist(), seed=1) for i in range(80)]
    jobs += [dict(key=f'outside_{i:03d}', x=out_x[i].tolist(), seed=1) for i in range(40)]
    return jobs, which


if __name__ == '__main__':
    jobs, which = design(); print(len(jobs), 'runs', flush=True)
    res = run_cases(one, jobs, progress=lambda k, n: print(f'  {k}/{n}', flush=True) if k % 20 == 0 else None)
    out = {j['key']: r for j, r in zip(jobs, res)}
    for k, w in enumerate(which): out[f'outside_{k:03d}']['outside_input'] = w
    json.dump(out, open(WR / 'chap35_runs.json', 'w')); print('seconds per run', np.mean([r['seconds'] for r in res]))
