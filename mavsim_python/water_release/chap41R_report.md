# Chapter 41-R: six failures found by review, and the review without 3D

A reviewer wrote six new tests of the site. All six failed. He also found
that a browser without 3D graphics could not upload a log, and that one
result of chapter 38-R was an artefact of its benchmark. Each was
reproduced before anything was changed. Plan: `chap41R_plan.json`. Check:
`pilot/check_41r.py`.

**Eight marks, eight met**, at the first run of the check.

The tests here are mine, written to the reviewer's descriptions; his
script was not in hand. Passing mine is not the same as passing his.

## What was wrong, and what was done

| the failure, as reproduced | the fix |
|---|---|
| A whole recording with zero flow, or with blank readings, was treated as a file with no flow columns. Nothing was said. | A file with flow columns is always checked. If no run has usable flow the review opens with that, and says the recorder cannot tell a dead meter from a dry boom. |
| Three runs, one with zero flow: nothing listed. The check wanted three ordinary runs to learn from, found two, and returned nothing. | A run with no flow or no readings is listed however few runs there are. With fewer than three ordinary runs the review says the usual flow could not be learned, so nothing subtler can be listed. |
| A file holding only its spraying rows, in the flow-only review: 12,226 L released where about 3,570 L is supported. | The volume is taken along each spray run, never across a gap, as the full review already did. |
| Two runs flown too fast for the model: 12.7 % of the product reported as landing outside the field, against 5.9 % for the same job fully mapped. | Product landing on ground that was set aside is its own part of the ledger, "on ground not assessed". |
| The pilot's time mark could be given on one timing among thirty jobs. | It is judged only if at least 20 jobs, and two thirds of all jobs, state both times. Changed while no record existed, as chapter 40 required. |
| Without 3D graphics, "Review your own log" ended on the sample job's report. Verdicts and the pilot record existed only in the 3D workspace. | An upload page that needs no 3D; the upload ends on its own written report; the report carries the verdict buttons and the pilot record. |

The third failure was in code I wrote one chapter earlier. The first two
come from a line as old as the site, which took "the largest reported
flow is zero" to mean "there is no flow information".

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| Q1 every reported flow zero: said at the head; every run listed as "no flow"; in both kinds of review | said; 23 of 23; both | met |
| Q2 the same with every reading blank | said; 23 of 23 "readings missing"; both | met |
| Q3 three runs with one at zero flow, two runs with one blank: the dead run listed, and the review says the usual flow could not be learned | run 2 listed in each; said | met |
| Q4 a file of spraying rows only gives the released volume within 1 % of the whole file's, in both kinds of review | identical in both (1,706 L; 3,583 L) | met |
| Q5 two runs too fast: "outside" within 1 point of the fully mapped job's 5.9 %; the parts add up; "not assessed" between 5 and 12 % | 6.2 %; 98.4 % with the rest landing further off; 6.6 % | met |
| Q6 one timing in 30 jobs: P1 not judged, with the reason; 20 in 30: judged | not judged, "1 of 30 jobs state both times"; judged; 19 in 30 not judged | met |
| Q7 with 3D switched off: from the main page to an upload form; the upload ends on that job's report; a verdict given and the record downloaded with the workspace's layout; no request to the server | all of it; 0 requests; no script error | met |
| Q8 the sample job as before; the flow check's listings as before on 2 recorded and 8 made-up jobs, with and without planted faults; the site's tests pass | identical figures and maps; 130 of 130 listings identical; 22 of 22 | met |

## A result of chapter 38-R corrected

Chapter 38-R said that flow swinging with a 2 s period "is not seen at
all" by a recorder reading once a second. The reviewer repeated it with
the swing started at other moments:

| the swing | found |
|---|---|
| as planted in the benchmark | 0 of 24 |
| a quarter-cycle later | 21 of 24 |
| at a random phase | 18 of 24 (his run: 19) |

The benchmark started every swing at the first spraying reading. With
readings a whole second apart and a 2 s period, each reading then falls
exactly on a zero crossing of the swing: the fault is planted where the
recorder cannot see it. I checked the benchmark's reading times: every
one is a whole number of seconds after the start.

So the statement was about my benchmark, not about the check. At this
rate unsteady flow shows or not depending on where the readings fall.
The chapter 38-R report now says so, and so does the site's caution for
slow recorders. The verdict on that chapter's mark R3 is unchanged: four
other fault families fall short at one reading a second.

The benchmark itself is left as it is. It has the same flaw for every
fault whose timing is tied to the first reading, and replacing it by one
that varies rate, phase, jitter, missing rows and noise is a chapter of
its own (42).

## Changed outside this chapter's own files

- `water_release/job_report_h.py` (chapter 36-R): the ledger's new part.
  That chapter's stored figures were not rerun; a note in its report says
  that its "outside" share for the AT-802 job is too high for this reason.
- `water_release/flow_check_r.py` (chapter 38-R): the case of fewer than
  three ordinary runs. With three or more it lists exactly what it did:
  130 of 130 comparisons.
- `chap40_plan.json`: the amendment to P1, dated to this chapter.

## What was expected, written beforehand

- Q1 to Q4 and Q6 met: right.
- Q5 met, the 1-point line untested: met, by 0.3 of a point.
- Q7 "the most likely to need a second try": wrong; it passed at the
  first run.
- Q8 met, with a chapter-41 test the likeliest to break: met, and none
  broke.

## Limits

- My tests, not the reviewer's. He should run his six again.
- When no run has usable flow the map assumes the flow asked for. That
  is a choice, stated on the page; the alternative, no map at all, would
  be as defensible.
- The upload page for browsers without 3D offers the file, the wing span,
  the lane spacing and a boundary. What is known of wind, nozzles and
  weather can only be entered in the workspace's form.
- The record made on the report and the one made in the workspace are
  built by two pieces of code. A test holds their layouts together; it
  does not hold every value together.

## Files

`pilot/engine.py` (`flow_summary`), `pilot/app.py` (`/upload`, the report's
verdicts), `pilot/summarise_records.py`, `pilot/check_41r.py`,
`pilot/test_pilot.py`; `water_release/flow_check_r.py`,
`water_release/job_report_h.py`; `chap41R_plan.json`,
`chap41R_results.json`; `launch_files/chap41R/`; video
`chap41R_review_failures_fixed.mp4` at the top of the repository.
