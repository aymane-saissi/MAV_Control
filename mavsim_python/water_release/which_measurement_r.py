"""Which extra measurement helps most, rerun (chapter 31-R).

As which_measurement.py (chapter 31, kept as it was), with three changes:
  - the same pass is estimated twice, once with cards made from a draw of the
    surrogate and once with cards made from a run of the spray model, with
    the same card noise and the same instrument readings (matched);
  - the 'true' width at the reference condition is handed in, so that it can
    come from an independent run of the spray model;
  - the likelihood is the repaired one of chapter 30-R (cards below detection,
    background, the surrogate's own error averaged in) on the twelve-input
    surrogate of chapter 33.

Error against truth is used throughout, not the method's own error bars.
"""
import numpy as np
from scipy.special import logsumexp
from . import surrogate as SG, infer_inputs_r as IR

D = np.arange(100.0, 300.1, 10.0)                       # median drop size (um)
MF = np.array([0.85, 0.925, 1.0, 1.075, 1.15])          # weight, as a factor on the nominal
AA = np.arange(0.0, 15.01, 1.0); ANG = np.concatenate((-AA[:0:-1], AA))
OFF = np.arange(-20.0, 20.01, 0.5)
SIG = np.array([0.5, 0.6, 0.7])
BG = np.array([0.0, 0.1, 0.3])
DRAWS = 4
REF = dict(airspeed=60.0, height=4.0, wind=2.0, angle=7.5, rh=75.0, temp=12.0)
SINGLE = ('weight', 'drop_size', 'track', 'wind_direction', 'second_card_line', 'denser_cards')
COMBOS = dict(track_and_wind=('track', 'wind_direction'), weight_and_drop_size=('weight', 'drop_size'), all_four_instruments=('weight', 'drop_size', 'track', 'wind_direction'))
OPTIONS = ('cards_only',) + SINGLE + tuple(COMBOS)
TARGETS = ('T1_drop_size', 'T2_width_elsewhere', 'T3_drift')
MASS_LIM = (3000.0, 5000.0)
ST3 = np.arange(-30.0, 39.1, 3.0); ST15 = np.arange(-30.0, 39.1, 1.5)


def reference_input(x):
    """the twelve inputs of a pass moved to the reference condition (same aircraft, weight, atomizers and drop size)"""
    return [x[0], x[1], REF['airspeed'], REF['height'], REF['wind'], REF['angle'], x[6], REF['rh'], REF['temp'], x[9], x[10], x[11]]


def tables(sur, x, nominal_mass, seed):
    """surrogate quantile positions (with tails) on (drop size, weight, |angle|): the mean and DRAWS draws; and the reference-condition width on (drop size, weight)"""
    masses = np.clip(MF * nominal_mass, *MASS_LIM)
    X = np.array([[x[0], m, x[2], x[3], x[4], a, d, x[7], x[8], x[9], x[10], x[11]] for d in D for m in masses for a in AA]); shape = (len(D), len(MF), len(AA), -1)
    mean, dr = sur.predict(X, DRAWS, seed=seed)
    Xr = np.array([reference_input([x[0], m, 0, 0, 0, 0, d, 0, 0, x[9], x[10], x[11]]) for d in D for m in masses])
    wref = SG.width_and_centre(sur.predict(Xr))[0].reshape(len(D), len(MF))
    return IR.with_tails(mean).reshape(shape), [IR.with_tails(np.sort(q, -1)).reshape(shape) for q in dr], wref, masses


def shares(PG, stations, cell):
    """share of the coverage on each card cell for every (drop size, weight, signed angle, offset)"""
    out = np.empty(PG.shape[:2] + (len(ANG), len(OFF), len(stations)))
    lo = stations[None, :] - cell / 2 - OFF[:, None]; hi = lo + cell
    for i in range(PG.shape[0]):
        for m in range(PG.shape[1]):
            for j, a in enumerate(ANG):
                P = PG[i, m, int(abs(a))]; s = -1.0 if a < 0 else 1.0
                out[i, m, j] = np.abs(np.interp(hi * s, P, IR.CUM) - np.interp(lo * s, P, IR.CUM))
    return out


