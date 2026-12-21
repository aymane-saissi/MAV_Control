"""Chapter 37: the flow check, made per spray run.

The check of chapters 28b to 36-R worked on 'windows' (runs close together
were merged into one, and a window that was mostly zero flow was dropped
before it was looked at). Here the unit is the spray run, numbered as in the
track, and nothing is dropped: a run with no flow, or with no readings, is
the first thing listed.

    check(T)   -> one entry per listed run: what, when, and whether the same
                  ground was flown again
    inject()   -> a copy of the track with a fault put into one run (tests)

T: a track with t, x, y, on, runs, width, and required / applied flow in
L/min. A missing reading is a nan in applied, not a zero.
"""
import numpy as np
from . import flight_log as FL

EDGES = np.array([0.05, 0.15, 0.3, 0.5, 0.8, 1.2, 2.0])          # time since the switch, s (chapter 32)
BEFORE, AFTER, EDGE_S = 1.0, 2.0, 2.0
MISSING_SHARE, NO_FLOW_LEVEL, NO_FLOW_SHARE, STRETCH_S = 0.20, 0.05, 0.50, 2.0
VOLUME_PCT, EDGE_PCT, STEADY_BAND = 5.0, 25.0, (0.8, 1.2)
LEARN, FLOWN_AGAIN_SHARE = 3, 0.80
FAULTS = ('low_10pct', 'opens_1s_late', 'shuts_1s_late', 'half_flow_3s', 'no_flow', 'readings_missing')


def longest(mask, t):
    """the longest unbroken stretch of True, in seconds"""
    best = 0.0; start = None
    for i, m in enumerate(mask):
        if m and start is None: start = i
        if (not m or i == len(mask) - 1) and start is not None:
            end = i if m else i - 1; best = max(best, float(t[end] - t[start]) + (float(np.median(np.diff(t))) if len(t) > 1 else 0.0)); start = None
    return best


def pieces(T):
    """for every run: its rows, and the rows around it that belong to it (1 s before, 2 s after, not past half way to its neighbours)"""
    t = T['t']; out = []
    for k, (a, b) in enumerate(T['runs']):
        lo = t[a] - BEFORE if k == 0 else max(t[a] - BEFORE, 0.5 * (t[T['runs'][k - 1][1]] + t[a]))
        hi = t[b] + AFTER if k == len(T['runs']) - 1 else min(t[b] + AFTER, 0.5 * (t[b] + t[T['runs'][k + 1][0]]))
        i0 = a; i1 = b
        while i0 > 0 and t[i0 - 1] >= lo and t[i0] - t[i0 - 1] <= 2.0: i0 -= 1
        while i1 < len(t) - 1 and t[i1 + 1] <= hi and t[i1 + 1] - t[i1] <= 2.0: i1 += 1
        rows = np.arange(i0, i1 + 1); out.append(dict(k=k + 1, a=a, b=b, rows=rows, s_on=t[rows] - t[a], s_off=t[rows] - t[b], inside=(rows >= a) & (rows <= b)))
    return out


def plain(T, p):
    """what can be said of a run before any table: the share of readings missing, the share with no flow, and the longest stretch of each"""
    i = np.arange(p['a'], p['b'] + 1); t = T['t'][i]; rep, ask = T['applied'][i], T['required'][i]; miss = np.isnan(rep); none = ~miss & (rep < NO_FLOW_LEVEL * np.clip(ask, 1e-9, None)); late = (t - t[0]) > EDGE_S
    return dict(missing_share=float(miss.mean()), missing_s=longest(miss, t), no_flow_share=float(none.mean()), no_flow_s=longest(none & late, t), seconds=float(t[-1] - t[0]))


def kind_of(m):
    if m['missing_share'] > MISSING_SHARE or m['missing_s'] >= STRETCH_S: return 'readings missing'
    if m['no_flow_share'] > NO_FLOW_SHARE or m['no_flow_s'] >= STRETCH_S: return 'no flow'
    return None


