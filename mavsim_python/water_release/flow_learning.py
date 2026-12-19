"""Learning one aircraft's boom-flow behaviour from its first few spray runs
(chapter 32). Six ways of predicting the flow a recorder reports, from the
flow asked for and the spray switch:

    M0  the physical model of chapter 28b with another aircraft's parameters
    M1  M0 with its gain refitted
    M2  all six physical parameters refitted
    M3  a table of reported/asked against time since the switch (no physics)
    M4  kernel ridge regression of the same (no physics)
    M5  M1 plus kernel ridge regression of what M1 leaves over (hybrid)

Windows, scored rows and the meter rule are those of water_release/flow_model.py.
"""
import numpy as np
from scipy.optimize import minimize
from . import flight_log as FL, flow_model as FM

EDGES = np.array([0.05, 0.15, 0.3, 0.5, 0.8, 1.2, 2.0])
LENGTHS, RIDGES = (0.1, 0.2, 0.4, 0.8), (1e-3, 1e-2, 1e-1)
LO = dict(gain=0.8, d_on=-0.2, d_off=-0.2, tau=0.0, A=0.0, tau_o=0.02); HI = dict(gain=1.2, d_on=0.6, d_off=0.8, tau=0.6, A=1.5, tau_o=1.0)
KEYS = ('gain', 'd_on', 'd_off', 'tau', 'A', 'tau_o')


def phases(log, w):
    """for each row of a window: time since the spray was last switched on (nan unless it is on) and since it was last switched off (nan unless it is off after a run)"""
    t = log['t'][w['rows']]; s_on = np.full(len(t), np.nan); s_off = np.full(len(t), np.nan)
    for t_on, t_off in w['events']:
        on = (t >= t_on) & (t < t_off); s_on[on] = t[on] - t_on; s_off[on] = np.nan
        off = t >= t_off; s_off[off] = t[off] - t_off; s_on[off] = np.nan
    return s_on, s_off


def thin(log):
    """the log with every second row removed, the rows at which the switch changes kept"""
    on = np.nan_to_num(log['on'], nan=-1.0); change = np.concatenate(([True], on[1:] != on[:-1]))
    keep = (np.arange(len(on)) % 2 == 0) | change
    return {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(on) else v) for k, v in log.items()}


def usable(log):
    return [w for w in FM.windows(log) if not FM.zero_interval(log, w)]


# ---- physical
def fit_gain(log, ws, p):
    unit = dict(p, gain=1.0); num = den = 0.0
    for w in ws:
        u = FM.predict_window(log, w, unit); a = log['applied_L_min'][w['rows']]; num += float(np.sum(u * a)); den += float(np.sum(u * u))
    return dict(p, gain=float(np.clip(num / max(den, 1e-12), LO['gain'], HI['gain'])))


def refit(log, ws, p0):
    full = lambda x: dict({k: float(np.clip(v, LO[k], HI[k])) for k, v in zip(KEYS, x)}, meter=p0.get('meter', 'mean'))
    f = lambda x: sum(float(np.sum((FM.predict_window(log, w, full(x)) - log['applied_L_min'][w['rows']]) ** 2)) for w in ws)
    best = None
    for x0 in ([p0[k] for k in KEYS], [1.0, 0.05, 0.05, 0.15, 0.1, 0.1]):
        r = minimize(f, x0, method='Nelder-Mead', options=dict(xatol=1e-3, fatol=1.0, maxiter=3000)); best = r if best is None or r.fun < best.fun else best
    return full(best.x)


# ---- table
class Table:
    def __init__(self, log, ws, fallback):
        self.fallback = fallback; on, off, steady = [[] for _ in EDGES], [[] for _ in EDGES], []
        for w in ws:
            s_on, s_off = phases(log, w); r = log['applied_L_min'][w['rows']] / np.clip(log['required_L_min'][w['rows']], 1e-9, None)
            for s, y in zip(s_on, r):
                if s == s:
                    (steady if s > EDGES[-1] else on[int(np.searchsorted(EDGES, s))]).append(y)
            for s, y in zip(s_off, r):
                if s == s and s <= EDGES[-1]: off[int(np.searchsorted(EDGES, s))].append(y)
        self.on = [np.mean(b) if b else None for b in on]; self.off = [np.mean(b) if b else None for b in off]; self.steady = float(np.mean(steady)) if steady else None

    def predict(self, log, w):
        s_on, s_off = phases(log, w); req = log['required_L_min'][w['rows']]; base = FM.predict_window(log, w, self.fallback); out = np.zeros(len(req))
        for i in range(len(req)):
            if s_on[i] == s_on[i]:
                v = self.steady if s_on[i] > EDGES[-1] else self.on[int(np.searchsorted(EDGES, s_on[i]))]
                out[i] = base[i] if v is None else v * req[i]
            elif s_off[i] == s_off[i] and s_off[i] <= EDGES[-1]:
                v = self.off[int(np.searchsorted(EDGES, s_off[i]))]; out[i] = base[i] if v is None else v * req[i]
        return out


# ---- kernel ridge
class KRR:
    def __init__(self, x, y, length, ridge):
        self.x, self.length = np.asarray(x, float), length
        K = np.exp(-0.5 * ((self.x[:, None] - self.x[None, :]) / length) ** 2)
        self.alpha = np.linalg.solve(K + ridge * np.eye(len(self.x)), np.asarray(y, float)) if len(self.x) else np.zeros(0)

    def __call__(self, xs):
        xs = np.asarray(xs, float)
        return np.exp(-0.5 * ((xs[:, None] - self.x[None, :]) / self.length) ** 2) @ self.alpha if len(self.x) else np.zeros(len(xs))


