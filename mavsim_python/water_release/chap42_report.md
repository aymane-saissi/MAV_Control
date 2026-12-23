# Chapter 42: what a recorder can show

A fault can be missed for two different reasons. It may not be in the
recorded readings at all, or it may be there and the check does not list
it. Chapter 38 could not tell these apart, and by tying every fault to
the first reading it made one case look impossible that is a matter of
chance (corrected in chapter 41-R).

Here faults are planted in continuous time, at random moments and
phases, and then read by a model of a recorder: every 0.1 to 1 second;
each reading either the flow at that instant ("sampled") or its mean
since the last reading ("averaged"); with jitter, lost rows and noise.
For every planted fault the job is recorded twice, with and without it,
at the same reading times and with the same noise, so that "is it in the
record at all?" has an answer. Plan: `chap42_plan.json`, fixed before
the code. Code: `water_release/recorder_bench.py`,
`tools/test_recorder_bench.py`. About 31,000 planted faults.

**Seven marks, four met.** Nothing in the check was changed.

Every job is made up, and so is the recorder. How real recorders take
their readings is not known to me; that is the first thing a pilot
should find out.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| W1 a 40 % swing with a 2 s period, sampled once a second at random phase: found in 60 to 90 % | 84 % (76 to 90); in the record 97 % | met |
| W2 a stop of length d, sampled: in the record within 8 points of min(1, d / interval), for every d and interval | 15 of 16 cells within 5 points; one off by 14 | **not met** |
| W3 averaged readings: every stop of 0.25 s or more in the record 95 % of the time | 100 % in every cell | met |
| W4 never more found than is in the record, plus the false-alarm rate, plus 5 points | no cell above | met |
| W5 at 0.4 s and faster, of the clear faults in the record at least 90 % found, in every family | shutting early 82 to 87 %; every other family 95 % or more | **not met** |
| W6 with nothing planted, at most 5 % of runs listed in any of the eight base recorders | at most 3.1 % (once a second, sampled) | met |
| W7 jitter of 30 % of the interval, and 5 % of rows lost: false alarms at most 10 %, clear faults within 10 points of the base, at 0.4 and 1.0 s | fine at 0.4 s; at 1.0 s with jitter a 1 s stop is found 16 points less often | **not met** |

![curves](chap42_recorder.png)

W2 was badly set: 96 trials resolve a share to about 10 points either
way, and the mark allowed 8. Added afterwards, without a mark: the same
four cells with about 3,000 trials each give 62.1 % against a law of
62.5, 100 against 100, 24.8 against 25 and 50.1 against 50. The law
holds; the cell that missed was chance.

## Not in the record, in the record but not listed, listed

Per cent of trials, in that order. They can add to 101 where a run was
listed that the fault did not touch.

| fault | every 0.4 s, sampled | every 1 s, sampled | every 1 s, averaged |
|---|---|---|---|
| steady loss of 10 % | 0 / 0 / 100 | 0 / 20 / 80 | 0 / 19 / 81 |
| steady loss of 25 % | 0 / 0 / 100 | 0 / 0 / 100 | 0 / 0 / 100 |
| opens 1 s late | 0 / 0 / 100 | 0 / 50 / 50 | 0 / 38 / 62 |
| shuts 1 s early | 0 / 31 / 69 | 0 / 65 / 35 | 0 / 50 / 50 |
| stop of 0.5 s | 0 / 0 / 100 | 36 / 0 / 65 | 0 / 0 / 100 |
| stop of 1 s | 0 / 0 / 100 | 0 / 0 / 100 | 0 / 0 / 100 |
| half flow for 2 s | 0 / 0 / 100 | 0 / 0 / 100 | 0 / 0 / 100 |
| 40 % swing, 2 s period | 0 / 0 / 100 | 3 / 12 / 84 | 0 / 28 / 72 |
| 40 % swing, 1 s period | 0 / 0 / 100 | 3 / 5 / 93 | 9 / 91 / 0 |
| ramp down to 70 % | 0 / 0 / 100 | 0 / 0 / 100 | 0 / 2 / 98 |

