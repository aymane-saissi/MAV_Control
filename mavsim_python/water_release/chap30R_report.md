# Chapter 30-R: the estimation of chapter 30, repaired

Chapter 30 tried to work back, from a line of cards, the inputs nobody
recorded for eight field passes. It failed two of four marks, its own check
showed its error bars were too narrow, and a review found a leak in its
leave-one-out test. This rerun makes four repairs and judges them on cases
chapter 30 never used. Plan: `chap30R_plan.json`, fixed before any of the new
code was run.

**Five of six marks met.** The method's error bars are now honest. It still
does not predict a pass better than simply assuming 200 µm.

The verdicts of chapter 30 stand as recorded; this chapter does not replace
them. Everything here assumes the spray model is right, through its
surrogate, and every card reading had been seen before.

## The four repairs

1. **Leak.** For the leave-one-out prediction of a pass, the drop size, the
   scatter and the level of coverage now all come from the other three
   passes of that aircraft.
2. **Zero readings.** 51 of the 194 cards read exactly zero, and ten more a
   few hundredths of a percent. Chapter 30 treated a zero as an exact
   measurement, which rewards an explanation for every card it places where
   it expects nothing. Now a reading at or below 0.05 % is "below detection"
   and enters as a probability. A small background level is also allowed, so
   a stray reading outside the surrogate's finite tails is not punished
   without limit.
3. **Surrogate error.** The likelihood at each trial setting is averaged
   over eight draws from the surrogate's own spread.
4. **Recalibration.** A tempering factor, chosen on 59 calibration cases and
   then frozen. It came out as 1: no recalibration was needed.

The surrogate is the twelve-input one of chapter 33. Code:
`water_release/infer_inputs_r.py`, `tools/test_inference_r.py`.

## Results

| mark | result | verdict |
|---|---|---|
| R1 on 80 held-out made-up card lines, truth inside the 90 % interval on 80 to 97 % | drop size 88 %, centre 94 % | met |
| R2 intervals still say something: median width at most 150 µm, median error at most 40 µm | 120 µm and 25 µm | met |
| R3 repairs 2 and 3 add at least 10 points of drop-size coverage before recalibration | 68 % to 88 % | met |
| R4 measured W80 inside the interval predicted from the other three passes, on 6 of 8 | 6 of 8 | met |
| R5 those predictions no worse than assuming 200 µm (4.55 m) | 6.05 m | **not met** |
| R6 80 to 97 % of cards inside their 90 % predictive intervals | 96 % | met |

![results](chap30R_inference.png)

## What each repair did

Made-up card lines from runs of the spray model itself, each with a hidden
drop size, wind side and flight-line offset. Truth inside the 90 % interval:

| | 59 calibration cases | 80 held-out cases |
|---|---|---|
| chapter 30's rule | drop size 81 %, centre 88 % | 68 %, 88 % |
| + zero readings repaired | 85 %, 90 % | 76 %, 90 % |
| + surrogate error | 92 %, 88 % | 88 %, 94 % |

On the held-out cases the zero-reading repair adds 8 points and the
surrogate's error another 12. The price is wider intervals: 120 µm instead
of 78 µm. The typical error of the point estimate hardly changes (25 µm
against 30 µm), so the repairs fix the error bars, not the estimate.

Two things to read with care:

