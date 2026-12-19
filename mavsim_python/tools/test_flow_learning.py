"""
test_flow_learning
    - chapter 32: learning one aircraft's flow behaviour from its first few
      spray runs. Plan: water_release/chap32_plan.json. Writes
      chap32_results.json and chap32_flow_learning.png.

    usage: python tools/test_flow_learning.py
"""
import os, sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.fspath(ROOT))
from water_release import flight_log as FL, flow_model as FM, flow_learning as LE

WR = ROOT / 'water_release'; A = WR / 'agri' / 'chap28'
PLAN = json.load(open(WR / 'chap32_plan.json')); B = json.load(open(WR / 'chap28b_results.json'))
load = lambda rec: FL.read(A / f'flow_inputs_{rec}.csv', A / f'flow_responses_{rec}.csv')
LOGS = {'2024': load('WPR24FA201_AT502B'), '2018': load('CEN18FA339_AT502B')}
PRIOR = {'2024': B['refit_on_2018']['parameters'], '2018': B['plan']['frozen_parameters']}       # the learner's starting model comes from the OTHER aircraft
METHODS = ('M0_prior', 'M1_gain', 'M2_refit', 'M3_table', 'M4_learned_alone', 'M5_hybrid', 'M5_shutoff_only', 'M5_startup_only')


def run(log, prior, k):
    ws = LE.usable(log); cal, ev = ws[:k], ws[k:]; preds, params = LE.build(log, cal, prior)
    return {m: LE.score(log, ev, preds[m]) for m in METHODS}, params, len(ev)


def difference(sa, sb, seed=0):
    """RMS of a minus RMS of b over resampled evaluation windows: 90 % interval, in points"""
    rng = np.random.default_rng(seed); qa, qb, n = np.array(sa['sq']), np.array(sb['sq']), np.array(sa['n']); i = rng.integers(0, len(n), (2000, len(n)))
    d = 100 * (np.sqrt(qa[i].sum(1) / n[i].sum(1)) - np.sqrt(qb[i].sum(1) / n[i].sum(1))) / sa['steady_flow']
    return [float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95))]


