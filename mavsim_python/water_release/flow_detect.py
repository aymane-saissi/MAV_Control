"""Chapter 39: measures of a spray run that keep a fault apart from the uncertainty of when the switch was thrown,
and two detectors on them: hand-written rules, and a logistic regression that says which measures moved it.

    M = measures(T)                 one entry per run: its kind, seven measures and their robust z-scores within the job
    rules(M, zc)                    listed runs, by rule        } both return what flow_check_r.check returns:
    learned(M, model)               listed runs, by the model   } dict(runs, listed, ...), each listing with 'what' and 'first'

flow_check_r.py, the site's check, is not changed. See chap39_plan.json.
"""
import json
from pathlib import Path
import numpy as np
from . import flow_check as FC, flow_check_r as FR

NAMES = ('level', 'spread', 'slope', 'dip', 'low2', 'start', 'end')
FLOOR = dict(level=0.01, spread=0.005, slope=0.01, dip=0.01, low2=0.01, start=0.08, end=0.08)                 # the least scatter a measure is credited with
SIDE = dict(level=0, spread=+1, slope=0, dip=+1, low2=-1, start=0, end=0)                                    # which way is a fault: both, only above, only below
SAY = dict(level='level %+.0f %% from the usual', spread='unsteady: varies by %.0f %% in steady spraying', slope='flow changes by %+.0f %% along the run', dip='a reading %.0f %% below the run\'s level', low2='2 s at %.0f %% of the usual level',
           start='flow comes %+.1f s from the usual after switch-on', end='flow goes %+.1f s from the usual at shut-off')
CAP = 20.0


def crossing(t, r, half, rising):
    """the time at which r passes half: going up (the first time) or coming down (the last time), interpolated between two readings"""
    above = r >= half
    if not above.any(): return None
    i = int(np.argmax(above)) if rising else int(len(r) - 1 - np.argmax(above[::-1]))
    j = i - 1 if rising else i + 1
    if j < 0 or j >= len(r) or r[j] != r[j] or r[i] == r[j]: return float(t[i])
    return float(t[j] + (half - r[j]) / (r[i] - r[j]) * (t[i] - t[j]))


def measures(T):
    ps = FC.pieces(T); out = []; raw = []
    for p in ps:
        m = FC.plain(T, p); kind = FR.kind_of(m); e = dict(run=p['k'], t_start=float(T['t'][p['a']]), t_end=float(T['t'][p['b']]), kind=kind, plain=m, x=None)
        if kind is None:
            rows = p['rows']; t = T['t'][rows]; r = T['applied'][rows] / np.clip(FR.asked(T, p), 1e-9, None); ok = r == r; st = p['inside'] & (p['s_on'] > 2.0) & (p['s_off'] < -0.5) & ok
            if st.sum() >= 4:
                ts, rs = t[st], r[st]; level = float(np.median(rs)); a1, a0 = np.polyfit(ts - ts[0], rs, 1); n = max(2, int(round(2.0 / max(np.median(np.diff(ts)), 1e-3))))
                low2 = float(np.min(np.convolve(rs, np.ones(n) / n, 'valid'))) if len(rs) >= n else float(np.mean(rs))
                e['x'] = dict(level=level, spread=float(np.std(rs - (a0 + a1 * (ts - ts[0])))), slope=float(a1 * (ts[-1] - ts[0])), dip=float(1 - rs.min() / max(level, 1e-9)), low2=low2); raw.append((e, p, t, r, ok))
        out.append(e)
    have = [e for e in out if e['x']]
    if len(have) < FC.LEARN: return dict(runs=out, usual=None, could_not_learn=True)
    L = float(np.median([e['x']['level'] for e in have]))
    for e, p, t, r, ok in raw:                                                   # the two timing measures need the job's usual level
        on = np.flatnonzero(ok & (p['s_on'] > -1.5) & (p['s_on'] <= 6.0)); off = np.flatnonzero(ok & (p['s_off'] >= -6.0) & (p['s_off'] <= 2.5))
        c1 = crossing(t[on], r[on], 0.5 * L, True) if len(on) > 1 else None; c2 = crossing(t[off], r[off], 0.5 * L, False) if len(off) > 1 else None
        e['x']['start'] = (c1 - T['t'][p['a']]) if c1 is not None else 6.0; e['x']['end'] = (c2 - T['t'][p['b']]) if c2 is not None else -6.0; e['x']['low2'] /= L
    usual = {}
    for n in NAMES:
        v = np.array([e['x'][n] for e in have]); med = float(np.median(v)); usual[n] = (med, max(1.4826 * float(np.median(np.abs(v - med))), FLOOR[n]))
    for e in have: e['z'] = {n: (e['x'][n] - usual[n][0]) / usual[n][1] for n in NAMES}
    return dict(runs=out, usual=usual, could_not_learn=False)