class Table:
    """reported over asked flow against time since switch-on and since switch-off, from a few ordinary runs"""
    def __init__(self, T, ps, as_planned=False):
        """as_planned: an empty bin after switch-off predicts zero, as the chapter's plan had it. Otherwise (the repair made after the result)
        an empty bin takes the value of the nearest bin that has readings: the recorder's rows fall 0.1 s or 0.2 s after the switch from run to run."""
        on, off, steady = [[] for _ in EDGES], [[] for _ in EDGES], []
        for p in ps:
            r = T['applied'][p['rows']] / np.clip(T['required'][p['rows']], 1e-9, None)
            for s, s2, inside, y in zip(p['s_on'], p['s_off'], p['inside'], r):
                if y != y: continue
                if inside: (steady if s > EDGES[-1] else on[int(np.searchsorted(EDGES, s))]).append(y)
                elif 0 < s2 <= EDGES[-1]: off[int(np.searchsorted(EDGES, s2))].append(y)
        self.steady = float(np.mean(steady)) if steady else 1.0; self.on = [float(np.mean(b)) if b else self.steady for b in on]; self.runs = [p['k'] for p in ps]
        have = [i for i, b in enumerate(off) if b]; self.off = [float(np.mean(b)) if b else (0.0 if as_planned or not have else float(np.mean(off[min(have, key=lambda j: abs(j - i))]))) for i, b in enumerate(off)]

    def predict(self, T, p):
        req = T['required'][p['rows']]; out = np.zeros(len(req))
        for i, (s, s2, inside) in enumerate(zip(p['s_on'], p['s_off'], p['inside'])):
            if inside: out[i] = (self.steady if s > EDGES[-1] else self.on[int(np.searchsorted(EDGES, s))]) * req[i]
            elif 0 < s2 <= EDGES[-1]: out[i] = self.off[int(np.searchsorted(EDGES, s2))] * req[i]
        return out


def against_the_table(T, p, table, as_planned=False):
    t = T['t'][p['rows']]; a = np.nan_to_num(T['applied'][p['rows']]); pr = table.predict(T, p); steady_flow = float(np.median(T['required'][p['a']:p['b'] + 1]))
    edge = (lambda m: float(np.mean(a[m] - pr[m]))) if as_planned else (lambda m: float(FL.integrate(t[m], a[m] - pr[m]) * 60.0 / max(t[m][-1] - t[m][0], 1e-9)) if m.sum() > 1 else 0.0)   # the repair: an average over time, not over rows
    va, vp = FL.integrate(t, a), FL.integrate(t, pr); st = p['inside'] & (p['s_on'] <= EDGE_S); sh = ~p['inside'] & (p['s_off'] > 0) & (p['s_off'] <= EDGE_S); m = p['inside'] & (p['s_on'] > EDGE_S) & (p['s_off'] < -0.5); lo = hi = 1.0
    if m.sum() >= 3:
        tt, ra, rp = t[m], a[m], pr[m]; n = max(int(round(EDGE_S / max(np.median(np.diff(tt)), 1e-3))), 2)
        if len(tt) >= n:
            k = np.ones(n); r = np.convolve(ra, k, 'valid') / np.clip(np.convolve(rp, k, 'valid'), 1e-9, None); lo, hi = float(r.min()), float(r.max())
    return dict(volume_pct=100 * (va / max(vp, 1e-9) - 1), startup_pct=100 * edge(st) / steady_flow if st.any() else 0.0, shutoff_pct=100 * edge(sh) / steady_flow if sh.any() else 0.0, steady_low=lo, steady_high=hi)


def words(m):
    f = []
    if abs(m['volume_pct']) > VOLUME_PCT: f.append('volume %+.1f %%' % m['volume_pct'])
    if abs(m['startup_pct']) > EDGE_PCT: f.append('start-up %+.0f %% of steady flow' % m['startup_pct'])
    if abs(m['shutoff_pct']) > EDGE_PCT: f.append('shut-off %+.0f %% of steady flow' % m['shutoff_pct'])
    if m['steady_low'] < STEADY_BAND[0]: f.append('2 s of steady spraying at %.0f %% of expected' % (100 * m['steady_low']))
    if m['steady_high'] > STEADY_BAND[1]: f.append('2 s of steady spraying at %.0f %% of expected' % (100 * m['steady_high']))
    return f


