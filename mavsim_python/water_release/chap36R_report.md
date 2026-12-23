# Chapter 36-R: the field map of chapter 36, with converged uncertainty

A review of chapter 36 found that its "settled" shares came from single
runs of 40 draws and moved with the random seed, and that the run-42
comparison of chapters 34-R and 35 set 240 m against about 214 m. It also
asked for rows flown outside the fast model's speed range to be set aside
and for a field boundary. Plan: `chap36R_plan.json`, fixed before the new
runs. Code: `tools/test_field_reliability_r.py`, with two options added to
`water_release/job_report_h.py`.

**Five marks, four met.** The one not met is the convergence mark itself:
with nothing recorded the settled share is still falling at 1,280 draws.

Everything here is simulation. What reached the ground on these flights has
not been measured. The verdicts of chapters 34-R, 35 and 36 stand as
recorded; their numbers for the settled share and for run 42 should be
taken from this chapter.

> **Note added with chapter 37.** The flow listings in this chapter are by "window", a group of nearby spray runs, not by spray run: "window 30" is spray run 42, and windows that were mostly zero flow were dropped before being looked at, so runs 43 to 45 of the AT-502B job (spray switch on, no flow reported) are not listed here. See `chap37_report.md`. The verdicts of this chapter stand as recorded.

> **Note added with chapter 41-R.** `job_report_h.py` counted product landing on ground set aside for its speed as "outside the field". It is now its own part of the ledger, "on ground not assessed". The figures of this chapter were not rerun; for the AT-802 job, where a quarter of the ground is set aside, the share "outside" in the stored results is too high for that reason.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| S1 the settled share at 640 and at 1,280 pooled draws differs by less than 1 point, in both cases followed | nothing recorded: 3.2 % and 1.8 %; wind and nozzles: 11.9 % and 11.0 % | **not met** |
| S2 recording wind and nozzle setup at least doubles the settled share (640 draws, mean of three made-up winds) | 3.2 % to 16.4 % | met |
| S3 run 42 on the same ground: more under-dosed with the recorded flow than with the flow asked for, in at least 95 % of 1,280 draws | 1,280 of 1,280 | met |
| S4 on the AT-802 job no assessed cell was flown outside the speed range | none; 23.8 ha of 97 set aside | met |
| S5 a supplied boundary gives the field's area within 2 % and counts a lane left out; the rule adds the AT-502B's unflown strip | 99.4 %; counted; 15 ha added | met |

![results](chap36R_field.png)

## Convergence

A cell is settled if at least 90 % of the pooled draws put it in one class.

| draws pooled | nothing recorded | wind and nozzle setup recorded |
|---|---|---|
| 40 | 15.4 % | 13.0 % |
| 80 | 5.3 % | 11.7 % |
| 160 | 1.6 % | 10.6 % |
| 320 | 4.9 % | 9.8 % |
| 640 | 3.2 % | 11.9 % |
| 1,280 | 1.8 % | 11.0 % |

Single batches of 40 draws give anything from 1.8 to 28.7 % for the first
case. Chapter 36's 11 % was one such batch.

**Why it will not settle.** With nothing recorded most cells have a true
agreement a little under 90 %. A threshold at 90 % then turns on a handful
of draws however many are pooled, and the share creeps down as the pool
grows. The reviewer's 1.7 % at 800 draws and the 1.8 % here at 1,280 agree.
The honest reading is "about 2 %, and not above 3", not a third figure.

**A measure that does settle.** The share of draws in a cell's commonest
class, averaged over the field, does not depend on a threshold: 0.78,
0.75, 0.74, 0.77, 0.76, 0.75 for the first column, and 0.76 throughout for
the second. It is used beside the settled share below.

## Chapter 36's table again, at 640 draws

Mean of the three made-up winds.

| recorded | chapter 36 (one batch) | 36-R settled | 36-R mean agreement |
|---|---|---|---|
| track and flow only | 11 % | **3.2 %** | 0.76 |
| + wind | 17 % | **4.4 %** | 0.76 |
| + nozzle setup | 25 % | **16.4 %** | 0.78 |
| + height, weight, weather | 42 % | 40.5 % | 0.83 |
| the same, no sideways allowance | 80 % | 79.0 % | 0.93 |

