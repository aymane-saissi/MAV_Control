"""Regression tests for the faults found in the chapter 27b review. Fast:
run with  python -m pytest tests/test_spray_regression.py  from mavsim_python."""
import os, sys
from pathlib import Path
sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[1]))
import numpy as np
import pytest
from water_release import swath as SW
from water_release import variable_rate as VR
from water_release.spray_boom import spray, fate_by_release


# ---- release timing and accounting
@pytest.mark.parametrize('U', [50.0, 58.0, 64.7, 67.9, 71.5])
def test_release_spans_the_pass(U):
    r = spray(U=U, height_m=3.0, pass_length_m=100.0, n_drops=4000, evaporate=False, seed=2)
    x = r['x_release_all']
    assert x.min() >= 0.0 and x.max() <= 100.0
    assert x.max() > 100.0 - 1.5 * U * r['dt_release'] * 0.2 - 0.5      # the last step reaches the end
    assert abs(r['dt_release'] * round(r['pass_s'] / r['dt_release']) - r['pass_s']) < 1e-9
    # every release step carries the same volume, and the steps tile the pass exactly
    n = int(round(r['pass_s'] / r['dt_release']))
    h, _ = np.histogram(x, bins=np.linspace(0, 100, n + 1), weights=r['w_start'])
    assert np.allclose(h, r['applied_m3'] / n, rtol=1e-9)
    assert abs(r['w_start'].sum() - r['applied_m3']) < 1e-9 * r['applied_m3']


def test_fate_by_release_sums_to_one_and_is_never_negative():
    r = spray(U=58.0, height_m=4.0, pass_length_m=100.0, n_drops=6000, wind=(0.0, -3.0), seed=3, y_stop=-60.0)
    f = fate_by_release(r, (30.0, 70.0), [-60.0, -9.0, 9.0])
    parts = f['landed_in'] + [f['landed_elsewhere'], f['not_landed']]
    assert min(parts) >= 0.0
    assert abs(sum(parts) - 1.0) < 1e-12


# ---- overlap with the wind fixed on the ground
def _gauss(y, c, s=4.0):
    return np.exp(-0.5 * ((y - c) / s) ** 2)


def test_back_and_forth_needs_the_reverse_pattern():
    y = np.arange(-60, 60, 0.25) + 0.125
    with pytest.raises(ValueError):
        SW.overlap(y, _gauss(y, 0.0), 12.0, 'back_and_forth')


def test_wind_displacement_is_not_mirrored_on_the_return_pass():
    """a symmetric aircraft in a steady crosswind lays the same displaced pattern both ways,
    so flying back and forth is as even as flying a racetrack"""
    y = np.arange(-80, 80, 0.25) + 0.125
    dep = _gauss(y, -8.0)                                              # displaced 8 m downwind
    for L in (8.0, 12.0, 16.0):
        assert abs(SW.cv(y, dep, L, 'back_and_forth', dep) - SW.cv(y, dep, L)) < 1e-6
    # the old behaviour (mirroring the displacement) is clearly different, so the test can tell them apart
    assert SW.cv(y, dep, 12.0, 'back_and_forth', SW.mirrored(y, dep)) > SW.cv(y, dep, 12.0) + 0.05


def test_one_sided_aircraft_in_still_air_still_differs():
    y = np.arange(-60, 60, 0.05) + 0.025
    one_sided = np.where((y > 0) & (y < 10), 1.0, 0.0)
    assert abs(SW.cv(y, one_sided, 10.0) - SW.cv(y, one_sided, 10.0, 'back_and_forth', SW.mirrored(y, one_sided))) > 0.05


# ---- controller
def _accelerating(v0=60.0, a=4.0, T=8.0, dt=0.01):
    t = np.arange(int(round(T / dt)) + 1) * dt
    v = v0 + a * t
    return dict(t=t, s=v0 * t + 0.5 * a * t ** 2, Vg=v, h=np.full(len(t), 3.0))


def test_dead_reckoning_reads_nothing_newer_than_the_last_fix():
    fl = _accelerating()
    presc = VR.Prescription([200.0, 400.0], [40.0])
    hz, phase, lead = 2.0, 0.13, 0.0
    cmd = VR.command(fl, presc, 18.3, lead, hz, 0.0, phase, interpolate=True)
    on = fl['t'][np.argmax(cmd > 0)]
    # by hand: from the last fix before the switch, position carried forward at that fix's speed
    tf = phase + np.floor((on - phase) * hz + 1e-9) / hz
    s_f, v_f = 60 * tf + 2 * tf ** 2, 60 + 4 * tf
    assert abs((tf + (200.0 - s_f) / v_f) - on) <= 0.011
    # the true position reaches the boundary earlier (the aircraft is speeding up); reading it would be cheating
    t_true = fl['t'][np.argmax(fl['s'] >= 200.0)]
    assert on > t_true + 0.005
    # changing the future of the flight after the last fix must not change the command before the next one
    fl2 = {k: v.copy() for k, v in fl.items()}
    i = int(round((tf + 0.01) / 0.01)); j = int(round((tf + 0.5 - 0.01) / 0.01))
    fl2['s'][i:j] += 50.0; fl2['Vg'][i:j] += 20.0
    cmd2 = VR.command(fl2, presc, 18.3, lead, hz, 0.0, phase, interpolate=True)
    assert np.array_equal(cmd[i:j], cmd2[i:j])


def test_dead_reckoning_equals_true_position_at_constant_speed():
    fl = VR.steady_pass(65.0, 3.0, 8.0)
    presc = VR.Prescription([150.0, 231.0, 312.0], [28.0, 47.0])
    a = VR.command(fl, presc, 18.3, 0.5, 5.0, 0.0, 0.07, interpolate=True)
    on = fl['t'][np.argmax(a > 0)]
    assert abs(on - (0.07 + (150.0 - 0.5 * 65.0 - 65.0 * 0.07) / 65.0)) <= 0.011


# ---- flow and deposit
def test_lag_fit_recovers_a_known_lag():
    t = 0.1 * np.arange(60)
    cmd = np.where((t >= 0.5) & (t < 2), 200.0, np.where((t >= 2) & (t < 4), 350.0, 0.0))
    act = VR.predict_trace(t, cmd, 0.12, 0.03)
    tau, delay, rms = VR.fit_lag(t, cmd, act)
    assert abs(tau - 0.12) < 0.006 and abs(delay - 0.03) < 0.011 and rms < 1e-6


