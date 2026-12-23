# Chapter 38-R: the flow check repaired against its benchmark

Chapter 38 measured the flow check of chapter 37 and found four plain
failures. This chapter makes four plain repairs, together, and judges
them on the same benchmark and on sixteen made-up jobs not seen before.
Plan: `chap38R_plan.json`, fixed before the new rule was written. Rule:
`water_release/flow_check_r.py`. Test: `tools/test_flow_benchmark_r.py`.
The old rule (`flow_check.py`) is left as it was, and the verdicts of
chapters 37 and 38 stand.

**Nine marks, eight met.** On recorders reading every 0.4 s or faster,
every failure chapter 38 found is repaired. The mark not met is clear
faults on a recorder that reads once a second: there the repaired rule
has almost no false alarms, and pays for it by finding only large
faults. That was expected; the size of the price was not.

The check reads the recorder alone. The faults are planted, and all jobs
but two are made up.

> **Corrected with chapter 41-R.** Where this report says swinging flow is "not seen at all" at one reading a second, that is an artefact of the benchmark, found by review: every swing was planted starting at the first spraying reading, so with readings a whole second apart each one fell on a zero crossing of the swing. Planted a quarter-cycle later the same swings are found 21 times in 24, and at a random phase 18 in 24. The honest statement is that at this rate unsteady flow shows or not depending on where the readings fall. The verdict on R3 is unchanged: four other families fall short there. The proper benchmark is chapter 42: at random phase such a swing is found 84 % of the time by a recorder that samples and 72 % by one that averages.

## The repairs

| chapter 38 found | repair |
|---|---|
| the usual flow is learned from three runs that are never checked | the usual flow is the median over every ordinary run; every run is checked |
| unsteady flow is not seen | a sixth measure: the spread of the flow in steady spraying, listed when over 4 times the usual spread and over 6 % |
| fixed lines are inside a slow recorder's timing error | the volume line is the larger of 5 % and (recorder interval / run length); the start-up and shut-off line the larger of 25 % and 37.5 % per second of interval |
| asked flow zero between runs is miscounted | where the file gives no asked flow outside a run, the run's own is used |
| a 2 s stop is named "no flow" | "no flow" is a run mostly without flow; a stop inside a run is a flow fault, "no flow for N s" |
| blank readings were counted as zero flow | they are left out of the measures, and listed from 5 % of rows or 1 s on end |

## Results against the marks

Made-up jobs are the new ones, seeds 16 to 31.

| mark, set beforehand | old rule, same jobs | repaired rule | verdict |
|---|---|---|---|
| R1 no fault: at most 5 % of runs listed, 10 % at any interval | 5.5 %; 22 % at 1.0 s | 0.3 %; 1.2 % at 1.0 s | met |
| R2 recorded job: every family's clear faults found 90 % | swinging flow 2 % | all twelve 95 to 100 %; swinging flow 100 % | met |
| R3 the same on made-up jobs, every interval | not met | 0.1 to 0.4 s: 94 % or more in every family. **1.0 s: five families short** (below) | **not met** |
| R4 another run made listed in at most 1 % of cases | 0 % | 0.4 % (24 of 6,726) | met |
| R5 right names; no other clear fault called "no flow" or "readings missing" in over 1 % | 5.7 % | 0 % | met |
| R6 negligible changes listed in at most 10 % | 2 %, 7 % | 1.4 % recorded, 0.2 % made-up | met |
| R7 a clear fault in an early run listed 90 %; at most 10 % of other runs made listed | not listed; up to 86 % | listed 94, 94, 100, 100 %; other runs at most 5 % | met |
| R8 asked flow zero between runs, no fault: at most 5 % listed | 17 % (26 % at 0.4 s, 38 % at 1.0 s) | 0.3 % | met |
| R9 recorded job as it is: run 42 a flow fault, 43 to 45 no flow and flown again, at most two others | | exactly those four; none of runs 1 to 3 | met |

![curves](chap38R_benchmark.png)

## The mark not met: one reading a second

Clear faults found on the four new made-up jobs that read once a second:

