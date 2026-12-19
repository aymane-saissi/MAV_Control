"""Estimating unrecorded inputs of a spray pass from a line of cards, repaired (chapter 30-R).

Differences from infer_inputs.py (chapter 30), which is kept as it was:
  - a reading at or below DETECT is 'below detection': it enters as the
    probability of reading that low, not as an exact value;
  - a background level is added to the expected reading (the surrogate's
    pattern has finite tails), on a small grid, summed out per pass;
  - the likelihood is averaged over draws from the surrogate's own spread;
  - the log likelihood can be tempered by a factor t (set on calibration cases);
  - the surrogate is the twelve-input one of chapter 33.

Every estimate is conditional on the spray model being right.
"""
import numpy as np
from scipy.special import logsumexp, log_ndtr
from . import surrogate as SG

D_GRID = np.linspace(100.0, 300.0, 41)            # median drop size (um)
ANG_ABS = np.arange(0.0, 15.01, 1.0)              # angle between flight and wind (deg)
ANG = np.concatenate((-ANG_ABS[:0:-1], ANG_ABS))  # signed: positive carries the spray towards positive card positions
OFF = np.arange(-20.0, 20.01, 0.5)                # offset of the flight line from the middle card (m)
SIG = np.arange(0.3, 1.01, 0.1)                   # card-to-card scatter, as a fraction of the expected reading
BG = np.array([0.0, 0.1, 0.3])                    # background level (% coverage)
FLOOR = 0.1                                       # reading resolution (% coverage)
DETECT = 0.05                                     # at or below this a card is 'below detection'
CELL = 3.0
T_GRID = (1.0, 0.8, 0.65, 0.5, 0.4, 0.3, 0.2, 0.15, 0.1)
LOG_PRIOR_OFF = -0.5 * (OFF / 5.0) ** 2 - logsumexp(-0.5 * (OFF / 5.0) ** 2)
CUM = np.concatenate(([0.0], SG.LEVELS, [1.0]))
IDX = np.round(np.abs(ANG)).astype(int); SIGN = np.where(ANG < 0, -1.0, 1.0)


def with_tails(Q):
    """quantile positions with the outer 5 % on each side spread over twice the neighbouring gap"""
    lo = Q[..., :1] - 2 * (Q[..., 1:2] - Q[..., :1]); hi = Q[..., -1:] + 2 * (Q[..., -1:] - Q[..., -2:-1])
    return np.concatenate((lo, Q, hi), axis=-1)


def grid_inputs(known):
    """the twelve inputs on the (drop size, |angle|) grid; known = span, mass, airspeed, height, wind speed, humidity, temperature, spread, heads, outer head"""
    X = np.empty((len(D_GRID) * len(ANG_ABS), 12)); k = 0
    for d in D_GRID:
        for a in ANG_ABS:
            X[k] = [known[0], known[1], known[2], known[3], known[4], a, d, known[5], known[6], known[7], known[8], known[9]]; k += 1
    return X


def quantile_grids(sur, known, draws=0, seed=0):
    """the surrogate's quantile positions on the grid: the mean, and `draws` draws from its predictive spread (sorted, so each is a valid pattern)"""
    X = grid_inputs(known); shape = (len(D_GRID), len(ANG_ABS), -1)
    if not draws:
        return with_tails(sur.predict(X)).reshape(shape), []
    mean, d = sur.predict(X, draws, seed=seed)
    return with_tails(mean).reshape(shape), [with_tails(np.sort(q, axis=-1)).reshape(shape) for q in d]


def cell_shares(P, stations, sign=1.0, offset=0.0):
    """share of the coverage on each card cell, for quantile positions P (with tails), mirrored if sign < 0 and moved by offset"""
    lo, hi = (stations - CELL / 2 - offset) * sign, (stations + CELL / 2 - offset) * sign
    return np.abs(np.interp(hi, P, CUM) - np.interp(lo, P, CUM))


def shares_grid(PG, stations):
    """shares for every (drop size, signed angle, offset, station)"""
    out = np.empty((len(D_GRID), len(ANG), len(OFF), len(stations))); base = stations[None, :] - OFF[:, None]
    for i in range(len(D_GRID)):
        for j in range(len(ANG)):
            P = PG[i, IDX[j]]; s = SIGN[j]
            out[i, j] = np.abs(np.interp((base + CELL / 2) * s, P, CUM) - np.interp((base - CELL / 2) * s, P, CUM))
    return out