class Learned:
    """kernel ridge regression of a ratio against time since switch-on and since switch-off. base=None: the ratio is
    reported/asked itself (M4). With base parameters: the ratio is what that physical model leaves over (M5)."""
    def __init__(self, log, ws, base=None, startup=True, shutoff=True):
        self.base, self.startup, self.shutoff = base, startup, shutoff
        D = [self._rows(log, w) for w in ws]
        if len(ws) >= 2:                                             # settings chosen by leaving one calibration window out in turn
            best = None
            for L in LENGTHS:
                for lam in RIDGES:
                    err = 0.0
                    for k in range(len(ws)):
                        self._fit([d for j, d in enumerate(D) if j != k], L, lam); err += float(np.sum((self.predict(log, ws[k]) - log['applied_L_min'][ws[k]['rows']]) ** 2))
                    if best is None or err < best[0]: best = (err, L, lam)
            self.length, self.ridge = best[1], best[2]
        else:
            self.length, self.ridge = 0.2, 1e-2
        self._fit(D, self.length, self.ridge)

    def _rows(self, log, w):
        s_on, s_off = phases(log, w); req = np.clip(log['required_L_min'][w['rows']], 1e-9, None); a = log['applied_L_min'][w['rows']]
        y = a / req if self.base is None else (a - FM.predict_window(log, w, self.base)) / req
        return s_on, s_off, y

    def _fit(self, D, L, lam):
        on = [(s, y) for s_on, _, yy in D for s, y in zip(s_on, yy) if s == s and s <= EDGES[-1]]; off = [(s, y) for _, s_off, yy in D for s, y in zip(s_off, yy) if s == s and s <= EDGES[-1]]
        st = [y for s_on, _, yy in D for s, y in zip(s_on, yy) if s == s and s > EDGES[-1]]
        self.f_on = KRR([a for a, _ in on], [b for _, b in on], L, lam); self.f_off = KRR([a for a, _ in off], [b for _, b in off], L, lam); self.steady = float(np.mean(st)) if st else (1.0 if self.base is None else 0.0)

    def predict(self, log, w):
        s_on, s_off = phases(log, w); req = log['required_L_min'][w['rows']]; start = (s_on == s_on) & (s_on <= EDGES[-1]); stop = (s_off == s_off) & (s_off <= EDGES[-1])
        if self.base is None:
            out = np.zeros(len(req)); out[(s_on == s_on) & ~start] = self.steady * req[(s_on == s_on) & ~start]
            out[start] = self.f_on(s_on[start]) * req[start]; out[stop] = self.f_off(s_off[stop]) * req[stop]
        else:
            out = FM.predict_window(log, w, self.base).copy()
            if self.startup: out[start] += self.f_on(s_on[start]) * req[start]
            if self.shutoff: out[stop] += self.f_off(s_off[stop]) * req[stop]
        return np.clip(out, 0.0, None)


# ---- all methods, and the score
def build(log, cal, prior):
    """the predictors of every method, fitted on the calibration windows"""
    m1 = fit_gain(log, cal, prior); m2 = refit(log, cal, prior); phys = lambda p: (lambda lg, w: FM.predict_window(lg, w, p))
    return dict(M0_prior=phys(prior), M1_gain=phys(m1), M2_refit=phys(m2), M3_table=Table(log, cal, m1).predict, M4_learned_alone=Learned(log, cal).predict,
                M5_hybrid=Learned(log, cal, m1).predict, M5_shutoff_only=Learned(log, cal, m1, startup=False).predict, M5_startup_only=Learned(log, cal, m1, shutoff=False).predict), dict(M1=m1, M2=m2)


def score(log, ws, predict):
    """errors of one predictor over windows, as chapter 28b defines them; and the squared error and row count of each window, for resampling"""
    t = log['t']; app = log['applied_L_min']; E, ST, SH, ref, vol, sq, n = [], [], [], [], [], [], []
    for w in ws:
        rows = w['rows']; a = app[rows]; tr = t[rows]; e = predict(log, w) - a
        steady = np.zeros(len(tr), bool); start = np.zeros(len(tr), bool); shut = np.zeros(len(tr), bool)
        for t_on, t_off in w['events']:
            steady |= (tr > t_on + 2.0) & (tr < t_off - 0.5); start |= (tr >= t_on) & (tr <= t_on + 1.0); shut |= (tr >= t_off - 1e-9) & (tr <= t_off + FM.AFTER)
        E.append(e); ST.append(e[start]); SH.append(e[shut & ~start]); ref.append(a[steady]); sq.append(float(np.sum(e ** 2))); n.append(len(e))
        va = FL.integrate(tr, a); vol.append((va, va + FL.integrate(tr, e)))
    ref = float(np.mean(np.concatenate(ref))); rms = lambda x: 100 * float(np.sqrt(np.mean(np.concatenate(x) ** 2))) / ref; vol = np.array(vol)
    return dict(rms_pct=rms(E), rms_startup_pct=rms(ST), rms_shutoff_pct=rms(SH), volume_total_pct=100 * float(vol[:, 1].sum() / vol[:, 0].sum() - 1),
                volume_window_mean_abs_pct=100 * float(np.mean(np.abs(vol[:, 1] / vol[:, 0] - 1))), steady_flow=ref, sq=sq, n=n)
