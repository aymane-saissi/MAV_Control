# Chapter 34: from a flight log to a deposit map with its uncertainty and a list of discrepancies

The earlier chapters each built one part: a reader for recorder logs (28a),
a flow model learned from an aircraft's first runs (32, 32-R), a fast copy
of the spray model with error bars and a check on its inputs (33), a rule
for what a card shows (28c-R). This chapter joins them into one run:

    flight log + a sheet of conditions
        -> replay
        -> map of what reached the ground, with a range in every cell
        -> written list of discrepancies

It is also the procedure a blind field test (28d) would follow: predictions
at the collectors are written and sealed before the readings are opened.
Plan: `chap34_plan.json`, fixed before the code was run. Code:
`water_release/job_report.py`, `tools/test_job_report.py`.

**Six checks, all met.** They are checks of the software. None is a test of
the spray model against a measurement, and no standing verdict changes.

> **Note added with chapter 37.** The flow listings in this chapter are by "window", a group of nearby spray runs, not by spray run: "window 30" is spray run 42, and windows that were mostly zero flow were dropped before being looked at, so runs 43 to 45 of the AT-502B job (spray switch on, no flow reported) are not listed here. See `chap37_report.md`. The verdicts of this chapter stand as recorded.

## Found in review (corrected in chapter 34-R)

Six faults: over-dosing listed on runs the model does not cover; head
counts drawn as fractions; the return lanes' wind from behind never
tested; all liquid placed on the ground; card ranges too narrow; card
readings in memory before the predictions were sealed. The 126 m quoted
below for run 42 is not a stable number. See `chap34R_report.md`.

## What the pipeline does

- **Sheet of conditions.** Every input the surrogate needs, as a range,
  marked recorded, stated or assumed. An input nobody recorded takes the
  whole range the surrogate was trained on. A range that reaches outside
  that is cut and reported as not supported.
- **Map.** 3 m cells. For each of 40 draws of the sheet (one wind, one drop
  size and so on for the whole job, and one draw of the surrogate's own
  error), every spray row lays its reported flow across the track with the
  surrogate's pattern. Per cell: the median, the 5 % and 95 % points, and
  the probability of less than 70 % or more than 130 % of the amount asked
  for.
- **Flow.** A plain table learned from the first three spray windows; later
  windows are listed if their volume, start-up, shut-off or any 2 s of
  steady spraying depart from it by fixed amounts.
- **List of discrepancies**, written as text: conditions assumed or not
  supported, oddities in the log, flow windows, stretches under- or
  over-dosed with probability at least 0.95 whatever the unrecorded
  conditions.
- **Collectors.** Each card's share of the line's coverage, with a 90 %
  range, sealed with a SHA-256. The comparison refuses to run on a file
  that is missing, changed, or sealed again.

## Results against the checks

| check, set beforehand | result | verdict |
|---|---|---|
| H1 volume on the map equals the volume the recorder reports, within 0.5 %, in every draw | worst 0.02 % | met |
| H2 one straight pass on the map has the surrogate's own W80, within 3 %, on 20 settings | worst 2.5 % | met |
| H3 80 made-up jobs whose truth is a spray-model run the surrogate never saw: truth inside the cell's 90 % range on 80 to 97 % of cells; the job's unevenness inside its range on 80 to 97 % of jobs | 88.7 % of 4,641 cells; 87.5 % of jobs | met |
| H4 each interior lane of the real job removed in turn: found in at least 90 % of cases; as flown, no more than 2 % of the area listed | 35 of 35; 1.13 % | met |
| H5 four flow faults put into each later window: each kind found in at least 90 %; false alarms on at most 10 % of windows as recorded | 100, 92, 98, 100 %; 4 % | met |
| H6 eight field passes through the collector procedure: sealed before opened, tampering refused, Thrush pass 1 named as unsupported and no other | all refused; Thrush pass 1 only | met |

![map](chap34_job_report.png)

## The recorded job (AT-502B, 2024)

The automatic report is `chap34_report_at502b.md`. In short:

- **Ten of twelve inputs were not recorded** (wind, height, load, drop size,
  humidity, temperature, atomizers). The map is therefore "whatever the
  surrogate supports", not a statement about this flight. The aircraft
  almost certainly carried hydraulic nozzles, not the rotary atomizers the
  surrogate knows.
- Treated area 93 ha in 37 lanes about 20 m apart. Pattern width across the
  draws: 18 to 34 m.
- Below 70 % of the amount asked for: 19.5 % of the area, or anything from
  11 to 27 % depending on the unrecorded conditions. Above 130 %: 7 % (3
  to 14 %).
- **Under-dosed whatever the conditions: 1.05 ha in 46 stretches.** All but
  one are the first 10 to 35 m of a lane, where the map has no spray
  arriving from before the switch-on. The exception is real: 126 m of run
  42.
