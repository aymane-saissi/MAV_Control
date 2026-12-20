"""Chapter 35: the fast copy of the spray model for aircraft with a boom of
hydraulic nozzles, in any wind direction.

A Family holds three surrogates of the pattern across the track (liquid,
product, card coverage: the positions of the 5 % to 95 % points, as in
chapters 29 and 33) and two emulators (the share of product that lands, the
share of landed liquid left after evaporation), all on thirteen inputs.

It is trained with the wind from ahead and to one side. The other side is
the mirror image; a wind from behind is taken as the wind from ahead at the
same crossing angle (tested in chapter 35).
"""
import json
import numpy as np
from . import surrogate as SG, job_report as JR, job_report_r as JRR, infer_inputs_r as IR

INPUTS = ('wing_span_m', 'mass_kg', 'speed_over_the_ground_m_s', 'release_height_m', 'wind_speed_m_s', 'angle_between_flight_and_wind_deg', 'median_drop_size_um', 'spectrum_spread',
          'boom_share_of_span', 'nozzle_pressure_kPa', 'nozzle_deflection_deg', 'relative_humidity_pct', 'temperature_C')
ANGLE = INPUTS.index('angle_between_flight_and_wind_deg')


def fold(angle_deg):
    """an angle between flight and wind of 0 to 180 degrees as the family knows it: 0 to 90"""
    a = np.abs(np.asarray(angle_deg, float)) % 360.0; a = np.where(a > 180.0, 360.0 - a, a)
    return np.where(a > 90.0, 180.0 - a, a)


class Family:
    def __init__(self, bounds, pattern=None, shares=None):
        self.bounds = [list(map(float, b)) for b in bounds]; self.pattern = pattern or {}; self.shares = shares

    def fit(self, X, runs):
        """runs: a list of dicts with q_vol, q_product, q_cov, landed_share, liquid_left, in the order of X"""
        for key in ('q_vol', 'q_product', 'q_cov'):
            self.pattern[key] = SG.Surrogate(self.bounds).fit(X, np.array([r[key] for r in runs]))
        self.shares = JRR.Shares(self.bounds).fit(X, [r['landed_share'] for r in runs], [r['liquid_left'] for r in runs])
        return self

    def unsupported(self, x):
        return SG.unsupported(x, self.bounds, names=INPUTS)

    def quantiles(self, X, key='q_vol', n_samples=0, seed=0):
        return self.pattern[key].predict(np.atleast_2d(X), n_samples=n_samples, seed=seed)

    def draw_patterns(self, X, key, seed):
        """for each row of X one draw of the pattern, in order, with tails (n x 21)"""
        _, d = self.pattern[key].predict(np.atleast_2d(X), n_samples=1, seed=seed)
        return IR.with_tails(np.sort(d[0], axis=1))

    def to_json(self):
        return dict(inputs=list(INPUTS), bounds=self.bounds, levels=SG.LEVELS.tolist(), pattern={k: s.to_json() for k, s in self.pattern.items()}, shares=self.shares.to_json())

    @classmethod
    def from_json(cls, d):
        return cls(d['bounds'], {k: SG.Surrogate.from_json(v) for k, v in d['pattern'].items()}, JRR.Shares.from_json(d['shares']))


def load(path):
    return Family.from_json(json.load(open(path)))


def w80_centre(Q):
    """W80 and the 50 % point of quantile positions (n x 19), with the tails of chapter 30-R"""
    P = IR.with_tails(np.sort(np.atleast_2d(Q), axis=1))
    return np.array([JR.w80(p) for p in P]), np.array([float(np.interp(0.5, JR.CUM, p)) for p in P])