- Chapter 30 reported 65 % for its own rule. Here the same rule gets 81 % on
  the calibration cases, which are the same sixty spray-model runs. The
  difference is the surrogate (chapter 33's, which uses the true median),
  the 1° angle grid and different random cards. On the held-out cases, which
  vary the spectrum spread and head layout, the old rule is back at 68 %.
- 11 of the 80 held-out intervals end at 300 µm, the edge of the grid. Of the
  ten misses, seven are true drop sizes below 160 µm.

**The recalibration step chose a factor of 1.** I had expected about 0.5. On
the held-out cases a smaller factor would have raised coverage further (94 %
at 0.65) at the cost of intervals nearly as wide as the prior; the rule fixed
beforehand did not ask for it.

## The real passes

| | chapter 30 | 30-R |
|---|---|---|
| M-18B median drop size (90 %) | 210 µm (170 to 220) | 205 µm (175 to 225) |
| Thrush 510G | 230 µm (185 to 295) | 280 µm (230 to 300) |
| card-to-card scatter | 60 % | 50 % |
| leave one out: measured width inside the predicted interval | 4 of 8 | 6 of 8 |
| leave one out: median error of the predicted width | 4.48 m | 6.05 m |
| leave one out: median interval width | 10.9 m | 12.7 m |

**The aircraft intervals did not widen**, though each single pass's did. I
had expected the M-18B to widen to about 150 to 250 µm. Multiplying four
passes together still gives a narrow answer, and nothing in this chapter
tests that product: the made-up cases are all single passes. The four
passes of each aircraft also disagree when taken alone (Thrush pass 3:
125 to 205 µm; passes 2 and 4: above 215 µm), which says "one drop size per
aircraft" or the spray model is wrong somewhere. The Thrush's answer sits
against the 300 µm edge of the grid.

**The aircraft-level curves are jagged** (see the figure). The eight draws of
the surrogate are independent at each grid point, so the averaged likelihood
is noisy from one drop size to the next, and a product of four passes
amplifies that. The intervals for the two aircraft should be read as rough.

**Leave one out (R4, R5).** Two more passes now fall inside their intervals,
because the intervals are 17 % wider, not because the predictions are
better: the median error went up, from 4.5 to 6.1 m, and is worse than
assuming 200 µm on five of the eight passes. Estimating drop size from three
passes still does not help predict the fourth. This is the same conclusion
as chapter 30, now with honest error bars.

**Sensitivity.** The drop-size estimate still moves with what nobody
recorded:

| assumption changed | M-18B (µm) | Thrush (µm) |
|---|---|---|
| as run | 175 – 205 – 225 | 230 – 280 – 300 |
| mass 15 % lower | 100 – 185 – 215 | 200 – 230 – 295 |
| mass 15 % higher | 195 – 220 – 230 | 265 – 290 – 300 |
| outer head at 0.65 of the half span | 150 – 175 – 210 | 195 – 230 – 295 |
| outer head at 0.90 | 155 – 215 – 240 | 230 – 280 – 300 |
| spectrum spread 2.2 | 145 – 160 – 185 | 200 – 210 – 265 |
| spectrum spread 4.2 | 180 – 210 – 245 | 255 – 290 – 300 |

The spectrum spread moves the answer as much as the mass does. Chapter 33
found the spread hardly changes the width of the pattern on average; here it
matters because the estimate rests on the shape of the pattern, not only its
width.

One pass (Thrush pass 1, 4.6 °C) is outside the surrogate's trained
temperature range, which starts at 5 °C.

## Expectations recorded beforehand

- R3 "met, 10 to 20 points, but short of 80 %, so t near 0.5": the gain was
  20 points and reached 88 %; no tempering was chosen. Half right.
- R1, R2 met, width near 120 µm: right.
- R4 "doubtful, 5 or 6 of 8": 6, met.
- R5 "doubtful, about equal": worse than equal. Not met.
- R6 "doubtful, may exceed 97 %": 96 %, met by a point.
- "M-18B interval widens to roughly 150 to 250": wrong, it stayed at 175 to
  225.
- "Outer head position moves the estimate by tens of µm": right.

## Limits

- The error bars are checked for one pass at a time. The product over an
  aircraft's four passes is not checked and is visibly noisy.
- The made-up cards are generated with the same error model the method
  assumes (scatter of 50 %, readings cut at zero). Real cards may scatter
  differently.
- The fitted level of coverage ignores the censoring of low cards; it is an
  approximation.
- The surrogate's draws include the run-to-run noise of a 20,000-drop
  physics run, which is right for the made-up cases and somewhat generous
  for the field.
- A wrong spray model is outside everything tested here.

## Reproduce

    python tools/test_inference_r.py           # about 40 minutes on 4 cores
    python launch_files/chap30R/mavsim_chap30R.py
    python -m pytest tests
