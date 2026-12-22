# Chapter 41: a review without the spray model

The site refused any job flown wholly outside the speeds the spray model
covers, 45 to 75 m/s. That shut out slower aeroplanes, helicopters and
drones, although two of the site's three kinds of finding use no spray
model: flow faults come from the recorder, lane gaps from the track.

Such a job now gets a review with those two and nothing else. Plan:
`chap41_plan.json`, written before the code. Check:
`pilot/check_flow_only.py`.

**Six marks, five met.** The one not met is "nothing else changed": every
figure and map of an ordinary job is identical to before, but one of the
site's existing tests failed, because it asserted the refusal this
chapter replaces.

Every job used here is made up. No file from a helicopter or a drone has
been tried.

## What a flow-only review holds

- The flow check for every spray run, exactly as for any other job
  (chapter 38-R).
- Lanes left out.
- The replay, with the ground coloured by flow reported over flow asked
  for along each lane. That is recorder data: what left the boom.
- A plain statement of why there is no coverage map, with the speeds
  read from the file.

It holds no dose map, no coverage figure, no share landing on the field
and no cost of a fault on the ground. The badge reads RECORDER ONLY in
place of SIMULATION, and the pilot record says the review was flow-only.

A job only partly outside the range is handled as before: that ground is
set aside and shown grey, and the rest is mapped.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| F1 the sample job at 30 m/s is reviewed, with the same flow finding and lane gap as at its own speed | run 15, flow fault; gap between runs 9 and 10; both as before | met |
| F2 a made-up job of 14 lanes 5 m apart at 5 m/s, one lane left out, one run with 3 s at half flow: that run and that gap listed, nothing else; lane spacing within 5 % | run 9 and the gap between runs 6 and 7, nothing else; 5.00 m | met |
| F3 no dose map, coverage share, ledger or footprint in the result; neither workspace nor report shows a coverage figure; both say why | none anywhere; both say why | met |
| F4 on the small job the clear faults of chapter 38's benchmark found 90 % in every family; at most 5 % of runs listed with nothing planted | 572 cases; every family 100 %; no good run listed | met |
| F5 in a browser: 3D opens on both jobs, a click moves the view to the finding, verdicts and the record work and the record says flow-only; without 3D the report opens | all of it, on both jobs, with no script error | met |
| F6 the sample job at its own speed gives the same result as before; a job partly outside the range is still mapped; the site's existing tests pass | same figures and maps to the last digit; still mapped, 3.3 ha set aside; **one existing test failed** | **not met** |

## The mark not met

The failing test was written in chapter 40: "a job flown wholly outside
the speed range is refused with the speeds read". This chapter exists to
replace that refusal, so the test asserted what was being removed. The
mark should have excepted it and did not. The test has been replaced by
one for the flow-only review; all 21 site tests pass now. The verdict
stays as judged.

## What had to change for a small, slow job

- The lane finder and the grid were built for lanes of 15 to 25 m. For
  jobs flown below 20 m/s the lane spacing is read from the gaps between
  neighbouring runs and accepted from 2 m, runs from 10 m long count, and
  the grid goes down to 1 m cells.
- The 3D view, the aircraft and the markers scale with the lane spacing.
- Flows of a few litres a minute are no longer rounded to whole numbers,
  and "spraying" is judged against the flow asked for instead of a fixed
  20 L/min.
- Found on the way, and changed for all jobs: the marker for a flow
  fault was placed at the lowest reading of the run, which could be the
  first reading after switch-on. It is now the lowest in steady spraying.

## What was expected, written beforehand

- F1 met: right.
- F2 doubtful at first try, because the lane finder was built for wide
  lanes: it would have failed as the site stood, which is why the plan
  included the changes above; with them it was met at the first run.
- F3 met: right.
- F4 met, shutting early the likeliest to fall short: met, and nothing
  fell short. With runs of 24 s read every 0.2 s this is an easy case.
- F5 met, with the view perhaps needing adjustment: right on both. The
  first run of the check stopped on a script error of mine in the new
  screen, before any mark was judged; after that, the map marker, the
  timeline's labels and one caption were adjusted after a look.
- F6 met: wrong, for the reason above.

## Limits

- The aircraft drawn is the same aeroplane schematic whatever flew the
  job.
- The made-up small job is tidy: straight lanes, even spacing, a steady
  recorder. A real drone log will have curved passes, hover, and rates
  per area instead of flows; none of that is tried.
- A review without the model says what left the boom, by the recorder.
  It says nothing about what reached the crop, and less than the full
  review about what a fault cost.
- Below 20 m/s the lane rules differ from above it. A job near that
  speed could be read either way.

## Files

`pilot/engine.py` (`flow_only`), `pilot/app.py`, `pilot/static/workspace.js`,
`pilot/check_flow_only.py`, `pilot/test_pilot.py`; `chap41_plan.json`,
`chap41_results.json`; `launch_files/chap41/`; video
`chap41_flow_only_review.mp4` at the top of the repository.
