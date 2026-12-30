"""The verdicts of chapters 24f to 28b as they stand, frozen (chapter 28c).

A verdict here changes only through a plan committed beforehand and a report.
If a result file is rewritten and a verdict moves, in either direction, these
tests fail: a failed mark may not quietly become a pass, nor a pass a failure.
Run with  python -m pytest tests/test_standing_marks.py  from mavsim_python."""
import json, os, sys
from pathlib import Path
W = Path(__file__).resolve().parents[1] / 'water_release'
J = lambda *p: json.load(open(W.joinpath(*p)))


def test_24f_wake_model_four_of_seven():
    p = J('chap27b', 'chap24f_results.json')['variants']['decay']['pass']
    assert p == dict(fritz_downwind=True, fritz_tower=True, sdtf_fine=True, sdtf_height=False, sdtf_level=True, thrush_r=False, thrush_20=False)


def test_24g_stoneville():
    d = J('chap27b', 'chap24g_results.json')
    assert d['trial_2009']['pass_mark']['four_of_five'] is False          # deposit markers beyond the field edge: 3 of 5
    assert d['trial_2008']['pass_mark'] is True                           # card diameters: 8 of 9


def test_24h_against_agdisp_two_of_four():
    d = J('chap27b', 'chap24h_results.json')
    assert d['at802']['pass_marks'] == dict(downwind_level=False, boom_effect=False)
    assert d['fritz']['pass_marks'] == dict(downwind_level=True, reduction=True)
    for case in ('reference', 'DRT'):                                     # the accounting of 27b: no negative share
        assert d['fritz']['model'][case]['airborne'] > 0


def test_25_mixed_boom_four_of_four():
    d = J('chap27b', 'chap25_results.json')
    assert all(d[k]['passed'] for k in ('A_flow_shares', 'B_composite', 'C_field', 'D_shape'))


def test_26_swath_three_of_three_and_no_crosswind_artefact():
    d = J('chap27b', 'chap26_results.json')
    assert all(d[k]['passed'] for k in ('A_algorithm', 'B_survey', 'C_boom'))
    for c in d['what_if_at802a']['crosswind'].values():                   # back and forth equals racetrack in a steady crosswind
        assert abs(c['back_and_forth'] - c['racetrack']) <= 1.5


def test_27_variable_rate_two_of_five():
    d = J('chap27c', 'chap27_results.json')
    got = {k: d[k]['passed'] for k in ('A_flow_response', 'B_rate_timing', 'C1_onset_without_calibration', 'C2_onset_after_one_calibration', 'D_zones_2008')}
    assert got == dict(A_flow_response=False, B_rate_timing=False, C1_onset_without_calibration=False, C2_onset_after_one_calibration=True, D_zones_2008=True)


def test_28b_flow_three_of_four():
    assert J('chap28b_results.json')['pass'] == dict(P1_beats_baselines=True, P2_transfers=False, P3_volume=True, P4_steady=True)


def test_28a_replay_checks():
    p = J('chap28a_replay_checks.json')['pass']
    assert p['R1_reconstruction'] == dict(at802=False, at402b=True, at502b=True) and p['R2_lane_spacing_at802'] is True


def test_28c_rotary_atomizers_four_of_five():
    assert J('chap28c_results.json')['pass'] == dict(S1_width=False, S2_two_aircraft=True, S3_displacement=True, S4_shape=True, S5_uniformity=True)


def test_28cR_cases_as_reported_and_28c_verdict_untouched():
    c = J('chap28cR_results.json')['cases']
    for seed in ('1', '2'):                                               # the stain rule repaired, nothing else changed
        assert c[f'rr28c|7.5|10|{seed}']['cov_usda']['met'] == dict(S1_width=True, S2_two_aircraft=True, S3_displacement=False, S4_shape=True, S5_uniformity=True)
        assert c[f'rr28c|7.5|10|{seed}']['cov_legacy']['S1_width_full_profile'] == 0
    assert c['primary|7.5|10|1']['cov_usda']['met'] == dict(S1_width=False, S2_two_aircraft=False, S3_displacement=False, S4_shape=True, S5_uniformity=True)
    assert J('chap28c_results.json')['pass']['S1_width'] is False          # the pre-registered verdict stands


def test_24g_card_check_with_landed_liquid_still_met():
    d = J('chap28cR', 'chap24g_results.json')
    assert d['trial_2008']['pass_mark'] is True and d['trial_2008']['within_one_sd'] == 8 and d['trial_2009']['pass_mark']['four_of_five'] is False


def test_29_surrogate_eight_of_eight():
    assert all(J('chap29_results.json')['pass'].values()) and len(J('chap29_results.json')['pass']) == 8


