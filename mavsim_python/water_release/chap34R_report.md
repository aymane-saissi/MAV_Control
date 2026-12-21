# Chapter 34-R: the job report of chapter 34, corrected

A review of chapter 34 found six faults. All six were real. This chapter
corrects each and attaches a mark to each correction. Plan:
`chap34R_plan.json`, fixed before the corrected code was run. Code:
`water_release/job_report_r.py`, `tools/test_job_report_r.py`,
`tools/predict_cards.py`; chapter 34's own code is kept as it was.

**Six marks, all met.** They are again checks of software and of error
bars, not a test of the spray model against a new measurement. The verdicts
of chapter 34 stand as recorded.

**The main result for a reader of the report:** the flow failure on run 42
is in the recorder and does not depend on any model. Its footprint on the
ground does. Chapter 34 gave it as 126 m; that number was not stable, and
should not have been quoted as a length.

> **Note added with chapter 37.** The flow listings in this chapter are by "window", a group of nearby spray runs, not by spray run: "window 30" is spray run 42, and windows that were mostly zero flow were dropped before being looked at, so runs 43 to 45 of the AT-502B job (spray switch on, no flow reported) are not listed here. See `chap37_report.md`. The verdicts of this chapter stand as recorded.

## The six faults and what was done

| fault found in review | correction | mark | result |
|---|---|---|---|
| 11 of 17 over-dosed stretches lay on two runs the model does not cover | those runs, and ground they feed by more than a tenth, are set aside as "not assessed"; totals and lists are for the rest | R1 nothing listed lies on the not-assessed area | 0 listed there; **met** |
| head counts drawn as fractions | drawn from the whole numbers the surrogate was trained on | R2 every draw a trained head count | 6, 8, 10, 12, 14 only; **met** |
| ground speed used as airspeed | see below: the input was ground speed all along; the untested part was the return lanes | R3 the spray model gives the same pattern with the wind from behind, on 18 of 20 pairs of runs | 20 of 20; **met** |
| all liquid placed on the ground | the map is the dose of product: released times the share that lands; a ledger for every draw | R4 ledger closes to 0.5 %; emulators within 0.02 and 0.05; ranges still hold on 80 to 97 % of cells | 0.005 %; 0.006 and 0.008; 88.7 %; **met** |
| 149 of 194 real cards inside their 90 % ranges | a term for sideways shift and scatter, chosen for each pass on the other seven | R5 80 to 97 % of cards inside; centre inside on 6 of 8 passes | 174 of 194 (89.7 %); 7 of 8; **met** |
| readings in memory before predictions were sealed | predicting is a separate program given conditions and card positions only | R6 same seals when run on a copy of the data with no readings in it | identical on all eight; **met** |

![results](chap34R_job_report.png)

## Speed, and the wind from behind

The reviewer's point was that recorded ground speed was fed in as airspeed.
Looking at the spray model to correct it, I found the situation is
different, and in one way worse:

- In the spray model the speed given is the aircraft's speed over the
  ground, and the wind is the air's motion over the ground. So the input
  that has been called "airspeed" since chapter 29 is ground speed, and
  giving it the recorded ground speed was consistent. The input is now
  named for what it is in the report.
- The spray model builds the wake from that same speed. With a headwind the
  true airspeed is higher by the wind. This is a fault of the spray model,
  from chapter 24 on. Its size, from the surrogate: raising the speed by
  the wind changes the pattern width by −1.7 % (−3.4 to −0.4 %). Small, and
  left for a later chapter.
- **Every run of the spray model since chapter 29 has had the wind from
  ahead.** A job flown back and forth has the wind from behind on every
  second lane, and chapter 34 used the headwind pattern there without
  testing it. Tested now with the spray model itself, 20 pairs of runs at
  the same settings: W80 differs by 1 % at the median (6 % at most), the
  centre by 0.6 m at most, the share landed by 1 point at most. The
  assumption holds; return lanes are assessed.

## Volume

Two emulators on the twelve inputs, trained on chapter 33's 360 runs,
judged on its 80 test runs: the share of product that lands (RMS error
0.006) and the share of landed liquid left after evaporation (0.008).

For the recorded job, 5,198 L released (median over the draws, with 5 %
and 95 % points):

| | L | |
|---|---|---|
| product landed on the assessed area | 4,423 | 4,174 to 4,555 |
| on the not-assessed area | 116 | 98 to 125 |
| landed outside the treated area | 555 | 446 to 710 |
| not landed | 69 | 0 to 287 |

About a tenth of the product lands outside the treated area: on the strip
between the two halves of the field, beyond the edges, and past lane ends.
Of the liquid that lands, 164 to 1,647 L of water evaporates on the way,
depending on humidity and drop size, neither of which was recorded; the
product it carried still lands.

The map uses the liquid's pattern for the product. The product's own
pattern is not emulated: small drops that have lost water carry more
product per litre and drift further, so the true product pattern is
slightly wider than drawn.

