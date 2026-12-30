# Chapter 46: a replay world made of real things

Chapters 43 and 45 drew the farm round a replayed job by rule: shapes
and colours worked out in code. The owner of the site said, three times,
that this was not the realism wanted, and was right. Nothing made that
way looks like a photograph. What looks real is made from real things,
so this chapter changes the ingredients.

Plan: `chap46_plan.json`, fixed before the code. Code:
`pilot/static/workspace.js` (`realWorld`), `pilot/tools/fetch_world_assets.py`,
`pilot/tools/bake_cards.py`. Assets: `pilot/static/world/` (listed with
their sources in `ASSETS.md`). Check: `pilot/check_46.py`. Results:
`chap46_results.json`.

**Seven marks, seven met**, one of them only because the check found a
fault and I repaired it (below). Whether this is the realism wanted is
not a mark, and I do not think it is all of it yet.

## What it is made of now

Everything is from Poly Haven and CC0 (public domain); 32 files,
9.7 MB, stored with the site. Nothing is fetched from elsewhere.

- **Light and sky.** A photographed sky all round. The same photograph,
  in high dynamic range, lights the scene, and the sun stands where it
  is in the photograph. Filmic tone mapping for the scenery.
- **Materials.** Scanned farm soil under the crops, scanned grass,
  asphalt, sheet iron, clay tiles and painted boards on the buildings
  and fences, each with its colour, its relief and its roughness.
- **Plants.** A real tree, a large shrub, a young fir, low shrubs and a
  crop plant, each a 3D model of up to a million triangles,
  photographed once from six sides in a headless browser and drawn in
  the scene on crossed cards. Trees and hedges are these; so are the
  plants that stand in the crop rows round the aircraft.
- **Built in code, clad in scans.** Barns, a house, sheds, silos and
  board fences: the library has no such models.
- **The spray.** The same drops at the same places (chapter 43), each
  drawn as a soft puff, so they read as mist.

## What is not touched, and one thing that was

The track, the drops' positions and the figures of the review are as
before; chapter 43's seven marks were run again and are met.

The dose map changed in one respect, on purpose. The check of its
colours found that it had always been drawn 8 % see-through: the colour
on screen was the map's mixed with the ground under it, never exactly
the legend's. A darker ground would have shifted it further. It is now
opaque wherever it has data. In the Map pane the colour on screen is the
map's own to within 1 part in 255 at 200 points.

In the 3D view the real plants standing on sprayed ground are tinted
towards the map's colour there, so that both the crop and the dose are
seen. That tint is a picture of the data, not the data: it passes
through the light and the tone mapping. The ground between the plants,
and the Map pane, show the map exactly.

## Results against the marks

| mark, set beforehand | result | verdict |
|---|---|---|
| R1 every request to the site's own address; every stored asset listed with its source; every licence CC0 | 40 requests, none elsewhere; 32 files, all listed; 15 assets, all CC0 | met |
| R2 at 200 points of the dose map in the map pane, the colour on screen within 6 of 255 of the map's own picture | worst 1 of 255 | met, after the repair above |
| R3 switching the map off changes at least 2 % of the 3D view from behind and the side, 3 % from 300 m up | 43 %, 46 %, 4.6 % | met |
| R4 chapter 43's seven marks again | seven met | met |
| R5 stored assets no more than 25 MB; the workspace ready no more than 2 s later than before | 9.7 MB; ready -0.2 s (2.4 to 2.6 s either way) | met |
| R6 without a graphics card, the page as such a machine gets it runs at 10 frames a second or more | 21, in the drawn world of chapter 45 | met |
| R7 the caption says the surroundings are invented in both kinds of review; tests pass; no script error | it does; 31 passed; none | met |

## What these marks do not say

- **A machine without a graphics card does not get this world.** The
  page times its first frames; a machine that cannot keep about 18 a
  second keeps the drawn world of chapter 45 and runs at 21. Forced
  onto such a machine, the scanned world runs at 4.8 frames a second.
  R6 is met by not showing it there.
- **Added afterwards:** the owner of the site opened the live replay on
  a computer with a graphics card and reports that it loads and looks
  right. That is one machine and one browser, seen by eye, not measured.
- **I could not run it on a real graphics card.** Every picture here is
  from a software renderer. The shaders compile and draw there; a real
  card's compiler may differ. If a card refuses a shader, the page opens
  again by itself with the drawn world; `?plain` on the address also
  refuses the scanned world. That fallback has not been exercised.
- **The scenery arrives late here**: 20 s after the page opens on this
  machine, most of it preparing the sky's light without a graphics
  card. The replay is usable from the start; the world changes under it
  when it arrives.

## What went wrong on the way

- **The colour check hung, then found the see-through map.** Its first
  version looked for cells whose neighbours had nearly the same colour
  and never found 200, because it also required full opacity and no
  cell had it. That is how the 8 % came to light.
- **Plant cards were black on one side.** The photographed sky has no
  ground in it, so a face turned downwards got no light. A card is now
  lit as the top of a plant whichever side is seen.
- **Plants were too dark**: photographed under one light and lit again
  in the scene. The photographs are lifted when they are taken.
- **A model file is often several plants in a row.** The first
  photographs squeezed a whole row into one picture. Each plant is now
  photographed alone.
- **A scanned grass model lost its transparency** on the way in and was
  dropped; the scanned grass ground is used instead.
- **A scanned gravel came out pink** under this light and was replaced
  on the tracks by the scanned soil, drier.
- **The first try at combining crop and map** laid the map over the
  plants like a sheet. It hid the crop and looked like a board. The
  plants are tinted instead.
- **The yard came out glossy and purple**, as if wet. It is dry earth
  now. The video was recorded before this and still shows it.
- A stray comment cut a line in half and stopped the page loading; the
  browser test caught it at once.

## Expectations, recorded beforehand

R1, R3, R4, R7 expected met: they were. R2 I expected met "if the map is
kept out of the tone mapping", and said a slip was likely: there was a
slip, of another kind (the see-through map). R5 I called doubtful at
25 MB: it is 9.7. R6 I called doubtful and expected 8 to 12: it is
21, but only because such a machine is not given the new world,
which I had not planned for.

## Limits

- **It is not the pictures it was asked to match.** Those are rendered
  offline, or generated, one frame in minutes. This is redrawn many
  times a second in a browser. The light, the sky, the ground and the
  leaves are now real; the buildings are simple shapes in real cladding;
  there are no animals, vehicles or people; grass is a surface, not
  blades; shadows are hard and near only.
- **The trees are not farm trees.** The library's free trees are a
  wind-bent coastal tree, a southern African shrub and a fir sapling.
  They are real, and they are what there was.
- **Cards are flat.** From straight above or very close a tree shows
  its three sheets.
- **Still invented.** Nothing round the field is the real place, and a
  better-looking world makes that easier to forget. The caption and the
  badge say it.
- **Models of barns, tractors, animals** exist for sale or to order;
  none under a free licence was found. That is the owner's decision.
