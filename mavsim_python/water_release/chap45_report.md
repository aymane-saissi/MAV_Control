# Chapter 45: the farm world of the site's replay, in detail

Chapter 43 made the spray in the replay true and rebuilt the scenery,
but the scenery was plain. Chapter 44 showed how much detail drawn by
rule adds to real outlines. This chapter brings the site's farm world to
that standard. One thing differs from the cities: they are real
footprints, fetched once. A customer's field must not be looked up
anywhere, so the farm stays invented, and the caption keeps saying so.

Plan: `chap45_plan.json`, fixed before the code. Code:
`pilot/static/workspace.js`. Check: `pilot/check_45.py`. Results:
`chap45_results.json`.

**Five marks, three met.** One of the two failures is a mark I set
badly; the other is a real shortfall in speed, repaired afterwards to
about the bar and no further. Whether it looks good is not a mark.

## What is drawn now

- **Fields.** Every pixel works out which row of the crop it is on, so
  rows are sharp near the aircraft and fade to an even colour far off
  instead of shimmering. Wheelings every 24 m, a headland worked the
  other way, a bare margin, uneven growth. Seven kinds: a row crop,
  cereal, stubble, ploughed soil, mown grass, rape in flower, a young
  crop.
- **What stands on them.** Broadleaf trees with lumpy crowns, conifers,
  rows of poplars; hedges in short lengths of uneven height; up to three
  small woods; a stream in a grass strip; gravel tracks with ruts and a
  grass crown; a paved road with poles and wires; two farms, each with a
  house (windows, a door, a chimney), barns with doors, a shed, silos, a
  yard and a tractor; hills on the horizon.
- **What stays.** The track, the dose map and the drops (chapter 43);
  the ground under the job flat, as the spray model assumes; nothing
  fetched.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| D1 every request the workspace makes goes to the site's own address | 6 requests, none elsewhere | met |
| D2 switching the dose map off changes at least 2 % of the 3D view from behind, from the side and from 300 m up; at least 8 % from high up | 46 %, 46 %, 4.6 % | **not met** |
| D3 chapter 43's seven marks, run again | seven met | met |
| D4 without a graphics card: at least 9 frames a second with shadows on (13 before); at least 13 as a slow machine gets it | 8.3; 17.3 (the page dropped the shadows and three tenths of the sharpness) | **not met** |
| D5 the caption says the surroundings are invented, in both kinds of review; tests pass; no script error | it does; 31 passed; none | met |

## The two failures

**D2 was badly set.** The map is seen from all three views. From high
up it fills 4.6 % of the view at the moment I chose, when two thirds
of the lanes were painted. I had guessed 8 % without measuring. Added
afterwards, no mark: with every lane painted it is 6.3 %. The field
is simply that small from there. The test does its job (the fault of
chapter 43, a map that vanished from far away, would have read 0 %); the
number in the mark was wrong. The verdict stands.

**D4 is a real shortfall.** With shadows on, the detailed world ran at
8.3 frames a second in a browser without a graphics card, against
the 9 I set and the 13 it ran at before. Repaired afterwards, no mark:
the fine grain of the soil and crop is worked out only where it can be seen; one fewer layer of unevenness; simpler crowns; 1,200 trees for 1,500; hedges cast shadows but take none. Measured three times after
that: 9.5, 9.2, 8.5. That is at the bar, not clearly over it.
What a slow machine actually gets is the lightened page (17 frames
a second), which now drops the shadows first and then some sharpness.
On a machine with a graphics card none of this should matter, but I
could not measure on one.

## Expectations, recorded beforehand

D1, D3, D5 expected met: they were. D2 expected met: not met, through
my own number. D4 I called doubtful and expected 8 to 11 with shadows:
it was 8.3, then about 9 after thinning.

## Limits

- **Invented, on purpose.** Nothing round the field is the real place.
  A real hedge, wood or power line that matters to a job is not shown.
- **Flat.** The ground under the job is flat, as the spray model
  assumes; only the horizon has hills.
- **One season, one light.** Crops as in early summer, a mid-morning
  sun, no weather.
- **Speed measured only without a graphics card**, the worst case.
- The trees round the farmyards were added after the video was
  recorded and after the check was run; the video shows the farms
  without them.
- Not done: real surroundings (they would need the field's location to
  leave the site), the desktop demos.
