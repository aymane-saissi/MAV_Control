"""
test_job_report_r
    - chapter 34-R: chapter 34's job report with six faults corrected.
      Plan: water_release/chap34R_plan.json. Writes chap34R_results.json,
      chap34R_job_report.png, chap34R_report_at502b.md, the sealed card
      predictions in water_release/chap34R_sealed/ and, the first time,
      the 20 spray-model runs with the wind from behind
      (chap34R_wind_from_behind.json, about four minutes).

    usage: python tools/test_job_report_r.py
"""
import os, sys, json, shutil, tempfile, subprocess, csv
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG, job_report as JR, job_report_r as JRR, infer_inputs_r as IR
from viewers.spray_replay_viewer import load_track
import test_job_report as T34

WR = ROOT / 'water_release'; Z = WR / 'agri' / 'zhang2015'
PLAN = json.load(open(WR / 'chap34R_plan.json')); D = json.load(open(WR / 'chap33_surrogate.json')); BOUNDS = D['bounds']; VOL, COV = T34.VOL, T34.COV; PRIOR = T34.PRIOR; I = T34.I
RUNS = json.load(open(WR / 'chap33_runs.json')); TRAINED_HEADS = sorted(set(float(v['x'][I['heads']]) for k, v in RUNS.items() if k.startswith('train')))


def shares():
    f = WR / 'chap34R_shares.json'
    if not f.exists():
        tr = [v for k, v in RUNS.items() if k.startswith('train')]; json.dump(JRR.Shares(BOUNDS).fit(np.array([v['x'] for v in tr]), [v['landed_share'] for v in tr], [v['liquid_left'] for v in tr]).to_json(), open(f, 'w'))
    return JRR.Shares.from_json(json.load(open(f)))


def wind_from_behind():
    f = WR / 'chap34R_wind_from_behind.json'
    if f.exists(): return json.load(open(f))
    import make_surrogate_runs_wide as MR
    out = []
    for k in range(20):
        r = RUNS['test_%03d' % k]; x = list(r['x']); x2 = list(x); x2[I['angle_between_flight_and_wind_deg']] = 180.0 - x[I['angle_between_flight_and_wind_deg']]; b = MR.physics(x2, seed=int(r['seed']))
        Pa, Pb = IR.with_tails(np.array(r['q_vol'])), IR.with_tails(np.array(b['q_vol']))
        out.append(dict(x=x, ahead=dict(w80=JR.w80(Pa), centre=float(np.interp(0.5, JR.CUM, Pa)), landed=r['landed_share']), behind=dict(w80=JR.w80(Pb), centre=float(np.interp(0.5, JR.CUM, Pb)), landed=b['landed_share']))); print('  wind from behind %d/20' % (k + 1), flush=True)
    json.dump(out, open(f, 'w'), indent=1)
    return out


def h3_again(SH):
    half = dict(wind_speed_m_s=1.0, angle_between_flight_and_wind_deg=5.0, release_height_above_cards_m=0.5, mass_kg=None, median_drop_size_um=None, relative_humidity_pct=10.0, temperature_C=2.0, spectrum_spread=0.5, outer_head_position=0.05); cells = inside = 0
    for k in range(80):
        r = RUNS['test_%03d' % k]; x = np.array(r['x'], float); rng = np.random.default_rng(3400 + k); given = dict(wing_span_m=(x[I['wing_span_m']], 'stated'), airspeed_m_s=(x[I['airspeed_m_s']], 'stated'), heads=(x[I['heads']], 'stated'))
        for name, h in half.items():
            h = h if h is not None else (0.10 if name == 'mass_kg' else 0.20) * x[I[name]]; c = x[I[name]] + h * rng.uniform(-1, 1); given[name] = (c - h, c + h, 'stated')
        sh, _ = JR.clip(JR.sheet(BOUNDS, **given), BOUNDS); J = JR.Job(T34.straight_job(float(x[I['airspeed_m_s']]), float(rng.uniform(18, 26)), lanes=8, length=600.0), reach=JRR.REACH)
        X, side = JRR.draw(sh, JR.DRAWS, 100 + k, TRAINED_HEADS); P = JR.patterns(VOL, X, 200 + k); M = JRR.maps(J, P, side, SH.draw(X, 300 + k)['landed']); truth = JRR.maps(J, [IR.with_tails(np.array(r['q_vol']))], [1.0], [float(r['landed_share'])])[0]
        col = J.nu // 2; tr = J.treated[:, col]; R = M[:, tr, col] / J.target[tr, col]; Rt = truth[tr, col] / J.target[tr, col]; lo, hi = np.quantile(R, [0.05, 0.95], axis=0); cells += int(tr.sum()); inside += int(np.sum((Rt >= lo) & (Rt <= hi)))
    return dict(cells=cells, inside=inside)