- **The low rows were too high.** As the log stands, about 2 to 3 % of the
  field can be classed, not 11 %. Recording the wind alone hardly helps
  (4 %): that is new, and differs from chapter 36, where it seemed to.
- **The high rows stand.** With everything recorded, about 40 %; without
  the sideways allowance, about 79 %. So chapter 36's conclusion holds and
  is sharper: the sideways error is the largest obstacle, and nothing short
  of recording nearly everything gives a cell-by-cell map.
- **S2** is met as a ratio (five-fold), but with a first number near zero a
  ratio says little. In points: +13 for wind and nozzles, +37 for
  everything, +76 without the sideways error.
- Chapter 36's mark F1 again at 640 draws: the under-dosed share differs by
  3.3 points with and without the allowance (19.7 % against 16.5 %). Still
  just over its limit of 3.

## Run 42 on the same ground

For each draw the map is made twice: with the flow the recorder reports on
run 42, and with the flow that was asked for on run 42, everything else
the same. The ground compared is identical: within 25 m of the run over
its whole 694 m.

- More under-dosed ground with the recorded flow in 1,280 of 1,280 draws.
- The extra: 2,655 m² at the median (1,790 to 3,780). The reviewer found
  2,502 m² in 200 simulations.
- For scale: on the same ground 5,760 m² is under-dosed even with the flow
  asked for (2,020 to 11,550), from lane spacing and the unknown pattern.
  The fault adds about half as much again.

This replaces the "240 m against the 240 m before" comparison of 34-R
(2,230 m²) and 35 (2,940 m²), whose second stretch was really 214 m. As a
length of one 20 m lane the footprint is about 90 to 190 m.

## Speeds outside the family

On the AT-802 job 163 spraying rows are above 75 m/s. The ground of those
stretches is now "not assessed": 23.8 ha of 97, a quarter of the job.
Chapter 35 reported the cut but still counted that ground. On the assessed
73 ha: below 70 % of the dose on 26 % (9 to 37).

## A field boundary

- **Supplied.** A polygon in the track's coordinates. On a made-up job of
  eight lanes with one left out and a rectangle supplied, the field is
  23.85 ha against the rectangle's 24, and every cell of the missing lane
  is under-dosed at the median.
- **By rule**, when none is supplied: ground between neighbouring lanes no
  more than three usual spacings apart is field. On the AT-502B job this
  adds 15 ha: the 40 m strip between the two halves (about 6 ha) and thin
  slivers between lanes, which are slightly further apart than the swath
  width the log implies.
- With the strip and slivers counted, the share below 70 % of the dose is
  23 % (17 to 34) against 19 % (11 to 31).

Whether that strip is field or a track is not in the log. A customer's
boundary file would decide it, and it moves the headline by four points.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| S1 met, flat beyond 640 draws | **wrong**: still falling with nothing recorded |
| nothing recorded about 2 % | 1.8 to 3.2 % |
| wind and nozzles 15 to 20 % | 16.4 % |
| everything about 30 % | 40.5 %: chapter 36's figure was nearly right |
| no sideways allowance 70 to 75 % | 79 % |
| S3 above 99 %, about 2,500 m² | 100 %, 2,655 m² |
| counting the strip adds about 4 points | 3.5 |

## What a reader should take

- From this log, almost no single cell of the field can be classed. That
  was chapter 36's conclusion with a number five times too large.
- Totals are steadier: over 640 draws the share of the field below 70 % of
  the dose is 20 % at the median (10 to 36 %), and chapter 36's single
  batch gave 19 %.
- Any statement "in at least 90 % of draws" about single cells needs
  hundreds of draws. The lists of stretches "under-dosed whatever the
  conditions" in chapters 34, 34-R and 35 were made from 40 and carry the
  same weakness; 34-R already found the run-42 listing unstable.
- The run-42 fault is the one finding that is in the recorder, survives
  every way it has been measured, and has a footprint of a stable order.

## Limits

- Simulation only.
- The conditions above the first row are made up; the sideways allowance
  is borrowed from another kind of atomizer (35).
- The rule for the field is a rule, not knowledge of the field.

## Reproduce

    python tools/test_field_reliability_r.py     # 256 batches of 40 draws, about 35 minutes; each is saved
    python launch_files/chap36R/mavsim_chap36R.py

Video: `chap36R_field_map_converged.mp4` at the top of the repository.
