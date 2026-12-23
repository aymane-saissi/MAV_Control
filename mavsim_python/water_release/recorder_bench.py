"""Chapter 42: a made-up spray job in continuous time, and a recorder that reads it.

    job = truth_job(seed)                       20 runs; the flow is a function of time, not a list of readings
    fault = plant(job, k, kind, size, rng)      a fault in run k (0-based), placed at a random moment and phase
    T = record(job, dt, reading, ..., fault)    what a recorder would write: a track flow_check_r.check can read
    in_the_record(T_clean, T_fault, ...)        could a detector that knew the fault-free readings see it?

Nothing here changes the check. See chap42_plan.json.
"""
import numpy as np

FAULTS = dict(steady_loss_pct=[5, 7.5, 10, 15, 25], opens_late_s=[0.25, 0.5, 1, 2], shuts_early_s=[0.25, 0.5, 1, 2], stop_for_s=[0.25, 0.5, 1, 2], half_flow_for_s=[0.5, 1, 2], swing_pct_period_2s=[10, 20, 40], swing_40pct_period_s=[1, 4], ramp_down_to_pct=[85, 70])
CLEAR = dict(steady_loss_pct=[10, 15, 25], opens_late_s=[1, 2], shuts_early_s=[1, 2], stop_for_s=[1, 2], half_flow_for_s=[2], swing_pct_period_2s=[40], ramp_down_to_pct=[70])
INTERVALS, READINGS = (0.1, 0.2, 0.4, 1.0), ('sampled', 'averaged')
BASE = dict(jitter=0.0, missing=0.0, noise=0.015)
SIGMAS = 5.0


def truth_job(seed):
    g = np.random.default_rng(4200 + seed); n = 20; length = g.uniform(8, 25); t = 5.0; runs = []
    job = dict(seed=seed, base=g.uniform(150, 500), tau_on=g.uniform(0.1, 0.6), over=g.uniform(0, 0.25), tau_off=g.uniform(0.1, 0.5))
    for k in range(n):
        L = length * g.uniform(0.85, 1.15); runs.append(dict(ta=t, tb=t + L, gain=1 + 0.01 * g.standard_normal())); t += L + 30.0
    job['runs'] = runs
    return job


def asked(job, t):
    return job['base'] * (1 + 0.03 * np.sin(2 * np.pi * np.asarray(t, float) / 600.0))


def plant(job, k, kind, size, rng, phase=None):
    """where and how: drawn here, so that the same fault can be recorded more than once"""
    r = job['runs'][k]; L = r['tb'] - r['ta']; f = dict(k=k, kind=kind, size=float(size))
    if kind in ('stop_for_s', 'half_flow_for_s'): f['at'] = float(rng.uniform(r['ta'] + 3.0, r['tb'] - 3.0 - size)) if L > 6.0 + size else None
    if kind.startswith('swing'): f['phase'] = float(rng.uniform(0, 2 * np.pi)) if phase is None else float(phase)
    return f


def flow(job, k, t, fault=None):
    """the true flow of run k at times t, L/min"""
    if isinstance(fault, list): fault = next((f for f in fault if f['k'] == k), None)            # several faulty runs in one record (chapter 39's training)
    r = job['runs'][k]; t = np.asarray(t, float); ta, tb = r['ta'], r['tb']; kind = fault['kind'] if fault and fault['k'] == k else None; size = fault['size'] if kind else 0.0
    start = ta + (size if kind == 'opens_late_s' else 0.0); end = tb - (size if kind == 'shuts_early_s' else 0.0); s = t - start
    level = lambda q: r['gain'] * (1 - np.exp(-np.clip(q, 0, None) / job['tau_on'])) * (1 + job['over'] * np.exp(-np.clip(q, 0, None) / 0.5))
    y = np.where(t < start, 0.0, np.where(t < end, level(s), level(end - start) * np.exp(-np.clip(t - end, 0, None) / job['tau_off'])))
    inside = (t >= ta) & (t < tb)
    if kind == 'steady_loss_pct': y = y * (1 - size / 100)
    elif kind in ('stop_for_s', 'half_flow_for_s') and fault['at'] is not None: y = np.where((t >= fault['at']) & (t < fault['at'] + size), y * (0.0 if kind == 'stop_for_s' else 0.5), y)
    elif kind == 'swing_pct_period_2s': y = np.where(inside, y * (1 + size / 100 * np.sin(2 * np.pi * (t - ta) / 2.0 + fault['phase'])), y)
    elif kind == 'swing_40pct_period_s': y = np.where(inside, y * (1 + 0.4 * np.sin(2 * np.pi * (t - ta) / size + fault['phase'])), y)
    elif kind == 'ramp_down_to_pct': y = np.where(inside, y * (1 - (1 - size / 100) * np.clip((t - ta) / (tb - ta), 0, 1)), y)
    return y * asked(job, t)