## Error bars for real cards

Chapter 34's ranges held 77 % of the cards, and the measured centre on 3
of 8 passes. The model's patterns sit in the wrong place sideways (28c-R),
and nothing in the ranges allowed for that. Now the whole pattern may sit
up to a given distance to either side, and the card scatter may be larger.
For each pass the two numbers are the smallest for which 90 % of the cards
of the other seven passes fall inside.

- The choice came out as 15 m and scatter 0.55 for seven of the eight
  passes left out (10 m and 0.8 for the other), and 15 m and 0.55 on all
  eight.
- 174 of 194 cards inside (89.7 %); centre inside on 7 of 8. M-18B pass 4
  stays outside: its pattern is 18 m off centre and only 19 of its 30
  cards are inside.

This is a calibration of error bars on eight passes of two aircraft with
rotary atomizers, on cards seen in seven chapters. It is an admission of
how far off the model can be in the field, not a repair. Whether 15 m is
right for another aircraft, site or wind is unknown; chapter 36 is the
place to find out why the shift is wrong.

The same ±15 m is now drawn in the flight map.

## The recorded job again

| | chapter 34 | 34-R |
|---|---|---|
| area | 93.4 ha, all counted | 91.3 ha assessed, 2.1 ha not assessed |
| below 70 % of the dose | 19.5 % (11.4 to 26.8) | 22.2 % (16.5 to 30.6) |
| above 130 % | 6.8 % (3.2 to 13.9) | 5.7 % (2.0 to 13.8) |
| under-dosed whatever the conditions | 1.05 ha, 46 stretches | 0.52 ha, 24 stretches, all lane starts |
| over-dosed whatever the conditions | 0.18 ha, 17 stretches | none |
| flow windows listed | 18 and 30 | 18 and 30, unchanged |

**Over-dosing.** All 17 stretches chapter 34 listed are gone: 11 were on
the two unsupported runs, the other 6 on ground those runs feed. Nothing
supports a claim of certain over-dosing anywhere on this job.

**Run 42.** The length listed as under-dosed whatever the conditions, as
each correction is added:

| | m |
|---|---|
| chapter 34 | 126 |
| whole head counts (the reviewer's rerun, rounding chapter 34's draws) | 108 |
| whole head counts (drawn afresh here) | 168 |
| and product dose | 171 |
| and the sideways shift | 0 |

Two things are going on. First, the listing is unstable: "under-dosed in
at least 95 % of 40 draws" turns on two or three draws, and two equally
valid ways of drawing whole head counts give 108 m and 168 m. Second, once
the pattern may sit 15 m to either side, no single cell is under-dosed in
95 % of draws, so nothing is listed, though the fault is in every draw.

Added after seeing this, with no mark: the fault measured draw by draw
instead of cell by cell. In 40 of 40 draws the 240 m around the fault hold
more under-dosed ground than the 240 m before it, by 2,230 m² (1,400 to
3,450 m²): roughly 70 to 170 m of one 20 m lane. That is the honest
statement of the footprint: it exists in every draw, it is of that order,
and its exact place is not known.

The remaining 24 listed stretches are all the first 10 to 20 m of a lane,
where the map places spray at the aircraft and not where it lands. They
are an artefact of that simplification as much as a finding.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| R1, R2, R6 met | right |
| R3 met, 17 to 20 of 20 | 20 of 20 |
| R4: landed share about 0.01, liquid left about 0.03, cells 85 to 92 % | 0.006, 0.008 (better than expected), 88.7 % |
| R5 doubtful; shift of 15 or 20 m, cards 85 to 95 %, centres 7 or 8 | 15 m, 89.7 %, 7; met |
| over-dosed stretches fall from 17 to about 6 | **wrong**: to none |
| run 42 shortens to roughly 90 to 110 m | **wrong**: it lengthened with fresh head counts and vanished from the list with the shift |

## Limits

- Software and error bars only. No new field measurement.
- The aircraft in the log almost certainly had hydraulic nozzles. Until the
  model covers them (chapter 35) the map for this flight shows what the
  pipeline does, not what happened.
- The sideways allowance comes from eight passes. It widens the ranges; it
  does not make the model right.
- One wind for the whole job; lane starts and ends placed at the aircraft;
  the wake built from ground speed.
- Forty draws are too few for statements at the 95 % level about single
  cells, as run 42 shows. Statements about areas and shares are steadier.

## Reproduce

    python tools/test_job_report_r.py        # about three minutes (the 20 wind-from-behind runs are stored)
    python launch_files/chap34R/mavsim_chap34R.py

Video: `chap34R_job_report_corrected.mp4` at the top of the repository.

## Found in review (redone in chapter 36-R)

The run-42 comparison here set 240 m around the fault against the 240 m
before it, but the run ends at 694 m, so the first stretch was about
214 m. Chapter 36-R measures the fault on the same ground against the
flow asked for: 2,655 m² (1,790 to 3,780) in place of the 2,230 m² above.