def loglik(cards, shares, sig, bg=0.0, censor=True):
    """log likelihood of the card readings for every setting in `shares` (..., stations), the amount fitted; also that amount"""
    y = cards - bg; A = np.clip(y.sum(), 0, None) / np.clip(shares.sum(-1), 1e-9, None)
    for _ in range(4):
        var = FLOOR ** 2 + (sig * (A[..., None] * shares + bg)) ** 2
        A = np.clip(np.sum(y * shares / var, -1) / np.clip(np.sum(shares ** 2 / var, -1), 1e-12, None), 0.0, None)
    mu = A[..., None] * shares + bg; sd = np.sqrt(FLOOR ** 2 + (sig * mu) ** 2)
    dens = -0.5 * ((cards - mu) / sd) ** 2 - np.log(sd) - 0.5 * np.log(2 * np.pi)
    if not censor:
        return dens.sum(-1), A
    low = cards <= DETECT
    return dens[..., ~low].sum(-1) + log_ndtr((DETECT - mu[..., low]) / sd[..., low]).sum(-1), A


class Pass:
    """one card line: the likelihood on the whole grid (drop size, signed angle, offset, scatter, background)"""
    def __init__(self, sur, known, stations, cards, draws=8, censor=True, bg=BG, seed=0, keep_draws=False):
        self.stations, self.cards, self.bg = np.asarray(stations, float), np.asarray(cards, float), np.asarray(bg, float)
        self.PG, PD = quantile_grids(sur, known, draws, seed); self.S = shares_grid(self.PG, self.stations)
        shape = self.S.shape[:3] + (len(SIG), len(self.bg)); self.A = np.empty(shape); acc = None
        for n, PGk in enumerate([self.PG] + PD):                         # the mean first (its fitted amounts are kept), then the draws
            S = self.S if n == 0 else shares_grid(PGk, self.stations); L = np.empty(shape)
            for m, s in enumerate(SIG):
                for b, g in enumerate(self.bg):
                    L[..., m, b], A = loglik(self.cards, S, s, g, censor)
                    if n == 0: self.A[..., m, b] = A
            if n == 0 and PD: continue                                   # with draws, the likelihood is their average; the mean only supplies the amounts
            acc = L if acc is None else np.logaddexp(acc, L)
        self.L = acc - np.log(max(len(PD), 1))
        self.SD = [shares_grid(PGk, self.stations) for PGk in PD] if keep_draws else []

    def joint(self, t=1.0):
        return t * self.L + (-np.log(len(ANG))) + LOG_PRIOR_OFF[None, None, :, None, None] - np.log(len(self.bg))

    def M(self, t=1.0):
        """(drop size, scatter): angle, offset and background summed out"""
        return logsumexp(self.joint(t), axis=(1, 2, 4))

    def centre_grid(self):
        """centre of the pattern on the card line for every (drop size, signed angle, offset)"""
        c = self.PG[..., 1:-1].mean(-1)
        return SIGN[None, :, None] * c[:, IDX][:, :, None] + OFF[None, None, :]

    def sample(self, logw_ds, n, rng, t=1.0):
        """draws of (drop size, angle, offset, scatter, background) indices given weights over (drop size, scatter), using this pass's cards"""
        J = self.joint(t); p = np.exp(logw_ds - logsumexp(logw_ds)).ravel(); ds = rng.choice(len(p), n, p=p); i, m = np.unravel_index(ds, logw_ds.shape)
        j = np.empty(n, int); k = np.empty(n, int); b = np.empty(n, int)
        for u in np.unique(ds):
            sel = ds == u; w = J[i[sel][0], :, :, m[sel][0], :]; q = np.exp(w - logsumexp(w)).ravel(); r = rng.choice(len(q), int(sel.sum()), p=q)
            j[sel], k[sel], b[sel] = np.unravel_index(r, w.shape)
        return i, j, k, m, b


def interval(values, weights, mass=0.90):
    """central interval and median of a weighted set of values"""
    o = np.argsort(values); c = np.cumsum(weights[o]); c = c / c[-1]
    return tuple(float(values[o][min(np.searchsorted(c, q), len(o) - 1)]) for q in ((1 - mass) / 2, 0.5, 1 - (1 - mass) / 2))


def simulate_cards(shares, A, sig, rng, bg=0.0):
    mu = A * shares + bg
    return np.clip(mu + np.sqrt(FLOOR ** 2 + (sig * mu) ** 2) * rng.standard_normal(mu.shape), 0.0, None)


def w80_cards(stations, c):
    e = np.append(stations - CELL / 2, stations[-1] + CELL / 2); cum = np.concatenate(([0.0], np.cumsum(c))); cum = cum / max(cum[-1], 1e-12)
    return float(np.interp(0.9, cum, e) - np.interp(0.1, cum, e))


def choose_t(coverage_by_t, need=0.88):
    """the largest tempering factor at which every listed coverage reaches `need`; the smallest factor if none does"""
    ok = [t for t in T_GRID if all(c >= need for c in coverage_by_t[t])]
    return max(ok) if ok else min(T_GRID)
