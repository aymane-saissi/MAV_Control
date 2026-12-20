"""Chapter 32-R: the comparison of chapter 32 on consistent evaluation windows,
with a volume-matched version of every method and checks of robustness. The
methods themselves are those of water_release/flow_learning.py, unchanged.
"""
import numpy as np
from . import flight_log as FL, flow_model as FM, flow_learning as LE

METHODS = ('M0_prior', 'M1_gain', 'M2_refit', 'M3_table', 'M4_learned_alone', 'M5_hybrid')
FULL = ('M2_refit', 'M3_table', 'M4_learned_alone', 'M5_hybrid')
START = 2.0          # s after switch-on counted as start-up when volume is split


def thin(log, n):
    """the log with only every n-th row kept, and the rows at which the switch changes"""
    on = np.nan_to_num(log['on'], nan=-1.0); change = np.concatenate(([True], on[1:] != on[:-1]))
    keep = (np.arange(len(on)) % n == 0) | change
    return {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(on) else v) for k, v in log.items()}


def volume(log, w, values):
    return FL.integrate(log['t'][w['rows']], values)


def volume_matched(log, cal, predict):
    """the predictor times one number: reported volume over predicted volume on the calibration windows"""
    rep = sum(volume(log, w, log['applied_L_min'][w['rows']]) for w in cal); pre = sum(volume(log, w, predict(log, w)) for w in cal)
    c = rep / max(pre, 1e-12)
    return (lambda lg, w: c * predict(lg, w)), float(c)


def weights(t):
    """trapezoid weight of each row, so that sum(weights * values) is the integral"""
    d = np.diff(t); w = np.zeros(len(t)); w[:-1] += d / 2; w[1:] += d / 2
    return w


def volume_by_phase(log, ws, predict):
    """excess predicted volume in start-up, steady and shut-off rows, each as a percentage of all reported volume; and the excess of each window (%)"""
    tot = 0.0; ph = dict(startup=0.0, steady=0.0, shutoff=0.0); per = []
    for w in ws:
        t = log['t'][w['rows']]; a = log['applied_L_min'][w['rows']]; e = predict(log, w) - a; q = weights(t); s_on, s_off = LE.phases(log, w)
        st = (s_on == s_on) & (s_on <= START); sd = (s_on == s_on) & ~st; sh = ~(s_on == s_on)
        ph['startup'] += float(np.sum(q[st] * e[st])); ph['steady'] += float(np.sum(q[sd] * e[sd])); ph['shutoff'] += float(np.sum(q[sh] * e[sh]))
        va = float(np.sum(q * a)); tot += va; per.append(100 * float(np.sum(q * e)) / va)
    return {k: 100 * v / tot for k, v in ph.items()}, per


def strip(s):
    return {a: b for a, b in s.items() if a not in ('sq', 'n')}


def difference(sa, sb, seed=0):
    """RMS of a minus RMS of b over resampled evaluation windows: 90 % interval, in points"""
    rng = np.random.default_rng(seed); qa, qb, n = np.array(sa['sq']), np.array(sb['sq']), np.array(sa['n']); i = rng.integers(0, len(n), (2000, len(n)))
    d = 100 * (np.sqrt(qa[i].sum(1) / n[i].sum(1)) - np.sqrt(qb[i].sum(1) / n[i].sum(1))) / sa['steady_flow']
    return [float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95))]
