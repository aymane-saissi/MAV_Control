"""Chapter 38-R: the per-run flow check, repaired against the benchmark of chapter 38.

Same use as flow_check.check(T). What differs (chap38R_plan.json):
  - the usual flow is the median over every ordinary run, and every run is checked, the first ones included;
  - a sixth measure, unsteadiness;
  - the volume and start-up / shut-off lines widen with the recorder interval;
  - where the file gives no asked flow outside a run, the run's own asked flow is used there;
  - 'no flow' is a run mostly without flow; a stop inside a run that otherwise sprays is a flow fault;
  - rows without a reading are left out of the measures, and listed from 5 % of rows or 1 s on end.
flow_check.py is left as chapters 37 and 38 judged it.
"""
import numpy as np
from . import flight_log as FL, flow_check as FC

EDGES, EDGE_S, LEARN = FC.EDGES, FC.EDGE_S, FC.LEARN
MISSING_SHARE, MISSING_S, NO_FLOW_LEVEL, NO_FLOW_SHARE, STOP_S = 0.05, 1.0, 0.05, 0.50, 2.0
VOLUME_PCT, EDGE_PCT, EDGE_PCT_PER_S, STEADY_BAND = 5.0, 25.0, 37.5, (0.8, 1.2)
UNSTEADY_TIMES, UNSTEADY_MIN = 4.0, 0.06


def asked(T, p):
    """the flow asked for on the rows of a run; where the file gives none outside the run, the run's own median"""
    req = np.array(T['required'][p['rows']], float); inside = p['inside']; own = float(np.median(req[inside])) if inside.any() else 0.0
    return np.where(~inside & (req <= 0), own, req)


def kind_of(m):
    if m['missing_share'] > MISSING_SHARE or m['missing_s'] >= MISSING_S: return 'readings missing'
    if m['no_flow_share'] > NO_FLOW_SHARE: return 'no flow'
    return None


def bins(T, p):
    """one run's reported over asked flow: a mean per time bin after switch-on and after switch-off, its steady median and its steady spread"""
    r = T['applied'][p['rows']] / np.clip(asked(T, p), 1e-9, None); ok = r == r; on, off = [np.nan] * len(EDGES), [np.nan] * len(EDGES)
    i_on = np.searchsorted(EDGES, p['s_on']); i_off = np.searchsorted(EDGES, p['s_off']); early = p['inside'] & (p['s_on'] <= EDGES[-1]) & ok; after = ~p['inside'] & (p['s_off'] > 0) & (p['s_off'] <= EDGES[-1]) & ok
    for b in range(len(EDGES)):
        if (early & (i_on == b)).any(): on[b] = float(np.mean(r[early & (i_on == b)]))
        if (after & (i_off == b)).any(): off[b] = float(np.mean(r[after & (i_off == b)]))
    st = p['inside'] & (p['s_on'] > EDGES[-1]) & ok
    return on, off, (float(np.median(r[st])) if st.any() else np.nan)


class Table:
    """the usual reported over asked flow: the median, bin by bin, over the ordinary runs"""
    def __init__(self, T, ps):
        each = [bins(T, p) for p in ps]; med = lambda v: float(np.nanmedian(v)) if np.isfinite(v).any() else np.nan
        self.steady = med(np.array([e[2] for e in each])); self.steady = 1.0 if self.steady != self.steady else self.steady
        self.on = [med(np.array([e[0][b] for e in each])) for b in range(len(EDGES))]; self.off = [med(np.array([e[1][b] for e in each])) for b in range(len(EDGES))]; self.runs = [p['k'] for p in ps]
        self.on = [self.steady if v != v else v for v in self.on]; have = [i for i, v in enumerate(self.off) if v == v]; self.off = [v if v == v else (float(self.off[min(have, key=lambda j: abs(j - i))]) if have else 0.0) for i, v in enumerate(self.off)]
        self.spread = 0.0; sp = [spread(T, p, self) for p in ps]; sp = [v for v in sp if v is not None]; self.spread = float(np.median(sp)) if sp else 0.0

    def predict(self, T, p):
        req = asked(T, p); out = np.zeros(len(req))
        for i, (s, s2, inside) in enumerate(zip(p['s_on'], p['s_off'], p['inside'])):
            if inside: out[i] = (self.steady if s > EDGES[-1] else self.on[int(np.searchsorted(EDGES, s))]) * req[i]
            elif 0 < s2 <= EDGES[-1]: out[i] = self.off[int(np.searchsorted(EDGES, s2))] * req[i]
        return out


def steady_rows(T, p):
    return p['inside'] & (p['s_on'] > EDGE_S) & (p['s_off'] < -0.5) & ~np.isnan(T['applied'][p['rows']])


def spread(T, p, table):
    """the standard deviation of reported over expected flow in steady spraying; None with fewer than five readings"""
    m = steady_rows(T, p)
    if m.sum() < 5: return None
    return float(np.std(T['applied'][p['rows']][m] / np.clip(table.predict(T, p)[m], 1e-9, None)))


