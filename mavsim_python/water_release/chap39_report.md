# Chapter 39: a better flow detector, hand-written and learned

Chapter 42 found faults that are in the recorder's readings and are not
listed by the site's check, mostly at one reading a second and for runs
that shut off early. This chapter tried to close that gap with two new
detectors built on seven new measures of a spray run: hand-written rules,
and a learned detector (a logistic regression) that names the measures
that moved it. Both were judged against the present check on chapter 42's
benchmark, trial for trial. Plan: `chap39_plan.json`, fixed before the
code. Code: `water_release/flow_detect.py`, `tools/test_flow_detect.py`.

**Seven marks, one met.** Neither new detector beats the present check.
I expected four to be met.

The site keeps the present check. Nothing in it was changed.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| D1 at one reading a second, the better new detector lists 15 points more of the clear faults that are in the record | present 87 %; rules 81 %; learned 85 % | **not met** |
| D2 no more than 5 % of good runs listed on any recorder, and within 1 point of the present check overall | 13 to 15 % on a sampling recorder read once a second; 1.9 % overall against 0.6 % | **not met** |
| D3 at 0.4 s and faster, no family more than 3 points below the present check; 90 % of 1 s early shut-offs at 0.4 s | late openings 20 points lower; early shut-offs 58 % (present 69 %) | **not met** |
| D4 the recorded jobs: run 42 and the three no-flow runs, at most two others; at most one on the 2018 job | both list those four and run 19; nothing on 2018 | met |
| D5 jobs from chapter 38's generator, nothing planted: at most 5 % listed overall, 10 % at any interval | 2.8 and 3.1 % overall; 11 and 10 % at one reading a second | **not met** |
| D6 the first measure named matches the fault in 80 % of listings | rules 47 %; learned 69 % | **not met** |
| D7 the learned detector lists 5 points more than the rules | 4.4 points | **not met** |

![curves](chap39_detectors.png)

## What worked

Three of the measures did what they were built for. A level taken from
steady readings, a slope and a spread do not depend on when the switch
was thrown, and with them the learned detector lists, at one reading a
second:

| fault | present check | rules | learned |
|---|---|---|---|
| steady loss of 5 % | 29 % | 8 % | 69 % |
| steady loss of 10 % | 81 % | 67 % | 100 % |
| ramp down to 85 % | 57 % | 76 % | 100 % |
| 20 % swing, 2 s period | 72 % | 87 % | 92 % |
| 40 % swing, 2 s period | 78 % | 87 % | 92 % |

At 0.4 s the learned detector lists 96 % of 5 % losses, where the
present check lists 40 %.

## What did not

The two timing measures, "start" and "end", are the time at which the
flow passes half its usual level, interpolated between two readings and
counted from the first or last spraying reading. At one reading a second
they are not stable.

- **Sampling recorder:** most good runs give nearly the same value, so
  the scatter the job credits itself with is about 0.1 s; but a run
  whose switch falls just before a reading gives a value half a second
  off. All 47 false alarms of the rules on the benchmark's 320 good runs
  came from these two measures.
- **Averaging recorder:** the scatter credited is about 0.3 s, and a
  shift of a whole second is then three scatters, under the critical
  value. A run opening a second late is listed 1 to 16 % of the time,
  against 62 % by the present check.

The second cause is mine too: one critical value for all seven measures,
set by the worst-behaved of them (6.5 scatters), is far stricter than the
well-behaved ones need. That is why the rules list fewer 10 % losses than
the present check although their level measure is better.

## Learned against hand-written

The learned detector was better than the rules almost everywhere, by 4.4
points at one reading a second, because it adds measures up where the
rules ask each one to clear a bar alone. It did not make up for two bad
measures, and it gave the same false alarms. Its weights are plain:
level 0.72, dip 0.56, spread 0.55, low2 0.50, start 0.46, end 0.39,
slope 0.07.

On saying why: the learned detector named the expected measure first in
69 % of listings and the rules in 47 %. The rules name the measure with
the largest z, and for a stop that is often the spread, not the dip; the
mark counted that as wrong. A reader told "unsteady" for a half-second
stop has not been misled much, but the mark was the mark.

So the answer to "would AI do better?" is, on this evidence: a simple
learned model does a little better than hand rules on the same measures,
and neither is better than its measures. The work is in the measures.

## What was expected, written beforehand

- D1 met, "timing measures should lift late openings and early
  shut-offs well above 50 % and 35 %": wrong. They lowered them.
- D2 met, "perhaps 1 to 4 % on the test jobs": right overall (1.9 %),
  wrong where it mattered: 13 to 15 % on one recorder.
- D3 met: wrong.
- D4 "the mark I trust least": it was the one that was met.
- D5 doubtful at one reading a second: not met there, as feared.
- D6 met for the rules: wrong; the rules did worse than the learned
  detector.
- D7 not met, "the gain is in the measures, not in the learning": the
  mark was not met, as expected; the learned detector was nonetheless
  the better of the two.

## A deviation from the plan

The rules' critical value was to be set so that 1.5 % of good training
runs are listed. It was set on the z-scores alone, before the test of
"a size that matters" is applied, which lists fewer; so the rules are a
little stricter than planned. This favours the present check in D1 and
the rules in D2. It does not change a verdict: the false alarms that
broke D2 pass both tests.

## What a rerun should do (not done here)

- Keep level, slope, spread, dip and low2; drop the interpolated
  crossing times and keep the present check's edge measures for faults
  of timing.
- A critical value for each measure, or the learned score, and set per
  recorder interval, not once for all.
- Judge it on jobs the detector has not been tuned on: these results
  were looked at, so the benchmark's seeds are spent for this purpose.

It should also wait, as the roadmap says, for operators' own data: every
job here comes from one generator, and D5 shows the new detectors are
less at home on another.

## Limits

- Trained and tested on made-up jobs from one generator and one recorder
  model; only D4 and D5 look outside it.
- No model beyond a logistic regression was tried. None is installed,
  and one that cannot say why it listed a run was ruled out beforehand.
- 96 trials a cell.

## Files

`water_release/flow_detect.py`, `tools/test_flow_detect.py`,
`chap39_plan.json`, `chap39_model.json`, `chap39_results.json`,
`chap39_detectors.png`; `launch_files/chap39/`; video
`chap39_three_detectors.mp4` at the top of the repository.
