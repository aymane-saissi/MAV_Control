# Automatic report: Air Tractor 502B (2024), one recorded job

Written by `water_release/job_report_h.py` (chapter 35) from the flight log and the sheet of conditions below, with the fast copy of the spray model for booms of hydraulic nozzles. Nothing here was measured on the ground.

## Conditions used

| input | from | to | status |
|---|---|---|---|
| wing_span_m | 15.9 | 15.9 | recorded |
| mass_kg | 1400 | 7500 | assumed |
| speed_over_the_ground_m_s | 57.21 | 66.72 | recorded |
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

- Nothing: every range is inside the family, and every run, whatever its heading, gets the pattern for its own angle to the wind.
- Runs 64, 65 are flown across the other lanes. They are assessed like the rest.

## Where the product went

Released, from the recorder: 5198 L. Across the draws (5 %, median, 95 %):

| | L | | |
|---|---|---|---|
| landed on the treated area | 4192 | 4393 | 4777 |
| landed within 250 m outside it | 351 | 568 | 806 |
| landed further than 250 m from the track | -0 | 0 | 0 |
| not landed within 600 m | 27 | 127 | 513 |

## Discrepancies

### Log

- 10810 rows, 4591 spraying; 103 repeated times; 0 gaps of more than 2 s while spraying; 0 spraying rows outside the fast model's speed range (45 to 75 m/s).

### Flow (from the recorder alone)

46 later windows checked against a table learned from the first three, 2 listed.

| window | starts at (s) | what |
|---|---|---|
| 18 | 1001 | shut-off -28 % of steady flow |
| 30 | 2745 | volume -9.7 %; 2 s of steady spraying at 30 % of expected |

### Ground (model output, not measurement)

Treated area 93.4 ha. Pattern width (W80) across the draws: 12 to 35 m; usual lane spacing 20 m.

- Below 70 % of the dose asked for: 18.8 % of the area (90 % range 9.4 to 32.4 %).
- Above 130 %: 2.5 % (90 % range 0.6 to 17.7 %).
- Under-dosed whatever the unrecorded conditions (probability at least 0.95): 0.53 ha in 28 stretches. Over-dosed likewise: 0.00 ha in 0 stretches.
- Between the lanes of runs 1 and 61: 60 m, where the usual spacing is 20 m. Not flown, or not part of the field.

The flow failure on run 42 is in the recorder (window 30 above). Its footprint on the ground is model output: in 40 of 40 draws the 240 m around the fault hold more under-dosed ground than the 240 m before it, by 2938 m2 (1319 to 4504).

Largest stretches under-dosed:

| run | from (m along it) | to (m) | area (m2) |
|---|---|---|---|
| 39 | 0 | 18 | 333 |
| 21 | 0 | 18 | 288 |
| 43 | 0 | 15 | 270 |
| 30 | 0 | 15 | 225 |
| 5 | 0 | 15 | 180 |
| 24 | 0 | 21 | 180 |
| 35 | 0 | 12 | 171 |
| 45 | 0 | 15 | 171 |

## What this report cannot say

- Whether the spray model is right. With hydraulic nozzles it was compared with field data in chapters 24f to 26, with mixed results; the fast model copies it, faults included.
- Which nozzles were fitted. The drop size, pressure and boom length are ranges, not facts about this aircraft.
- Where the spray landed at the start and end of a lane: it is placed where the aircraft was.
- One wind is drawn for the whole job.
