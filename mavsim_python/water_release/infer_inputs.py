"""Estimating unrecorded inputs of a spray pass from a line of cards (chapter 30).

The surrogate of chapter 29 stands in for the spray model. For a trial median
drop size, signed angle between flight and wind, and offset of the flight line
from the middle card, it gives the share of coverage expected on each card
cell. The cards scatter about that. Everything is worked on fixed grids, so
there is no sampler to converge.

Every estimate is conditional on the spray model being right and on the
surrogate's family (ten heads, one spectrum shape, within 15 degrees of the wind).
"""
import numpy as np
from scipy.special import logsumexp
from . import surrogate as SG

D_GRID = np.linspace(100.0, 300.0, 41)            # median drop size (um)
ANG_ABS = np.arange(0.0, 15.01, 0.5)              # angle between flight and wind (deg)
ANG = np.concatenate((-ANG_ABS[:0:-1], ANG_ABS))  # signed: positive carries the spray towards positive card positions
OFF = np.arange(-20.0, 20.01, 0.5)                # offset of the flight line from the middle card (m)
SIG = np.arange(0.3, 1.01, 0.1)                   # card-to-card scatter, as a fraction of the expected reading
FLOOR = 0.1                                       # reading resolution (% coverage)
CELL = 3.0
LOG_PRIOR_OFF = -0.5 * (OFF / 5.0) ** 2 - logsumexp(-0.5 * (OFF / 5.0) ** 2)
LOG_PRIOR_ANG = np.full(len(ANG), -np.log(len(ANG)))
CUM = np.concatenate(([0.0], SG.LEVELS, [1.0]))


def with_tails(Q):
    """quantile positions with the outer 5 % on each side spread over twice the neighbouring gap"""
    lo = Q[..., :1] - 2 * (Q[..., 1:2] - Q[..., :1]); hi = Q[..., -1:] + 2 * (Q[..., -1:] - Q[..., -2:-1])
    return np.concatenate((lo, Q, hi), axis=-1)


def quantile_grid(sur, known):
    """surrogate quantile positions on the (drop size, |angle|) grid for one pass; known = the seven other inputs in the surrogate's order"""
    X = np.empty((len(D_GRID) * len(ANG_ABS), 9)); k = 0
    for d in D_GRID:
        for a in ANG_ABS:
            X[k] = [known[0], known[1], known[2], known[3], known[4], a, d, known[5], known[6]]; k += 1
    return with_tails(sur.predict(X)).reshape(len(D_GRID), len(ANG_ABS), -1)


def cell_shares(P, stations, sign=1.0, offset=0.0):
    """share of the coverage on each card cell, for quantile positions P (with tails), mirrored if sign < 0 and moved by offset"""
    cdf = lambda x: np.interp(x, P, CUM)
    lo, hi = (stations - CELL / 2 - offset) * sign, (stations + CELL / 2 - offset) * sign
    return np.abs(cdf(hi) - cdf(lo))


def shares_grid(PG, stations):
    """shares for every (drop size, signed angle, offset, station)"""
    out = np.empty((len(D_GRID), len(ANG), len(OFF), len(stations)))
    for i in range(len(D_GRID)):
        for j, a in enumerate(ANG):
            P = PG[i, int(round(abs(a) / 0.5))]; s = -1.0 if a < 0 else 1.0
            for k, o in enumerate(OFF):
                out[i, j, k] = cell_shares(P, stations, s, o)
    return out


def loglik(cards, shares, sig):
    """log likelihood of the card readings for every setting in `shares` (..., stations), the amount fitted; also that amount"""
    A = cards.sum() / np.clip(shares.sum(-1), 1e-9, None)
    for _ in range(4):
        var = FLOOR ** 2 + (sig * A[..., None] * shares) ** 2
        A = np.sum(cards * shares / var, -1) / np.clip(np.sum(shares ** 2 / var, -1), 1e-12, None)
    mu = A[..., None] * shares; var = FLOOR ** 2 + (sig * mu) ** 2
    return -0.5 * np.sum((cards - mu) ** 2 / var + np.log(2 * np.pi * var), -1), A


class Pass:
    """one card line: the likelihood on the whole grid"""
    def __init__(self, sur, known, stations, cards):
        self.stations, self.cards = np.asarray(stations, float), np.asarray(cards, float)
        self.PG = quantile_grid(sur, known); self.S = shares_grid(self.PG, self.stations)
        LA = [loglik(self.cards, self.S, s) for s in SIG]
        self.L = np.stack([l for l, _ in LA], -1); self.A = np.stack([a for _, a in LA], -1)       # (drop size, angle, offset, scatter)
        self.joint = self.L + LOG_PRIOR_ANG[None, :, None, None] + LOG_PRIOR_OFF[None, None, :, None]
        self.M = logsumexp(self.joint, axis=(1, 2))                                                # (drop size, scatter): angle and offset summed out

    def centre_grid(self):
        """centre of the pattern on the card line for every (drop size, signed angle, offset)"""
        c = self.PG[..., 1:-1].mean(-1)                                                            # (drop size, |angle|)
        idx = np.round(np.abs(ANG) / 0.5).astype(int)
        return np.sign(ANG + 1e-12)[None, :, None] * c[:, idx][:, :, None] + OFF[None, None, :]

    def sample(self, logw_ds, n, rng):
        """draws of (drop size index, angle index, offset index, scatter index) given weights over (drop size, scatter), using this pass's cards"""
        p = np.exp(logw_ds - logsumexp(logw_ds)).ravel(); ds = rng.choice(len(p), n, p=p); i, m = np.unravel_index(ds, logw_ds.shape)
        j = np.empty(n, int); k = np.empty(n, int)
        for u in np.unique(ds):
            w = self.joint[i[ds == u][0], :, :, m[ds == u][0]]; q = np.exp(w - logsumexp(w)).ravel(); r = rng.choice(len(q), int(np.sum(ds == u)), p=q)
            j[ds == u], k[ds == u] = np.unravel_index(r, w.shape)
        return i, j, k, m


def interval(values, weights, mass=0.90):
    """central interval and median of a weighted set of values"""
    o = np.argsort(values); c = np.cumsum(weights[o]); c = c / c[-1]
    return tuple(float(values[o][np.searchsorted(c, q)]) for q in ((1 - mass) / 2, 0.5, 1 - (1 - mass) / 2))


def simulate_cards(shares, A, sig, rng):
    mu = A * shares
    return np.clip(mu + np.sqrt(FLOOR ** 2 + (sig * mu) ** 2) * rng.standard_normal(mu.shape), 0.0, None)


def w80_cards(stations, c):
    e = np.append(stations - CELL / 2, stations[-1] + CELL / 2); cum = np.concatenate(([0.0], np.cumsum(c))); cum = cum / max(cum[-1], 1e-12)
    return float(np.interp(0.9, cum, e) - np.interp(0.1, cum, e))
