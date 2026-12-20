# Automatic report: Air Tractor 802, one recorded job

Written by `water_release/job_report_h.py` (chapter 35) from the flight log and the sheet of conditions below, with the fast copy of the spray model for booms of hydraulic nozzles. Nothing here was measured on the ground.

## Conditions used

| input | from | to | status |
|---|---|---|---|
| wing_span_m | 18.1 | 18.1 | recorded |
| mass_kg | 1400 | 7500 | assumed |
| speed_over_the_ground_m_s | 66.905 | 75 | recorded |
| release_height_m | 2 | 6 | assumed |
| wind_speed_m_s | 0.5 | 6 | assumed |
| median_drop_size_um | 150 | 500 | assumed |
| spectrum_spread | 2.5 | 5.5 | assumed |
| boom_share_of_span | 0.6 | 0.8 | assumed |
| nozzle_pressure_kPa | 150 | 400 | assumed |
| nozzle_deflection_deg | 0 | 60 | assumed |
| relative_humidity_pct | 30 | 95 | assumed |
| temperature_C | 5 | 35 | assumed |
| wind_blows_towards_deg | 0 | 360 | assumed |

**11 of 13 inputs were not recorded** and take the whole range the fast model supports, the wind every direction. A sideways shift of up to 15 m either way is drawn as well; that size was found on cards under rotary atomizers and is borrowed here.

## Not supported

- speed_over_the_ground_m_s asked for 66.905 to 77.94, the fast model covers 45 to 75; cut to that. **The map does not cover the part cut off.**
- Runs 68, 69, 71, 72, 74, 75, 76 are flown across the other lanes. They are assessed like the rest.

## Where the product went

This log has a spray flag but no flow; amounts are shares of what was released. Across the draws (5 %, median, 95 %):

| | % of what was released | | |
|---|---|---|---|
| landed on the treated area | 76.9 | 90.0 | 96.0 |
| landed within 250 m outside it | 2.5 | 6.3 | 14.1 |
| landed further than 250 m from the track | -0.0 | 0.0 | 0.0 |
| not landed within 600 m | 0.4 | 2.7 | 11.0 |

## Discrepancies

### Log

- 3930 rows, 671 spraying; 122 repeated times; 0 gaps of more than 2 s while spraying; 163 spraying rows outside the fast model's speed range (45 to 75 m/s).

### Ground (model output, not measurement)

Treated area 97.0 ha. Pattern width (W80) across the draws: 13 to 36 m; usual lane spacing 24 m.

- Below 70 % of the dose asked for: 25.0 % of the area (90 % range 9.2 to 36.7 %).
- Above 130 %: 9.5 % (90 % range 0.7 to 32.9 %).
- Under-dosed whatever the unrecorded conditions (probability at least 0.95): 0.00 ha in 0 stretches. Over-dosed likewise: 0.00 ha in 0 stretches.
- Between the lanes of runs 20 and 23: 37 m, where the usual spacing is 24 m. Not flown, or not part of the field.
- Between the lanes of runs 28 and 32: 44 m, where the usual spacing is 24 m. Not flown, or not part of the field.
- Between the lanes of runs 3 and 45: 483 m, where the usual spacing is 24 m. Not flown, or not part of the field.
- Between the lanes of runs 55 and 53: 37 m, where the usual spacing is 24 m. Not flown, or not part of the field.
- Between the lanes of runs 51 and 49: 37 m, where the usual spacing is 24 m. Not flown, or not part of the field.
- Between the lanes of runs 47 and 67: 52 m, where the usual spacing is 24 m. Not flown, or not part of the field.
- Between the lanes of runs 48 and 46: 45 m, where the usual spacing is 24 m. Not flown, or not part of the field.

## What this report cannot say

- Whether the spray model is right. With hydraulic nozzles it was compared with field data in chapters 24f to 26, with mixed results; the fast model copies it, faults included.
- Which nozzles were fitted. The drop size, pressure and boom length are ranges, not facts about this aircraft.
- Where the spray landed at the start and end of a lane: it is placed where the aircraft was.
- One wind is drawn for the whole job.