def record(job, dt, reading='sampled', jitter=0.0, missing=0.0, noise=0.015, seed=0, fault=None):
    """the job as a recorder writes it. The reading times, the lost rows and the noise depend on seed only, never on the fault."""
    g = np.random.default_rng(900001 * (seed + 1) + job['seed']); off = g.uniform(0, dt); cols = dict(t=[], x=[], y=[], on=[], required=[], applied=[], k=[])
    for k, r in enumerate(job['runs']):
        n0, n1 = int(np.floor((r['ta'] - 3 - off) / dt)), int(np.ceil((r['tb'] + 3 - off) / dt)); t = off + np.arange(n0, n1 + 1) * dt
        if jitter: t = np.maximum.accumulate(t + jitter * dt * g.standard_normal(len(t)) + np.arange(len(t)) * 1e-9)
        eps = g.standard_normal(len(t)); keep = g.uniform(size=len(t)) >= missing
        if reading == 'sampled': y = flow(job, k, t, fault)
        else: sub = (np.arange(16) + 0.5) / 16; y = np.mean(flow(job, k, (t[:, None] - dt * (1 - sub[None, :])).ravel(), fault).reshape(len(t), 16), axis=1)
        y = np.clip(y * (1 + noise * eps), 0, None); on = (t >= r['ta']) & (t < r['tb']); s = t - r['ta']; L = r['tb'] - r['ta']
        for name, v in (('t', t), ('x', 60.0 * s if k % 2 == 0 else 60.0 * (L - s)), ('y', np.full(len(t), 20.0 * k)), ('on', on.astype(float)), ('required', asked(job, t)), ('applied', y), ('k', np.full(len(t), k))): cols[name] += list(v[keep])
    T = {n: np.array(v) for n, v in cols.items()}; T['width'] = 20.0; T['dt'] = dt; on = T['on'] == 1; runs = []; s = None
    for i in range(len(on)):                                                    # runs as the site reads them: a gap of more than 2 s ends one
        brk = i > 0 and T['t'][i] - T['t'][i - 1] > 2.0
        if on[i] and (s is None or brk):
            if s is not None and i - 1 > s: runs.append((s, i - 1))
            s = i
        elif not on[i] and s is not None:
            if i - 1 > s: runs.append((s, i - 1))
            s = None
    if s is not None and len(on) - 1 > s: runs.append((s, len(on) - 1))
    T['runs'] = runs
    return T


def in_the_record(job, clean, faulted, k, noise):
    """do the readings of run k differ by more than SIGMAS standard deviations of the noise in all? (the rows are the same in both)"""
    m = clean['k'] == k; a, b = clean['applied'][m], faulted['applied'][m]; sd = noise * np.maximum(np.abs(a), 0.05 * clean['required'][m])
    return bool(np.sqrt(np.sum(((b - a) / sd) ** 2)) > SIGMAS)


def listed_runs(job, T, check):
    """which of the job's runs (0-based) carry a listing, by time, since lost rows can split a run in two"""
    out = set()
    for e in check(T)['listed']:
        for k, r in enumerate(job['runs']):
            if e['t_start'] < r['tb'] and e['t_end'] >= r['ta']: out.add(k)
    return out