if __name__ == '__main__':
    out = dict(plan=PLAN)
    for learner in ('2024', '2018'):
        res = {}
        for k in (1, 2, 3):
            sc, params, n_ev = run(LOGS[learner], PRIOR[learner], k); res[str(k)] = dict(scores={m: {a: b for a, b in s.items() if a not in ('sq', 'n')} for m, s in sc.items()}, params=params, n_eval_windows=n_ev,
                                                                                   hybrid_minus_refit_90=difference(sc['M5_hybrid'], sc['M2_refit']), hybrid_minus_table_90=difference(sc['M5_hybrid'], sc['M3_table']))
        out[f'learner_{learner}'] = res
    thin = LE.thin(LOGS['2024']); sc, _, n_ev = run(thin, PRIOR['2024'], 3)
    out['learner_2024_thinned'] = dict(scores={m: {a: b for a, b in s.items() if a not in ('sq', 'n')} for m, s in sc.items()}, n_eval_windows=n_ev, rows_kept=int(len(thin['t'])), rows_all=int(len(LOGS['2024']['t'])),
                                       hybrid_minus_refit_90=difference(sc['M5_hybrid'], sc['M2_refit']))
    r3 = out['learner_2024']['3']['scores']; r1 = out['learner_2024']['1']['scores']; th = out['learner_2024_thinned']['scores']; g = lambda d, m: d[m]['rms_pct']
    best = min(METHODS, key=lambda m: g(r3, m))
    out['best_method_k3'] = best
    out['pass'] = dict(F1_learning_helps=bool(all(g(r3, m) < g(r3, 'M0_prior') for m in METHODS[1:6])), F2_hybrid_beats_refit=bool(g(r3, 'M5_hybrid') < g(r3, 'M2_refit') and out['learner_2024']['3']['hybrid_minus_refit_90'][1] < 0),
                       F3_hybrid_no_worse_than_a_table=bool(g(r3, 'M5_hybrid') <= g(r3, 'M3_table')), F4_volume_kept=bool(abs(r3[best]['volume_total_pct']) <= 1.0 and r3[best]['volume_window_mean_abs_pct'] <= 2.0),
                       F5_one_run_is_nearly_enough=bool(g(r1, 'M5_hybrid') <= 1.5 * g(r3, 'M5_hybrid')), F6_coarser_recording=bool(g(th, 'M5_hybrid') < g(th, 'M2_refit') and g(th, 'M5_hybrid') <= 1.5 * g(r3, 'M5_hybrid')))
    json.dump(out, open(WR / 'chap32_results.json', 'w'), indent=1)
    for learner in ('2024', '2018'):
        print(f'\nlearner {learner}: RMS % (start-up / shut-off) volume total % / per window %')
        for m in METHODS:
            print('  %-18s' % m, '   '.join('k=%s %5.2f (%4.1f/%4.1f) %+5.2f/%4.2f' % (k, *(out[f'learner_{learner}'][k]['scores'][m][q] for q in ('rms_pct', 'rms_startup_pct', 'rms_shutoff_pct', 'volume_total_pct', 'volume_window_mean_abs_pct'))) for k in ('1', '2', '3')))
        print('   hybrid - refit (90 %):', {k: np.round(out[f'learner_{learner}'][k]['hybrid_minus_refit_90'], 2).tolist() for k in ('1', '2', '3')}, ' hybrid - table:', np.round(out[f'learner_{learner}']['3']['hybrid_minus_table_90'], 2).tolist(), ' eval windows', out[f'learner_{learner}']['3']['n_eval_windows'])
    print('\n2024 thinned, k=3:', {m: round(th[m]['rms_pct'], 2) for m in METHODS}, 'hybrid - refit', np.round(out['learner_2024_thinned']['hybrid_minus_refit_90'], 2).tolist(), 'rows', out['learner_2024_thinned']['rows_kept'], '/', out['learner_2024_thinned']['rows_all'])
    print('best at k=3:', best); print('pass', out['pass'])

    LAB = dict(M0_prior='other aircraft\'s model', M1_gain='gain refitted', M2_refit='physical refit', M3_table='table', M4_learned_alone='learned alone', M5_hybrid='hybrid', M5_shutoff_only='hybrid, shut-off only', M5_startup_only='hybrid, start-up only')
    fig, ax = plt.subplots(1, 3, figsize=(20, 5.5))
    for a_, learner, ttl in ((ax[0], '2024', 'the test: 2018 model learning the 2024 aircraft'), (ax[1], '2018', 'already seen: 2024 model learning the 2018 aircraft')):
        x = np.arange(len(METHODS))
        for j, k in enumerate(('1', '2', '3')):
            a_.bar(x + 0.27 * (j - 1), [out[f'learner_{learner}'][k]['scores'][m]['rms_pct'] for m in METHODS], 0.27, label=f'{k} calibration run' + ('s' if k != '1' else ''), color=['#9ecae1', '#4292c6', '#084594'][j])
        a_.set_xticks(x); a_.set_xticklabels([LAB[m] for m in METHODS], rotation=28, ha='right', fontsize=8); a_.set_ylabel('RMS error, % of steady flow'); a_.set_title(ttl, fontsize=10); a_.legend(fontsize=8); a_.grid(alpha=.3, axis='y')
    a_ = ax[2]; x = np.arange(len(METHODS)); a_.bar(x - 0.2, [r3[m]['rms_startup_pct'] for m in METHODS], 0.4, label='start-up', color='tab:orange'); a_.bar(x + 0.2, [r3[m]['rms_shutoff_pct'] for m in METHODS], 0.4, label='shut-off', color='tab:green')
    a_.set_xticks(x); a_.set_xticklabels([LAB[m] for m in METHODS], rotation=28, ha='right', fontsize=8); a_.set_title('2024 aircraft, three calibration runs: where the error is', fontsize=10); a_.legend(fontsize=8); a_.grid(alpha=.3, axis='y')
    fig.suptitle('Chapter 32: learning an aircraft\'s boom flow from its first spray runs', fontsize=12); fig.tight_layout(); fig.savefig(WR / 'chap32_flow_learning.png', dpi=105)