def test_deposit_has_no_ripple_and_conserves_volume():
    fl = VR.steady_pass(65.0, 3.0, 10.0)                              # 0.65 m a step against 0.5 m cells
    flow = np.full(len(fl['t']), 300.0)
    off = np.arange(-40, 80, 0.5) + 0.25
    ker = (off, np.where(np.abs(off - 2.25) < 0.1, 1.0, 0.0))
    g, dep = VR.deposit(fl, flow, ker, 18.3)
    mid = (g > 100) & (g < 500)
    assert dep[mid].std() / dep[mid].mean() < 1e-6
    assert abs(dep[mid].mean() - 300.0 / 60.0 / 65.0 / 18.3 / 1e-4) < 1e-6 * dep[mid].mean()
    assert abs(dep.sum() * 0.5 * 18.3 * 1e-4 - 300.0 / 60.0 * 10.0) < 1e-3


def test_zero_command_shuts_the_flow_without_a_tail():
    cmd = np.concatenate((np.zeros(50), np.full(200, 250.0), np.zeros(50)))
    q = VR.boom_flow(cmd, 0.01, 0.1)
    assert q[251] == 0.0 and q[249] > 200.0


# ---- chapter 27c: uneven clocks, the half-cell offset, recorder logs
from water_release import flight_log as FL
import csv, json
AGRI = Path(__file__).resolve().parents[1] / 'water_release' / 'agri' / 'chap28'


def _uneven_pass(seed=3):
    rng = np.random.default_rng(seed)
    step = rng.choice([0.05, 0.1, 0.2, 0.4, 0.8], size=120)
    t = np.concatenate(([0.0], np.cumsum(step)))
    return dict(t=t, s=60.0 * t, Vg=np.full(len(t), 60.0)), step


def test_one_litre_on_uneven_steps_is_one_litre_on_the_ground():
    fl, step = _uneven_pass()
    flow = np.full(len(fl['t']), 60.0 / fl['t'][-1])                    # one litre over the record
    ker = (np.arange(-10, 10.01, 0.5), np.where(np.abs(np.arange(-10, 10.01, 0.5)) < 0.1, 1.0, 0.0))
    g, dep = VR.deposit(fl, flow, ker, 18.3)
    assert abs(dep.sum() * 0.5 * 18.3 * 1e-4 - 1.0) < 1e-9


@pytest.mark.parametrize('first', [-40.0, -39.75, -39.9])
def test_a_point_release_lands_where_the_throw_puts_it(first):
    fl = VR.steady_pass(50.0, 3.0, 4.0)
    flow = np.where(np.abs(fl['s'] - 100.0) < 0.26, 300.0, 0.0)         # released within a quarter metre of 100 m
    off = first + 0.5 * np.arange(240)
    j = np.argmin(np.abs(off - 7.0))
    ker = (off, np.where(np.arange(240) == j, 1.0, 0.0))                # thrown off[j] metres forward
    g, dep = VR.deposit(fl, flow, ker, 18.3)
    centre = np.sum(g * dep) / dep.sum()
    assert abs(centre - (100.0 + off[j])) < 0.005


def test_throw_kernel_cells_sit_on_whole_multiples():
    rng = np.random.default_rng(0)
    xr = rng.uniform(0, 100, 20000)
    res = dict(x_release=xr, x=xr + 3.0, y=np.zeros(20000), w_tracer=np.ones(20000), applied_m3=20000.0)
    off, share = VR.throw_kernel(res, 5.0, 100.0)
    assert abs(off[np.argmax(share)] - 3.0) < 1e-9 and abs(off[0] / 0.5 - round(off[0] / 0.5)) < 1e-9
    assert abs(share.sum() - 1.0) < 0.02


@pytest.mark.parametrize('rec', ['WPR24FA201_AT502B', 'CEN18FA339_AT502B'])
def test_reader_reproduces_the_published_clock_checks(rec):
    log = FL.read(AGRI / f'flow_inputs_{rec}.csv', AGRI / f'flow_responses_{rec}.csv')
    want = {r['record']: r for r in csv.DictReader(open(AGRI / 'clock_checks.csv'))}[rec]
    got = FL.clock_summary(log)
    for k, v in got.items():
        assert abs(float(want[k]) - v) < 0.051, k
    n = sum(1 for r in csv.DictReader(open(AGRI / 'spray_intervals.csv')) if r['record'] == rec)
    assert len(FL.on_intervals(log)) == n


def test_a_repeated_time_adds_no_volume_and_a_gap_is_not_integrated():
    t = np.array([0.0, 1.0, 1.0, 2.0, 60.0, 61.0])
    q = np.array([60.0, 60.0, 600.0, 60.0, 60.0, 60.0])                 # the repeated row carries a wild value
    assert abs(FL.integrate(t, np.full(6, 60.0)) - 3.0) < 1e-12         # 2 s + 1 s; the 58 s gap is left out
    assert FL.integrate(t, q) == pytest.approx(1.0 + 0.0 + 5.5 + 1.0)   # trapezoids over 1 s, 0 s, 1 s, then 1 s after the gap
    assert list(FL.blocks(t)) == [1, 1, 1, 1, 2, 2]


def test_blank_states_are_unknown_unless_carried():
    log = dict(t=np.arange(6.0), on=np.array([0, 1, np.nan, 1, 0, np.nan]))
    assert FL.on_intervals(log) == [(1, 1), (3, 3)]
    assert FL.on_intervals(log, carry=True) == [(1, 3)]
    assert np.isnan(FL.state(log)[2]) and FL.state(log, carry=True)[5] == 0
    on = FL.state(log) == 1
    assert FL.integrate(log['t'], np.full(6, 60.0), on) == 0.0          # no step has both ends known to be on
    assert FL.integrate(log['t'], np.full(6, 60.0), FL.state(log, carry=True) == 1) == pytest.approx(2.0)


# ---- chapter 28c-R: measured spectra, card stains, liquid that arrives
from water_release import wsp_cards as CARD
from water_release.spray_boom import tabulated, sample_spectrum


def test_tabulated_spectrum_reproduces_the_measured_distribution():
    up, cum = [56, 89, 122, 154, 187, 219, 252, 284, 318], [4.07, 8.61, 14.82, 27.44, 43.25, 60.08, 79.35, 92.41, 100.0]
    sp = tabulated(up, cum); r, share = sample_spectrum(200000, np.random.default_rng(0), sp)
    assert abs(share.sum() - 1) < 1e-9 and (2 * r >= 20e-6 - 1e-12).all()
    for u, c in zip(up, cum):                                           # equal volume per drop: the count below a size is the volume below it
        assert abs(np.mean(2 * r <= u * 1e-6) - c / 100) < 0.005
    assert abs(sp['Dv50'] * 1e6 - 200) < 3