def test_30_estimation_two_of_four():
    assert J('chap30_results.json')['pass'] == dict(B1_method_recovers_known_inputs=False, B2_predicts_a_pass_it_did_not_use=False, B3_better_than_an_assumed_spectrum=True, B4_cards_fit_the_estimate=True)


def test_31_measurements_none_of_three():
    d = J('chap31_results.json'); assert d['pass'] == dict(V1_holds_on_the_spray_model=False, V2_the_winner_is_clear=False, V3_no_nonsense=False)
    for k in ('simulated', 'physics'):                                    # the one result that holds on both versions
        assert d[k]['T1_drop_size']['best_single'] == 'drop_size'
    assert d['simulated']['T1_drop_size']['options']['drop_size']['reduction_90'][0] > 0
    assert d['simulated']['T2_width_elsewhere']['options']['weight_and_drop_size']['reduction_90'][0] > 0


def test_32_flow_learning_three_of_six():
    assert J('chap32_results.json')['pass'] == dict(F1_learning_helps=False, F2_hybrid_beats_refit=False, F3_hybrid_no_worse_than_a_table=True, F4_volume_kept=False, F5_one_run_is_nearly_enough=True, F6_coarser_recording=True)


def test_33_wider_surrogate_seven_of_seven():
    r = J('chap33_results.json')
    assert all(r['pass'].values()) and len(r['pass']) == 7 and r['flags'] == dict(outside_flagged=40, test_flagged=0)


def test_30R_repaired_estimation_five_of_six_and_chapter_30_untouched():
    r = J('chap30R_results.json')['pass']
    assert sum(r.values()) == 5 and len(r) == 6 and r['R5_better_than_an_assumed_spectrum'] is False
    assert J('chap30_results.json')['pass'] == dict(B1_method_recovers_known_inputs=False, B2_predicts_a_pass_it_did_not_use=False, B3_better_than_an_assumed_spectrum=True, B4_cards_fit_the_estimate=True)


def test_31R_measurements_three_of_four_and_chapter_31_untouched():
    r = J('chap31R_results.json')
    assert r['pass'] == dict(W1_same_answer_in_both_worlds=False, W2_a_clear_winner_on_the_spray_model=True, W3_weight_and_drop_size_together=True, W4_no_nonsense=True)
    for t in ('T1_drop_size', 'T2_width_elsewhere'):
        assert r['checks']['W1'][t]['best_surrogate_world'] == r['checks']['W1'][t]['best_spray_model_world'] == 'drop_size'
    assert J('chap31_results.json')['pass'] == dict(V1_holds_on_the_spray_model=False, V2_the_winner_is_clear=False, V3_no_nonsense=False)


def test_32R_flow_learning_three_of_five_and_chapter_32_untouched():
    r = J('chap32R_results.json')
    assert r['pass'] == dict(G1_three_runs_are_enough=True, G2_volume_can_be_kept=False, G3_not_an_accident_of_the_first_three_runs=True, G4_no_method_beats_the_physical_refit=False, G5_coarser_still=True)
    assert r['A_consistent_windows']['n_eval_windows'] == 45 and r['C_which_runs']['n_eval_windows'] == 25
    assert J('chap32_results.json')['pass'] == dict(F1_learning_helps=False, F2_hybrid_beats_refit=False, F3_hybrid_no_worse_than_a_table=True, F4_volume_kept=False, F5_one_run_is_nearly_enough=True, F6_coarser_recording=True)


def test_34_job_report_six_of_six():
    r = J('chap34_results.json')
    assert all(r['pass'].values()) and len(r['pass']) == 6 and r['checks']['H6_unsupported'] == ['T510G_1']
    assert sum(v[2] == 'assumed' for v in r['at502b']['sheet'].values()) == 10


def test_34R_job_report_six_of_six_and_chapter_34_untouched():
    r = J('chap34R_results.json')
    assert all(r['pass'].values()) and len(r['pass']) == 6 and r['checks']['R3_same'] == 20 and r['checks']['R1_listed_on_not_assessed'] == 0
    assert not r['at502b']['over_stretches'] and [f['window'] for f in r['at502b']['flow_listed']] == [18, 30]
    assert all(J('chap34_results.json')['pass'].values())


def test_35_boom_family_five_of_six():
    r = J('chap35_results.json')
    assert r['pass'] == dict(P1_copies_the_spray_model=True, P2_how_much_lands=True, P3_says_when_asked_too_much=True, P4_wind_from_behind=True, P5_agrees_with_the_long_runs_of_chapter_26=False, P6_the_recorded_job_is_inside_the_family=True)
    assert r['checks']['P5_within'] == 30 and r['checks']['P5_flagged'] == 10 and r['job']['at502b']['cut'] == [] and [c['input'] for c in r['job']['at802']['cut']] == ['speed_over_the_ground_m_s']


