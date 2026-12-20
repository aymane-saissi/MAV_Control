# Automatic report: Air Tractor 502B (2024), one recorded job

Written by `water_release/job_report.py` (chapter 34) from the flight log and the sheet of conditions below. Nothing here was measured on the ground: the map is the spray model, through its surrogate, laid along the recorded track.

## Conditions used

| input | from | to | status |
|---|---|---|---|
| wing_span_m | 15.9 | 15.9 | recorded |
| mass_kg | 3000 | 5000 | assumed |
| airspeed_m_s | 57.21 | 66.72 | recorded |
| release_height_above_cards_m | 3 | 5 | assumed |
| wind_speed_m_s | 0.5 | 5 | assumed |
| angle_between_flight_and_wind_deg | -15 | 15 | assumed |
| median_drop_size_um | 100 | 300 | assumed |
| relative_humidity_pct | 55 | 95 | assumed |
| temperature_C | 5 | 16 | assumed |
| spectrum_spread | 2 | 4.5 | assumed |
| heads | 6 | 14 | assumed |
| outer_head_position | 0.6 | 0.9 | assumed |

**10 of 12 inputs were not recorded** and take the whole range the surrogate supports: mass_kg, release_height_above_cards_m, wind_speed_m_s, angle_between_flight_and_wind_deg, median_drop_size_um, relative_humidity_pct, temperature_C, spectrum_spread, heads, outer_head_position. The map below is therefore "whatever the surrogate supports", not a statement about this flight.

## Discrepancies

### Conditions

- No range had to be cut to the surrogate's limits.
- Runs 64, 65 are flown across the other lanes. For them the wind is across the track, which the surrogate does not cover; they are drawn with the same pattern as the rest.

### Log

- 10810 rows, 4591 spraying; 103 repeated times; 0 gaps of more than 2 s while spraying.
- 0 spraying rows at a speed outside 45 to 70 m/s, the surrogate's range.

### Flow

A table learned from the first three spray windows; 46 later windows checked, 2 listed.

| window | starts at (s) | what |
|---|---|---|
| 18 | 1001 | shut-off -28 % of steady flow |
| 30 | 2745 | volume -9.7 %; 2 s of steady spraying at 30 % of expected |

### Ground

Treated area 93.4 ha (within half a lane spacing of a spray track). Pattern width (W80) across the draws: 18 to 34 m.

- Below 70 % of the amount asked for: 19.5 % of the area (90 % range 11.4 to 26.8 %).
- Above 130 %: 6.8 % of the area (90 % range 3.2 to 13.9 %).
- Under-dosed whatever the unrecorded conditions (probability at least 0.95): 1.05 ha in 46 stretches. Over-dosed likewise: 0.18 ha in 17 stretches.

- Between the lanes of runs 1 and 61: 60 m, where the usual spacing is 20 m. A strip was not flown, or is not part of the field; it is outside the treated area above and so is not counted as under-dosed.

Largest stretches under-dosed:

| run | from (m along it) | to (m) | area (m2) |
|---|---|---|---|
| 42 | 513 | 639 | 990 |
| 45 | 0 | 36 | 531 |
| 43 | 0 | 24 | 351 |
| 21 | 0 | 18 | 306 |
| 5 | 0 | 18 | 297 |
| 38 | 0 | 18 | 297 |
| 39 | 0 | 18 | 297 |
| 35 | 0 | 15 | 270 |
| 24 | 0 | 24 | 243 |
| 28 | 0 | 15 | 234 |
| 48 | 0 | 24 | 216 |
| 26 | 0 | 12 | 207 |

Largest stretches over-dosed:

| run | from (m along it) | to (m) | area (m2) |
|---|---|---|---|
| 65 | 15 | 27 | 126 |
| 65 | 132 | 147 | 117 |
| 64 | 54 | 66 | 108 |
| 65 | 78 | 90 | 99 |
| 65 | 96 | 108 | 99 |
| 65 | 114 | 126 | 99 |
| 65 | 153 | 165 | 99 |
| 64 | 36 | 48 | 90 |
| 65 | 174 | 186 | 72 |
| 64 | 96 | 105 | 63 |
| 65 | 57 | 69 | 63 |
| 58 | 27 | 39 | 54 |

## What this report cannot say

- Whether the spray model is right: on eight field passes its widths were within 30 % on five to seven (chapter 28c-R), and its sideways shift was too small.
- Anything about a crossing wind of more than 15 degrees from the flight line, hydraulic nozzles, or temperatures outside 5 to 16 C.
- Where the spray landed at the start and end of a lane: it is placed where the aircraft was.
- The airborne share: all liquid released is placed on the ground.
