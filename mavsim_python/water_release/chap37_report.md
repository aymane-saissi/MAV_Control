# Chapter 37: the flow check, made for every spray run

A review of the pilot site found four failures, and each was reproduced
before anything was changed:

1. the fault on the recorded AT-502B job lies on spray run 42, and was
   reported as "run 30";
2. its footprint was worked out on run 41 (80 m2) instead of run 42;
3. a whole run with its reported flow set to zero was not listed;
4. a whole run with its flow readings removed was not listed.

One cause lies under all four. The check of chapters 28b to 36-R grouped
nearby spray runs into "windows", numbered the windows, and dropped any
window that was mostly zero flow before looking at it. So a fault carried
the window's number, its cost was worked out on the wrong run, and the
worst fault there is was never reported.

This chapter makes the check for every spray run and drops nothing
(`water_release/flow_check.py`), puts it into the pilot site, and makes
four repairs to the site. Plan: `chap37_plan.json`, fixed before the new
code was run. Tests: `tools/test_flow_check.py`, `pilot/check_site.py`.

**Six marks, five met.** The one not met is the false-alarm half of K4: the
check as planned listed 46 % of the ordinary runs of the recorded job,
where the plan allowed 10 %. The cause was found and the rule repaired
after the result; the repair is reported below without a mark, and the
verdict stays "not met".

The flow check reads the recorder alone; no spray model is involved. What
a fault cost on the ground is a simulation, as before. The verdicts of
earlier chapters stand as recorded; where they list flow faults by
"window", the listing should be read with this chapter in mind.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| K1 every listed fault carries the number of the run it lies in; the fault of 36-R is on run 42; its footprint's median is inside 36-R's range (1,790 to 3,780 m2) | all numbers agree with the track; run 42 listed; 2,637 m2 (2,069 to 3,903 over 40 draws) | met |
| K2 each later run in turn set to zero flow: listed as "no flow" every time, on both jobs | AT-502B 60 of 60; sample 20 of 20 | met |
| K3 each later run in turn with its readings blanked: listed as "readings missing" every time, never as "no flow" | 60 of 60; 20 of 20; none called "no flow" | met |
| K4 the four faults of chapter 34 each found in at least 90 % of runs; no more than 10 % of ordinary runs listed | found 100, 100, 98, 100 %; **45.8 % of 59 ordinary runs listed** | **not met** |
| K5 on the AT-502B job runs 43, 44 and 45 are listed as "no flow" and marked "flown again" | listed; flown again by runs 46, 47 and 48 | met |
| K6 the pilot: without 3D the visitor ends on the report; a 5 MB upload makes no file; boundary and speed set-aside reach the result; the pilot's tests pass | all five parts hold (below) | met |

![results](chap37_flow_check.png)

The figure shows the rule as repaired after the result (see below): left,
the recorded job; middle, runs 41 and 42; right, planted faults found.

## The check

The unit is the spray run: one unbroken stretch with the spray switch on,
numbered as in the track. For each run, in this order:

- **readings missing**: more than 20 % of its rows, or 2 s on end, have no
  reported flow (a blank, not a zero);
- **no flow**: reported flow below 5 % of the flow asked for on more than
  half its rows, or for 2 s on end after the first 2 s;
- **flow fault**: against a table of reported over asked flow, learned as
  in chapter 32-R from the first three ordinary runs: volume more than
  5 % off; start-up or shut-off more than 25 % of steady flow off; any
  2 s of steady spraying below 80 % or above 120 %.

A run listed for no flow or missing readings is marked "flown again" if a
later run covers at least 80 % of its length within half a lane spacing.

## What the recorded job shows

Runs 43, 44 and 45 of the 2024 AT-502B job, about 2,950 m of lane, have
the spray switch on and no reported flow at all. Runs 46, 47 and 48 then
fly the same lanes with ordinary flow. Chapter 28b had noticed the zero
flow and excluded those windows by rule; no chapter from 34 on listed
them. Why there was no flow is not known and is not guessed here. A
report that shows a customer every flow fault should have shown this one
first.

| | listed before (by window) | listed now (by run, repaired rule) |
|---|---|---|
| the fault of 36-R | "window 30": volume -9.7 %, 2 s at 30 % | run 42: volume -20.5 %, 2 s at 30 % |
| no flow | not listed | runs 43, 44, 45: no flow; flown again by 46, 47, 48 |
| other | "window 18": shut-off 28 % early | not listed: the largest early shut-off is now 23 % of steady flow (run 29), under the 25 % line |