def flown_again(T, k):
    """does a later run cover at least 80 % of run k (1-based) within half a lane spacing?"""
    a, b = T['runs'][k - 1]; P = np.column_stack((T['x'][a:b + 1], T['y'][a:b + 1])); near = np.zeros(len(P), bool); by = []
    for j in range(k, len(T['runs'])):
        c, d = T['runs'][j]; Q = np.column_stack((T['x'][c:d + 1], T['y'][c:d + 1])); seg = np.hypot(*np.diff(Q, axis=0).T).max() if len(Q) > 1 else 0.0
        hit = np.sqrt(((P[:, None, :] - Q[None, :, :]) ** 2).sum(-1)).min(1) <= np.hypot(T['width'] / 2, seg / 2)
        if hit.mean() > 0.2: by.append(j + 1)
        near |= hit
    return bool(near.mean() >= FLOWN_AGAIN_SHARE), by


def check(T, as_planned=False):
    """every spray run looked at; returns dict(runs=[one entry per run], listed=[those with something to say], learned_from=[...])"""
    ps = pieces(T); first = [plain(T, p) for p in ps]; kinds = [kind_of(m) for m in first]; ordinary = [p for p, k in zip(ps, kinds) if k is None][:LEARN]
    if len(ordinary) < LEARN: return dict(runs=[], listed=[], learned_from=[p['k'] for p in ordinary], checked=0)
    table = Table(T, ordinary, as_planned); out = []
    for p, m, kind in zip(ps, first, kinds):
        e = dict(run=p['k'], t_start=float(T['t'][p['a']]), t_end=float(T['t'][p['b']]), kind=kind, what=[], measures=m, learned=p['k'] in table.runs)
        if kind == 'readings missing': e['what'] = ['no flow reading for %.0f s of %.0f s' % (max(m['missing_s'], m['missing_share'] * m['seconds']), m['seconds'])]
        elif kind == 'no flow': e['what'] = ['spray switch on, no flow reported for %.0f s of %.0f s' % (max(m['no_flow_s'], m['no_flow_share'] * m['seconds']), m['seconds'])]
        else:
            mm = against_the_table(T, p, table, as_planned); e['measures'] = dict(m, **mm); e['what'] = [] if e['learned'] else words(mm); e['kind'] = 'flow fault' if e['what'] else None
        if kind in ('readings missing', 'no flow'): e['flown_again'], e['flown_again_by'] = flown_again(T, p['k'])
        out.append(e)
    return dict(runs=out, listed=[e for e in out if e['what']], learned_from=table.runs, checked=sum(not e['learned'] for e in out))


def inject(T, k, kind):
    """a copy of the track with a fault in run k (1-based); None if the run is too short for it"""
    a, b = T['runs'][k - 1]; t = T['t']
    if t[b] - t[a] < 6.0: return None
    out = dict(T, applied=np.array(T['applied'], float)); p = pieces(T)[k - 1]; rows = p['rows']; tt = t[rows]; v = out['applied'][rows].copy(); mid = 0.5 * (t[a] + t[b])
    if kind == 'low_10pct': v = 0.9 * v
    elif kind == 'opens_1s_late': v = np.where(tt < mid, np.interp(tt - 1.0, tt, v, left=0.0), v)
    elif kind == 'shuts_1s_late': v = np.where(tt >= mid, np.interp(tt - 1.0, tt, v), v)
    elif kind == 'half_flow_3s': v = np.where(np.abs(tt - mid) <= 1.5, 0.5 * v, v)
    elif kind == 'no_flow': v = np.where(p['inside'], 0.0, v)
    elif kind == 'readings_missing': v = np.where(p['inside'], np.nan, v)
    else: raise ValueError(kind)
    out['applied'][rows] = v
    return out