def cards():
    """ranges with a field term, chosen for each pass on the other seven"""
    rows = list(csv.DictReader(open(Z / 'Zhang2015_passes.csv'))); pos = JRR.card_positions(Z / 'Zhang2015_stations.csv'); rd = JRR.card_readings(Z / 'Zhang2015_stations.csv'); ids = [r['pass_id'] for r in rows]; tab = {}
    for k, row in enumerate(rows):
        sh, _ = JRR.card_sheet(row, BOUNDS); pid = row['pass_id']; share = rd[pid] / rd[pid].sum(); st = pos[pid]; mid = 0.5 * (st[1:] + st[:-1]); edges = np.concatenate(([st[0] - (mid[0] - st[0])], mid, [st[-1] + (st[-1] - mid[-1])]))
        centre = float(np.interp(0.5, np.concatenate(([0.0], np.cumsum(share))), edges))
        for s in JRR.SHIFTS:
            for c in JRR.SCATTERS:
                p = JRR.predict_cards(COV, sh, st, s, c, seed=k); ins = (share >= np.array(p['share_p05'])) & (share <= np.array(p['share_p95']))
                tab[(pid, s, c)] = dict(inside=int(ins.sum()), cards=len(share), centre_inside=bool(p['centre_m'][0] <= centre <= p['centre_m'][2]), centre=centre, centre_range=p['centre_m'])
    order = [(s, c) for s in JRR.SHIFTS for c in JRR.SCATTERS]

    def choose(train):
        for s, c in order:
            if sum(tab[(p, s, c)]['inside'] for p in train) / sum(tab[(p, s, c)]['cards'] for p in train) >= 0.90: return s, c
        return order[-1]
    loo = {}
    for pid in ids:
        s, c = choose([p for p in ids if p != pid]); loo[pid] = dict(shift_half_m=s, scatter=c, **tab[(pid, s, c)])
    s_all, c_all = choose(ids)
    return dict(leave_one_out=loo, chosen_on_all_eight=dict(shift_half_m=s_all, scatter=c_all), grid={f'{s:g}|{c:g}': dict(inside=sum(tab[(p, s, c)]['inside'] for p in ids), centres_inside=sum(tab[(p, s, c)]['centre_inside'] for p in ids)) for s, c in order},
                chapter_34=dict(inside=sum(tab[(p, 5.0, 0.55)]['inside'] for p in ids), centres_inside=sum(tab[(p, 5.0, 0.55)]['centre_inside'] for p in ids)))


