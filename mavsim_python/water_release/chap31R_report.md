# Chapter 31-R: which measurement to ask for first, rerun

Chapter 31 asked which extra measurement would most reduce the error of the
estimate of chapter 30, and met none of its three marks. A review then found
two faults in the comparison itself: the "true" width at another condition
came from the surrogate even when the cards came from the spray model, and
the two versions of the experiment used different passes. This rerun repairs
both. Plan: `chap31R_plan.json`, fixed before any run.

**Three of four marks met.** Measuring the drop size is the one measurement
that clearly helps, for both targets, in both worlds. The order of the other
measurements is still noise.

The verdicts of chapter 31 stand as recorded; this chapter does not replace
them. Everything here is inside the spray model: no field measurement is
used, and nothing says the spray model itself is right.

## What changed

1. **Independent reference.** For every pass a separate run of the spray
   model (40,000 drops) is made at the reference condition with that pass's
   aircraft, weight, atomizers and true drop size. Its W80 is the true width
   elsewhere. Twenty were repeated with another seed: they differ by 0.12 m
   (rms), small beside the errors below.
2. **Matched worlds.** The same 139 passes are estimated twice. In the
   surrogate world the cards come from a draw of the surrogate; in the
   spray-model world they come from the run of the spray model. Card noise
   and instrument readings are the same random numbers in both.
3. **Repaired likelihood**, from chapter 30-R, on the twelve-input surrogate
   of chapter 33.

The passes are the test runs of chapters 29 and 33 (never used to train a
surrogate), without one whose true median is above 300 µm. Code:
`water_release/which_measurement_r.py`, `tools/test_measurements_r.py`.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| W1 same best single measurement in both worlds and rank correlation at least 0.7, for drop size and for width elsewhere | same best (drop size) for both; correlations 0.94 and 0.43 | **not met** |
| W2 on the spray model the best single measurement clearly reduces the error, for both | drop size: 55 % (43 to 66) and 37 % (22 to 50) | met |
| W3 on the spray model with the independent reference, weight and drop size together cut the error of the width elsewhere by at least 20 % | 33 % (22 to 47) | met |
| W4 nothing clearly worse than cards only; all four instruments within 10 % of the best single one | nothing clearly worse; all four equal to the best for drop size, 6 % behind for width | met |

![results](chap31R_measurements.png)

## The numbers

Median error, and its reduction against cards only with a 90 % range.
Positive is better.

**Median drop size** (cards only: 24.9 µm in the surrogate world, 24.1 µm in
the spray-model world)

| measurement added | surrogate world | spray-model world |
|---|---|---|
| aircraft weight to 2 % | 6 % (−3 to 17) | 8 % (−6 to 21) |
| drop size to 10 % | **60 % (52 to 69)** | **55 % (43 to 66)** |
| track to 1 m | 3 % (−7 to 14) | 0 % (−16 to 12) |
| wind direction to 3° | 3 % (−10 to 15) | 7 % (−8 to 14) |
| second card line | 24 % (10 to 35) | 17 % (−2 to 28) |
| cards twice as dense | 13 % (−3 to 30) | 7 % (−18 to 26) |
| weight and drop size | 59 % (49 to 66) | 61 % (47 to 68) |
| all four instruments | 64 % (55 to 70) | 55 % (45 to 66) |

**Width at another condition** (cards only: 1.63 m and 1.51 m)

| measurement added | surrogate world | spray-model world, independent reference |
|---|---|---|
| aircraft weight | −7 % (−22 to 6) | −6 % (−17 to 6) |
| drop size | **48 % (31 to 59)** | **37 % (22 to 50)** |
| track | 1 % (−19 to 18) | −13 % (−26 to 6) |
| wind direction | 2 % (−8 to 20) | −7 % (−20 to 16) |
| second card line | 14 % (−8 to 30) | −7 % (−22 to 17) |
| cards twice as dense | 3 % (−28 to 26) | 11 % (−22 to 33) |
| weight and drop size | 50 % (33 to 59) | 33 % (22 to 47) |
| all four instruments | 54 % (38 to 63) | 33 % (19 to 48) |

## What this says

**Ask for the drop size first.** It is the best single measurement for both
targets in both worlds, and the only one whose range stays clear of zero on
the spray model. It cuts the error in drop size by a little over half and
the error in the width predicted elsewhere by about a third.

**Weight adds nothing to it.** Chapter 31 reported that weight and drop size
together help predict the width elsewhere. They do (W3), but all of the gain
is the drop size: 37 % with drop size alone, 33 % with weight added. Weight
alone does not help either target.

**The rest cannot be ranked.** For the width elsewhere every other single
measurement has a range that includes zero in both worlds, and their order
changes between worlds (correlation 0.43). That is why W1 is not met, and it
is the same finding as chapter 31: beyond drop size there is no trustworthy
order. A second card line clearly helps the drop-size estimate in the
surrogate world (24 %); on the spray model its range just reaches zero.

**The two worlds now agree on the main result.** In chapter 31 they did not
(correlations −0.09 and 0.09 on two of three targets); part of that was the
different passes.

## How much the old reference flattered

The spray-model world scored again, but against the surrogate's width
instead of the independent run's, as chapter 31 did:

| reduction of the error in width elsewhere | surrogate's reference | independent reference |
|---|---|---|
| drop size | 55 % | 37 % |
| weight and drop size | 52 % | 33 % |
| all four instruments | 54 % | 33 % |

The reference that was not independent made the gains look 18 to 21 points
larger. Chapter 31's 58 % for weight and drop size should be read as about
a third.

The reason: at the reference condition the surrogate and the independent
runs differ by 1.16 m (rms; no bias, median 0.03 m), which is as large as the
error being measured. An estimate that knows the drop size lands on the
surrogate's width and so scores well against it; against the spray model it
keeps the surrogate's own error. With the drop size known the error stops
near 1 m, and no further instrument lowers it. The floor is the surrogate,
not the cards.

## The third target

How far the wind carried the pattern. Chapter 31 found this target badly
posed; it carries no mark here. Best single measurement: wind direction in
the surrogate world (29 %), track in the spray-model world (39 %); rank
correlation 0.6. All four instruments together: 52 % and 43 %.

## Expectations recorded beforehand

- Drop size wins clearly for the drop-size target, high correlation: right.
- W1 doubtful for the width, the single measurements being nearly tied:
  right, not met.
- W2 doubtful for the width: wrong. Drop size is a clear winner there.
- W3 met with 35 to 45 %: met, with 33 %, just under what I expected.
- W4 doubtful: wrong, met.
- The old reference flattered by 5 to 15 points: it was 18 to 21.

## Limits

- All inside the spray model. Whether a measured drop size helps predict a
  real pattern is the question of chapter 30-R's R5, which was not met.
- The assumed accuracies of the instruments (weight 2 %, drop size 10 %,
  track 1 m, wind direction 3°) are those of chapter 31 and are not
  measured.
- Spectrum spread, head count and outer head position were given to the
  estimator as known. Chapter 30-R showed the estimate moves with them.
- 139 passes; ranges of ±15 to 25 points on the smaller effects. A
  measurement worth less than about 15 % cannot be seen here.
- "Drop size to 10 %" means the median of the spectrum actually sprayed,
  which in the field needs a wind-tunnel or laser measurement of the same
  atomizer setting.

## Demo and video

`python launch_files/chap31R/mavsim_chap31R.py`;
`chap31R_which_measurement_rerun.mp4` at the top of the repository.