def test_stain_formula_is_the_inverse_of_the_published_equation():
    x = np.array([60.0, 150.0, 400.0, 900.0]); y = 0.53549306 * x - 0.000084839 * x ** 2
    assert np.allclose(CARD.stain_usda(y), x, rtol=1e-9)
    assert CARD.stain_hill(40.0) == 0.0 and abs(CARD.stain_hill(155.0) - 200.0) < 1e-9


def test_an_evaporated_drop_stains_less_than_the_same_drop_whole():
    v0 = np.pi * (200e-6) ** 3 / 6; v1 = np.pi * (120e-6) ** 3 / 6      # the same drop, landed at 200 um and at 120 um
    for rule in ('usda', 'hill'):
        assert CARD.coverage_weight(v1, 120e-6, rule) < CARD.coverage_weight(v0, 200e-6, rule)
    assert v0 / 120e-6 > v0 / 200e-6                                    # the stand-in of chapter 28c went the other way


def test_liquid_never_exceeds_tracer_and_fate_sums_to_one_with_a_measured_spectrum():
    sp = tabulated([56, 89, 122, 154, 187, 220], [12.08, 31.48, 59.78, 86.18, 92.51, 100.0])
    r = spray(U=60.0, height_m=3.4, P_pa=1.0, pass_length_m=60.0, wind=(-1.0, -0.3), RH=0.6, spectrum=sp, flow_m3s=5e-3, n_drops=6000, seed=1, solids=0.03, nozzle_y=[-4.0, -2.0, 2.0, 4.0], span_m=8.0, y_stop=-200.0)
    assert (r['w'] <= r['w_tracer'] * (1 + 1e-9)).all() and (r['w'] >= 0.03 * r['w_tracer'] * (1 - 1e-6)).all()
    assert abs(sum(r['fate'].values()) - 1.0) < 1e-9


# ---- chapter 29: the surrogate
from water_release import surrogate as SG


def test_surrogate_learns_a_known_function_and_its_error_bars_hold():
    rng = np.random.default_rng(0); B = [(0, 1)] * 3; X = SG.latin_hypercube(80, B, 1)
    f = lambda X: np.stack([np.sin(3 * X[:, 0]) + q * X[:, 1] for q in np.linspace(-2, 2, 19)], 1)
    s = SG.Surrogate(B).fit(X, f(X) + 0.02 * rng.standard_normal((80, 19)))
    Xt = SG.latin_hypercube(60, B, 2); m, d = s.predict(Xt, 300); truth = f(Xt) + 0.02 * rng.standard_normal((60, 19))
    assert np.sqrt(np.mean((m - f(Xt)) ** 2)) < 0.02
    lo, hi = np.quantile(d, 0.05, 0), np.quantile(d, 0.95, 0); assert 0.8 < np.mean((truth >= lo) & (truth <= hi)) < 0.98
    assert s.length_scales()[2] > 5 * s.length_scales()[0]              # the input that does nothing is found to do nothing
    assert np.allclose(SG.Surrogate.from_json(s.to_json()).predict(Xt), m)


def test_quantile_positions_of_a_flat_profile():
    y = np.arange(-9.75, 10, 0.5); q = SG.quantile_positions(y, np.ones(len(y)))
    assert np.allclose(q, -10 + 20 * SG.LEVELS) and abs(SG.width_and_centre(q)[0][0] - 16.0) < 1e-9


# ---- chapter 30: estimating inputs from cards
from water_release import infer_inputs as IN


def test_cell_shares_sum_to_one_and_follow_mirror_and_offset():
    P = IN.with_tails(np.linspace(-9.0, 9.0, 19)); st = np.arange(-60.0, 61.0, 3.0)
    a = IN.cell_shares(P, st); assert abs(a.sum() - 1) < 1e-9
    b = IN.cell_shares(P + 4.0, st); c = IN.cell_shares(P + 4.0, st, sign=-1.0); d = IN.cell_shares(P, st, offset=6.0)
    cen = lambda s: float(np.sum(st * s))
    assert abs(cen(b) - 4.0) < 0.2 and abs(cen(c) + 4.0) < 0.2 and abs(cen(d) - 6.0) < 0.2


def test_likelihood_prefers_the_setting_that_made_the_cards():
    rng = np.random.default_rng(0); st = np.arange(-30.0, 31.0, 3.0)
    S = np.stack([IN.cell_shares(IN.with_tails(np.linspace(-w, w, 19) + o), st) for w in (6.0, 12.0, 20.0) for o in (-5.0, 0.0, 5.0)])
    cards = IN.simulate_cards(S[5], 60.0, 0.3, rng); ll, A = IN.loglik(cards, S, 0.3)
    assert int(np.argmax(ll)) == 5 and abs(A[5] / 60.0 - 1) < 0.3


# ---- chapter 32: learning the flow
from water_release import flow_learning as LE, flow_model as FM


def _toy_log(tau, seed=0):
    rng = np.random.default_rng(seed); t = np.arange(0, 120, 0.2); on = np.zeros(len(t)); req = np.full(len(t), 300.0)
    for a in range(5, 110, 20): on[(t >= a) & (t < a + 10)] = 1
    log = dict(t=t, on=on, required_L_min=req, applied_L_min=np.zeros(len(t)))
    p = dict(gain=1.0, d_on=0.05, d_off=0.05, tau=tau, A=0.0, tau_o=0.1, meter='mean')
    for w in FM.windows(log): log['applied_L_min'][w['rows']] = FM.predict_window(log, w, p)
    log['applied_L_min'] += 2.0 * rng.standard_normal(len(t)) * (log['applied_L_min'] > 0)
    return log, p


def test_every_learning_method_recovers_a_slower_valve_from_three_runs():
    log, true = _toy_log(0.3); ws = LE.usable(log); prior = dict(true, tau=0.05)
    preds, params = LE.build(log, ws[:3], prior); sc = {m: LE.score(log, ws[3:], f)['rms_pct'] for m, f in preds.items()}
    assert abs(params['M2']['tau'] - 0.3) < 0.05
    for m in ('M2_refit', 'M3_table', 'M4_learned_alone', 'M5_hybrid'):
        assert sc[m] < 0.4 * sc['M0_prior'], m


