# Automatic report: Air Tractor 502B (2024), one recorded job

Written by `water_release/job_report_r.py` (chapter 34-R) from the flight log and the sheet of conditions below. Nothing here was measured on the ground: the map is the spray model, through its surrogate, laid along the recorded track.

## Conditions used

| input | from | to | status |
|---|---|---|---|
| wing_span_m | 15.9 | 15.9 | recorded |
| mass_kg | 3000 | 5000 | assumed |
| speed_over_the_ground_m_s | 57.21 | 66.72 | recorded |
| release_height_above_cards_m | 3 | 5 | assumed |
| wind_speed_m_s | 0.5 | 5 | assumed |
| angle_between_flight_and_wind_deg | -15 | 15 | assumed |
| median_drop_size_um | 100 | 300 | assumed |
| relative_humidity_pct | 55 | 95 | assumed |
| temperature_C | 5 | 16 | assumed |
| spectrum_spread | 2 | 4.5 | assumed |
| heads | 6 | 14 | assumed |
| outer_head_position | 0.6 | 0.9 | assumed |

**10 of 12 inputs were not recorded** and take the whole range the surrogate supports. Head counts are drawn from the whole numbers it was trained on. A sideways shift of the whole pattern of up to 15 m either way is drawn as well, the size found necessary on field cards.

## Not supported, and kept out of the totals

- Runs 64, 65 are flown across the other lanes, with the wind across the track. Their cells, and cells where they supply more than a tenth of the deposit, are **not assessed**: 2.1 ha. 2 stretches there would have been listed as under-dosed and 0 as over-dosed; they are not counted.
- Return lanes are flown with the wind from behind, which the surrogate was never trained on. The spray model itself gives the same pattern either way (chapter 34-R, check R3), so they are assessed.

## Where the liquid went

Released, from the recorder: 5198 L. Across the draws (5 %, median, 95 %):

| | L | | |
|---|---|---|---|
| product landed on the assessed area | 4174 | 4423 | 4555 |
| on the not-assessed area | 98 | 116 | 125 |
| landed outside the treated area | 446 | 555 | 710 |
| not landed (still airborne where the model stops) | 0 | 69 | 287 |

Of the liquid that lands, 164 to 1647 L of water evaporates on the way down; the product it carried still lands and is counted above.

## Discrepancies

### Log

- 10810 rows, 4591 spraying; 103 repeated times; 0 gaps of more than 2 s while spraying; 0 spraying rows outside the surrogate's speed range.

### Flow (from the recorder alone; no model of the spray is involved)

46 later windows checked against a table learned from the first three, 2 listed.

| window | starts at (s) | what |
|---|---|---|
| 18 | 1001 | shut-off -28 % of steady flow |
| 30 | 2745 | volume -9.7 %; 2 s of steady spraying at 30 % of expected |

### Ground (assessed area only; model output, not measurement)

Assessed area 91.3 ha. Pattern width (W80) across the draws: 18 to 34 m.

- Below 70 % of the dose asked for: 22.2 % of the area (90 % range 16.5 to 30.6 %).
- Above 130 %: 5.7 % (90 % range 2.0 to 13.8 %).
- Under-dosed whatever the unrecorded conditions (probability at least 0.95): 0.52 ha in 24 stretches. Over-dosed likewise: 0.00 ha in 0 stretches.
- Between the lanes of runs 1 and 61: 60 m, where the usual spacing is 20 m. Not flown, or not part of the field.

The flow failure on run 42 is in the recorder (window 30 above). Its footprint on the ground is model output. Without the sideways shift a stretch of 126 to 171 m is listed there, depending on which head counts are drawn. With the shift no single cell is certain, so nothing is listed; but in 40 of 40 draws the 240 m around the fault hold more under-dosed ground than the 240 m before it, by 2232 m2 (1399 to 3454).

Largest stretches under-dosed:

| run | from (m along it) | to (m) | area (m2) |
|---|---|---|---|
| 39 | 0 | 18 | 324 |
| 21 | 0 | 18 | 306 |
| 30 | 0 | 15 | 243 |
| 5 | 0 | 15 | 198 |
| 45 | 0 | 15 | 198 |
| 35 | 0 | 12 | 189 |
| 38 | 0 | 15 | 189 |
| 19 | 0 | 9 | 162 |
| 24 | 0 | 21 | 162 |
| 43 | 0 | 9 | 162 |

## What this report cannot say

- Whether the spray model is right. On field cards its widths were within 30 % on five to seven passes of eight, and its sideways shift was too small (28c-R); the shift drawn here is an allowance for that, not a repair.
- Anything about hydraulic nozzles, a crossing wind of more than 15 degrees, or temperatures outside 5 to 16 C.
- Where the spray landed at the start and end of a lane: it is placed where the aircraft was.
- The spray model builds the wake from ground speed, ignoring that the airspeed differs by the wind along the track.