def one_sided(z):
    """how far each measure is on the side that is a fault, capped: what both detectors read"""
    return np.array([min(CAP, max(0.0, SIDE[n] * z[n]) if SIDE[n] else abs(z[n])) for n in NAMES])


def words(e, usual, names):
    x = e['x']; out = []
    for n in names:
        v = dict(level=100 * (x['level'] / usual['level'][0] - 1), spread=100 * x['spread'], slope=100 * x['slope'], dip=100 * x['dip'], low2=100 * x['low2'], start=x['start'] - usual['start'][0], end=x['end'] - usual['end'][0])[n]; out.append(SAY[n] % v)
    return out


def matters(e, usual):
    """the sizes below which a measure is not worth a listing, whatever its z"""
    x = e['x']
    return dict(level=abs(x['level'] / usual['level'][0] - 1) >= 0.03, start=abs(x['start'] - usual['start'][0]) >= 0.4, end=abs(x['end'] - usual['end'][0]) >= 0.4, dip=x['dip'] >= 0.15, low2=x['low2'] < 0.85 * usual['low2'][0] / max(usual['level'][0], 1e-9) * usual['level'][0] and x['low2'] < 0.85,
                spread=x['spread'] > 0.04, slope=abs(x['slope']) >= 0.08)


def listing(M, fired):
    """fired(e) -> the measures to name, most telling first, or []"""
    out = []
    for e in M['runs']:
        r = dict(run=e['run'], t_start=e['t_start'], t_end=e['t_end'], kind=e['kind'], what=[], first=None, learned=False); m = e['plain']
        if e['kind'] == 'readings missing': r['what'] = ['no flow reading for %.0f s of %.0f s' % (max(m['missing_s'], m['missing_share'] * m['seconds']), m['seconds'])]; r['first'] = 'readings missing'
        elif e['kind'] == 'no flow': r['what'] = ['spray switch on, no flow reported for %.0f s of %.0f s' % (max(m['no_flow_s'], m['no_flow_share'] * m['seconds']), m['seconds'])]; r['first'] = 'no flow'
        elif e.get('z') and not M['could_not_learn']:
            names = fired(e)
            if names: r['what'] = words(e, M['usual'], names); r['first'] = names[0]; r['kind'] = 'flow fault'
        out.append(r)
    return dict(runs=out, listed=[r for r in out if r['what']], checked=len(out), could_not_learn=M['could_not_learn'])


def rules(M, zc):
    def fired(e):
        z = one_sided(e['z']); ok = matters(e, M['usual']); hit = [(z[i], n) for i, n in enumerate(NAMES) if z[i] > zc and ok[n]]
        return [n for _, n in sorted(hit, reverse=True)]
    return listing(M, fired)


def learned(M, model):
    w, b, cut = np.array(model['weights']), model['bias'], model['cut']
    def fired(e):
        z = one_sided(e['z']); score = float(w @ z + b)
        if score <= cut: return []
        c = w * z; order = np.argsort(-c); return [NAMES[i] for i in order[:2] if c[i] > 0.15 * max(c[order[0]], 1e-9)]
    return listing(M, fired)


def fit(X, y, l2=1.0, steps=400):
    """a logistic regression by Newton steps; X: one-sided z-scores, y: 1 for a fault that is in the record"""
    A = np.column_stack((X, np.ones(len(X)))); w = np.zeros(A.shape[1]); R = l2 * np.eye(A.shape[1]); R[-1, -1] = 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(A @ w, -30, 30))); g = A.T @ (p - y) + R @ w; H = (A * (p * (1 - p))[:, None]).T @ A + R + 1e-9 * np.eye(len(w)); step = np.linalg.solve(H, g); w = w - step
        if np.max(np.abs(step)) < 1e-8: break
    return w[:-1], float(w[-1])


def model():
    return json.load(open(Path(__file__).with_name('chap39_model.json')))