def test_thinning_keeps_the_switch_rows():
    log, _ = _toy_log(0.1); th = LE.thin(log)
    assert len(th['t']) < 0.6 * len(log['t']) and len(FM.windows(th)) == len(FM.windows(log))
    assert [w['events'] for w in FM.windows(th)] == [w['events'] for w in FM.windows(log)]


# ---- chapter 33: the wider family and the unsupported-input check
def test_family_spectrum_has_the_median_and_spread_asked_for():
    s = SG.spectrum(180.0, 2.7)
    assert abs(s['Dv50'] * 1e6 - 180.0) < 1e-6 and abs(s['Dv90'] / s['Dv10'] - 2.7) < 1e-9


def test_a_family_curve_is_described_as_itself_and_a_two_humped_one_is_not():
    s = SG.spectrum(150.0, 3.0); d = np.linspace(25, 600, 60); c = 100 * (1 - np.exp(-(d * 1e-6 / s['X']) ** s['q']))
    got = SG.describe_spectrum(d, c)
    assert abs(got['median_um'] - 150.0) < 3 and abs(got['spread'] - 3.0) < 0.1 and got['mismatch'] < 0.03
    two = 50 * (d > 60) + 50 * (d > 400)                                         # half the volume near 60 um, half near 400 um
    assert SG.describe_spectrum(d, two)['mismatch'] > 0.10


def test_head_positions_reduce_to_the_layout_of_chapter_29():
    half = np.linspace(0.12, 0.78, 5) * 17.7 / 2
    assert np.allclose(SG.head_positions(17.7, 10, 0.78), np.concatenate((-half[::-1], half)))
    assert len(SG.head_positions(14.5, 14, 0.9)) == 14 and abs(SG.head_positions(14.5, 14, 0.9).max() - 0.9 * 7.25) < 1e-9


def test_unsupported_names_the_input_that_is_outside():
    B = [[0, 1]] * 12; x = [0.5] * 12
    assert SG.unsupported(x, B) == []
    x[6] = 1.3; why = SG.unsupported(x, B)
    assert len(why) == 1 and 'median_drop_size_um' in why[0]
    assert len(SG.unsupported([0.5] * 12, B, spectrum_mismatch=0.2)) == 1


def test_gaussian_process_gradient_matches_the_likelihood():
    rng = np.random.default_rng(0); X = rng.random((40, 4)); g = SG.GP.__new__(SG.GP); g.X = X; g.y = rng.standard_normal(40); th = rng.normal(0, 0.4, 6)
    f, grad = g._nll_grad(th); num = np.array([(g._nll(th + 1e-5 * e) - g._nll(th - 1e-5 * e)) / 2e-5 for e in np.eye(6)])
    assert abs(f - g._nll(th)) < 1e-9 and np.allclose(grad, num, atol=1e-5)


# ---- chapter 30-R: the repaired likelihood
from water_release import infer_inputs_r as IR


def test_a_card_below_detection_is_a_probability_not_a_density():
    sh = np.array([[0.0, 0.5, 0.5]]); cards = np.array([0.0, 2.0, 2.0])
    old, _ = IR.loglik(cards, sh, 0.5, 0.0, censor=False); new, _ = IR.loglik(cards, sh, 0.5, 0.0)
    assert old[0] - new[0] > 1.0                                                  # the old rule rewarded the zero card with a density above 1
    assert np.allclose(IN.loglik(cards, sh, 0.5)[0], old)                         # and with the repair off it is chapter 30's rule


def test_background_stops_a_stray_reading_from_being_punished_without_limit():
    sh = np.array([[0.0, 0.5, 0.5]]); cards = np.array([0.4, 2.0, 2.0])
    assert IR.loglik(cards, sh, 0.5, 0.3)[0][0] > IR.loglik(cards, sh, 0.5, 0.0)[0][0] + 3.0


def test_vectorised_shares_match_one_at_a_time_and_sum_to_at_most_one():
    Q = np.linspace(-10.0, 20.0, 19); PG = np.tile(IR.with_tails(Q), (len(IR.D_GRID), len(IR.ANG_ABS), 1)); st = np.arange(-30.0, 39.1, 3.0); S_ = IR.shares_grid(PG, st)
    assert np.allclose(S_[3, 2, 30], IR.cell_shares(PG[3, IR.IDX[2]], st, IR.SIGN[2], IR.OFF[30])) and S_.sum(-1).max() <= 1.0 + 1e-9


def test_tempering_factor_is_the_largest_that_reaches_the_target():
    cov = {t: (0.95 - 0.2 * t, 0.99 - 0.1 * t) for t in IR.T_GRID}
    assert IR.choose_t(cov) == 0.3 and IR.choose_t({t: (0.5, 0.5) for t in IR.T_GRID}) == 0.1


# ---- chapter 31-R: matched worlds and the reference condition
from water_release import which_measurement_r as WMR


def test_reference_condition_keeps_the_aircraft_and_atomizers_and_changes_the_flight():
    x = [17.7, 4300.0, 52.0, 4.4, 3.1, 11.0, 180.0, 66.0, 9.0, 2.7, 12.0, 0.81]; r = WMR.reference_input(x)
    assert [r[k] for k in (0, 1, 6, 9, 10, 11)] == [x[k] for k in (0, 1, 6, 9, 10, 11)] and r[2:6] == [60.0, 4.0, 2.0, 7.5] and r[7:9] == [75.0, 12.0]


def test_two_worlds_get_the_same_card_noise():
    truth = dict(angle=5.0, offset=2.0); q = np.linspace(-8.0, 22.0, 19)
    a = WMR.make_cards(q, truth, WMR.ST3, 3.0, np.random.default_rng(4)); b = WMR.make_cards(q, truth, WMR.ST3, 3.0, np.random.default_rng(4)); c = WMR.make_cards(q + 1.0, truth, WMR.ST3, 3.0, np.random.default_rng(4))
    assert np.array_equal(a, b) and not np.array_equal(a, c) and abs(a.sum() - c.sum()) < 0.5 * a.sum()


def test_likelihood_averages_draws_and_sums_out_the_background():
    S = np.full((2, 1, 1, 1, 3), 1 / 3, np.float32); cards = np.array([2.0, 2.0, 2.0])
    one = WMR.likelihood([S], cards); two = WMR.likelihood([S, S], cards)
    assert one.shape == (2, 1, 1, 1, len(WMR.SIG)) and np.allclose(one, two, atol=1e-4)


