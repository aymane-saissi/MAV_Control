# Chapter 38: a benchmark of the flow check

Chapter 37 repaired its rule on the one job it was tested on, with six
faults planted by hand. This chapter measures the same rule, unchanged, on
faults of thirteen kinds and forty-four sizes, on a recorded job and on
sixteen made-up jobs whose recorders read every 0.1 to 1 second: 6,682
planted faults in all. Plan: `chap38_plan.json`, fixed before any of it
was run. Code: `water_release/flow_benchmark.py`,
`tools/test_flow_benchmark.py`.

**Seven marks, two met.** The check does what chapter 37 claimed on the
kinds of fault it was written for. It fails on three things the plan
asked about: unsteady flow, recorders that read once a second, and a
fault on one of the runs the usual flow is learned from. Nothing in the
rule was changed after the results; the pilot site now carries three
cautions, and repairs are left to a rerun with its own marks.

The flow check reads the recorder alone. The faults are planted; the
made-up jobs are inventions that test the rule's arithmetic against
sampling and noise, not against real recorders.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| B1 made-up jobs with no fault: no more than 5 % of runs listed overall, 10 % at any recorder interval | 4.8 % overall; 0, 0, 1.5 % at 0.1, 0.2, 0.4 s; **17.6 % at 1.0 s** | **not met** |
| B2 recorded job: every family's clear faults found in at least 90 % of runs | eleven families 92 to 100 %; **flow swinging by 40 %: 2 %** | **not met** |
| B3 the same on made-up jobs, at every interval | swinging flow 0 to 13 %; shutting early 89.6 % at 0.2 s; all else 92 % or more | **not met** |
| B4 a planted fault makes another run listed in no more than 1 % of cases | 0 of 6,682 | met |
| B5 no flow and blank readings named right in 95 %; no other clear fault given those names in more than 1 % | named right 100 %; **5.8 % of other clear faults called "no flow"** | **not met** |
| B6 negligible changes listed in no more than 10 % of cases | recorded 2.1 %; made-up 7.3 % | met |
| B7 a clear fault in a learning run is listed in 90 % of cases, and no more than 10 % of other runs become listed | listed only when it is no flow (1 kind of 4); **other runs listed: 19 to 22 % on average, up to 86 %** | **not met** |

![curves](chap38_benchmark.png)

## What the check finds, and from what size

Share of the 56 to 58 ordinary runs of the recorded job in which the
fault was listed:

| fault | sizes tried | listed | found 9 times in 10 from |
|---|---|---|---|
| low throughout | 2, 3, 5, 7.5, 10, 15, 25 % | 5, 18, 68, 98, 100, 100, 100 % | 7.5 % |
| high throughout | 2, 5, 10, 20 % | 2, 32, 100, 100 % | 10 % |
| opens late | 0.1, 0.25, 0.5, 1, 2 s | 0, 11, 75, 100, 100 % | 1 s |
| shuts early | 0.1, 0.5, 1, 2 s | 4, 64, 84, 100 % | 2 s |
| shuts late | 0.1, 0.5, 1, 2 s | 0, 63, 95, 95 % | 1 s |
| dip to half | 0.5, 1, 2, 4 s | 9, 100, 100, 100 % | 1 s |
| dip to zero | 0.5, 1, 2 s | 98, 100, 100 % | 0.5 s |
| 4 s at 80 % | | 93 % | |
| ramp down, ending at | 85, 70, 50 % | 96, 100, 100 % | 85 % |
| swinging, 2 s period | ±10, 20, 40 % | 0, 0, 2 % | never |
| readings blank, share of rows | 10, 30, 60 % | 98, 100, 100 % | 10 % |
| readings blank on end | 1, 3 s | 100, 100 % | 1 s |
| no flow | | 100 % | |

On the 2018 AT-502B job (6 later runs, nothing listed without a fault)
the pattern is the same: every clear fault found except swinging flow.

Read as a customer would: a steady loss of 7.5 % or more, a second lost
at either end of a run, any stop, and any gap in the readings are found
almost every time. A loss of 5 % is found two times in three, and a loss
of 3 % one time in six: the check does not see small losses, and it is
not meant to.

## Where it fails

**Unsteady flow.** A flow swinging by 40 % around the right mean leaves
the volume unchanged and never stays below 80 % for 2 s. None of the
rule's five measures looks at steadiness. This was expected.

