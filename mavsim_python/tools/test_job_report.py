"""
test_job_report
    - chapter 34: the pipeline from a flight log to a deposit map with its
      uncertainty and a list of discrepancies. Plan:
      water_release/chap34_plan.json. Writes chap34_results.json,
      chap34_job_report.png, chap34_report_at502b.md and the sealed card
      predictions in water_release/chap34_sealed/.

    usage: python tools/test_job_report.py
"""
import os, sys, json, shutil, tempfile
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG, job_report as JR, flight_log as FL, flow_learning as LE, infer_inputs_r as IR
from viewers.spray_replay_viewer import load_track

WR = ROOT / 'water_release'; A = WR / 'agri' / 'chap28'
PLAN = json.load(open(WR / 'chap34_plan.json')); D = json.load(open(WR / 'chap33_surrogate.json')); BOUNDS = D['bounds']
VOL, COV = SG.Surrogate.from_json(D['volume']), SG.Surrogate.from_json(D['coverage'])
PRIOR = json.load(open(WR / 'chap28b_results.json'))['refit_on_2018']['parameters']
I = {n: j for j, n in enumerate(JR.INPUTS)}


def straight_job(speed, spacing, lanes=1, length=1500.0, flow=300.0, dt=0.4):
    """a made-up job of parallel lanes flown back and forth"""
    n = int(length / speed / dt) + 1; t, x, y, runs = [], [], [], []
    for k in range(lanes):
        s = np.arange(n) * speed * dt; runs.append((len(t), len(t) + n - 1)); t += list(k * 100.0 + np.arange(n) * dt); x += list(s if k % 2 == 0 else s[::-1]); y += [k * spacing] * n
    m = len(t)
    return dict(t=np.array(t), x=np.array(x), y=np.array(y), v=np.full(m, speed), on=np.ones(m), applied=np.full(m, flow), required=np.full(m, flow), runs=runs, width=spacing)


def at502b_sheet():
    T = load_track('at502b'); on = T['on'] == 1
    return T, JR.sheet(BOUNDS, wing_span_m=(15.9, 'recorded'), airspeed_m_s=(float(np.quantile(T['v'][on], 0.05)), float(np.quantile(T['v'][on], 0.95)), 'recorded'))


def h2():
    rng = np.random.default_rng(34); lo, hi = np.array(BOUNDS).T; out = []
    for k in range(20):
        x = lo + (hi - lo) * rng.random(len(lo)); P = IR.with_tails(np.sort(VOL.predict(x[None])[0])); side = 1.0 if k % 2 else -1.0
        J = JR.Job(straight_job(float(x[I['airspeed_m_s']]), 20.0)); M = J.maps([P], [side])[0]; prof = M.sum(1); cum = np.concatenate(([0.0], np.cumsum(prof))) / prof.sum(); edges = np.arange(len(cum)) * J.cell
        out.append(dict(surrogate=JR.w80(P), on_map=float(np.interp(0.9, cum, edges) - np.interp(0.1, cum, edges))))
    return out


def h3():
    runs = json.load(open(WR / 'chap33_runs.json')); half = dict(wind_speed_m_s=1.0, angle_between_flight_and_wind_deg=5.0, release_height_above_cards_m=0.5, mass_kg=None, median_drop_size_um=None, relative_humidity_pct=10.0, temperature_C=2.0, spectrum_spread=0.5, outer_head_position=0.05)
    rows = []
    for k in range(80):
        r = runs['test_%03d' % k]; x = np.array(r['x'], float); rng = np.random.default_rng(3400 + k); given = dict(wing_span_m=(x[I['wing_span_m']], 'stated'), airspeed_m_s=(x[I['airspeed_m_s']], 'stated'), heads=(x[I['heads']], 'stated'))
        for name, h in half.items():
            h = h if h is not None else (0.10 if name == 'mass_kg' else 0.20) * x[I[name]]; c = x[I[name]] + h * rng.uniform(-1, 1); given[name] = (c - h, c + h, 'stated')
        sh, _ = JR.clip(JR.sheet(BOUNDS, **given), BOUNDS); spacing = float(rng.uniform(18, 26)); T = straight_job(float(x[I['airspeed_m_s']]), spacing, lanes=8, length=600.0); J = JR.Job(T)
        X, side = JR.draw(sh, JR.DRAWS, 100 + k); P = JR.patterns(VOL, X, 200 + k); M = J.maps(P, side); truth = J.maps([IR.with_tails(np.array(r['q_vol']))], [1.0])[0] * float(r['landed_share'])
        col = J.nu // 2; tr = J.treated[:, col]; R = M[:, tr, col] / J.target[tr, col]; Rt = truth[tr, col] / J.target[tr, col]; lo, hi = np.quantile(R, [0.05, 0.95], axis=0)
        cv = lambda a: float(np.std(a) / np.mean(a)); cvs = np.array([cv(R[d]) for d in range(len(R))]); c_lo, c_hi = np.quantile(cvs, [0.05, 0.95])
        rows.append(dict(cells=int(tr.sum()), inside=int(np.sum((Rt >= lo) & (Rt <= hi))), cv_true=cv(Rt), cv_range=[float(c_lo), float(c_hi)], cv_inside=bool(c_lo <= cv(Rt) <= c_hi), spacing=spacing, w80_true=JR.w80(IR.with_tails(np.array(r['q_vol']))),
                         mean_true=float(Rt.mean()), mean_median=float(np.median(R.mean(1)))))
    return rows