# ---- chapter 32-R: volume matching, volume by phase, thinning by any step
from water_release import flow_learning_r as LR


def test_volume_matching_makes_calibration_volume_exact_and_phases_add_up():
    log, true = _toy_log(0.2); ws = LE.usable(log); wrong = lambda lg, w: 1.07 * FM.predict_window(lg, w, true)
    vm, c = LR.volume_matched(log, ws[:3], wrong)
    rep = sum(LR.volume(log, w, log['applied_L_min'][w['rows']]) for w in ws[:3]); pre = sum(LR.volume(log, w, vm(log, w)) for w in ws[:3])
    assert abs(pre / rep - 1) < 1e-9 and abs(c - 1 / 1.07) < 0.005
    ph, per = LR.volume_by_phase(log, ws[3:], wrong); tot = LE.score(log, ws[3:], wrong)['volume_total_pct']
    assert abs(sum(ph.values()) - tot) < 0.05 and abs(tot - 7.0) < 0.5 and len(per) == len(ws) - 3


def test_thinning_by_three_keeps_the_switch_rows():
    log, _ = _toy_log(0.1); th = LR.thin(log, 3)
    assert len(th['t']) < 0.45 * len(log['t']) and [w['events'] for w in FM.windows(th)] == [w['events'] for w in FM.windows(log)]
    assert len(LR.thin(log, 2)['t']) == len(LE.thin(log)['t'])


# ---- chapter 34: the job report
from water_release import job_report as JR


def _one_lane(speed=60.0, length=900.0, flow=300.0, spacing=20.0, lanes=1):
    n = int(length / speed / 0.4) + 1; t, x, y, runs = [], [], [], []
    for k in range(lanes):
        s = np.arange(n) * speed * 0.4; runs.append((len(t), len(t) + n - 1)); t += list(k * 100.0 + np.arange(n) * 0.4); x += list(s if k % 2 == 0 else s[::-1]); y += [k * spacing] * n
    m = len(t)
    return dict(t=np.array(t), x=np.array(x), y=np.array(y), v=np.full(m, speed), on=np.ones(m), applied=np.full(m, flow), required=np.full(m, flow), runs=runs, width=spacing)


def test_job_map_keeps_the_volume_and_mirrors_with_the_wind_side():
    P = JR.IR.with_tails(np.linspace(-8.0, 14.0, 19)); J = JR.Job(_one_lane(lanes=3)); M = J.maps([P, P], [1.0, -1.0])
    assert abs(M[0].sum() * J.cell ** 2 / J.released_L() - 1) < 2e-3 and abs(M[1].sum() / M[0].sum() - 1) < 1e-4
    across = np.arange(J.nw) * J.cell; c0 = (M[0].sum(1) * across).sum() / M[0].sum(); c1 = (M[1].sum(1) * across).sum() / M[1].sum()
    assert c0 - c1 > 3.0                                                     # the pattern leans the other way when the wind comes from the other side
    assert abs(np.nanmedian(J.summary(M)['median'][J.lane_of == 1]) - 1.0) < 0.25


def test_sheet_marks_what_is_assumed_and_cuts_what_is_unsupported():
    b = [[14.0, 18.5], [3000, 5000], [45, 70], [3.0, 5.0], [0.5, 5.0], [0, 15], [100, 300], [55, 95], [5, 16], [2.0, 4.5], [6.0, 14.0], [0.6, 0.9]]
    sh, cut = JR.clip(JR.sheet(b, temperature_C=(4.6, 'stated'), wing_span_m=(15.9, 'recorded')), b)
    assert [c['input'] for c in cut] == ['temperature_C'] and sh['temperature_C'][:2] == [5.0, 5.0] and sh['mass_kg'][2] == 'assumed'
    X, side = JR.draw(sh, 200, 0)
    assert set(side) == {-1.0, 1.0} and X[:, JR.ANGLE].min() >= 0 and X[:, JR.ANGLE].max() <= 15


def test_sealed_predictions_refuse_a_changed_file(tmp_path):
    pred = dict(stations=[-3.0, 0.0, 3.0], share_p05=[0.1, 0.2, 0.1], share_median=[0.3, 0.4, 0.3], share_p95=[0.5, 0.6, 0.5], centre_m=[-1.0, 0.0, 1.0], w80_m=[4.0, 5.0, 6.0])
    seal = JR.seal(pred, tmp_path / 'p.json'); r = JR.open_and_compare(tmp_path / 'p.json', [3.0, 4.0, 3.0], seal)
    assert r['cards_inside'] == 3 and r['centre_inside']
    d = json.load(open(tmp_path / 'p.json')); d['predictions']['share_p95'][0] = 0.9; json.dump(d, open(tmp_path / 'q.json', 'w'))
    for path, s in ((tmp_path / 'q.json', seal), (tmp_path / 'p.json', 'f' * 64)):
        try: JR.open_and_compare(path, [3.0, 4.0, 3.0], s); raise AssertionError('accepted')
        except ValueError: pass


def test_flow_faults_are_listed_on_a_clean_toy_log():
    log, true = _toy_log(0.1); predict, ws = JR.flow_table(log, true)
    assert not any(JR.flow_flags(JR.window_measures(log, w, predict)) for w in ws[3:])
    for kind in JR.FAULTS:
        assert JR.flow_flags(JR.window_measures(JR.inject(log, ws[4], kind), ws[4], predict)), kind


# ---- chapter 34-R: the corrections
from water_release import job_report_r as JRR


def test_head_counts_are_drawn_from_trained_whole_numbers():
    b = [[14.0, 18.5], [3000, 5000], [45, 70], [3.0, 5.0], [0.5, 5.0], [0, 15], [100, 300], [55, 95], [5, 16], [2.0, 4.5], [6.0, 14.0], [0.6, 0.9]]
    X, _ = JRR.draw(JR.sheet(b), 300, 1)
    assert set(X[:, JRR.HEADS]) == {6.0, 8.0, 10.0, 12.0, 14.0}
    X, _ = JRR.draw(JR.sheet(b, heads=(10, 'stated')), 20, 1)
    assert set(X[:, JRR.HEADS]) == {10.0}