| family | found |
|---|---|
| low by 10, 15, 25 % | 79 % together (54, 83, 100 %) |
| high by 10, 20 % | 85 % (71, 100 %) |
| opens late by 1, 2 s | 71 % |
| shuts early by 1, 2 s | 67 % (33, 100 %) |
| shuts late by 1, 2 s | 92 % |
| flow swinging by 40 %, 2 s period | 0 % |
| dips, ramps, blank readings, no flow | 100 % |

A run of 8 to 25 s read once a second has its start and end known to the
second, which is 4 to 12 % of its volume; a 10 % loss is inside that, and
a line that does not raise false alarms cannot find it. A swing with a
2 s period read once a second gives two readings a cycle, and can read as
steady. So at this rate the check finds stops, dips, ramps, missing
readings and losses of 25 %, and little else.

The old rule found more at 1.0 s and listed one good run in five. I had
expected the price to be a steady loss found from about 15 %; it is 25 %
(the old rule: 7.5 %). On chapter 38's own made-up jobs the picture is
the same, and there the early-run faults at 1.0 s are also missed often
enough to take R7's "listed" to 82 to 88 %: on jobs already seen, that
mark would not have been met.

## What else changed

- **Sensitivity on the recorded job is nearly unchanged**: low by 5 % is
  found 53 % of the time (was 68 %), by 7.5 % 96 % (98 %); opening 0.5 s
  late 54 % (75 %). The median over all runs is a slightly stricter
  "usual" than three early runs. Dips of 0.5 s to half flow are now
  found every time (were 9 %), through the unsteadiness measure.
- **Swinging flow**: ±10 % is found every time on the recorded job, whose
  usual spread is 1.4 %; on made-up jobs with more noise, ±10 % is found
  about half the time and ±20 % and ±40 % always, except at 1.0 s.
- **Several faulty runs at once** (10 % low on 2, 6 and 9 of 20 runs, no
  mark): the repaired rule lists 84 to 89 % of them and no good run. The
  old rule listed 64 to 84 % and 4 to 29 % of good runs. Which runs the
  repaired rule misses was not traced.
- **The 24 cases of another run made listed** are one job, at 1.0 s: a
  fault that removes a run from the learning set moves the median just
  far enough to tip two borderline runs.
- **Precision**, with clear faults on 1 run in 20: 94 % on made-up jobs
  (the old rule: 46 %).

## What was expected, written beforehand

- R1 met but close at 1.0 s (3 to 8 %): met, and not close (1.2 %).
- R2 met, shutting early weakest: right (96 %; shutting late 95 %).
- R3 not met at 1.0 s through steady losses: right, but the price was
  underestimated (25 %, not 15 %), and I did not foresee the timing
  faults and swings failing there too.
- R4 to R8 met: right.
- R9 met, with one or two of runs 1 to 3 possibly listed: met; none is.
- Several at once: "at 9 of 20 some good runs listed": wrong; none.

## The pilot site

Uses the repaired rule. The caution about asked flow written as zero is
gone, since it no longer matters. The caution for slow recorders now says
that only large faults are found. The third says that the usual flow is
the middle of all ordinary runs, so a fault on most runs would be taken
as usual.

## Limits

- The repairs were designed knowing chapter 38's results; only the
  sixteen new made-up jobs are unseen, and they come from the same
  generator.
- Real recorders drop rows, repeat values and round. None of that is
  here. The recorded evidence is one job, plus a second of nine runs.
- The unsteadiness lines (4 times, 6 %) and the widening of the lines
  are choices. The first has not been tried on a recorded job known to
  be unsteady.
- A fault on most runs of a job is the usual, by construction. A check
  that knew the aircraft from earlier jobs would not have this limit.

## Files

`water_release/flow_check_r.py`, `tools/test_flow_benchmark_r.py`,
`chap38R_plan.json`, `chap38R_results.json`, `chap38R_benchmark.png`;
`pilot/engine.py`; `launch_files/chap38R/`; video
`chap38R_flow_check_repaired.mp4` at the top of the repository.
