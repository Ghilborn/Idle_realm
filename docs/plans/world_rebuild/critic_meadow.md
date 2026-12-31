# The countryside judged (S4-13)

31 December 2026. World seed 7, step Medium, drawn by the game itself on a software renderer, never on a phone. Places picked by dice in the meadow region: half in woods, a quarter on roads, a quarter at water; day, golden hour and night; clear, cloudy, rain and mist.

## Round 1: 115 pictures

(120 were asked for; the last five were left out.) Four faults had a cause worth mending. How many of the pictures showed one was not counted.

| Fault | Cause | Mended in |
|---|---|---|
| The edge of a paved country road steps like a staircase | the paving asked each cell alone; only town roads had a smooth line (their kerb) | `Ground3D._road_sides`, `ground_lies.gdshaderinc` |
| Stones at rivers shine pale in the rain | the wet sheen of roofs and paving on small round stones | `rock_layer.gd`, `rainy` in `set_lit.gdshader` |
| The shine under a wild plant is cut off on a slope | it lay level, half of it in the hill | `ForageLayer._lean` |
| Single bright dots in dark crowns at night, only in trees in front of the hero | the picture of what stands before him carries a number as steps of 3.0, and rounding took black plus 3 for 2.998 | `carried()` in `see_through.gdshaderinc` |

## Round 2: 24 fresh pictures, with those four mends in

23 pass (96%), 1 does not. Goal: 90%, and at most one bad picture in 24.

| Fault | Cause | Mended in |
|---|---|---|
| A river loops back beside its own waterfall: a wall of stretched grass, a sheet of water in the air | nothing kept two arms of one river apart | `LandBrooks` LOOP and APART; none of the 58 rivers round the start does it now, 28 of them have a fall (30 before) |

## How heavy the screens are

| | Round 1 (102 measured) | Round 2 (24) |
|---|---|---|
| Triangles, on average | 215,000 | 202,000 |
| Draws, on average | 109 | 105 |
| Over 180,000 triangles | 60 | 12 |
| Over 120 draws | 21 | 4 |

The six heaviest (463,000 to 778,000 triangles, up to 256 draws) all show a graveyard. That is the first thing to make lighter in the country.

## Not judged

A phone: dense wood, meadow in full grass, river in rain, a ten-minute walk (at the very end, by the owner's word). Creatures: the wild boar looks poor, but creatures are a project of their own.