def blind(shift, scatter):
    """the predicting program run twice in separate processes: on the data as it is, and on a copy that holds no readings"""
    tmp = Path(tempfile.mkdtemp()); shutil.copy(Z / 'Zhang2015_passes.csv', tmp / 'passes.csv'); rows = list(csv.DictReader(open(Z / 'Zhang2015_stations.csv')))
    with open(tmp / 'stations.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['pass_id', 'offset_m']); w.writeheader(); [w.writerow(dict(pass_id=r['pass_id'], offset_m=r['offset_m'])) for r in rows]
    run = lambda passes, stations, out: json.loads(subprocess.run([sys.executable, os.fspath(ROOT / 'tools' / 'predict_cards.py'), os.fspath(passes), os.fspath(stations), os.fspath(out), str(shift), str(scatter)], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
    sealed = WR / 'chap34R_sealed'; a = run(Z / 'Zhang2015_passes.csv', Z / 'Zhang2015_stations.csv', sealed); b = run(tmp / 'passes.csv', tmp / 'stations.csv', tmp / 'out')
    rd = JRR.card_readings(Z / 'Zhang2015_stations.csv'); out = {}
    for pid, seal in a.items():
        cmp_ = JR.open_and_compare(sealed / f'{pid}.json', rd[pid], seal); d = json.load(open(sealed / f'{pid}.json')); d['predictions']['share_p95'][0] *= 2; json.dump(d, open(tmp / 'bad.json', 'w')); ref = []
        for path, s_, err in ((tmp / 'bad.json', seal, ValueError), (tmp / 'none.json', seal, FileNotFoundError), (sealed / f'{pid}.json', '0' * 64, ValueError)):
            try: JR.open_and_compare(path, rd[pid], s_); ref.append(False)
            except err: ref.append(True)
        pr = json.load(open(sealed / f'{pid}.json'))['predictions']
        out[pid] = dict(seal=seal, seal_without_readings=b[pid], same=bool(seal == b[pid]), refused=bool(all(ref)), unsupported=[c['input'] for c in pr['unsupported']], heads_drawn=pr['heads_drawn'], **cmp_)
    shutil.rmtree(tmp)
    return out


if __name__ == '__main__':
    out = dict(plan=PLAN); SH = shares(); T, sh = T34.at502b_sheet()
    te = [v for k, v in RUNS.items() if k.startswith('test')]; pe = SH.predict(np.array([v['x'] for v in te])); rms = lambda a, b: float(np.sqrt(np.mean((np.asarray(a) - np.asarray(b)) ** 2)))
    out['emulators'] = dict(landed_rms=rms(pe['landed'][0], [v['landed_share'] for v in te]), left_rms=rms(pe['left'][0], [v['liquid_left'] for v in te]),
                            landed_inside_90=float(np.mean(np.abs(pe['landed'][0] - [v['landed_share'] for v in te]) <= 1.645 * pe['landed'][1])), left_inside_90=float(np.mean(np.abs(pe['left'][0] - [v['liquid_left'] for v in te]) <= 1.645 * pe['left'][1])))
    print('emulators', out['emulators'], flush=True)
    out['cards'] = cards(); loo = out['cards']['leave_one_out']; n_in = sum(v['inside'] for v in loo.values()); n_c = sum(v['cards'] for v in loo.values()); cen = sum(v['centre_inside'] for v in loo.values()); ch = out['cards']['chosen_on_all_eight']
    print('cards: leave-one-out %d of %d inside, centres %d of 8; chosen on all eight %s; chapter 34 %s' % (n_in, n_c, cen, ch, out['cards']['chapter_34']), {p: (v['shift_half_m'], v['scatter'], v['inside'], v['cards'], v['centre_inside']) for p, v in loo.items()}, flush=True)
    wb = wind_from_behind(); out['wind_from_behind'] = wb; ok3 = [abs(r['behind']['w80'] / r['ahead']['w80'] - 1) <= 0.10 and abs(r['behind']['centre'] - r['ahead']['centre']) <= 2.0 for r in wb]
    print('wind from behind: %d of 20 the same; W80 ratio %s, centre difference %s' % (sum(ok3), np.round(np.quantile([r['behind']['w80'] / r['ahead']['w80'] for r in wb], [0, .5, 1]), 3), np.round(np.quantile([r['behind']['centre'] - r['ahead']['centre'] for r in wb], [0, .5, 1]), 2)), flush=True)
    supported_back = sum(ok3) >= 18
    # the recorded job, one correction at a time
    steps = dict(chapter_34=dict(whole_heads=False, product=False, shift_half=0.0), whole_head_counts=dict(whole_heads=True, product=False, shift_half=0.0), and_product_dose=dict(whole_heads=True, product=True, shift_half=0.0), and_sideways_shift=dict(whole_heads=True, product=True, shift_half=ch['shift_half_m']))
    foot = {}
    for name, kw in steps.items():
        res = JRR.run_job(T, VOL, SH, BOUNDS, sh, PRIOR, **kw); foot[name] = dict(run_42_m=JRR.longest_on_run(res, 42), sure_under_ha=res['sure_under_ha'], sure_over_ha=res['sure_over_ha'], under_stretches=len(res['under_stretches']), over_stretches=len(res['over_stretches']), share_under=res['share_under'])
        print('  %-20s run 42: %3.0f m; sure under %.2f ha (%d), sure over %.2f ha (%d); under %s' % (name, foot[name]['run_42_m'], res['sure_under_ha'], len(res['under_stretches']), res['sure_over_ha'], len(res['over_stretches']), np.round(res['share_under'], 3)), flush=True)
    lens = [v['run_42_m'] for k, v in foot.items()]
    J = res['job']
    # added after the results, no mark: with a sideways shift no single cell is certain, so the fault on run 42 is also measured draw by draw
    r42 = next(r for r in J.runs if r['k'] + 1 == 42); band = np.abs(r42['cross']) <= 25.0; zone = band & (r42['along'] >= 480) & (r42['along'] < 720); before = band & (r42['along'] >= 240) & (r42['along'] < 480)
    area = lambda m: [float(np.sum(res['summary']['ratio'][d][r42['iw'][m], r42['iu'][m]] < JR.LOW) * J.cell ** 2) for d in range(len(res['maps']))]
    az, ab = np.array(area(zone)), np.array(area(before)); q3 = lambda v: [float(x) for x in np.quantile(v, [0.05, 0.5, 0.95])]
    out['run_42_draw_by_draw'] = dict(band_m=50.0, under_dosed_m2_at_the_fault=q3(az), under_dosed_m2_on_the_240_m_before=q3(ab), extra_m2=q3(az - ab), draws_with_more_at_the_fault=int(np.sum(az > ab)), draws=len(az))
    print('run 42 draw by draw', out['run_42_draw_by_draw'], flush=True)
    JRR.write_report(res, 'Automatic report: Air Tractor 502B (2024), one recorded job', WR / 'chap34R_report_at502b.md', supported_back,
                     footprint=f"The flow failure on run 42 is in the recorder (window 30 above). Its footprint on the ground is model output. Without the sideways shift a stretch of {min(l for l in lens if l):.0f} to {max(lens):.0f} m is listed there, depending on which head counts are drawn. With the shift no single cell is certain, so nothing is listed; but in {out['run_42_draw_by_draw']['draws_with_more_at_the_fault']} of {out['run_42_draw_by_draw']['draws']} draws the 240 m around the fault hold more under-dosed ground than the 240 m before it, by {out['run_42_draw_by_draw']['extra_m2'][1]:.0f} m2 ({out['run_42_draw_by_draw']['extra_m2'][0]:.0f} to {out['run_42_draw_by_draw']['extra_m2'][2]:.0f}).")
    on_na = [s for s in res['under_stretches'] + res['over_stretches'] if not any(res['assessed'][r['iw'], r['iu']][(J.lane_of[r['iw'], r['iu']] == j)].any() for j, r in enumerate(J.runs) if r['k'] + 1 == s['run'])]
    across_listed = [s for s in res['under_stretches'] + res['over_stretches'] if s['run'] in res['runs_across']]
    out['at502b'] = {k: res[k] for k in ('sheet', 'cut', 'runs_across', 'area_assessed_ha', 'area_not_assessed_ha', 'share_under', 'share_over', 'sure_under_ha', 'sure_over_ha', 'under_stretches', 'over_stretches', 'set_aside_under', 'set_aside_over', 'ledger', 'widths_m', 'log', 'lane_gaps')}
    out['at502b']['flow_listed'] = [dict(window=m['window'], flags=m['flags']) for m in res['flow']['listed']]; out['at502b']['heads_drawn'] = sorted(set(float(h) for h in res['X'][:, JRR.HEADS])); out['footprint'] = foot
    led = np.array([l['unaccounted_pct'] for l in res['ledger']]); h3 = h3_again(SH); print('ledger worst %.3f %%; H3 again %.1f %% of %d' % (np.abs(led).max(), 100 * h3['inside'] / h3['cells'], h3['cells']), flush=True)
    out['blind'] = blind(ch['shift_half_m'], ch['scatter']); bl = out['blind']; print('blind', {p: (v['same'], v['refused'], v['unsupported'], v['cards_inside'], v['cards']) for p, v in bl.items()}, flush=True)
    lo, hi = np.array(BOUNDS).T; rng = np.random.default_rng(5); Xs = lo + (hi - lo) * rng.random((300, len(lo))); Xs[:, JRR.HEADS] = rng.choice(TRAINED_HEADS[1:], 300); X2 = Xs.copy(); X2[:, JRR.SPEED] = np.clip(Xs[:, JRR.SPEED] + Xs[:, I['wind_speed_m_s']], lo[JRR.SPEED], hi[JRR.SPEED])
    w = lambda X: np.array([JR.w80(IR.with_tails(np.sort(q))) for q in VOL.predict(X)]); dw = w(X2) / w(Xs) - 1; out['speed_plus_wind_changes_w80'] = dict(median_pct=float(100 * np.median(dw)), p05_pct=float(100 * np.quantile(dw, 0.05)), p95_pct=float(100 * np.quantile(dw, 0.95)))
    heads_all = set(out['at502b']['heads_drawn']) | {h for v in bl.values() for h in v['heads_drawn']}
    out['checks'] = dict(R1_listed_on_not_assessed=len(on_na) + len(across_listed), R2_heads_drawn=sorted(heads_all), R2_trained=TRAINED_HEADS, R3_same=int(sum(ok3)), R4_ledger_worst_pct=float(np.abs(led).max()), R4_landed_rms=out['emulators']['landed_rms'], R4_left_rms=out['emulators']['left_rms'],
                         R4_cells_inside=h3['inside'] / h3['cells'], R5_cards_inside=n_in / n_c, R5_centres_inside=cen, R6_same_seals=bool(all(v['same'] for v in bl.values())), R6_refused=bool(all(v['refused'] for v in bl.values())), return_lanes_supported=bool(supported_back))
    c = out['checks']
    out['pass'] = dict(R1_unsupported_kept_apart=bool(c['R1_listed_on_not_assessed'] == 0), R2_head_counts=bool(heads_all <= set(TRAINED_HEADS)), R3_wind_from_behind=bool(c['R3_same'] >= 18),
                       R4_volume=bool(c['R4_ledger_worst_pct'] <= 0.5 and c['R4_landed_rms'] <= 0.02 and c['R4_left_rms'] <= 0.05 and 0.80 <= c['R4_cells_inside'] <= 0.97), R5_cards=bool(0.80 <= c['R5_cards_inside'] <= 0.97 and cen >= 6), R6_blind=bool(c['R6_same_seals'] and c['R6_refused']))
    out['chapter_34'] = dict(json.load(open(WR / 'chap34_results.json'))['pass'])
    json.dump(out, open(WR / 'chap34R_results.json', 'w'), indent=1); print(json.dumps(c, indent=1)); print('pass', out['pass'])

    S = res['summary']; ext = [0, J.nu * J.cell, 0, J.nw * J.cell]; fig, ax = plt.subplots(2, 3, figsize=(22, 10))
    for a, v, ttl, cm, vm in ((ax[0, 0], S['median'], 'dose over dose asked for, median (grey: not assessed)', 'RdYlGn', (0.4, 1.6)), (ax[0, 1], S['p_under'], 'probability of less than 70 % of the dose asked for', 'Reds', (0, 1))):
        v = np.where(res['assessed'], v, np.nan); a.imshow(np.where(res['not_assessed'], 0.5, np.nan), origin='lower', extent=ext, cmap='Greys', vmin=0, vmax=1, aspect='equal'); im = a.imshow(v, origin='lower', extent=ext, cmap=cm, vmin=vm[0], vmax=vm[1], aspect='equal')
        a.set_title(ttl, fontsize=10); a.set_xlabel('along the lanes (m)'); a.set_ylabel('across the lanes (m)'); fig.colorbar(im, ax=a, shrink=0.7)
    a = ax[0, 2]; keys = (('product_on_assessed_area', 'landed, assessed area'), ('on_not_assessed_area', 'not-assessed area'), ('outside_the_treated_area', 'outside the treated area'), ('not_landed', 'not landed')); med = [np.median([l[k] for l in res['ledger']]) for k, _ in keys]
    err = [[m - np.quantile([l[k] for l in res['ledger']], 0.05) for m, (k, _) in zip(med, keys)], [np.quantile([l[k] for l in res['ledger']], 0.95) - m for m, (k, _) in zip(med, keys)]]
    a.bar(range(4), med, yerr=err, color=['tab:green', '0.6', 'tab:orange', 'tab:red'], capsize=4); a.set_xticks(range(4)); a.set_xticklabels([n for _, n in keys], fontsize=8); a.set_ylabel('L of product'); a.set_title(f"where the {res['ledger'][0]['released_L']:.0f} L released went (bars: 90 % range over the draws)", fontsize=10); a.grid(alpha=.3, axis='y')
    a = ax[1, 0]; a.plot([r['ahead']['w80'] for r in wb], [r['behind']['w80'] for r in wb], 'o', color='tab:blue'); lim = [15, 50]; a.plot(lim, lim, 'k-', lw=.8); a.plot(lim, [1.1 * x for x in lim], 'k--', lw=.6); a.plot(lim, [0.9 * x for x in lim], 'k--', lw=.6)
    a.set_xlabel('W80, wind from ahead (m)'); a.set_ylabel('W80, wind from behind (m)'); a.set_title(f'the spray model, same settings, wind from ahead and from behind: {sum(ok3)} of 20 the same', fontsize=10); a.grid(alpha=.3)
    a = ax[1, 1]; ids = list(loo); x = np.arange(len(ids)); t34 = json.load(open(WR / 'chap34_results.json'))['H6']; a.bar(x - 0.2, [100 * t34[p]['cards_inside'] / t34[p]['cards'] for p in ids], 0.4, label='chapter 34', color='tab:red'); a.bar(x + 0.2, [100 * loo[p]['inside'] / loo[p]['cards'] for p in ids], 0.4, label='34-R, term chosen on the other seven passes', color='tab:blue')
    a.axhline(90, color='k', lw=.8, ls='--'); a.set_xticks(x); a.set_xticklabels(ids, rotation=25, fontsize=8); a.set_ylabel('cards inside their 90 % range, %'); a.set_title('field cards', fontsize=10); a.set_ylim(0, 125); a.legend(fontsize=8, loc='upper left'); a.grid(alpha=.3, axis='y')
    a = ax[1, 2]; names = list(foot); a.bar(range(len(names)), [foot[n]['run_42_m'] for n in names], color='tab:purple'); a.set_xticks(range(len(names))); a.set_xticklabels([n.replace('_', ' ') for n in names], fontsize=8, rotation=12); a.set_ylabel('m'); a.set_title('length listed as under-dosed on run 42, as each correction is added', fontsize=10); a.grid(alpha=.3, axis='y')
    fig.suptitle('Chapter 34-R: the job report corrected', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap34R_job_report.png', dpi=95)