def test_36_sideways_error_two_of_five():
    r = J('chap36_results.json')
    assert r['pass'] == dict(L1_one_cause_predicts_a_pass_from_the_others=True, L2_wind_and_track_offset_can_be_told_apart=False, L3_the_wind_explanation_is_within_the_record=False,
                             F1_a_common_shift_moves_the_map_but_not_the_amounts=False, F2_recording_wind_and_nozzles_doubles_what_is_settled=True)
    assert r['part_A']['checks']['angle_needed_deg']['M-18B'] == 90.0 and r['part_A']['checks']['best'] == 'W'


def test_36R_field_map_four_of_five_and_chapter_36_untouched():
    r = J('chap36R_results.json')
    assert r['pass'] == dict(S1_converged=False, S2_recording_wind_and_nozzles_doubles_what_is_settled=True, S3_run_42_on_the_same_ground=True, S4_unsupported_speeds_set_aside=True, S5_boundary=True)
    assert r['run_42']['share_of_draws_with_more_under_dosed'] == 1.0 and r['ladder_mean_of_three_winds']['nothing'] < 0.05 < 0.35 < r['ladder_mean_of_three_winds']['everything']
    assert sum(J('chap36_results.json')['pass'].values()) == 2



def test_37_flow_check_per_run_five_of_six_and_chapter_34_untouched():
    r = J('chap37_results.json')
    assert r['pass'] == dict(K1_the_right_run=True, K2_total_loss=True, K3_missing_readings=True, K4_nothing_lost=False, K5_the_recorded_loss=True, K6_the_pilot=True)
    assert r['checks']['K4_ordinary_runs_listed'] > 0.4 and min(r['checks']['K4_found'].values()) >= 0.9 and r['checks']['K5_no_flow_runs'] == [43, 44, 45]
    rep = r['repaired_after_the_result']; assert [e['run'] for e in rep['listed']] == [42, 43, 44, 45] and rep['ordinary_runs_listed'] < 0.02 and min(rep['found'].values()) >= 0.9
    assert all(r['site']['parts'].values()) and r['site']['upload_5_MB']['moved_to_disk'] == 0
    assert [f['window'] for f in J('chap34R_results.json')['at502b']['flow_listed']] == [18, 30]                # the earlier listing stays as it was recorded


def test_38_benchmark_two_of_seven():
    r = J('chap38_results.json')
    assert r['pass'] == dict(B1_false_alarms_on_unseen_jobs=False, B2_clear_faults_recorded_job=False, B3_clear_faults_made_up_jobs=False, B4_the_right_run_only=True, B5_the_right_kind=False, B6_not_over_sensitive=True, B7_a_fault_in_a_learning_run=False)
    c = r['checks']; assert c['B4_another_run_listed'] == 0.0 and c['B1_listed_by_interval']['1.0'] > 0.15 and c['B2_clear_found_by_family']['swings_pct_with_a_2s_period'] < 0.05
    assert min(v for f, v in c['B2_clear_found_by_family'].items() if not f.startswith('swings')) > 0.9 and c['B7_by_fault']['low_throughout_pct=10']['listed'] == 0.0 and len(r['deviations']) == 1
    assert sum(J('chap37_results.json')['pass'].values()) == 5


def test_38R_repaired_flow_check_eight_of_nine_and_chapter_38_untouched():
    r = J('chap38R_results.json'); want = dict.fromkeys(r['pass'], True); want['R3_clear_faults_made_up_jobs'] = False; assert r['pass'] == want and len(want) == 9
    c = r['checks']; assert c['R1_listed_by_interval']['1.0'] < 0.05 and c['R2_clear_found_by_family']['swings_pct_with_a_2s_period'] == 1.0 and c['R3_clear_found_by_family_and_interval']['1.0']['swings_pct_with_a_2s_period'] == 0.0
    assert min(v for dt, d in c['R3_clear_found_by_family_and_interval'].items() if dt != '1.0' for v in d.values()) >= 0.9 and [e['run'] for e in r['recorded_as_it_is']['at502b_2024']] == [42, 43, 44, 45]
    assert sum(J('chap38_results.json')['pass'].values()) == 2


def test_40_pilot_ready_five_of_five_and_the_pilot_itself_not_run():
    r = J('chap40_results.json'); assert all(r['pass'].values()) and len(r['pass']) == 5 and len(r['C1_layouts']) == 12 and len(r['C2_refusals']) == 8
    assert r['the_pilot']['records_received'] == 0 and all(r['the_pilot'][k] is None for k in ('P1_time', 'P2_real', 'P3_actionable', 'P4_not_real', 'P5_judged'))
    assert r['C5_promises']['requests_made_by_verdicts_and_the_record'] == 0 and not r['C3_record']['numbers_near_a_latitude_or_longitude']


