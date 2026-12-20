"""
test_surrogate_boom
    - chapter 35: fit and judge the fast copy of the spray model for
      aircraft with a boom of hydraulic nozzles. Plan:
      water_release/chap35_plan.json. Needs water_release/chap35_runs.json
      (tools/make_surrogate_runs_boom.py). Writes chap35_surrogate.json,
      chap35_results.json, chap35_surrogate.png and, the first time, the 20
      runs with the wind from behind (chap35_wind_from_behind.json).

    usage: python tools/test_surrogate_boom.py
"""
import os, sys, json, time
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT)); sys.path.insert(0, os.fspath(ROOT / 'tools'))
from water_release import surrogate as SG, boom_family as BF, job_report as JR, swath as SW
from water_release.spray_boom import rosin_rammler

WR = ROOT / 'water_release'; PLAN = json.load(open(WR / 'chap35_plan.json')); BOUNDS = [PLAN['family']['inputs_and_ranges'][k] for k in BF.INPUTS]; I = {n: j for j, n in enumerate(BF.INPUTS)}
close = lambda c, ct: np.abs(c - ct) <= np.maximum(2.0, 0.10 * np.abs(ct))


def wind_from_behind(runs):
    f = WR / 'chap35_wind_from_behind.json'; out = json.load(open(f)) if f.exists() else []
    if len(out) >= 20: return out
    import make_surrogate_runs_boom as MB
    for k in range(len(out), 20):                                   # saved after every run: a restart loses one run at most
        r = runs['test_%03d' % k]; x2 = list(r['x']); x2[BF.ANGLE] = 180.0 - x2[BF.ANGLE]; b = MB.physics(x2, seed=int(r['seed'])); (wa,), (ca,) = BF.w80_centre(r['q_vol']); (wb,), (cb,) = BF.w80_centre(b['q_vol'])
        out.append(dict(x=r['x'], ahead=dict(w80=float(wa), centre=float(ca), landed=r['landed_share']), behind=dict(w80=float(wb), centre=float(cb), landed=b['landed_share']))); print('  wind from behind %d/20' % (k + 1), flush=True); json.dump(out, open(f, 'w'), indent=1)
    return out


def chapter_26(fam):
    """the 30 pattern tests of chapter 26 at the family's inputs"""
    import test_swath as TS
    C = json.load(open(WR / 'chap26_results.json')); rows = []
    for key, run in C['runs'].items():
        if not key.startswith('B|'): continue
        _, name, variant = key.split('|'); span = next(a[1] for a in TS.D['antuniassi2022']['aircraft'] if a[0] == name); mass, U = TS.FLEET[name]
        kw = dict(boom=0.75, height=3.0, spec=TS.MEDIUM, cross=0.0); kw.update(dict(base={}, boom_65=dict(boom=0.65), boom_85=dict(boom=0.85), height_4=dict(height=4.0), fine=dict(spec=TS.FINE), cross_1=dict(cross=1.0))[variant])
        rr = rosin_rammler(kw['spec'][0] * 1e-6, kw['spec'][1] * 1e-6); dv = lambda F: rr['X'] * (-np.log(1 - F)) ** (1 / rr['q']) * 1e6; W = float(np.hypot(2.0, kw['cross'])); ang = float(np.degrees(np.arctan2(kw['cross'], 2.0)))
        x = [span, mass, U, kw['height'], W, ang, dv(0.5), kw['spec'][1] / kw['spec'][0], kw['boom'], 276.0, 0.0, 60.0, 28.0]
        y, dep = np.array(run['y']), np.array(run['pattern']); cum = np.cumsum(dep) / dep.sum(); w_long = float(np.interp(0.9, cum, y) - np.interp(0.1, cum, y)); c_long = float(np.interp(0.5, cum, y))
        q, d = fam.quantiles(x, 'q_vol', n_samples=200, seed=len(rows)); (w_s,), (c_s,) = BF.w80_centre(q); wd, _ = BF.w80_centre(d[:, 0]); P = JR.IR.with_tails(np.sort(q[0]))
        yy = np.arange(-60.0, 60.01, 0.5); pat = np.diff(np.interp(np.concatenate((yy - 0.25, [yy[-1] + 0.25])), P, JR.CUM)) / 0.5; cvs = SW.cv_curve(yy, pat, np.array(C['spacings_m']), 'racetrack', SW.mirrored(yy, pat)); ok = np.where(cvs <= 0.15)[0]
        rows.append(dict(aircraft=name, setup=variant, x=x, flagged=fam.unsupported(x), w80_long=w_long, w80_surrogate=float(w_s), w80_90=[float(v) for v in np.quantile(wd, [0.05, 0.95])], centre_long=c_long, centre_surrogate=float(c_s),
                         swath_long=run['racetrack']['swath_cv15'], swath_rebuilt=float(np.array(C['spacings_m'])[ok[-1]]) if len(ok) else 0.0))
    return rows


