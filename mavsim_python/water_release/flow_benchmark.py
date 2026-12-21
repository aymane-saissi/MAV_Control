"""Chapter 38: what the benchmark of the flow check is made of.

    made_up_job(seed)          an invented job: lanes, a recorder interval, a flow that rises, overshoots, falls and is noisy
    plant(T, k, family, size)  a copy of a track with one fault of a named family and size in run k (1-based)
    FAMILIES                   every family and the sizes tried; CLEAR and NEGLIGIBLE say which sizes the marks are about

Nothing here changes the check itself (flow_check.py).
"""
import numpy as np
from . import flow_check as FC

FAMILIES = dict(low_throughout_pct=[2, 3, 5, 7.5, 10, 15, 25], high_throughout_pct=[2, 5, 10, 20], opens_late_s=[0.1, 0.25, 0.5, 1, 2], shuts_early_s=[0.1, 0.5, 1, 2], shuts_late_s=[0.1, 0.5, 1, 2],
                dip_to_half_for_s=[0.5, 1, 2, 4], dip_to_zero_for_s=[0.5, 1, 2], dip_to_80pct_for_s=[4], ramp_down_to_pct_at_the_end=[85, 70, 50], swings_pct_with_a_2s_period=[10, 20, 40],
                readings_blank_share_pct=[10, 30, 60], readings_blank_for_s=[1, 3], no_flow=[1])
CLEAR = dict(low_throughout_pct=[10, 15, 25], high_throughout_pct=[10, 20], opens_late_s=[1, 2], shuts_early_s=[1, 2], shuts_late_s=[1, 2], dip_to_half_for_s=[2, 4], dip_to_zero_for_s=[2], ramp_down_to_pct_at_the_end=[70, 50],
             swings_pct_with_a_2s_period=[40], readings_blank_share_pct=[30, 60], readings_blank_for_s=[3], no_flow=[1])
NEGLIGIBLE = dict(low_throughout_pct=[2], high_throughout_pct=[2], opens_late_s=[0.1], shuts_early_s=[0.1], shuts_late_s=[0.1])
KIND = dict(readings_blank_share_pct='readings missing', readings_blank_for_s='readings missing', no_flow='no flow')          # every other family: 'flow fault'
INTERVALS = (0.1, 0.2, 0.4, 1.0)
TIMED = ('opens_late_s', 'shuts_early_s', 'shuts_late_s', 'dip_to_half_for_s', 'dip_to_zero_for_s', 'dip_to_80pct_for_s', 'readings_blank_for_s')


def made_up_job(seed, asked_when_off=True):
    """an invented job (see chap38_plan.json). asked_when_off: the flow asked for is recorded between runs too, as on the AT-502B; False: it is zero there."""
    g = np.random.default_rng(1000 + seed); dt = INTERVALS[seed % 4]; runs = 20; length = g.uniform(8, 25); base = g.uniform(150, 500); tau_on, over, tau_off, noise = g.uniform(0.1, 0.6), g.uniform(0, 0.25), g.uniform(0.1, 0.5), g.uniform(0.005, 0.03)
    t, x, y, on, ask, rep = [], [], [], [], [], []; start = 5.0
    for k in range(runs):
        L = length * g.uniform(0.85, 1.15); ta = start + g.uniform(0, dt); tb = ta + L; gain = 1 + 0.01 * g.standard_normal(); tt = np.arange(np.floor((ta - 3) / dt), np.ceil((tb + 3) / dt) + 1) * dt
        s, s2 = tt - ta, tt - tb; inside = (s >= 0) & (s2 < 0); asked = base * (1 + 0.03 * np.sin(2 * np.pi * tt / 600.0))
        level = gain * (1 - np.exp(-np.clip(s, 0, None) / tau_on)) * (1 + over * np.exp(-np.clip(s, 0, None) / 0.5)); end = gain * (1 - np.exp(-L / tau_on))
        flow = np.where(s < 0, 0.0, np.where(inside, level, end * np.exp(-np.clip(s2, 0, None) / tau_off))) * asked * (1 + noise * g.standard_normal(len(tt)))
        along = 60.0 * s if k % 2 == 0 else 60.0 * (L - s)
        t += list(tt); x += list(along); y += [20.0 * k] * len(tt); on += list(inside.astype(float)); ask += list(asked if asked_when_off else asked * inside); rep += list(np.clip(flow, 0, None)); start = tb + 30.0
    T = dict(t=np.array(t), x=np.array(x), y=np.array(y), on=np.array(on), required=np.array(ask), applied=np.array(rep), width=20.0, dt=dt, seed=seed); edge = np.flatnonzero(np.diff(np.concatenate(([0.0], T['on'], [0.0]))))
    T['runs'] = [(int(a), int(b) - 1) for a, b in zip(edge[::2], edge[1::2])]
    return T


def plant(T, k, family, size):
    """a copy of the track with the fault in run k (1-based); None if the fault is too long for the run"""
    a, b = T['runs'][k - 1]; t = T['t']; L = float(t[b] - t[a])
    if family in TIMED and size > L - 3.0: return None
    if L < 6.0: return None
    out = dict(T, applied=np.array(T['applied'], float)); p = FC.pieces(T)[k - 1]; rows = p['rows']; tt = t[rows]; v = out['applied'][rows].copy(); mid = 0.5 * (t[a] + t[b]); inside = p['inside']
    if family == 'low_throughout_pct': v = (1 - size / 100) * v
    elif family == 'high_throughout_pct': v = (1 + size / 100) * v
    elif family == 'opens_late_s': v = np.where(tt < mid, np.interp(tt - size, tt, v, left=0.0), v)
    elif family == 'shuts_late_s': v = np.where(tt >= mid, np.interp(tt - size, tt, v), v)
    elif family == 'shuts_early_s': v = np.where(tt >= mid, np.interp(tt + size, tt, v, right=0.0), v)
    elif family in ('dip_to_half_for_s', 'dip_to_zero_for_s', 'dip_to_80pct_for_s'): v = np.where(np.abs(tt - mid) <= size / 2, dict(dip_to_half_for_s=0.5, dip_to_zero_for_s=0.0, dip_to_80pct_for_s=0.8)[family] * v, v)
    elif family == 'ramp_down_to_pct_at_the_end': v = np.where(inside, (1 - (1 - size / 100) * np.clip((tt - t[a]) / L, 0, 1)) * v, v)
    elif family == 'swings_pct_with_a_2s_period': v = np.where(inside, (1 + size / 100 * np.sin(2 * np.pi * (tt - t[a]) / 2.0)) * v, v)
    elif family == 'readings_blank_share_pct':
        g = np.random.default_rng(7919 * k + int(size)); i = np.flatnonzero(inside); v[g.choice(i, max(1, int(round(size / 100 * len(i)))), replace=False)] = np.nan
    elif family == 'readings_blank_for_s': v = np.where(np.abs(tt - mid) <= size / 2, np.nan, v)
    elif family == 'no_flow': v = np.where(inside, 0.0, v)
    else: raise ValueError(family)
    out['applied'][rows] = v
    return out