def test_runs_across_the_lanes_are_set_aside_with_the_ground_they_feed():
    T = _one_lane(lanes=4); n = len(T['t']); y = np.arange(-40.0, 100.0, 24.0); m = len(y)                 # a fifth run flown across the far end of the lanes
    T2 = {k: (np.concatenate((v, dict(t=1000 + 0.4 * np.arange(m), x=np.full(m, 880.0), y=y, v=np.full(m, 60.0), on=np.ones(m), applied=np.full(m, 300.0), required=np.full(m, 300.0))[k])) if isinstance(v, np.ndarray) else v) for k, v in T.items()}
    T2['runs'] = T['runs'] + [(n, n + m - 1)]; J = JR.Job(T2, reach=JRR.REACH); P = [JR.IR.with_tails(np.linspace(-10.0, 10.0, 19))]
    assert [r['off_axis'] for r in J.runs] == [False] * 4 + [True]
    M = JRR.maps(J, P, [1.0]); MA = JRR.maps(J, P, [1.0], only=[4]); na = JRR.not_assessed(J, M, MA)
    assert na.any() and na[J.lane_of == 4].all() and not na[:, : J.nu // 2].any()
    assert abs(JRR.maps(J, P, [1.0], scale=[0.9]).sum() / M.sum() - 0.9) < 1e-5
    c = lambda A: (A.sum(1) * np.arange(J.nw) * J.cell).sum() / A.sum(); A0 = JRR.maps(J, P, [1.0], only=[0]); A1 = JRR.maps(J, P, [1.0], shift=[12.0], only=[0])
    assert abs((c(A1[0]) - c(A0[0])) - 12.0) < 0.5                         # a sideways shift moves the whole pattern by that much


def test_card_positions_are_read_without_the_readings(tmp_path):
    f = tmp_path / 's.csv'; f.write_text('pass_id,offset_m\nA,-3\nA,0\nA,3\n')
    assert JRR.card_positions(f)['A'].tolist() == [-3.0, 0.0, 3.0]
    with pytest.raises(KeyError): JRR.card_readings(f)


# ---- chapter 35: the boom family and the wind from any direction
from water_release import boom_family as BF, job_report_h as JH


def test_any_wind_direction_folds_to_what_the_family_knows():
    assert BF.fold([0, 30, 90, 100, 170, 180, 200, 270, 350, -30]).tolist() == [0, 30, 90, 80, 10, 0, 20, 90, 10, 30]


def test_each_run_gets_the_angle_and_side_for_its_own_heading():
    T = _one_lane(lanes=2); J = JR.Job(T, reach=100.0)                                       # lane 1 flown towards +x, lane 2 back towards -x
    A, S = JH.angles(J, np.array([180.0, 0.0, 90.0, 270.0, 135.0]))                          # where the wind blows to
    assert A.tolist() == [[0, 0], [0, 0], [90, 90], [90, 90], [45, 45]]                      # ahead and behind count the same
    assert S[2].tolist() == [1.0, 1.0] and S[3].tolist() == [-1.0, -1.0]                     # the spray goes the way the wind blows, whichever way the lane is flown


def test_boom_family_copies_the_stored_test_runs_and_flags_what_is_outside():
    wr = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'water_release'); fam = BF.load(os.path.join(wr, 'chap35_surrogate.json')); runs = json.load(open(os.path.join(wr, 'chap35_runs.json')))
    te = [runs['test_%03d' % k] for k in range(20)]; w, c = BF.w80_centre(fam.quantiles(np.array([r['x'] for r in te]))); wt, ct = BF.w80_centre([r['q_vol'] for r in te])
    assert np.mean(np.abs(w / wt - 1) <= 0.10) >= 0.85 and np.max(np.abs(c - ct)) < 3.0
    x = list(te[0]['x']); assert not fam.unsupported(x)
    x[BF.INPUTS.index('boom_share_of_span')] = 0.85; assert fam.unsupported(x)


# ---- chapter 36: the sideways error
def test_card_centre_and_fit_of_a_track_offset():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
    import test_lateral_shift as LS
    st = np.arange(-30.0, 39.1, 3.0); q = np.linspace(-9.0, 9.0, 19).tolist()
    assert abs(LS.centre(LS.model_shares(q, st), st)) < 0.2 and abs(LS.centre(LS.model_shares(q, st, offset=6.0), st) - 6.0) < 0.3
    lean = (np.linspace(-9.0, 9.0, 19) + np.linspace(0.0, 8.0, 19)).tolist()                # a pattern leaning to one side
    assert LS.centre(LS.model_shares(lean, st, side=-1.0), st) < 0 < LS.centre(LS.model_shares(lean, st), st)


def test_settled_cells_need_nine_draws_in_ten_to_agree():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
    import test_field_reliability as FR
    R = np.ones((10, 1, 3)); R[:, 0, 0] = 0.5; R[:2, 0, 1] = 0.5; R[:, 0, 2] = [0.5] * 5 + [1.5] * 5
    f, settled, cls = FR.classes(dict(summary=dict(ratio=R), assessed=np.ones((1, 3), bool)))
    assert settled.tolist() == [[True, False, False]] and cls.tolist() == [[0, 3, 3]]


# ---- chapter 36-R: a field boundary and speeds outside the family
def test_a_supplied_boundary_counts_a_lane_left_out():
    T = _one_lane(lanes=5); T['runs'] = [r for k, r in enumerate(T['runs']) if k != 2]; J = JR.Job(T, reach=60.0); before = J.treated.sum()
    added = JH.apply_field(J, np.array([(0.0, -10.0), (900.0, -10.0), (900.0, 90.0), (0.0, 90.0)]))
    assert added.sum() > 0 and abs(J.treated.sum() * J.cell ** 2 / (900.0 * 100.0) - 1) < 0.03 and np.all(J.target[added] > 0)
    J2 = JR.Job(T, reach=60.0); assert JH.apply_field(J2, 'rule').sum() > 0 and J2.treated.sum() >= before


def test_ground_flown_too_fast_is_found():
    T = _one_lane(lanes=2); T['v'] = T['v'].copy(); a, b = T['runs'][1]; T['v'][a:b + 1] = 80.0; J = JR.Job(T, reach=60.0)
    class Fam: bounds = [[0, 1]] * 2 + [[45.0, 75.0]] + [[0, 1]] * 10
    bad = JH.outside_speed(J, Fam)
    assert bad[J.lane_of == 1].all() and not bad[J.lane_of == 0].any()


# ---------------------------------------------------------------- chapter 37: the flow check per spray run
from water_release import flow_check as FC


