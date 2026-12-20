# Chapter 36: the sideways error on field cards, and how far a whole-field map can be relied on

On the eight field passes of Zhang et al. the cards' centre sits up to 18 m
from the flight line, further than the spray model puts it. Chapter 34-R
allowed 15 m either way for that and called it an admission, not a repair.
This chapter asks what could cause the shift, and what it does to a map of
a whole field. Plan: `chap36_plan.json`, fixed before any run.

**Five marks, two met.**

- A crossing wind larger than stated predicts a pass from the aircraft's
  other three better than anything else tried. But for the M-18B it needs
  the wind fully across the track, which the record rules out, and it is
  still short on three passes of four.
- The cards cannot tell a wind from a track offset.
- For a whole field, the unexplained sideways error limits a cell-by-cell
  map more than the missing records do.

No cause is established here. There is no track and no wind at the cards.

## Found in review (redone in chapter 36-R)

The settled shares of part B (11 %, 17 %, 25 %) came from single runs of
40 draws and move with the random seed. Pooled to 640 draws they are 3 %,
4 % and 16 %; the 42 % and 80 % stand. See `chap36R_report.md`.

## Part A: the shift

192 runs of the spray model (rotary atomizers, the settings of chapter 33):
each pass at seven crossing angles from 0 to 90° at the stated wind speed,
at 15° with the wind speed multiplied by 2, 3 and 5, and the seven angles
again for two other drop sizes. Code: `tools/test_lateral_shift.py`.

Four explanations, each with one free number per aircraft. That number is
fitted on the aircraft's other three passes; the centre of the pass left
out is then predicted.

| | measured centre | as stated | crossing angle | track offset | wind speed multiplied |
|---|---|---|---|---|---|
| M-18B 1 (0.9 m/s) | +4.8 | +1.4 | +3.5 | +10.0 | +4.4 |
| M-18B 2 (1.1 m/s) | +7.9 | +1.8 | +5.3 | +13.5 | +5.8 |
| M-18B 3 (1.4 m/s) | +13.6 | +1.8 | +6.0 | +11.4 | +6.6 |
| M-18B 4 (4.6 m/s) | +18.3 | +2.9 | +17.5 | +11.1 | +24.0 |
| Thrush 1 (1.3 m/s) | +1.0 | +1.6 | +0.9 | −1.0 | −1.5 |
| Thrush 2 (2.3 m/s) | +7.3 | +1.8 | −2.2 | −1.4 | −2.0 |
| Thrush 3 (3.0 m/s) | −7.3 | +1.9 | +1.8 | +2.6 | +3.4 |
| Thrush 4 (3.4 m/s) | −0.6 | +2.0 | +0.7 | +1.7 | −3.3 |
| **median error, m** | | 5.8 | **2.0** | 5.4 | 4.1 |
| largest error, m | | 15.4 | 9.6 | 9.9 | 10.7 |
| shape correlation, not re-centred (median) | | 0.49 | 0.63 | 0.58 | 0.57 |

![shift](chap36_shift.png)

| mark, set beforehand | result | verdict |
|---|---|---|
| L1 the best explanation predicts the centre left out to 4 m (median), and to half the error of the stated geometry | crossing angle: 2.0 m against 5.8 m | met |
| L2 wind and track offset can be told apart: one has the better shape on 6 of 8 passes left out | the wind on 5 of 8 | **not met** |
| L3 the angle the wind explanation needs is at most 45° for both aircraft | M-18B: 90°, the most there is; Thrush: 0° | **not met** |

**What L1 is worth.** It is met by the rule, and should be read with L3.
For the M-18B the fitted angle is 90° on every leave-one-out: the fit runs
into its limit. The median of 2.0 m is helped by three Thrush passes whose
centres are near zero, where any explanation that does little scores well.

**The M-18B.** Its four shifts grow with the stated wind speed (5, 8, 14,
18 m at 0.9, 1.1, 1.4, 4.6 m/s). A fixed track offset cannot do that, and
it predicts worst here (errors 2 to 7 m). A wind can. But with the wind
fully across the track at the stated speed the model puts the centre at
+3.5, +5.3, +6.0 and +17.5 m. Only pass 4 is reached. On passes 1 to 3, in
light wind, the model is short by 1 to 8 m whatever the wind direction.
The record says the flights were within 15° of the wind.

So for those passes one of these must be true, and perhaps more than one:

- the wind at the cards was stronger than the 0.9 to 1.4 m/s read at the
  airfield station (the multiplier fitted is 4.35, which is hard to
  believe as a steady wind but not as a gust during a ten-second pass);
- the aircraft was several metres to one side of the middle card, and
  further to that side on each later pass;
- the model carries the spray sideways too little in light wind.

The third is more likely than it looked in 28c-R, because turning the wind
to its most favourable direction no longer rescues the model. It is still
not shown.

**The Thrush.** Centres +1, +7, −7, −1 m with the wind "variable" and the
flights "adjusted to wind". Nothing with one number per aircraft predicts
passes 2 and 3 (errors 9 to 10 m for every explanation). The sign changes
between passes; a single cause cannot do that.