**A recorder reading once a second.** With no fault at all, 12 of 68
runs are listed, most of them for volume. A run's start and end are then
known only to the second, which on an 8 to 25 s run is 4 to 12 % of its
volume; the 5 % line is inside that. At 0.4 s and faster the false
alarms are 0 to 1.5 %.

**A fault on a learning run.** The usual flow is learned from the first
three ordinary runs, and those runs are never listed. That was known and
the mark was expected to fail. What was not expected is the damage: a
learning run that is 10 % low teaches the check a "usual" that is too
low, and the good runs after it are listed as too high. On the recorded
job, with run 1 made 10 % low, 54 of the 58 other runs are listed
("volume +8 %"), every one of them false. Across all jobs a fifth of the
other runs become listed on average.

**The name "no flow".** A stop of 2 s in the middle of a run is called
"no flow" (51 of 56 cases), because the rule says no flow for 2 s on end
is no flow. The mark assumed that name was kept for a whole run. The
name is defensible; the mark as written is not met.

Without a mark, and found while building the made-up jobs: if the file
gives the flow asked for as zero between runs (the recorded job gives it
throughout), the flow tailing off after shut-off is counted as extra and
about a quarter of ordinary runs are listed (22 to 29 %). A visitor's
upload could well be written that way.

## Precision and recall, without a mark

Recall on clear faults, families weighted equally: 91 % on the recorded
job and 91 % on made-up jobs (swinging flow is the missing twelfth). False
alarms: 0 of 58 on the recorded job, which is the job the rule was
repaired on; 4.8 % on made-up jobs.

| if clear faults are | precision, recorded job | precision, made-up jobs |
|---|---|---|
| 1 run in 20 | 100 % | 50 % |
| 1 run in 5 | 100 % | 83 % |

The recorded column flatters the rule for the reason just given. The
made-up column says what a 5 % false-alarm rate means when faults are
rare: half of what is listed is nothing.

## What was expected, written beforehand

- B1 "more than 10 % at 1.0 s, under 5 % elsewhere": right.
- B2 "swings missed, all else met": right.
- B3 "not met, for swings and at 1.0 s": half right. Swings, yes; but
  the other shortfall is shutting early at 0.2 s (89.6 %), and at 1.0 s
  the clear faults were found.
- B4 met: right.
- B5 met: wrong. I had not thought of a 2 s stop being named "no flow".
- B6 met on the recorded job, doubtful on made-up: met on both.
- B7 not met: right. "Without making other runs listed": wrong, and
  this is the most useful thing the chapter found.
- Smallest fault found nine times in ten: low by about 7.5 % (right);
  opening late by about 0.5 s (wrong: 1 s).

## Deviation from the plan

B7 on the 2024 job: the faults went into run 1, not run 2. Run 2 lasts
5.8 s and the faults need 6 s. The test stopped on this before printing
any result.

## What changed on the pilot site

The rule is the same. The flow findings now come with up to three
cautions, each taken from this chapter: readings slower than every 0.5 s;
asked flow zero between runs; and, always, which runs the usual flow was
learned from and that a fault there is not listed.

## What a rerun should try (not done here)

- Learn the usual flow from all ordinary runs by medians, and check the
  first runs like the rest.
- A measure of unsteadiness: the spread of the reported flow in steady
  spraying against the spread in the learning runs.
- A volume line that widens with the recorder interval.
- Compare flow after shut-off with the table whatever the asked flow is.

Each would be judged on the same benchmark, with marks fixed first. A
learned classifier (proposed as chapter 39) is not called for by these
results: every failure here has a plain cause and a plain remedy.

## Limits

- One recorded job carries nearly all the recorded evidence, and the
  rule was repaired on it.
- The made-up jobs are a first-order flow with noise. Real recorders
  drop rows, repeat values and round; none of that is here.
- "Clear" and "negligible" are choices made beforehand, not measurements
  of what matters agronomically.
- One fault at a time. Two in one run, or the same fault on every run
  (which the check would learn as usual), were not tried.

## Files

`water_release/flow_benchmark.py`, `tools/test_flow_benchmark.py`,
`chap38_plan.json`, `chap38_results.json`, `chap38_benchmark.png`;
`pilot/engine.py` (`flow_cautions`); `launch_files/chap38/`; video
`chap38_flow_check_benchmark.mp4` at the top of the repository.
