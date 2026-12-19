"""Which extra measurement helps most (chapter 31): the estimate of chapter 30
made with and without each candidate measurement, on simulated passes whose
truth is known. Aircraft weight is an unknown here as well.

One simulated pass -> the error of the estimate against the truth, for three
targets and every combination of measurements. Error against truth is used
throughout, not the method's own error bars.
"""
import numpy as np
from scipy.special import logsumexp
from . import surrogate as SG, infer_inputs as IN

D = np.arange(100.0, 300.1, 10.0)                       # median drop size (um)
MF = np.array([0.85, 0.925, 1.0, 1.075, 1.15])          # weight, as a factor on the nominal
AA = np.arange(0.0, 15.01, 1.0); ANG = np.concatenate((-AA[:0:-1], AA))
OFF = np.arange(-20.0, 20.01, 0.5)
SIG = np.array([0.5, 0.6, 0.7])
REF = dict(airspeed=60.0, height=4.0, wind=2.0, angle=7.5, rh=75.0, temp=12.0)
SINGLE = ('weight', 'drop_size', 'track', 'wind_direction', 'second_card_line', 'denser_cards')
COMBOS = dict(track_and_wind=('track', 'wind_direction'), weight_and_drop_size=('weight', 'drop_size'), all_four_instruments=('weight', 'drop_size', 'track', 'wind_direction'))
OPTIONS = ('cards_only',) + SINGLE + tuple(COMBOS)
TARGETS = ('T1_drop_size', 'T2_width_elsewhere', 'T3_drift')
MASS_LIM = (3000.0, 5000.0)


def tables(sur, span, U, h, W, rh, T, nominal_mass):
    """surrogate quantile positions (with tails) on (drop size, weight, |angle|), and the reference-condition width on (drop size, weight)"""
    masses = np.clip(MF * nominal_mass, *MASS_LIM)
    X = np.array([[span, m, U, h, W, a, d, rh, T] for d in D for m in masses for a in AA])
    PG = IN.with_tails(sur.predict(X)).reshape(len(D), len(MF), len(AA), -1)
    Xr = np.array([[span, m, REF['airspeed'], REF['height'], REF['wind'], REF['angle'], d, REF['rh'], REF['temp']] for d in D for m in masses])
    wref = SG.width_and_centre(sur.predict(Xr))[0].reshape(len(D), len(MF))
    return PG, wref, masses


def shares(PG, stations, cell):
    """share of the coverage on each card cell for every (drop size, weight, signed angle, offset)"""
    out = np.empty(PG.shape[:2] + (len(ANG), len(OFF), len(stations)))
    lo = stations[None, :] - cell / 2 - OFF[:, None]; hi = lo + cell
    for i in range(PG.shape[0]):
        for m in range(PG.shape[1]):
            for j, a in enumerate(ANG):
                P = PG[i, m, int(abs(a))]; s = -1.0 if a < 0 else 1.0
                out[i, m, j] = np.abs(np.interp(hi * s, P, IN.CUM) - np.interp(lo * s, P, IN.CUM))
    return out


def likelihood(S, cards):
    return np.stack([IN.loglik(cards, S, s)[0] for s in SIG], -1)       # (drop size, weight, angle, offset, scatter)


def normal_log(grid, mean, sd):
    return -0.5 * ((grid - mean) / sd) ** 2


def one_pass(sur, known, truth, rng, physics_q=None):
    """errors of the estimate for one simulated pass. known = (span, U, h, W, rh, T, nominal mass);
    truth = dict(d, mass, angle (signed), offset). With physics_q the cards come from a run of the spray model itself."""
    span, U, h, W, rh, T, nominal = known
    PG, wref, masses = tables(sur, span, U, h, W, rh, T, nominal)
    if physics_q is None:                                               # a draw of the surrogate at the truth: its own error is in the cards
        x = np.array([[span, truth['mass'], U, h, W, abs(truth['angle']), truth['d'], rh, T]])
        q = np.sort(sur.predict(x, 1, seed=int(rng.integers(1 << 30)))[1][0, 0]); xr = np.array([[span, truth['mass'], REF['airspeed'], REF['height'], REF['wind'], REF['angle'], truth['d'], REF['rh'], REF['temp']]])
    else:
        q = np.asarray(physics_q, float); xr = np.array([[span, truth['mass'], REF['airspeed'], REF['height'], REF['wind'], REF['angle'], truth['d'], REF['rh'], REF['temp']]])
    Pt = IN.with_tails(q); sgn = -1.0 if truth['angle'] < 0 else 1.0
    true = dict(T1_drop_size=truth['d'], T2_width_elsewhere=float(SG.width_and_centre(sur.predict(xr))[0][0]), T3_drift=sgn * float(q.mean()))

    def cards_for(stations, cell):
        lo = (stations - cell / 2 - truth['offset']) * sgn; hi = (stations + cell / 2 - truth['offset']) * sgn
        sh = np.abs(np.interp(hi, Pt, IN.CUM) - np.interp(lo, Pt, IN.CUM)); A = 2.0 * len(stations) / max(sh.sum(), 1e-9) * (cell / 3.0)
        return IN.simulate_cards(sh, A, 0.6, rng)
    st3 = np.arange(-30.0, 39.1, 3.0); st15 = np.arange(-30.0, 39.1, 1.5)
    S3 = shares(PG, st3, 3.0); L1 = likelihood(S3, cards_for(st3, 3.0)); L2 = likelihood(S3, cards_for(st3, 3.0)); Ld = likelihood(shares(PG, st15, 1.5), cards_for(st15, 1.5))
    # what each instrument would read, and the prior it gives
    pri = dict(weight=normal_log(masses, truth['mass'] * (1 + 0.02 * rng.standard_normal()), 0.02 * truth['mass'])[None, :, None, None, None],
               drop_size=(lambda dm: normal_log(D, dm, 0.1 * dm))(truth['d'] * (1 + 0.1 * rng.standard_normal()))[:, None, None, None, None],
               track=normal_log(OFF, truth['offset'] + rng.standard_normal(), 1.0)[None, None, None, :, None],
               wind_direction=normal_log(ANG, truth['angle'] + 3.0 * rng.standard_normal(), 3.0)[None, None, :, None, None])
    base_off = normal_log(OFF, 0.0, 5.0)[None, None, None, :, None]
    drift = (np.sign(ANG + 1e-12)[None, None, :] * PG[..., 1:-1].mean(-1)[:, :, np.abs(ANG).astype(int)])     # (drop size, weight, signed angle)
    out = {}
    for opt in OPTIONS:
        parts = COMBOS.get(opt, (opt,)); L = Ld if opt == 'denser_cards' else (L1 + L2 if opt == 'second_card_line' else L1)
        lw = L + (pri['track'] if 'track' in parts else base_off)
        for k in ('weight', 'drop_size', 'wind_direction'):
            if k in parts: lw = lw + pri[k]
        w = np.exp(lw - logsumexp(lw)); wd = w.sum((1, 2, 3, 4)); wdm = w.sum((2, 3, 4)); wdma = w.sum((3, 4))
        est = dict(T1_drop_size=float(np.sum(wd * D)), T2_width_elsewhere=float(np.sum(wdm * wref)), T3_drift=float(np.sum(wdma * drift)))
        out[opt] = {t: abs(est[t] - true[t]) for t in TARGETS}
    return out
