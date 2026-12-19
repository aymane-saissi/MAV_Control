"""A fast surrogate of the spray model (chapter 29): Gaussian processes on the
principal components of the deposit's quantile positions. numpy and scipy only.

It copies the physics model, faults included. It is for exploring inputs
quickly; it is evidence about the model, never about the field.
"""
import json
import numpy as np
from scipy.optimize import minimize
from scipy.linalg import cho_factor, cho_solve

INPUTS = ('wing_span_m', 'mass_kg', 'airspeed_m_s', 'release_height_above_cards_m', 'wind_speed_m_s', 'angle_between_flight_and_wind_deg', 'median_drop_size_um',
          'relative_humidity_pct', 'temperature_C')
LEVELS = np.arange(0.05, 0.951, 0.05)            # the running totals whose positions are emulated


def latin_hypercube(n, bounds, seed):
    rng = np.random.default_rng(seed); d = len(bounds)
    u = (np.array([rng.permutation(n) for _ in range(d)]).T + rng.random((n, d))) / n
    lo, hi = np.array(bounds).T
    return lo + u * (hi - lo)


def quantile_positions(y, density, levels=LEVELS):
    """positions at which the running total of a profile reaches the given shares; y are cell centres, evenly spaced"""
    step = y[1] - y[0]; e = np.append(y - step / 2, y[-1] + step / 2)
    cum = np.concatenate(([0.0], np.cumsum(density))); cum = cum / cum[-1]
    return np.interp(levels, cum, e)


class GP:
    """one output: squared-exponential kernel with a length scale per input, a signal variance and a noise variance"""
    def __init__(self, X, y):
        self.X = X; self.mu = float(y.mean()); self.sd = float(y.std()) or 1.0; self.y = (y - self.mu) / self.sd
        d = X.shape[1]
        best = None
        for start in (np.concatenate((np.zeros(d), [0.0, -3.0])), np.concatenate((np.full(d, 1.0), [0.0, -2.0])), np.concatenate((np.full(d, -1.0), [0.0, -4.0]))):
            r = minimize(self._nll, start, method='L-BFGS-B', bounds=[(-3.0, 4.0)] * d + [(-4.0, 4.0), (-9.0, 1.0)])
            if best is None or r.fun < best.fun: best = r
        self.theta = best.x; self._fit(self.theta)

    def _k(self, A, B, th):
        ell = np.exp(th[:-2]); a = A / ell; b = B / ell
        d2 = np.sum(a ** 2, 1)[:, None] + np.sum(b ** 2, 1)[None, :] - 2 * a @ b.T
        return np.exp(th[-2]) * np.exp(-0.5 * np.clip(d2, 0, None))

    def _nll(self, th):
        K = self._k(self.X, self.X, th) + (np.exp(th[-1]) + 1e-8) * np.eye(len(self.X))
        try:
            c = cho_factor(K, lower=True)
        except np.linalg.LinAlgError:
            return 1e10
        a = cho_solve(c, self.y)
        return float(0.5 * self.y @ a + np.sum(np.log(np.diag(c[0]))))

    def _fit(self, th):
        K = self._k(self.X, self.X, th) + (np.exp(th[-1]) + 1e-8) * np.eye(len(self.X))
        self.c = cho_factor(K, lower=True); self.alpha = cho_solve(self.c, self.y)

    def predict(self, Xs):
        """mean and standard deviation of a new run's value (noise of a single physics run included)"""
        Ks = self._k(Xs, self.X, self.theta); m = Ks @ self.alpha
        v = np.exp(self.theta[-2]) - np.sum(Ks * cho_solve(self.c, Ks.T).T, 1) + np.exp(self.theta[-1])
        return self.mu + self.sd * m, self.sd * np.sqrt(np.clip(v, 1e-12, None))


class Surrogate:
    """quantile positions (and any scalars) as a function of the nine inputs"""
    def __init__(self, bounds):
        self.lo, self.hi = np.array(bounds, float).T

    def _z(self, X):
        return (np.atleast_2d(X) - self.lo) / (self.hi - self.lo)

    def fit(self, X, Q, keep=0.995):
        Z = self._z(X); self.qm = Q.mean(0); U, s, Vt = np.linalg.svd(Q - self.qm, full_matrices=False)
        k = int(np.searchsorted(np.cumsum(s ** 2) / np.sum(s ** 2), keep) + 1)
        self.V = Vt[:k]; scores = (Q - self.qm) @ self.V.T
        self.gps = [GP(Z, scores[:, j]) for j in range(k)]
        self.residual_sd = float(np.sqrt(np.mean((Q - self.qm - scores @ self.V) ** 2)))    # what the dropped components carried
        return self

    def predict(self, X, n_samples=0, seed=0):
        """mean quantile positions; with n_samples, also draws (samples x points x levels) from the predictive spread"""
        Z = self._z(X); ms = np.array([g.predict(Z) for g in self.gps])              # components x (mean, sd) x points
        mean = self.qm + ms[:, 0].T @ self.V
        if not n_samples:
            return mean
        rng = np.random.default_rng(seed)
        draw = ms[:, 0][None] + ms[:, 1][None] * rng.standard_normal((n_samples,) + ms[:, 0].shape)
        return mean, self.qm + np.einsum('skp,kl->spl', draw, self.V) + self.residual_sd * rng.standard_normal((n_samples, len(Z), len(self.qm)))

    def length_scales(self):
        """per input, the shortest length scale over the components, as a share of the input's range (small = matters)"""
        return np.min([np.exp(g.theta[:-2]) for g in self.gps], axis=0)

    def to_json(self):
        return dict(lo=self.lo.tolist(), hi=self.hi.tolist(), qm=self.qm.tolist(), V=self.V.tolist(), residual_sd=self.residual_sd,
                    gps=[dict(X=g.X.tolist(), y=g.y.tolist(), mu=g.mu, sd=g.sd, theta=g.theta.tolist()) for g in self.gps])

    @classmethod
    def from_json(cls, d):
        s = cls(list(zip(d['lo'], d['hi']))); s.qm = np.array(d['qm']); s.V = np.array(d['V']); s.residual_sd = d['residual_sd']; s.gps = []
        for e in d['gps']:
            g = GP.__new__(GP); g.X = np.array(e['X']); g.y = np.array(e['y']); g.mu, g.sd, g.theta = e['mu'], e['sd'], np.array(e['theta']); g._fit(g.theta); s.gps.append(g)
        return s


def width_and_centre(Q, levels=LEVELS):
    """W80 (between the 10 % and 90 % positions) and the centre (mean of the quantile positions) from quantile rows"""
    Q = np.atleast_2d(Q); i10, i90 = int(np.argmin(np.abs(levels - 0.10))), int(np.argmin(np.abs(levels - 0.90)))
    return Q[..., i90] - Q[..., i10], Q.mean(-1)