**Drop size** does not change the picture: with medians of 150 and 250 µm
the crossing angle is still best (2.5 and 3.2 m) and still needs 90°.

**The allowance.** If the crossing-angle explanation were adopted, the
error left over at the 90 % point would be 9.3 m. Since the explanation is
outside the record it is not adopted, and the 15 m of chapter 34-R stays.

## Part B: a whole field

The recorded AT-502B job with the fast model of chapter 35. Code:
`tools/test_field_reliability.py`.

| mark, set beforehand | result | verdict |
|---|---|---|
| F1 with and without the 15 m allowance, the share of the field below 70 % of the dose differs by less than 3 points | 18.8 % with, 15.4 % without: 3.4 points | **not met** |
| F2 recording wind and nozzle setup at least doubles the settled share of the field | 11 % to 25 % | met |

![field](chap36_field.png)

**A cell is settled** if at least 90 % of the draws put it in the same
class: below 70 % of the dose, 70 to 130 %, or above 130 %. Since the truth
for this flight is not known, three winds are made up (1.5 m/s along the
lanes, 3 m/s at 45°, 5 m/s across) with everything else at the middle of
the family, and the record is centred on each.

| recorded | along | at 45° | across | mean |
|---|---|---|---|---|
| track and flow only (what the log holds) | 11 % | 11 % | 11 % | 11 % |
| + wind (speed to 1 m/s, direction to 20°) | 15 % | 16 % | 22 % | 17 % |
| + nozzle setup | 26 % | 19 % | 31 % | 25 % |
| + height, weight, humidity, temperature | 48 % | 35 % | 45 % | 42 % |
| the same, without the 15 m sideways allowance (added afterwards, no mark) | 81 % | 81 % | 79 % | 80 % |

- **As the log stands, 11 % of the field can be classed at all**, nearly
  all of it "as asked". Nothing about under-dosing can be said cell by cell.
- **Each record helps**, and recording everything brings the settled share
  to 42 %.
- **The sideways allowance is the largest single obstacle.** Removing it,
  with everything recorded, takes the settled share from 42 % to 80 %. The
  lanes are 20 m apart; a pattern that may sit 15 m to either side cannot
  say which stripe is thin. This row was added after seeing the others.
- **Totals are steadier than places.** With everything recorded the share
  of the field below 70 % of the dose is 16 to 19 % at the middle and its
  90 % range is 11 to 16 points wide, against 23 points with nothing
  recorded. A statement about the field as a whole can be made long before
  a statement about a given cell.

**F1.** I expected a common sideways shift to move the map without changing
the amounts. It changes the under-dosed share by 3.4 points. The field has
edges and a 40 m strip that was not flown; spray shifted off the edge
lanes is lost from the treated area. Not met, by 0.4 of a point.

**Product leaving the field** does not follow the crosswind in the draw
(correlation 0.02): about 10 to 12 % of the product lands outside the
treated area in light and strong crosswind alike. With the sideways
allowance drawn independently of the wind, and a field with a long edge
for its area, geometry outweighs the wind here.

## Expectations recorded beforehand

| expectation | outcome |
|---|---|
| M-18B predicted to about 3 m by a crossing angle of 30 to 50° | errors 1 to 8 m; the angle is 90° and still short. **Wrong**: I thought a plausible angle would do |
| Thrush: nothing predicts it, errors about 6 m | right for passes 2 and 3 (9 to 10 m) |
| L1 doubtful, best is the crossing angle | met; best is the crossing angle |
| multipliers of 3 to 5 | 4.35 |
| L2 not met | right |
| L3 doubtful | not met, clearly |
| F1 met | **wrong**, by 0.4 of a point |
| F2 doubtful, about 30 % to 50 % | 11 % to 25 %: lower than I expected at both ends, but more than double |

## What to take from it

- The sideways error is not explained by the wind direction being wrong.
  On light-wind passes the model cannot reach the cards whatever the wind
  direction.
- To settle it needs what 28d would bring: the aircraft's track over the
  cards and a wind measured at the cards during the pass. With those, the
  three causes separate at once.
- Until then a whole-field map should be read for totals (how much of the
  field, how much product), not for the place of a stripe.
- For a customer, the order of what to record is: wind, nozzle setup,
  then height, weight and weather. None of it makes the map reliable cell
  by cell while the sideways error stands.

## Limits

- Eight passes, two aircraft, one site, rotary atomizers. Seen in nine
  chapters now.
- Part B's conditions above the first row are made up. The 15 m is borrowed
  from rotary-atomizer cards and applied to a model of hydraulic nozzles.
- "Settled" at 90 % of 40 draws turns on four draws; the shares are good
  to a few points.
- The model's patterns are rebuilt from 19 points and look jagged on a
  line of cards; the centres and shares used here do not depend on that.

## Reproduce

    python tools/test_lateral_shift.py       # 192 runs, about 25 minutes the first time; each run is saved
    python tools/test_field_reliability.py   # about 5 minutes
    python launch_files/chap36/mavsim_chap36.py
    python launch_files/chap36/mavsim_chap36_shift.py

Video: `chap36_sideways_error_and_field_map.mp4` at the top of the repository.