def made_up_job(runs=8, seconds=10.0, dt=0.1, flow=300.0):
    """straight lanes 20 m apart, flown one after another, with the flow rising over 0.5 s at switch-on"""
    t, x, y, on, ask, rep = [], [], [], [], [], []; now = 0.0; n = int(seconds / dt)
    for k in range(runs):
        for i in range(-20, n + 20):
            inside = 0 <= i < n; t.append(now + i * dt); x.append(60.0 * i * dt * (1 if k % 2 == 0 else -1) + (0 if k % 2 == 0 else 60.0 * seconds)); y.append(20.0 * k); on.append(1.0 if inside else 0.0)
            ask.append(flow if inside else 0.0); rep.append(flow * min(1.0, (i + 1) * dt / 0.5) if inside else 0.0)
        now += seconds + 30.0
    T = dict(t=np.array(t), x=np.array(x), y=np.array(y), on=np.array(on), required=np.array(ask), applied=np.array(rep), width=20.0); edge = np.flatnonzero(np.diff(np.concatenate(([0.0], T['on'], [0.0]))))
    T['runs'] = [(int(a), int(b) - 1) for a, b in zip(edge[::2], edge[1::2])]
    return T


def test_every_run_is_looked_at_and_named_by_its_own_number():
    T = made_up_job(); c = FC.check(T); assert c['learned_from'] == [1, 2, 3] and c['checked'] == 5 and not c['listed'] and [e['run'] for e in c['runs']] == list(range(1, 9))
    for kind, word in (('no_flow', 'no flow'), ('readings_missing', 'readings missing'), ('half_flow_3s', 'flow fault'), ('low_10pct', 'flow fault')):
        c = FC.check(FC.inject(T, 6, kind)); assert [(e['run'], e['kind']) for e in c['listed']] == [(6, word)], kind


def test_a_faulty_first_run_is_not_learned_from_and_is_still_listed():
    T = FC.inject(made_up_job(), 2, 'no_flow'); c = FC.check(T)
    assert c['learned_from'] == [1, 3, 4] and [(e['run'], e['kind']) for e in c['listed']] == [(2, 'no flow')]


def test_flown_again_needs_a_later_run_over_the_same_lane():
    T = made_up_job(); T = FC.inject(T, 5, 'no_flow'); e = FC.check(T)['listed'][0]; assert e['run'] == 5 and e['flown_again'] is False
    a, b = T['runs'][7]; T['y'] = T['y'].copy(); T['y'][a - 20:b + 21] = T['y'][T['runs'][4][0]]                # run 8 moved onto run 5's lane
    e = FC.check(T)['listed'][0]; assert e['flown_again'] is True and e['flown_again_by'] == [8]


# ---------------------------------------------------------------- chapter 38: the benchmark of the flow check
from water_release import flow_benchmark as FB


def test_made_up_jobs_are_repeatable_and_planted_faults_change_one_run_only():
    A, B = FB.made_up_job(5), FB.made_up_job(5); assert np.array_equal(A['applied'], B['applied']) and A['dt'] == 0.2 and len(A['runs']) == 20 and FB.made_up_job(3)['dt'] == 1.0
    a, b = A['runs'][9]; lo, hi = A['runs'][8][1] + 1, A['runs'][10][0]
    for fam, sizes in FB.FAMILIES.items():
        P = FB.plant(A, 10, fam, sizes[-1]); changed = np.flatnonzero(~np.isclose(P['applied'], A['applied'], equal_nan=False)); assert len(changed) and lo <= changed.min() and changed.max() < hi, fam
    low = FB.plant(A, 10, 'low_throughout_pct', 10); assert np.allclose(low['applied'][a:b + 1], 0.9 * A['applied'][a:b + 1]) and FB.plant(A, 10, 'dip_to_half_for_s', 60) is None
    sw = FB.plant(A, 10, 'swings_pct_with_a_2s_period', 40); assert abs(sw['applied'][a:b + 1].sum() / A['applied'][a:b + 1].sum() - 1) < 0.05              # swings leave the volume nearly unchanged


def test_the_benchmark_finds_what_the_report_says_on_one_made_up_job():
    J_ = FB.made_up_job(4); assert not FC.check(J_)['listed']
    found = lambda fam, size: bool(next(e for e in FC.check(FB.plant(J_, 10, fam, size))['runs'] if e['run'] == 10)['what'])
    assert found('low_throughout_pct', 15) and found('no_flow', 1) and found('readings_blank_for_s', 3) and not found('swings_pct_with_a_2s_period', 40) and not found('low_throughout_pct', 2)
    low = FC.check(FB.plant(J_, 2, 'low_throughout_pct', 10)); assert 2 not in [e['run'] for e in low['listed']]                                     # a fault in a learning run is not listed


# ---------------------------------------------------------------- chapter 38-R: the repaired flow check
from water_release import flow_check_r as FR


def test_the_repaired_check_lists_what_the_old_one_could_not():
    J_ = FB.made_up_job(4); assert not FR.check(J_)['listed']
    listed = lambda T: {e['run']: (e['kind'], e['what']) for e in FR.check(T)['listed']}
    sw = listed(FB.plant(J_, 10, 'swings_pct_with_a_2s_period', 40)); assert list(sw) == [10] and any('unsteady' in w for w in sw[10][1])
    early = listed(FB.plant(J_, 2, 'low_throughout_pct', 10)); assert list(early) == [2] and early[2][0] == 'flow fault'                    # a fault on an early run: listed, and nothing else is
    stop = listed(FB.plant(J_, 10, 'dip_to_zero_for_s', 2)); assert stop[10][0] == 'flow fault' and any(w.startswith('no flow for') for w in stop[10][1])
    assert listed(FB.plant(J_, 10, 'no_flow', 1))[10][0] == 'no flow' and listed(FB.plant(J_, 10, 'readings_blank_for_s', 1))[10][0] == 'readings missing'
    assert not FR.check(FB.made_up_job(4, asked_when_off=False))['listed']                                                                  # asked flow written as zero between runs


def test_the_lines_widen_with_the_recorder_interval():
    slow = FB.made_up_job(3); m = next(e for e in FR.check(slow)['runs'] if e['kind'] is None)['measures']; a, b = slow['runs'][0]
    assert slow['dt'] == 1.0 and m['edge_line'] == 37.5 and m['volume_line'] >= 100 * 1.0 / 30 and m['volume_line'] >= 5.0
    fast = next(e for e in FR.check(FB.made_up_job(4))['runs'] if e['kind'] is None)['measures']; assert fast['edge_line'] == 25.0 and fast['volume_line'] == 5.0