def h4(res):
    J, M = res['job'], res['maps']; lanes = J.lanes(); out = []
    for lane in lanes[1:-1]:
        iw, iu = J.centre_cells(lane); under = np.zeros(len(iw))
        for d in range(len(M)):
            tmp = np.zeros((J.nw, J.nu), np.float32)
            for j in lane: np.add.at(tmp, (J.runs[j]['iw'], J.runs[j]['iu']), J.lay(J.runs[j], res['P'][d], res['side'][d]))
            under += ((M[d][iw, iu] - tmp[iw, iu]) / J.target[iw, iu]) < JR.LOW
        p = under / len(M); out.append(dict(runs=[J.runs[j]['k'] + 1 for j in lane], share_of_centre_line_listed=float(np.mean(p >= JR.SURE)), mean_probability=float(p.mean())))
    return out


def h5():
    log = FL.read(A / 'flow_inputs_WPR24FA201_AT502B.csv', A / 'flow_responses_WPR24FA201_AT502B.csv'); predict, ws = JR.flow_table(log, PRIOR); later = ws[3:]
    clean = [dict(JR.window_measures(log, w, predict), window=i + 4) for i, w in enumerate(later)]
    for m in clean: m['flags'] = JR.flow_flags(m)
    out = dict(windows=len(later), clean=clean, clean_listed=int(sum(bool(m['flags']) for m in clean)), faults={})
    for kind in JR.FAULTS:
        n = found = 0
        for w in later:
            lg = JR.inject(log, w, kind)
            if lg is None: continue
            n += 1; found += bool(JR.flow_flags(JR.window_measures(lg, w, predict)))
        out['faults'][kind] = dict(tried=n, found=found)
    return out


def h6():
    import test_inference_r as TI
    sealed = WR / 'chap34_sealed'; sealed.mkdir(exist_ok=True); out = {}
    for pid in TI.IDS:
        k = TI.known_inputs(pid); st = TI.S[pid][:, 0]; readings = TI.S[pid][:, 1]
        sh0 = JR.sheet(BOUNDS, wing_span_m=(k[0], 'stated'), mass_kg=(0.87 * k[1], 1.13 * k[1], 'assumed'), airspeed_m_s=(k[2], 'stated'), release_height_above_cards_m=(k[3], 'stated'), wind_speed_m_s=(k[4], 'stated'),
                       relative_humidity_pct=(k[5], 'stated'), temperature_C=(k[6], 'stated'), spectrum_spread=(2.2, 4.2, 'assumed'), heads=(k[8], 'stated'), outer_head_position=(0.65, 0.90, 'assumed'))
        sh, cut = JR.clip(sh0, BOUNDS); pred = JR.predict_cards(COV, sh, st, seed=TI.IDS.index(pid)); path = sealed / f'{pid}.json'; seal = JR.seal(dict(pass_id=pid, sheet=sh, **pred), path)
        cmp_ = JR.open_and_compare(path, readings, seal)
        tmp = Path(tempfile.mkdtemp()); bad = tmp / 'changed.json'; d = json.load(open(path)); d['predictions']['share_p95'][0] *= 2; json.dump(d, open(bad, 'w'))
        refused_changed = refused_missing = refused_wrong_seal = False
        try: JR.open_and_compare(bad, readings, seal)
        except ValueError: refused_changed = True
        try: JR.open_and_compare(tmp / 'none.json', readings, seal)
        except FileNotFoundError: refused_missing = True
        try: JR.open_and_compare(path, readings, '0' * 64)
        except ValueError: refused_wrong_seal = True
        shutil.rmtree(tmp)
        out[pid] = dict(seal=seal, unsupported=cut, refused_changed=refused_changed, refused_missing=refused_missing, refused_wrong_seal=refused_wrong_seal, predicted_centre_m=pred['centre_m'], predicted_w80_m=pred['w80_m'], **cmp_)
    return out


