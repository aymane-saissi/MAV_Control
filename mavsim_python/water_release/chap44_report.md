# Chapter 44: the chapter 12 flight through real cities

The city of chapters 12 to 17 is invented: boxes on a street grid. Here
the same 3D planner (an RRT of Dubins airplane paths) and the same full
simulation (6-DOF dynamics, sensors, the 15-state EKF, the autopilot,
wind and gusts) fly through the real building footprints of three
districts, each 2.4 km on a side: La Défense in Paris, the City of
London with the Thames and the Shard, and Nishi-Shinjuku in Tokyo.

Plan: `chap44_plan.json`, fixed before the code. Code:
`tools/make_real_city.py` (the one-off fetch),
`message_types/msg_real_city_map.py`, `planners/real_city_tour.py`,
`viewers/real_city_viewer.py`. Check: `tools/test_real_city.py`.
Results: `chap44_results.json`. Data: `worlds/`.

**Seven marks, seven met; six on the first run.** The seventh failed
through the check, not the code (below). Whether the cities look
impressive is not a mark.

This is a planning exercise on real geometry. Flying like this over
these places is not permitted.

## What is real and what is not

| district | buildings | tallest | over 100 m | height from a tag | from a floor count | guessed at 12 m | water |
|---|---|---|---|---|---|---|---|
| La Défense, Paris | 5,670 | 259 m | 70 | 4 % | 21 % | 76 % | 5 % |
| City of London | 7,324 | 310 m | 266 | 25 % | 40 % | 34 % | 12 % |
| Nishi-Shinjuku, Tokyo | 15,156 | 243 m | 166 | 44 % | 3 % | 53 % | 0 % |

Real: the outline of every building, of the water, the parks, the roads
and the railways, and the heights that are tagged. All of it is
© OpenStreetMap contributors, Open Database Licence, fetched once on
2026-12-30 and kept in `worlds/`; nothing is fetched at run time.

Not real: a building with no tagged height stands at its floor count
times 3.2 m, or at 12 m if it has neither. That guess covers
76 % of the buildings in the Paris district. The ground is flat.
Courtyards are filled in. And everything that makes a building look
like one is drawn by rule, not taken from the place: windows (a grid by
storey and bay), colours (by height and by city), the hipped roofs of
small buildings (the peak at the building's height, never above it),
roof plant, and trees (scattered inside the real outlines of parks).
Shadows fall on the ground only. Beyond the district there is haze.

The towers are where they are and as tall as they are tagged. Their
faces are not theirs.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| C1 at least 1,000 buildings each; every height's source recorded and adding up; credit and licence in the files | 5,670, 7,324, 15,156; all add up; credited | met |
| C2 at 20,000 points per city the planner's height is never below the footprint's, and above it at no more than 8 % of points; the viewer's roofs at the map's heights | never below; above at 3.0, 3.8, 6.8 %; roofs the same | met |
| C3 the first plan in each city is nowhere inside a building and nowhere within 10 m of one, away from the low ends | none inside; least 20, 20, 18 m, the low ends included | met |
| C4 those three flown to the end, never within 5 m of a building, 95 % of the flight within 20 m of the plan | least 19, 22, 17 m; 95 % within 3.7 m | met |
| C5 five seeds per city: at least 13 of 15 planned and flown clean | 15 of 15; least clearance over all of them 16 m | met |
| C6 the invented city's tour for seed 8 unchanged; the project's tests pass | same waypoints; 108 passed | met |
| C7 no network call in the run-time modules; a tour runs with the network off; the fetch sends a bounding box only | no import, call or address; a tour planned and flown 20 s with every socket refused | met (not on the first run) |

| district | plan | heights flown | plan's least clearance | flight | flight's least clearance | 95 % within | least clearance over five seeds | open sites tried for the low pass |
|---|---|---|---|---|---|---|---|---|
| La Défense, Paris | 8.9 km | 35 to 284 m | 20 m | 367 s | 19 m | 3.0 m | 18 to 24 m | 2 |
| City of London | 11.2 km | 35 to 335 m | 20 m | 461 s | 22 m | 3.7 m | 18 to 22 m | 1 |
| Nishi-Shinjuku, Tokyo | 8.6 km | 35 to 268 m | 18 m | 357 s | 17 m | 2.9 m | 16 to 23 m | 3 |

## What went wrong on the way

- **C7 failed on the first run, through the check.** It searched the
  run-time modules for the bare word "requests" and found it in the
  planner's own variable `manager_requests_waypoints`. The same run had
  already planned and flown a tour with every socket refused. The
  search now looks for imports, calls and addresses. No module changed.
- **The first fetch lost every shape mapped in several pieces.** The
  query asked for tags without members, so the Thames, the Seine and
  about 250 to 320 large buildings per city came back without geometry.
  Found when London showed 0.8 % water. Fetched again; nothing had been
  judged on the first data.
- **The Thames is not mapped as water but by its shore line**, with the
  water on the right of the line. It is filled from there.
- **The nearest open ground to Tokyo's tallest tower cannot be
  reached**: it is walled in by 240 m towers and the aircraft cannot
  descend into it at 8 degrees. The planner now tries the open sites in
  order of nearness until the whole tour can be planned (the third in
  Tokyo, the second in Paris, the first in London). This rule was added
  after the plan was fixed; the plan said only that open ground is
  found from the map, not typed in.
- **The first picture was flat-coloured blocks**, and was rightly
  rejected. The viewer was rebuilt: windows, curtain walls, roofs,
  ground shadows, trees, haze, clouds. It is still drawn by rule on
  real outlines. It is not photogrammetry and does not look like it.

## Expectations, recorded beforehand

C1, C2, C3, C6 expected met: they were. C7 expected met: it was, but
only after the check was repaired. C4 I called doubtful, expecting
gusts to eat the 5 m margin: wrong, the least was 17 m. C5 I called
the most doubtful, expecting 11 to 14 of 15 with failures in Tokyo:
wrong, 15 of 15. The reason is not flattering to the test: the tour is
mostly flown above the roofs. Outside the tower cluster a real city is
lower than the invented one, and the planner goes over it.

## Added afterwards, no mark

Decided after the plan was fixed and before its result was known: if
every building standing at the 12 m guess stood at 25 m instead, would
the first plan in each city still be clear? Yes: least clearance
20, 20, 17 m, no point within 10 m. The plans do not rest on the guess,
because they stay well above it except over open ground.

## Limits

- **The winds were light.** Five seeds drew 0.9 to 3.8 m/s. Nothing
  here says how the flight holds up in a strong wind between towers,
  and the wind model knows nothing of buildings: no street canyons, no
  wakes behind towers.
- **The test is easier than it looks.** A turn radius of about 165 m
  does not fit between towers 100 m apart, so the planner does not
  thread them; it climbs over or goes round the whole cluster.
- **Heights are partly guessed** (the table), roofs carry no masts or
  cranes unless mapped, and the ground is flat.
- **The map is a snapshot** of a public map that anyone can edit. It
  was not checked against the places.
- **Only chapter 12** runs here. Chapters 13 to 17 need a real street
  network for the truck and real open ground for the landings.
- **The picture is drawn by rule.** Photogrammetry of real cities
  exists from map providers under licence, with an account and a bill;
  it is not used here and could not be kept in this repository.
- Not measured on a machine with a graphics card.