if __name__ == '__main__':
    runs = json.load(open(WR / 'chap35_runs.json')); get = lambda kind: [v for k, v in sorted(runs.items()) if k.startswith(kind)]; tr, te, ou = get('train'), get('test'), get('outside'); X = lambda rs: np.array([r['x'] for r in rs])
    out = dict(plan=PLAN, n_train=len(tr), n_test=len(te), n_outside=len(ou), physics_seconds_mean=float(np.mean([r['seconds'] for r in tr + te])))
    f = WR / 'chap35_surrogate.json'
    if f.exists(): fam = BF.load(f)
    else:
        t = time.time(); fam = BF.Family(BOUNDS).fit(X(tr), tr); out['fit_seconds'] = time.time() - t; json.dump(fam.to_json(), open(f, 'w')); print('fitted in %.0f s' % out['fit_seconds'], flush=True)
    res = {}
    for key in ('q_vol', 'q_product', 'q_cov'):
        q, d = fam.quantiles(X(te), key, n_samples=200, seed=1); w, c = BF.w80_centre(q); wt, ct = BF.w80_centre([r[key] for r in te]); wd = np.array([BF.w80_centre(d[s])[0] for s in range(len(d))]); lo, hi = np.quantile(wd, [0.05, 0.95], axis=0)
        res[key] = dict(w80=w.tolist(), w80_true=wt.tolist(), centre=c.tolist(), centre_true=ct.tolist(), within_10pct=float(np.mean(np.abs(w / wt - 1) <= 0.10)), centre_close=float(np.mean(close(c, ct))), interval_90_contains=float(np.mean((wt >= lo) & (wt <= hi))),
                        rms_pct=float(100 * np.sqrt(np.mean((w / wt - 1) ** 2))), worst_pct=float(100 * np.abs(w / wt - 1).max()), components=len(fam.pattern[key].gps))
        print(key, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in res[key].items() if not isinstance(v, list)}, flush=True)
    out['test'] = res; p = fam.shares.predict(X(te)); rms = lambda a, b: float(np.sqrt(np.mean((np.asarray(a) - np.asarray(b)) ** 2)))
    out['shares'] = dict(landed_rms=rms(p['landed'][0], [r['landed_share'] for r in te]), left_rms=rms(p['left'][0], [r['liquid_left'] for r in te]), landed_range=[float(min(r['landed_share'] for r in tr)), float(max(r['landed_share'] for r in tr))],
                         left_range=[float(min(r['liquid_left'] for r in tr)), float(max(r['liquid_left'] for r in tr))]); print('shares', out['shares'], flush=True)
    f_out = [fam.unsupported(r['x']) for r in ou]; f_te = [fam.unsupported(r['x']) for r in te]; qo = fam.quantiles(X(ou), 'q_vol'); wo, _ = BF.w80_centre(qo); wot, _ = BF.w80_centre([r['q_vol'] for r in ou])
    out['outside'] = dict(flagged=int(sum(map(bool, f_out))), test_flagged=int(sum(map(bool, f_te))), within_10pct=float(np.mean(np.abs(wo / wot - 1) <= 0.10)), rms_pct=float(100 * np.sqrt(np.mean((wo / wot - 1) ** 2))), pushed=[r.get('outside_input') for r in ou]); print('outside', {k: v for k, v in out['outside'].items() if k != 'pushed'}, flush=True)
    wb = wind_from_behind(runs); out['wind_from_behind'] = wb; same = [abs(r['behind']['w80'] / r['ahead']['w80'] - 1) <= 0.10 and bool(close(np.array(r['behind']['centre']), np.array(r['ahead']['centre']))) for r in wb]
    print('wind from behind: %d of 20 the same' % sum(same), np.round([r['behind']['w80'] / r['ahead']['w80'] for r in wb], 2), np.round([r['behind']['centre'] - r['ahead']['centre'] for r in wb], 1), flush=True)
    c26 = chapter_26(fam); out['chapter_26'] = c26; ok26 = [abs(r['w80_surrogate'] / r['w80_long'] - 1) <= 0.10 for r in c26]; sw = [abs(r['swath_rebuilt'] / r['swath_long'] - 1) <= 0.15 for r in c26 if r['swath_long'] > 0]
    print('chapter 26: %d of %d within 10 %%; flagged %d; rebuilt swath within 15 %% on %d of %d' % (sum(ok26), len(c26), sum(bool(r['flagged']) for r in c26), sum(sw), len(sw)), np.round([r['w80_surrogate'] / r['w80_long'] for r in c26], 2), flush=True)
    lo, hi = np.array(BOUNDS).T; rng = np.random.default_rng(35); base = lo + (hi - lo) * rng.random((300, len(lo))); eff = {}
    for j, name in enumerate(BF.INPUTS):
        a, b = base.copy(), base.copy(); a[:, j] = lo[j]; b[:, j] = hi[j]; wa, ca = BF.w80_centre(fam.quantiles(a)); wb_, cb = BF.w80_centre(fam.quantiles(b)); eff[name] = dict(w80_m=float(np.mean(wb_ - wa)), centre_m=float(np.mean(cb - ca)))
    out['effect_of_each_input_low_to_high'] = eff; t = time.time(); fam.quantiles(base); out['seconds_per_prediction'] = (time.time() - t) / len(base); out['speed_up'] = out['physics_seconds_mean'] / out['seconds_per_prediction']
    v = res['q_vol']; out['checks'] = dict(P1_width=v['within_10pct'], P1_centre=v['centre_close'], P1_interval=v['interval_90_contains'], P2_landed_rms=out['shares']['landed_rms'], P2_left_rms=out['shares']['left_rms'], P3_outside_flagged=out['outside']['flagged'], P3_test_flagged=out['outside']['test_flagged'],
                                           P4_same=int(sum(same)), P5_within=int(sum(ok26)), P5_flagged=int(sum(bool(r['flagged']) for r in c26)))
    c = out['checks']
    out['pass'] = dict(P1_copies_the_spray_model=bool(c['P1_width'] >= 0.85 and c['P1_centre'] >= 0.85 and 0.80 <= c['P1_interval'] <= 0.97), P2_how_much_lands=bool(c['P2_landed_rms'] <= 0.03 and c['P2_left_rms'] <= 0.05),
                       P3_says_when_asked_too_much=bool(c['P3_outside_flagged'] == len(ou) and c['P3_test_flagged'] == 0), P4_wind_from_behind=bool(c['P4_same'] >= 18), P5_agrees_with_the_long_runs_of_chapter_26=bool(c['P5_within'] >= 24 and c['P5_flagged'] == 0))
    old = json.load(open(WR / 'chap35_results.json')) if (WR / 'chap35_results.json').exists() else {}
    for k in ('job', 'pass_job'):
        if k in old: out[k] = old[k]
    json.dump(out, open(WR / 'chap35_results.json', 'w'), indent=1); print(json.dumps(c, indent=1)); print('pass', out['pass']); print('effects', {k: (round(e['w80_m'], 1), round(e['centre_m'], 1)) for k, e in eff.items()})

    fig, ax = plt.subplots(1, 4, figsize=(23, 5.4)); a = ax[0]; a.plot(v['w80_true'], v['w80'], 'o', ms=4, color='tab:blue'); lim = [0, max(v['w80_true']) * 1.05]; a.plot(lim, lim, 'k-', lw=.8); a.plot(lim, [1.1 * x for x in lim], 'k--', lw=.6); a.plot(lim, [0.9 * x for x in lim], 'k--', lw=.6)
    a.set_xlabel('W80, spray model (m)'); a.set_ylabel('W80, surrogate (m)'); a.set_title(f"80 test runs: within 10 % on {100 * v['within_10pct']:.0f} %; interval holds {100 * v['interval_90_contains']:.0f} %", fontsize=10); a.grid(alpha=.3)
    a = ax[1]; a.plot(v['centre_true'], v['centre'], 'o', ms=4, color='tab:green'); lim = [min(v['centre_true']) - 2, max(v['centre_true']) + 2]; a.plot(lim, lim, 'k-', lw=.8); a.set_xlabel('centre of the pattern downwind of the track, spray model (m)'); a.set_ylabel('surrogate (m)'); a.set_title(f"centre: close on {100 * v['centre_close']:.0f} %", fontsize=10); a.grid(alpha=.3)
    a = ax[2]; a.plot([r['ahead']['w80'] for r in wb], [r['behind']['w80'] for r in wb], 'o', color='tab:purple', label='W80'); a.plot([r['ahead']['centre'] for r in wb], [r['behind']['centre'] for r in wb], 's', color='tab:orange', label='centre'); lim = [0, max(max(r['ahead']['w80'], r['ahead']['centre']) for r in wb) * 1.05]; a.plot(lim, lim, 'k-', lw=.8)
    a.set_xlabel('wind from ahead (m)'); a.set_ylabel('wind from behind, same crossing angle (m)'); a.set_title(f'the spray model with the wind from behind: {sum(same)} of 20 pairs the same', fontsize=10); a.legend(fontsize=8); a.grid(alpha=.3)
    a = ax[3]; col = dict(base='k', boom_65='tab:blue', boom_85='tab:cyan', height_4='tab:green', fine='tab:red', cross_1='tab:orange')
    for s_ in col: a.plot([r['w80_long'] for r in c26 if r['setup'] == s_], [r['w80_surrogate'] for r in c26 if r['setup'] == s_], 'o', color=col[s_], label=s_.replace('_', ' '), ms=5)
    lim = [8, 30]; a.plot(lim, lim, 'k-', lw=.8); a.plot(lim, [1.1 * x for x in lim], 'k--', lw=.6); a.plot(lim, [0.9 * x for x in lim], 'k--', lw=.6); a.set_xlabel('W80, long runs of chapter 26 (m)'); a.set_ylabel('W80, surrogate (m)'); a.set_title(f'five aircraft, six setups: {sum(ok26)} of {len(c26)} within 10 %', fontsize=10); a.legend(fontsize=8); a.grid(alpha=.3)
    fig.suptitle('Chapter 35: a fast copy of the spray model for booms of hydraulic nozzles, any wind direction', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap35_surrogate.png', dpi=100)
