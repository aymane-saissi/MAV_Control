"""
test_flow_learning_r
    - chapter 32-R: chapter 32 on consistent evaluation windows, with a
      volume-matched version of every method, other choices of calibration
      runs and coarser recording. Plan: water_release/chap32R_plan.json.
      Writes chap32R_results.json and chap32R_flow_learning.png.

    usage: python tools/test_flow_learning_r.py
"""
import os, sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT))
from water_release import flight_log as FL, flow_model as FM, flow_learning as LE, flow_learning_r as LR

WR = ROOT / 'water_release'; A = WR / 'agri' / 'chap28'
PLAN = json.load(open(WR / 'chap32R_plan.json')); B = json.load(open(WR / 'chap28b_results.json'))
load = lambda rec: FL.read(A / f'flow_inputs_{rec}.csv', A / f'flow_responses_{rec}.csv')
LOGS = {'2024': load('WPR24FA201_AT502B'), '2018': load('CEN18FA339_AT502B')}
PRIOR = {'2024': B['refit_on_2018']['parameters'], '2018': B['plan']['frozen_parameters']}
M = LR.METHODS; g = lambda sc, m: sc[m]['rms_pct']


def fit_and_score(log, prior, cal, ev):
    preds, params = LE.build(log, cal, prior)
    return {m: LE.score(log, ev, preds[m]) for m in M}, preds, params


