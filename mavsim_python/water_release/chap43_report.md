# Chapter 43: the spray in the replay is the spray model's own, in a farm world

In the site's 3D replay the dose on the ground has always been the spray
model's. The mist behind the aircraft was not: it was a random puff,
scaled by the flow, put there to look right. It was the one thing in the
replay shown only for effect. This chapter replaces it with what the
model computes, and rebuilds the scenery so the replay looks like
farmland while still saying that it is not the real place.

Plan: `chap43_plan.json`, fixed before the code. Code: `pilot/engine.py`
(`spray_model`, `plume_paths`, `plume`), `pilot/static/workspace.js`.
Check: `pilot/check_43.py`. Results: `chap43_results.json`.

**Seven marks, seven met.** Whether the world looks good is not a mark;
it is for the owner of the site to judge from the screenshots and video.

## What is drawn now

For each review the spray model itself (`spray_boom.spray`: drop sizes
from the spectrum, drag, the wind, the wake of the wing, evaporation) is
run once at the middle of every input's range, called exactly as the
fast model's training runs called it, with the drops' positions kept.
The paths of 400 drops, chosen in proportion to the volume they
carry, go to the browser (265 kB). A point drawn at age *a* behind the
aircraft is at the place the model put that drop at age *a*, set down
where the aircraft was *a* seconds earlier and turned to its heading
then. A drop that has landed is no longer drawn; the ground map shows
it. Nothing is drawn at random: the page's script no longer calls a
random number at all, and the same review always draws the same drops.

The number of drops follows the recorder: a drop is drawn only if the
spray switch was on when it left the boom, and in proportion to the flow
reported then over the flow asked for. A recorder-only review (chapter
41), for which no spray model is run, draws no drops.

With the drops true to scale the aircraft is now drawn at its true size
(it was at twice its size) with the boom at the height the model
released from.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| V1 the call that makes the plume gives the same landed share as the training code for the same inputs, to 12 places | 0.971522 both; difference 0e+00 | met |
| V2 in a browser, 200 drops drawn are within 0.1 m of the model's path placed on the track | 400 drops; furthest 8 mm, the rounding used to send them | met |
| V3 the plume lands with its centre within 3 m of the fast model's pattern and its 80 % width within 25 % | centre 6.5 m against 6.4 m; width 20.3 m against 18.8 m (+8 %) | met |
| V4 further sideways in more wind; longer in the air from a higher boom | at 3 s: 3.8, 10.3, 18.5 m at 1, 3.25, 6 m/s; half the volume down by 1.0 s from 2 m and 3.1 s from 6 m | met |
| V5 at 30 % flow, 20 to 40 % of the drops; none on a run with no flow; none in a recorder-only review | 28 % of the drops where the recorder reports 30 %; 0 on the dead run (19248 counted the same way on the next); no plume in the recorder-only result or page | met |
| V6 the same side flown out and back; wind from the west drifts east | 14.3 m and 12.5 m to the same side; 14.3 m east, 0.5 m north | met |
| V7 no more than 15 s longer; no script errors; tests pass; the caption says what is invented and what the plume is drawn for | 1.1 s longer on the last run of the check (5.1 to 6.2 s); 1.1 and 3.9 s on the two before; no errors in four pages; 31 passed | met |

The figures of the review itself (shares, map, ledger) are unchanged.

## What went wrong on the way

- **V5 failed on the first run of the check, and the fault was in the
  check.** Its "30 % flow" window was every row of run 15 below half
  flow, which includes the ordinary rise at the start of the run; the
  recorder averaged 77 % over that window and 79 % of the drops were
  drawn. The window was narrowed to leave out 2 s at each end of the
  run. The page was not changed. The mark as written ("during the 2 s
  at 30 % flow") is what is now measured.
- **A hook added for the video recorder stopped the page loading.** It
  was caught when the recording failed, before anything was deployed.
  The site's tests did not run the page's script at all; one now opens
  the workspace in a real browser and fails on any script error.
- **From far away the dose map vanished.** Found in the last scene of
  the video: a 40 km ground plane put under the fields was drawn over
  them from some directions, hiding the crop and the map. It is now
  smaller, in pieces, and 4 m below the fields. No mark covers this; it
  was seen, not measured, and the tests do not look at pixels.
- **The first scenery was thirteen times slower** than the old one in a
  browser without a graphics card (4 frames a second against 52),
  almost all of it trees. They are now simpler and only near the field;
  it runs at about 16. A machine that cannot keep 18 frames a second
  loses the shadows after a few seconds. No real graphics card was
  available to me to measure on.

## Expectations, recorded beforehand

V1, V2, V4, V5, V7 expected met: they were (V7 expected "about 10 s
longer"; it is 1 to 4 s). V3 I called doubtful, expecting the width to
miss with so few drops: it passed, +8 %. V6 I expected met but said
the sign conventions were where I was most likely to slip: no slip.

## The farm world

Built in code; nothing is fetched and no map provider is contacted, so
a field's location never leaves the site. The treated field has crop
rows along the lanes and a sprayer's wheelings; round it are fields of
other crops, stubble and bare soil with uneven growth, hedges and tree
lines on some boundaries, farm tracks, and one farmyard with barns and
silos. The sky is shaded from haze at the horizon to blue overhead with
the sun and clouds in it; the sun casts shadows. The aircraft has a
fuselage, tapered wings, a tail, wheels, a propeller disc and a boom
with nozzles at the length the review was run for. It is of no
particular make.

## Limits

- **One set of conditions.** The drops are for the middle of every
  range. The dose map covers the ranges (40 sets of conditions); the
  drops do not. Where conditions are guesses, so is the plume.
- **The wind's direction is usually not recorded.** Then the plume is
  drawn for a wind straight across the lanes, and the caption says so.
  It could as well be along them.
- **Steady conditions.** One model run at one speed, height and wind is
  replayed along the whole track: no gusts, and nothing different in
  the turns or where the aircraft climbs.
- **400 paths, reused.** The points on screen repeat the same paths
  at different places along the track. The picture is of where drops
  go, not a count of them.
- **The plume's own run stops following a drop** 85 m downwind at this
  wind (the training runs follow to 600 m); the furthest fine drops
  simply leave the picture after 12 s.
- **The scenery is invented.** A good-looking field is not evidence
  about the real one. The caption and the badge keep saying
  "simulation" and "surroundings invented".
- Not done: real imagery or terrain, cities, drops in the desktop demos.