- **That stretch is also in the flow list.** Window 30: volume 10 % short,
  two seconds at 30 % of the expected flow. The recorder shows the flow
  falling from 370 to about 110 L/min at the end of that lane. The pipeline
  found it twice, independently, in the flow and on the ground.
- One other window listed (18: shut-off 28 % of steady flow early).
- Two runs are flown across the other lanes (headland passes); the
  surrogate does not cover a wind across the track, and the report says so.
- Added after the results, with no check attached: a list of lane spacings
  over 1.5 times the usual. It finds a strip 60 m wide between two lanes,
  where the usual spacing is 20 m. Two lanes were not flown there, or the
  strip is not part of the field (a track or ditch); the log cannot say.

## The checks, one by one

**H3, the ranges.** Each made-up job is eight lanes, 18 to 26 m apart. The
truth is one of chapter 33's 80 test runs of the spray model. The sheet is
centred off the truth by a random error (wind 1 m/s, angle 5°, height
0.5 m, drop size 20 %, mass 10 %, and so on) and is as wide as that error
allows. The 90 % ranges held the truth on 88.7 % of cells. This checks the
map's arithmetic and the surrogate's error bars together; it does not check
the spray model, since the truth is the spray model.

**H4, a lane left out.** With the lanes 20 m apart and patterns 18 to 34 m
wide, the neighbours do not fill a missing lane: its centre line is listed
on at least 91 % of its length in every case. The 1.13 % of the area listed
on the job as flown is nearly all lane starts.

**H5, flow faults.** Found: flow 10 % low throughout, 48 of 48 windows; a
3 s halving, 48 of 48; shut-off 1 s late, 47 of 48; opening 1 s late, 44 of
48. As recorded, 2 of 50 windows are listed. Both are real departures (the
one at +10.5 % volume that chapter 32-R saw, and an early shut-off), so
"false alarm" overstates it.

**H6, sealed before opened.** Rehearsed on the eight passes of Zhang et al.
with drop size, wind side, track offset, spectrum spread, outer atomizer
position and mass left as ranges. Not a test: these cards have been seen in
six chapters. What the rehearsal shows without a check attached:

- 149 of 194 cards (77 %) inside their 90 % ranges. The ranges are too
  narrow for real cards, as they were in chapter 30 before repair; here
  nothing is fitted to the cards.
- The measured centre of the pattern is outside its predicted range on 5 of
  8 passes (M-18B passes 2, 3, 4 at +8, +14, +18 m; Thrush passes 2 and 3 at
  +7 and −7 m, against a range of about ±6.5 m). This is the sideways shift
  chapter 28c-R found the model cannot produce. The pipeline lists it by
  itself.

**Corrected after the first run.** A unit test written afterwards showed
the measured centre was computed half a card (1.5 m) too far to one side.
With that corrected the count above went from 4 of 8 to 5 of 8. No check
depended on it.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| H1, H2, H6 met | right |
| H3 cells 85 to 92 %; unevenness doubtful | 88.7 %; 87.5 %, met |
| H4 lanes found nearly always; under 1 % listed as flown | 35 of 35; 1.13 %, a little more than I expected, from lane starts |
| H5: 10 % low found in about 95 % | 100 % |
| H5: late opening found in all | **wrong**: 92 % |
| H5: clean windows listed 5 to 15 % | 4 % |

## Limits

- **Software only.** Everything the map says comes from the spray model
  through its surrogate. On field cards that model's widths were within
  30 % on five to seven passes of eight and its sideways shift too small
  (28c-R); the map inherits both.
- The surrogate covers rotary atomizers, winds within 15° of the flight
  line, 5 to 16 °C. A real job outside that gets a map with "not supported"
  on it, not a better map.
- One wind and one drop size are drawn for the whole job. A wind that
  changes during a job is not represented.
- The start and end of a lane are placed where the aircraft was. The 45
  short stretches listed at lane starts are partly this.
- All liquid released is placed on the ground.
- The flow thresholds were written knowing chapter 32-R's per-window
  volume errors on this same log.
- "Treated area" is whatever lies within half a lane spacing of a spray
  track. Without a field boundary the pipeline cannot count a lane never
  flown as under-dosed; it can only list the gap.

## What it is for

When a partner supplies a flight log, a weather record and collector
positions (28d), this is the run: fill in the sheet, seal the predictions,
open the readings, read the list. Until then it shows what such a report
would contain and, on a log with nothing but track and flow, how little of
the map can be vouched for.

## Reproduce

    python tools/test_job_report.py        # about two minutes
    python launch_files/chap34/mavsim_chap34.py

Video: `chap34_job_report.mp4` at the top of the repository.