def against_the_table(T, p, table):
    rows = p['rows']; ok = ~np.isnan(T['applied'][rows]); t = T['t'][rows]; a = np.nan_to_num(T['applied'][rows]); pr = table.predict(T, p); steady_flow = float(np.median(T['required'][p['a']:p['b'] + 1])); inside = p['inside']
    ti = T['t'][p['a']:p['b'] + 1]; dt = float(np.median(np.diff(ti))) if len(ti) > 1 else 0.0; L = max(float(ti[-1] - ti[0]), 1e-9)
    def mean_over_time(m):
        m = m & ok
        return float(FL.integrate(t[m], a[m] - pr[m]) * 60.0 / max(t[m][-1] - t[m][0], 1e-9)) if m.sum() > 1 else (float(a[m][0] - pr[m][0]) if m.sum() == 1 else 0.0)
    va, vp = (FL.integrate(t[ok], a[ok]), FL.integrate(t[ok], pr[ok])) if ok.sum() > 1 else (0.0, 0.0); st = inside & (p['s_on'] <= EDGE_S); sh = ~inside & (p['s_off'] > 0) & (p['s_off'] <= EDGE_S); m = steady_rows(T, p); lo = hi = 1.0
    if m.sum() >= 3:
        tt, ra, rp = t[m], a[m], pr[m]; n = max(int(round(EDGE_S / max(np.median(np.diff(tt)), 1e-3))), 2)
        if len(tt) >= n:
            k = np.ones(n); r = np.convolve(ra, k, 'valid') / np.clip(np.convolve(rp, k, 'valid'), 1e-9, None); lo, hi = float(r.min()), float(r.max())
    none = inside & ok & (a < NO_FLOW_LEVEL * np.clip(asked(T, p), 1e-9, None)) & (p['s_on'] > EDGE_S)
    return dict(volume_pct=100 * (va / max(vp, 1e-9) - 1) if vp > 0 else 0.0, startup_pct=100 * mean_over_time(st) / steady_flow, shutoff_pct=100 * mean_over_time(sh) / steady_flow, steady_low=lo, steady_high=hi, spread=spread(T, p, table), stop_s=FC.longest(none, t),
                volume_line=max(VOLUME_PCT, 100 * dt / L), edge_line=max(EDGE_PCT, EDGE_PCT_PER_S * dt), usual_spread=table.spread)


def words(m):
    f = []
    if m['stop_s'] >= STOP_S: f.append('no flow for %.0f s' % m['stop_s'])
    if abs(m['volume_pct']) > m['volume_line']: f.append('volume %+.1f %%' % m['volume_pct'])
    if abs(m['startup_pct']) > m['edge_line']: f.append('start-up %+.0f %% of steady flow' % m['startup_pct'])
    if abs(m['shutoff_pct']) > m['edge_line']: f.append('shut-off %+.0f %% of steady flow' % m['shutoff_pct'])
    if m['steady_low'] < STEADY_BAND[0]: f.append('2 s of steady spraying at %.0f %% of expected' % (100 * m['steady_low']))
    if m['steady_high'] > STEADY_BAND[1]: f.append('2 s of steady spraying at %.0f %% of expected' % (100 * m['steady_high']))
    if m['spread'] is not None and m['spread'] > max(UNSTEADY_TIMES * m['usual_spread'], UNSTEADY_MIN): f.append('unsteady: flow varies by %.0f %% in steady spraying (usual %.0f %%)' % (100 * m['spread'], 100 * m['usual_spread']))
    return f


def check(T):
    """every spray run looked at; returns dict(runs, listed, learned_from, checked) as flow_check.check does. No run is exempt: 'learned' is False for all."""
    ps = FC.pieces(T); first = [FC.plain(T, p) for p in ps]; kinds = [kind_of(m) for m in first]; ordinary = [p for p, k in zip(ps, kinds) if k is None]
    if len(ordinary) < LEARN:                                                                         # too few ordinary runs to learn the usual flow: a run with no flow, or no readings, is still plain to see (chapter 41-R)
        out = []
        for p, m, kind in zip(ps, first, kinds):
            e = dict(run=p['k'], t_start=float(T['t'][p['a']]), t_end=float(T['t'][p['b']]), kind=kind, what=[], measures=m, learned=False)
            if kind == 'readings missing': e['what'] = ['no flow reading for %.0f s of %.0f s' % (max(m['missing_s'], m['missing_share'] * m['seconds']), m['seconds'])]
            elif kind == 'no flow': e['what'] = ['spray switch on, no flow reported for %.0f s of %.0f s' % (max(m['no_flow_s'], m['no_flow_share'] * m['seconds']), m['seconds'])]
            if kind: e['flown_again'], e['flown_again_by'] = FC.flown_again(T, p['k'])
            out.append(e)
        return dict(runs=out, listed=[e for e in out if e['what']], learned_from=[p['k'] for p in ordinary], checked=len(out), could_not_learn=True)
    table = Table(T, ordinary); out = []
    for p, m, kind in zip(ps, first, kinds):
        e = dict(run=p['k'], t_start=float(T['t'][p['a']]), t_end=float(T['t'][p['b']]), kind=kind, what=[], measures=m, learned=False)
        if kind == 'readings missing': e['what'] = ['no flow reading for %.0f s of %.0f s' % (max(m['missing_s'], m['missing_share'] * m['seconds']), m['seconds'])]
        elif kind == 'no flow': e['what'] = ['spray switch on, no flow reported for %.0f s of %.0f s' % (max(m['no_flow_s'], m['no_flow_share'] * m['seconds']), m['seconds'])]
        else:
            mm = against_the_table(T, p, table); e['measures'] = dict(m, **mm); e['what'] = words(mm); e['kind'] = 'flow fault' if e['what'] else None
        if kind in ('readings missing', 'no flow'): e['flown_again'], e['flown_again_by'] = FC.flown_again(T, p['k'])
        out.append(e)
    return dict(runs=out, listed=[e for e in out if e['what']], learned_from=table.runs, checked=len(out), could_not_learn=False)