def likelihood(S_draws, cards):
    """(drop size, weight, angle, offset, scatter): averaged over the surrogate's draws, the background summed out"""
    acc = None
    for S in S_draws:
        c = cards.astype(S.dtype); L = np.stack([logsumexp(np.stack([IR.loglik(c, S, S.dtype.type(s), S.dtype.type(g))[0] for g in BG], -1), -1) for s in SIG], -1).astype(float)
        acc = L if acc is None else np.logaddexp(acc, L)
    return acc - np.log(len(S_draws)) - np.log(len(BG))


def normal_log(grid, mean, sd):
    return -0.5 * ((grid - mean) / sd) ** 2


def make_cards(q, truth, stations, cell, rng):
    Pt = IR.with_tails(np.asarray(q, float)); sgn = -1.0 if truth['angle'] < 0 else 1.0
    lo = (stations - cell / 2 - truth['offset']) * sgn; hi = (stations + cell / 2 - truth['offset']) * sgn
    sh = np.abs(np.interp(hi, Pt, IR.CUM) - np.interp(lo, Pt, IR.CUM)); A = 2.0 * len(stations) / max(sh.sum(), 1e-9) * (cell / 3.0)
    return IR.simulate_cards(sh, A, 0.6, rng)


def one_pass(sur, x, nominal_mass, truth, worlds, seed):
    """errors of the estimate for one pass, for each world in `worlds` (name -> (quantile positions the cards are made from, true width elsewhere)).
    x = the twelve true inputs; truth = dict(d, mass, angle (signed), offset). Every world gets the same card noise and the same instrument readings."""
    PG, PD, wref, masses = tables(sur, x, nominal_mass, seed); sgn = -1.0 if truth['angle'] < 0 else 1.0
    S3 = [shares(P, ST3, 3.0).astype(np.float32) for P in PD]; S15 = [shares(P, ST15, 1.5).astype(np.float32) for P in PD]      # single precision: for time
    base_off = normal_log(OFF, 0.0, 5.0)[None, None, None, :, None]
    drift = (np.sign(ANG + 1e-12)[None, None, :] * PG[..., 1:-1].mean(-1)[:, :, np.abs(ANG).astype(int)])     # (drop size, weight, signed angle)
    res = {}
    for name, (q_world, true_width) in worlds.items():
        rng = np.random.default_rng(seed)                               # the same stream for every world
        true = dict(T1_drop_size=truth['d'], T2_width_elsewhere=true_width, T3_drift=sgn * float(np.mean(q_world)))
        L1 = likelihood(S3, make_cards(q_world, truth, ST3, 3.0, rng)); L2 = likelihood(S3, make_cards(q_world, truth, ST3, 3.0, rng)); Ld = likelihood(S15, make_cards(q_world, truth, ST15, 1.5, rng))
        pri = dict(weight=normal_log(masses, truth['mass'] * (1 + 0.02 * rng.standard_normal()), 0.02 * truth['mass'])[None, :, None, None, None],
                   drop_size=(lambda dm: normal_log(D, dm, 0.1 * dm))(truth['d'] * (1 + 0.1 * rng.standard_normal()))[:, None, None, None, None],
                   track=normal_log(OFF, truth['offset'] + rng.standard_normal(), 1.0)[None, None, None, :, None],
                   wind_direction=normal_log(ANG, truth['angle'] + 3.0 * rng.standard_normal(), 3.0)[None, None, :, None, None])
        out = {}
        for opt in OPTIONS:
            parts = COMBOS.get(opt, (opt,)); L = Ld if opt == 'denser_cards' else (L1 + L2 if opt == 'second_card_line' else L1)
            lw = L + (pri['track'] if 'track' in parts else base_off)
            for k in ('weight', 'drop_size', 'wind_direction'):
                if k in parts: lw = lw + pri[k]
            w = np.exp(lw - logsumexp(lw)); wd = w.sum((1, 2, 3, 4)); wdm = w.sum((2, 3, 4)); wdma = w.sum((3, 4))
            est = dict(T1_drop_size=float(np.sum(wd * D)), T2_width_elsewhere=float(np.sum(wdm * wref)), T3_drift=float(np.sum(wdma * drift)))
            out[opt] = {t: abs(est[t] - true[t]) for t in TARGETS}; out[opt]['estimate_T2'] = est['T2_width_elsewhere']
        res[name] = out
    return res