## What this says

**1. A sampling recorder loses a short stop; an averaging one does not.**
A stop shorter than the interval falls wholly between two sampled
readings with chance 1 − (length / interval), and then leaves no trace:
half a second at one reading a second is lost half the time. A recorder
that averages since its last reading keeps every such stop in its
numbers, and the check lists it. What a recorder does between two
readings matters more than how often it reads.

**2. A swing is hidden only at particular phases, and they differ.**
Read once a second, a 2 s swing is invisible to a sampling recorder only
when the readings fall on its zero crossings (found 2 % there, 97 % at
every other phase tried), and to an averaging recorder only a
quarter-cycle from there (1 %, against 96 %). At random phase: 84 % and
72 %. Chapter 38 had planted every swing on the one blind phase.

**3. When the swing's period equals the interval, the two recorders fail
in opposite ways.** The sampling recorder reads the same point of every
cycle and reports a steady offset: the run is listed (93 %), but as a
loss or gain of volume, which is the wrong description. The averaging
recorder reads the mean of exactly one cycle and reports nothing (0 %).

**4. At one reading a second, most of what is missed is in the record.**
A steady loss of 10 % is in the record every time and listed 80 % of the
time; opening a second late, 100 % and 50 %; shutting a second early,
100 % and 35 %. The check is holding back there (chapter 38-R widened its
lines to stop false alarms), the recorder is not hiding these faults.
That gap is the room a better detector has, and the honest place to try
one: any method, learned or not, can be scored against "in the record"
on this benchmark.

**5. Shutting early is the check's weak fault at any rate.** At 0.4 s it
is always in the record and found 69 % of the time for 1 s.

**6. Jitter and lost rows matter only at the slow end.** At 0.4 s, jitter
of 30 % of the interval, 5 % of rows lost and noise from 0.5 to 5 % leave
false alarms under 2 % and detection unchanged. At 1.0 s false alarms
reach 10 % with a jitter of 10 % of the interval and with 20 % of rows
lost, and a 1 s stop is found 16 points less often with 30 % jitter.

## What was expected, written beforehand

- W1 met, about 75 %: met, at 84 %.
- W2 met, "it is geometry": the geometry is right; the mark was not
  met, because I gave it a tolerance finer than its trials.
- W3, W4, W6 met: right.
- W5 "not met for swings, perhaps met after all; doubtful for shutting
  early": swings were met; shutting early was the one that failed.
- W7 "not met at 1.0 s with rows lost, since two lost rows split a run":
  not met, but for the other reason. Lost rows at 5 % passed; jitter
  failed.
- "Averaged readings make a 2 s swing at one reading a second much
  weaker but not invisible; a 1 s swing averaged over a second
  vanishes": both right.

## The site

The caution shown for a file read about once a second now gives these
measured figures in place of chapter 38-R's.

## Limits

- The recorder is a model with two kinds of reading. Real ones may
  filter, round, repeat a value or timestamp on a different clock.
  Nothing here says which kind a given recorder is.
- "In the record" is what a detector could see that knew the fault-free
  readings exactly. None does. It is an upper bound, and a generous one
  for small steady losses, which are "in the record" long before anyone
  could tell them from a run that is simply a little low.
- The jitter model gives a reading that would precede the last one the
  same time as it: 0.9 % of rows at 30 % jitter have a repeated time.
  Recorded jobs do contain repeated times, but this was not designed.
- One fault at a time, on a tidy made-up job.
- 96 trials a cell: a share near 50 % is known to about 10 points either
  way. The intervals are in `chap42_results.json`.

## Files

`water_release/recorder_bench.py`, `tools/test_recorder_bench.py`,
`chap42_plan.json`, `chap42_results.json`, `chap42_recorder.png`;
`launch_files/chap42/`; video `chap42_what_a_recorder_can_show.mp4` at
the top of the repository.