def test_41_flow_only_review_five_of_six():
    r = J('chap41_results.json'); want = dict.fromkeys(r['pass'], True); want['F6_nothing_else_changed'] = False; assert r['pass'] == want and len(want) == 6
    assert all(r['F6']['sample_at_its_own_speed_same_as_before'].values()) and r['F3']['model_output_in_the_result'] == [] and r['F2']['listed'] == [[9, 'flow fault']] and 'afterwards_no_mark' in r


def test_41R_review_failures_eight_of_eight():
    r = J('chap41R_results.json'); assert all(r['pass'].values()) and len(r['pass']) == 8 and r['Q8']['check_listings_same'] == r['Q8']['check_listings_compared'] == 130
    assert r['Q7']['requests_made_by_verdicts_and_the_record'] == 0 and r['Q6']['one_timing_in_30']['P1'] is None and 'amended_before_any_record' in J('chap40_plan.json')


def test_42_recorder_benchmark_four_of_seven():
    r = J('chap42_results.json'); assert r['pass'] == dict(W1_the_swing_at_one_reading_a_second=True, W2_a_short_stop_sampled=False, W3_a_short_stop_averaged=True, W4_never_more_than_is_there=True, W5_little_lost_at_fast_recorders=False, W6_false_alarms=True, W7_jitter_and_lost_rows=False)
    P = r['swing_by_phase_at_1s']; assert P['sampled']['0.000']['found'] < 0.05 < 0.9 < P['sampled']['1.571']['found'] and P['averaged']['1.571']['found'] < 0.05 < 0.9 < P['averaged']['0.000']['found']
    more = r['added_afterwards_no_mark']['short_stop_sampled_with_more_trials']; assert all(abs(v['in_the_record'] - v['law']) < 0.02 and v['trials'] >= 2900 for v in more.values())


def test_39_two_new_detectors_one_of_seven():
    r = J('chap39_results.json'); want = dict.fromkeys(r['pass'], False); want['D4_the_recorded_jobs'] = True; assert r['pass'] == want and len(want) == 7
    a = r['checks']['D1_found_of_those_in_the_record_at_1s']; assert a['rules'] < a['learned'] < a['present'] and r['checks']['D2_false_alarms']['learned']['1|sampled'] > 0.1 > r['checks']['D2_false_alarms']['present']['1|sampled']
    assert set(r['added_afterwards_no_mark']['why']['1|sampled']['rules_false_alarms_by_first_measure']) <= {'start', 'end'}


def test_43_the_plume_is_the_models_own_seven_of_seven():
    r = J('chap43_results.json'); assert all(r['pass'].values()) and len(r['pass']) == 7
    assert r['V1']['difference'] < 1e-12 and r['V2']['furthest_apart_m'] < 0.1 and r['V2']['drops_compared'] >= 200 and 0.2 <= r['V5']['ratio'] <= 0.4 and r['V5']['run_with_no_flow']['drops'] == 0
    assert r['V6']['wind_from_the_west']['drift_east_m'] > 0 and r['V7']['numbers_of_the_review_unchanged']


def test_44_real_cities_seven_of_seven_fifteen_tours_clean():
    r = J('chap44_results.json'); assert all(r['pass'].values()) and len(r['pass']) == 7 and r['C5']['flown_clean'] == r['C5']['tours'] == 15 and r['C5']['least_clearance_m'] >= 5
    assert all(r['C2'][k]['planner_lower_than_footprint'] == 0 for k in ('paris_la_defense', 'london_city', 'tokyo_shinjuku')) and 'not met' in r['C7']['first_run']


def test_45_farm_world_three_of_five():
    r = J('chap45_results.json'); assert r['pass'] == dict(D1_nothing_fetched=True, D2_the_map_is_seen=False, D3_the_spray_is_still_the_models=True, D4_not_slower_than_it_can_bear=False, D5_says_what_it_is=True)
    assert min(r['D2']['share_of_the_3d_view_that_changes_when_the_map_is_switched_off'].values()) > 0.02 and not r['D1']['to_other_addresses'] and 'added_afterwards_no_mark' in r


def test_46_world_of_real_things_seven_of_seven():
    r = J('chap46_results.json'); assert all(r['pass'].values()) and len(r['pass']) == 7 and r['R2']['worst_difference_of_255'] <= 6 and not r['R1']['to_other_addresses'] and not r['R1']['not_cc0']
    assert r['R6']['world_a_slow_machine_gets'] == 'drawn' and r['R6']['frames_a_second']['the_full_picture_reported_not_marked'] < 10      # met by not showing the scanned world there: kept on record