if __name__ == '__main__':
    out = dict(plan=PLAN); log = LOGS['2024']; prior = PRIOR['2024']; ws = LE.usable(log); n = len(ws)

    # A: the same windows for every number of calibration runs
    ev = ws[8:]; A_ = {}
    for k in range(1, 9):
        sc, _, _ = fit_and_score(log, prior, ws[:k], ev); A_[str(k)] = dict(scores={m: LR.strip(sc[m]) for m in M}, hybrid_minus_refit_90=LR.difference(sc['M5_hybrid'], sc['M2_refit']))
        print('A k=%d' % k, {m: round(g(sc, m), 2) for m in M}, flush=True)
    out['A_consistent_windows'] = dict(n_eval_windows=len(ev), by_k=A_)
    w18 = LE.usable(LOGS['2018']); out['A_2018_already_seen'] = dict(n_eval_windows=len(w18[3:]), by_k={str(k): {m: LR.strip(s) for m, s in fit_and_score(LOGS['2018'], PRIOR['2018'], w18[:k], w18[3:])[0].items()} for k in (1, 2, 3)})

    # B: volume
    cal, ev = ws[:3], ws[3:]; sc, preds, _ = fit_and_score(log, prior, cal, ev); B_ = {}
    for m in M:
        vm, c = LR.volume_matched(log, cal, preds[m]); s2 = LE.score(log, ev, vm); ph, per = LR.volume_by_phase(log, ev, preds[m]); ph2, per2 = LR.volume_by_phase(log, ev, vm)
        slope = float(np.polyfit(np.arange(len(per)), per, 1)[0])
        B_[m] = dict(plain=LR.strip(sc[m]), matched=LR.strip(s2), factor=c, excess_volume_by_phase_pct=ph, matched_excess_volume_by_phase_pct=ph2, excess_per_window_pct=per, matched_excess_per_window_pct=per2, slope_pct_per_window=slope,
                     first_half_pct=float(np.mean(per[:len(per) // 2])), second_half_pct=float(np.mean(per[len(per) // 2:])))
        print('B %-18s plain rms %5.2f vol %+5.2f/%4.2f | matched (x%.4f) rms %5.2f vol %+5.2f/%4.2f | phases %s slope %+.3f' % (m, g(sc, m), sc[m]['volume_total_pct'], sc[m]['volume_window_mean_abs_pct'], c, s2['rms_pct'], s2['volume_total_pct'], s2['volume_window_mean_abs_pct'], {a: round(b, 2) for a, b in ph.items()}, slope), flush=True)
    cal_ph = {m: LR.volume_by_phase(log, cal, preds[m])[1] for m in M}
    out['B_volume'] = dict(n_eval_windows=len(ev), methods=B_, excess_on_the_calibration_windows_pct=cal_ph)

    # C: which runs
    ev = ws[n - 25:]; C_ = []
    for i in range(9):
        cal = ws[3 * i:3 * i + 3]; sc, _, _ = fit_and_score(log, prior, cal, ev)
        C_.append(dict(first_window=3 * i + 1, scores={m: LR.strip(sc[m]) for m in M}, hybrid_minus_refit_90=LR.difference(sc['M5_hybrid'], sc['M2_refit'])))
        print('C windows %d-%d' % (3 * i + 1, 3 * i + 3), {m: round(g(sc, m), 2) for m in M}, flush=True)
    out['C_which_runs'] = dict(n_eval_windows=len(ev), triples=C_)

    # D: coarser recording
    D_ = {}
    for step in (1, 2, 3):
        lg = LR.thin(log, step) if step > 1 else log; w2 = LE.usable(lg); sc, _, _ = fit_and_score(lg, prior, w2[:3], w2[3:])
        D_[str(step)] = dict(rows=int(len(lg['t'])), n_windows=len(w2), scores={m: LR.strip(sc[m]) for m in M}); print('D every %d' % step, len(w2), {m: round(g(sc, m), 2) for m in M}, flush=True)
    out['D_coarser_recording'] = D_

    a = [A_[str(k)]['scores']['M2_refit']['rms_pct'] for k in range(1, 9)]; bm = B_['M2_refit']; c2 = np.array([[t['scores'][m]['rms_pct'] for m in M] for t in C_]); im = {m: j for j, m in enumerate(M)}
    wins = {m: int(np.sum(c2[:, im[m]] < c2[:, im['M2_refit']])) for m in ('M3_table', 'M4_learned_alone', 'M5_hybrid')}; means = {m: float(c2[:, im[m]].mean()) for m in M}
    out['checks'] = dict(G1=dict(refit_by_k=a, k3_minus_k8=a[2] - a[7], largest_rise=float(max(np.diff(a)))),
                         G2=dict(total_pct=bm['matched']['volume_total_pct'], per_window_pct=bm['matched']['volume_window_mean_abs_pct'], rms_matched=bm['matched']['rms_pct'], rms_plain=bm['plain']['rms_pct']),
                         G3=dict(refit_by_triple=c2[:, im['M2_refit']].tolist(), worst_minus_best=float(np.ptp(c2[:, im['M2_refit']]))),
                         G4=dict(triples_won_against_refit=wins, mean_by_method=means, refit_minus_best_mean=means['M2_refit'] - min(means[m] for m in LR.FULL)),
                         G5=dict(full=D_['1']['scores']['M2_refit']['rms_pct'], every_second=D_['2']['scores']['M2_refit']['rms_pct'], every_third=D_['3']['scores']['M2_refit']['rms_pct']))
    ck = out['checks']
    out['pass'] = dict(G1_three_runs_are_enough=bool(ck['G1']['k3_minus_k8'] <= 0.5 and ck['G1']['largest_rise'] <= 0.3),
                       G2_volume_can_be_kept=bool(abs(ck['G2']['total_pct']) <= 1.0 and ck['G2']['per_window_pct'] <= 2.0 and ck['G2']['rms_matched'] <= ck['G2']['rms_plain'] + 0.2),
                       G3_not_an_accident_of_the_first_three_runs=bool(ck['G3']['worst_minus_best'] <= 1.5),
                       G4_no_method_beats_the_physical_refit=bool(max(wins.values()) <= 7 and ck['G4']['refit_minus_best_mean'] <= 0.3),
                       G5_coarser_still=bool(ck['G5']['every_third'] <= 1.5 * ck['G5']['full']))
    out['chapter_32'] = dict(json.load(open(WR / 'chap32_results.json'))['pass'])
    json.dump(out, open(WR / 'chap32R_results.json', 'w'), indent=1)
    print(json.dumps(ck, indent=1)); print('pass', out['pass'])

    LAB = dict(M0_prior="other aircraft's model", M1_gain='gain refitted', M2_refit='physical refit', M3_table='table', M4_learned_alone='learned alone', M5_hybrid='hybrid'); COL = dict(M0_prior='0.6', M1_gain='tab:brown', M2_refit='tab:blue', M3_table='tab:green', M4_learned_alone='tab:purple', M5_hybrid='tab:orange')
    fig, ax = plt.subplots(1, 4, figsize=(23, 5.4))
    for m in M: ax[0].plot(range(1, 9), [A_[str(k)]['scores'][m]['rms_pct'] for k in range(1, 9)], 'o-', color=COL[m], label=LAB[m], ms=4)
    ax[0].set_xlabel('calibration runs'); ax[0].set_ylabel('RMS error, % of steady flow'); ax[0].set_title(f'A. the same {out["A_consistent_windows"]["n_eval_windows"]} windows for every number of runs', fontsize=10); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
    x = np.arange(len(M)); ax[1].bar(x - 0.2, [B_[m]['plain']['volume_total_pct'] for m in M], 0.4, label='as fitted', color='tab:red'); ax[1].bar(x + 0.2, [B_[m]['matched']['volume_total_pct'] for m in M], 0.4, label='volume matched on the calibration runs', color='tab:blue')
    ax[1].axhline(1, color='k', lw=.8, ls='--'); ax[1].axhline(-1, color='k', lw=.8, ls='--'); ax[1].set_xticks(x); ax[1].set_xticklabels([LAB[m] for m in M], rotation=25, ha='right', fontsize=8); ax[1].set_ylabel('predicted minus reported volume, %'); ax[1].set_title('B. total volume over 50 later windows (dashed: the 1 % mark)', fontsize=10); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3, axis='y')
    per = B_['M2_refit']['excess_per_window_pct']; xx = np.arange(len(per)) + 4; ax[2].plot(xx, per, 'o', color='tab:blue', ms=4); pf = np.polyfit(xx, per, 1); ax[2].plot(xx, np.polyval(pf, xx), 'k-', lw=1); ax[2].axhline(0, color='k', lw=.6)
    ax[2].set_xlabel('spray window, in flight order'); ax[2].set_ylabel('predicted minus reported volume, %'); ax[2].set_title('B. physical refit: volume error of each window through the flight', fontsize=10); ax[2].grid(alpha=.3)
    for m in LR.FULL: ax[3].plot(range(1, 10), c2[:, im[m]], 'o-', color=COL[m], label=LAB[m], ms=4)
    ax[3].plot(range(1, 10), c2[:, im['M0_prior']], 'o-', color=COL['M0_prior'], label=LAB['M0_prior'], ms=3); ax[3].set_xticks(range(1, 10)); ax[3].set_xticklabels([f'{3 * i + 1}-{3 * i + 3}' for i in range(9)], fontsize=8)
    ax[3].set_xlabel('calibration windows'); ax[3].set_ylabel('RMS error on the same last 25 windows, %'); ax[3].set_title('C. calibrating on other runs than the first three', fontsize=10); ax[3].legend(fontsize=8); ax[3].grid(alpha=.3)
    fig.suptitle("Chapter 32-R: learning an aircraft's boom flow, rerun", fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap32R_flow_learning.png', dpi=105)