# ---------------------------------------------------------------- chapter 41-R: too few runs to learn from; ground set aside in the ledger
def test_a_run_without_flow_is_listed_even_when_the_usual_flow_cannot_be_learned():
    J_ = FB.made_up_job(4); few = dict(J_, runs=J_['runs'][:3]); dead = FB.plant(few, 2, 'no_flow', 1); c = FR.check(dead)
    assert c['could_not_learn'] and [(e['run'], e['kind']) for e in c['listed']] == [(2, 'no flow')] and c['checked'] == 3 and c['learned_from'] == [1, 3]
    assert FR.check(few)['could_not_learn'] is False and not FR.check(few)['listed']                 # three ordinary runs are enough to learn from
    every = dict(J_, applied=np.zeros_like(J_['applied'])); c = FR.check(every); assert c['could_not_learn'] and len(c['listed']) == 20 and {e['kind'] for e in c['listed']} == {'no flow'}


def test_swings_planted_on_the_zero_crossings_of_a_slow_recorder_cannot_be_seen():
    J_ = FB.made_up_job(19); a, b = J_['runs'][5]; t = J_['t'][a:b + 1]; assert J_['dt'] == 1.0 and np.allclose((t - t[0]) % 1.0, 0)
    def swing(phase): out = dict(J_, applied=np.array(J_['applied'], float)); out['applied'][a:b + 1] *= 1 + 0.4 * np.sin(2 * np.pi * (t - t[0]) / 2.0 + phase); return bool(next(e for e in FR.check(out)['runs'] if e['run'] == 6)['what'])
    assert not swing(0.0) and swing(np.pi / 2)                                                       # the benchmark of chapter 38 used the first: an artefact (chapter 41-R)


# ---------------------------------------------------------------- chapter 42: a job in continuous time, read by a recorder
from water_release import recorder_bench as RB


def test_the_recorder_reads_the_same_times_and_noise_with_and_without_a_fault():
    job = RB.truth_job(1); g = np.random.default_rng(0); f = RB.plant(job, 4, 'steady_loss_pct', 10, g); a = RB.record(job, 0.4, 'sampled', seed=3); b = RB.record(job, 0.4, 'sampled', seed=3, fault=f)
    m = a['k'] == 4; assert np.array_equal(a['t'], b['t']) and np.array_equal(a['applied'][~m], b['applied'][~m]) and np.allclose(b['applied'][m & (a['on'] == 1)], 0.9 * a['applied'][m & (a['on'] == 1)]) and len(a['runs']) == 20
    assert RB.in_the_record(job, a, b, 4, 0.015) and not RB.in_the_record(job, a, a, 4, 0.015) and RB.listed_runs(job, b, FR.check) == {4} and not RB.listed_runs(job, a, FR.check)
    lost = RB.record(job, 0.4, 'sampled', missing=0.2, seed=3); assert len(lost['t']) < 0.85 * len(a['t']) and np.all(np.diff(RB.record(job, 0.4, 'sampled', jitter=0.3, seed=3)['t']) >= 0)          # a reading that would precede the last is given the same time: about 1 % of rows at this jitter


def test_a_stop_between_two_readings_leaves_no_trace_unless_the_recorder_averages():
    job = RB.truth_job(2); r = job['runs'][5]; clean_s = RB.record(job, 1.0, 'sampled', seed=1); clean_a = RB.record(job, 1.0, 'averaged', seed=1); t = clean_s['t'][(clean_s['k'] == 5) & (clean_s['on'] == 1)]
    between = dict(k=5, kind='stop_for_s', size=0.5, at=float(t[4] + 0.25)); on_one = dict(between, at=float(t[4] - 0.25))                       # wholly between two readings; across one
    assert not RB.in_the_record(job, clean_s, RB.record(job, 1.0, 'sampled', seed=1, fault=between), 5, 0.015) and RB.in_the_record(job, clean_s, RB.record(job, 1.0, 'sampled', seed=1, fault=on_one), 5, 0.015)
    assert RB.in_the_record(job, clean_a, RB.record(job, 1.0, 'averaged', seed=1, fault=between), 5, 0.015)


def test_a_swing_is_hidden_from_a_sampling_recorder_only_at_its_zero_crossings():
    job = RB.truth_job(3); k = 7; clean = RB.record(job, 1.0, 'sampled', seed=3); first = clean['t'][(clean['k'] == k) & (clean['on'] == 1)][0]; at = lambda deg: np.radians(deg) - 2 * np.pi * (first - job['runs'][k]['ta']) / 2.0
    seen = lambda deg: RB.in_the_record(job, clean, RB.record(job, 1.0, 'sampled', seed=3, fault=dict(k=k, kind='swing_pct_period_2s', size=40.0, phase=at(deg))), k, 0.015)
    assert not seen(0) and not seen(180) and seen(90) and seen(30)


# ---------------------------------------------------------------- chapter 39: measures of a run, and two detectors on them
from water_release import flow_detect as FD


def test_the_measures_see_a_loss_a_ramp_and_a_swing_and_name_them():
    job = RB.truth_job(5); g = np.random.default_rng(1); m = FD.model(); clean = FD.measures(RB.record(job, 0.4, 'sampled', seed=5)); assert not clean['could_not_learn'] and all(e.get('z') for e in clean['runs']) and set(clean['usual']) == set(FD.NAMES)
    for kind, size, name in (('steady_loss_pct', 10, 'level'), ('ramp_down_to_pct', 70, ('slope', 'level', 'low2')), ('swing_pct_period_2s', 40, ('spread', 'dip'))):
        M = FD.measures(RB.record(job, 0.4, 'sampled', seed=5, fault=RB.plant(job, 6, kind, size, g)))
        for out in (FD.rules(M, m['zc']), FD.learned(M, m)): e = [x for x in out['listed']]; assert [x['run'] for x in e] == [7] and e[0]['first'] in (name if isinstance(name, tuple) else (name,)) and e[0]['what'], (kind, e)
    dead = FD.rules(FD.measures(RB.record(job, 0.4, 'sampled', seed=5, fault=RB.plant(job, 6, 'stop_for_s', 2, g))), m['zc']); assert [x['run'] for x in dead['listed']] == [7]


def test_the_logistic_fit_separates_what_can_be_separated():
    g = np.random.default_rng(0); X = np.vstack((np.abs(g.normal(0, 1, (400, 3))), np.abs(g.normal(0, 1, (400, 3))) + [6, 0, 0])); y = np.repeat([0, 1], 400); w, b = FD.fit(X, y)
    assert w[0] > 1.0 and abs(w[1]) < 0.5 and np.mean(((X @ w + b) > 0) == y) > 0.99