if __name__ == '__main__':
    out = dict(plan=PLAN)
    T, sh = at502b_sheet(); res = JR.run_job(T, VOL, BOUNDS, sh, PRIOR); X, side = JR.draw(res['sheet'], JR.DRAWS, 0); res['P'], res['side'] = JR.patterns(VOL, X, 1), side
    JR.write_report(res, 'Automatic report: Air Tractor 502B (2024), one recorded job', WR / 'chap34_report_at502b.md')
    out['at502b'] = {k: res[k] for k in ('sheet', 'cut', 'widths_m', 'released_L', 'on_map_L', 'area_ha', 'share_under', 'share_over', 'sure_under_ha', 'sure_over_ha', 'under_stretches', 'over_stretches', 'log', 'runs_across', 'lane_gaps', 'lanes')}
    out['at502b']['flow_listed'] = [dict(window=m['window'], flags=m['flags']) for m in res['flow']['listed']]; out['at502b']['flow_windows'] = len(res['flow']['windows'])
    print('at502b: area %.1f ha, widths %s, under %s, over %s, sure under %.2f ha, sure over %.2f ha, flow listed %d of %d' % (res['area_ha'], np.round(res['widths_m'], 1), np.round(res['share_under'], 3), np.round(res['share_over'], 3), res['sure_under_ha'], res['sure_over_ha'], len(res['flow']['listed']), len(res['flow']['windows'])), flush=True)
    vol = np.array(res['on_map_L']) / res['released_L'] - 1; out['H1'] = dict(worst_pct=float(100 * np.abs(vol).max()))
    out['H2'] = h2(); e2 = np.array([abs(r['on_map'] / r['surrogate'] - 1) for r in out['H2']]); print('H1 worst %.3f %%   H2 worst %.2f %%' % (out['H1']['worst_pct'], 100 * e2.max()), flush=True)
    out['H3'] = h3(); cells = sum(r['cells'] for r in out['H3']); ins = sum(r['inside'] for r in out['H3']); cvi = float(np.mean([r['cv_inside'] for r in out['H3']])); print('H3 cells inside %.1f %% of %d; CV inside %.1f %% of jobs' % (100 * ins / cells, cells, 100 * cvi), flush=True)
    out['H4'] = h4(res); f4 = float(np.mean([r['share_of_centre_line_listed'] >= 0.5 for r in out['H4']])); as_flown = res['sure_under_ha'] / res['area_ha']; print('H4 skipped lanes found %.0f %% of %d; as flown %.2f %% of the area listed' % (100 * f4, len(out['H4']), 100 * as_flown), flush=True)
    out['H5'] = h5(); print('H5', {k: (v['found'], v['tried']) for k, v in out['H5']['faults'].items()}, 'clean listed', out['H5']['clean_listed'], 'of', out['H5']['windows'], flush=True)
    out['H6'] = h6(); uns = [p for p, v in out['H6'].items() if v['unsupported']]; print('H6 unsupported', uns, {p: (v['cards_inside'], v['cards'], v['centre_inside']) for p, v in out['H6'].items()}, flush=True)
    h5r = out['H5']; h6r = out['H6']
    out['checks'] = dict(H1_worst_pct=out['H1']['worst_pct'], H2_worst_pct=float(100 * e2.max()), H3_cells_inside=ins / cells, H3_cv_inside=cvi, H4_found=f4, H4_as_flown_share=as_flown,
                         H5_found={k: v['found'] / max(v['tried'], 1) for k, v in h5r['faults'].items()}, H5_clean_listed=h5r['clean_listed'] / h5r['windows'], H6_unsupported=uns,
                         H6_all_refused=bool(all(v['refused_changed'] and v['refused_missing'] and v['refused_wrong_seal'] for v in h6r.values())))
    c = out['checks']
    out['pass'] = dict(H1_volume_kept=bool(c['H1_worst_pct'] <= 0.5), H2_one_pass_is_the_surrogate=bool(c['H2_worst_pct'] <= 3.0), H3_ranges_hold_on_made_up_jobs=bool(0.80 <= c['H3_cells_inside'] <= 0.97 and 0.80 <= c['H3_cv_inside'] <= 0.97),
                       H4_a_skipped_lane_is_found=bool(c['H4_found'] >= 0.9 and c['H4_as_flown_share'] <= 0.02), H5_flow_faults_are_found=bool(min(c['H5_found'].values()) >= 0.9 and c['H5_clean_listed'] <= 0.10),
                       H6_sealed_before_opened=bool(c['H6_all_refused'] and len(uns) == 1 and uns[0].startswith('T510G') and uns[0].endswith('1')))
    json.dump(out, open(WR / 'chap34_results.json', 'w'), indent=1); print(json.dumps(c, indent=1)); print('pass', out['pass'])

    J, S = res['job'], res['summary']; ext = [0, J.nu * J.cell, 0, J.nw * J.cell]; fig, ax = plt.subplots(2, 2, figsize=(17, 9.5))
    for a, key, ttl, cm, vm in ((ax[0, 0], 'median', 'deposit over amount asked for: median over the unrecorded conditions', 'RdYlGn', (0.4, 1.6)), (ax[0, 1], None, 'width of the 90 % range of that ratio', 'magma', (0, 1.2)),
                                (ax[1, 0], 'p_under', 'probability of less than 70 % of the amount asked for', 'Reds', (0, 1)), (ax[1, 1], 'p_over', 'probability of more than 130 %', 'Blues', (0, 1))):
        im = a.imshow(S[key] if key else S['p95'] - S['p05'], origin='lower', extent=ext, cmap=cm, vmin=vm[0], vmax=vm[1], aspect='equal'); a.set_title(ttl, fontsize=10); a.set_xlabel('along the lanes (m)'); a.set_ylabel('across the lanes (m)'); fig.colorbar(im, ax=a, shrink=0.8)
    fig.suptitle('Chapter 34: one recorded job of an AT-502B. The map is the spray model along the recorded track; wind, height, load and atomizers were not recorded', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap34_job_report.png', dpi=100)