The volume loss on run 42 was diluted before because the window held two
runs, one of them without a fault.

## The mark not met, and the repair made afterwards (no mark)

As planned, the check listed 30 runs of the recorded job. Twenty-six of
them were ordinary runs listed for "shut-off +28 to +98 % of steady
flow". The cause is in the table, which is new in this chapter and was
not tried before the plan was frozen:

- the table has no entry for times well after shut-off when the three
  learning runs have no rows there; an empty entry was read as zero flow,
  so any run still reporting a trickle looked like a late shut-off;
- the mean over the 2 s was taken over rows, and the recorder adds event
  rows at uneven times, so the mean moved with how many there were.

Repair: an empty entry takes the nearest filled one, and the mean is taken
over time. It sits behind `as_planned=False`; the marks above were judged
with `as_planned=True`. With the repair:

| | as planned | repaired afterwards |
|---|---|---|
| runs listed on the recorded job | 30 | 4 (42, 43, 44, 45) |
| ordinary runs listed | 45.8 % | 1.7 % (run 42 itself) |
| 10 % low throughout, found | 100 % | 100 % |
| opening 1 s late, found | 100 % | 100 % |
| shut-off 1 s late, found | 98 % | 95 % |
| 3 s at half flow, found | 100 % | 100 % |
| no flow; readings missing, found | 100 %; 100 % | 100 %; 100 % |

Two cautions. The "found" figures of the planned rule are flattered: a
fault planted in a run that was already listed counts as found. The
repaired figures do not have that help, and are the ones to keep. And the
repaired rule has been tried on the same job it was repaired on; it has
no mark, and a test on faults it has not seen is chapter 38's work.

The pilot site uses the repaired rule.

## The pilot site (K6)

| part | result |
|---|---|
| a browser with 3D graphics switched off | ends on the written report, with a line saying why; with 3D on, the workspace opens with its findings |
| a 5 MB upload | 0 files written: uploads are held in memory whatever their size (the web library's default writes anything over 500 kB to a temporary file) |
| a field boundary uploaded as a second file | reaches the result: the area becomes the boundary's (60.3 ha against 35.5 ha flown), and ground inside it that was never flown counts as under-dosed |
| two runs flown at 93 m/s, outside the model's 45 to 75 m/s | 3.3 ha set aside and shown grey, left out of the totals |
| the pilot's tests | 14 pass |

Also changed, without a mark: every fault is named by its run, and the
camera, the timeline mark and the footprint all use that run; "no flow"
and "readings missing" are shown in red, with whether the ground was
flown again; for a run with readings missing the map assumes the flow
asked for and says the cost is not known; the wording about files now
says what is true (the file is read in memory and not kept; the review
stays in memory for up to 30 minutes and can be deleted at once; nothing
is written to disk); a "Request a pilot" button on the main page and in
the workspace.

## What was expected, written beforehand

- K1 met, footprint about 2,500 m2: right (2,637).
- K2, K3 met: right.
- K4 doubtful on "opening 1 s late", ordinary runs listed about 5 %:
  wrong twice. Opening late was found every time; the weak one is
  shut-off late. And 46 % of ordinary runs were listed, not 5 %.
- K5, K6 met: right.
- "The recorded job will list five or six runs: 42, the three without
  flow, the early shut-off of window 18, perhaps one more": wrong. Thirty
  as planned; four with the repair, and the early shut-off is not among
  them.

## Limits

- One recorded job with flow (the AT-502B) and one made-up sample. The
  faults were planted by hand, six kinds, one at a time.
- "No flow" is what the recorder reports. A flow meter that failed while
  the boom sprayed would read the same; the check cannot tell these
  apart, and says "no flow reported".
- "Flown again" is geometric: a later run over the same lane. It does not
  say the second pass was meant as a repeat.
- The thresholds (5 %, 20 %, 25 %, 80 %, 2 s) are choices, not
  measurements.
- The cost of a fault on the ground is from the spray model of chapters
  35 and 36-R, with their limits.

## Files

`water_release/flow_check.py`, `tools/test_flow_check.py`,
`chap37_plan.json`, `chap37_results.json`, `chap37_flow_check.png`;
`pilot/engine.py`, `pilot/app.py`, `pilot/static/workspace.js`,
`pilot/check_site.py`, `pilot/test_pilot.py`;
`launch_files/chap37/`; video `chap37_flow_check_per_run.mp4` at the top
of the repository.
