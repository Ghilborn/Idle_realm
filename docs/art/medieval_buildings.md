# Medieval European buildings: art reference (milestone 14.11)

A short brief for the procedural building kit (`docs/art/building_kit.md`). It is not history
homework: each point says what it means for a 64x32-tile isometric sprite at ~1 px per voxel.
The setting is generic north-west European, 13th–15th century, with no real town copied.

## 1. Vernacular houses

- **Timber frame (box frame).** Oak posts on a stone sill wall or plinth, a sill beam, a wall
  plate on top, studs between, and diagonal braces near the corners. Joints were cut and
  numbered in the yard, then raised on site. At sprite scale it reads as a **dark grid on a
  pale wall**. Wide-spaced studs mean poor or early work; close studding (tight vertical
  posts) was a show of wealth, because oak was costly.
- **Wattle and daub infill.** Woven hazel or willow rods packed with clay, dung and straw,
  then limewashed. The limewash is off-white, cream or dirty ochre, and it streaks and greys
  near the ground. Unwashed daub is mud brown, which suits the slums.
- **Jetties.** In towns the upper floor overhangs the street by 0.5–1 m on projecting joists.
  The joist ends and a heavy beam (the bressumer) under the overhang are the giveaway. Jetties
  win floor space on a narrow plot and put rooms above the shop. At game scale use one ~1/3 tile
  step out on the street side, with a dark shadow line under it.
- **Plots.** Burgage plots are narrow, deep strips with the house gable-end or eaves-on to the
  street, a side passage, and yards behind. Street fronts are 1–2 bays wide (1 bay is about
  2.5–5 m, so 2–3 tiles).
- **Stone houses.** Only the wealthy, in towns, or where stone was the local material:
  rubble walls for the common sort, dressed ashlar with quoins (bigger corner stones) for the
  rich. Often a stone undercroft or ground floor with a timber upper floor.
- **Hall house plan.** An open hall with a central hearth (later a chimney stack), a service
  end (buttery, pantry), and a private chamber or solar, often upstairs.

## 2. Roofs: materials and how they read

| Material | Who | Pitch | Look at small scale |
|---|---|---|---|
| Thatch (straw, reed) | poor, rural, early town | steep, ~50–55° | thick, soft eaves, no hard edges; brown-gold going grey-brown with age; moss |
| Wooden shingles | common, wooded areas, churches | steep | fine grey-brown rows |
| Clay tile (peg tile) | common to well-off townsfolk; towns pushed it to stop fires | ~45–50° | warm red-brown with horizontal courses and patchy colour |
| Stone slate / slate | wealthy, civic, and regions with slate | 35–45° | blue-grey to near black, crisp courses, sharp ridges |
| Lead | churches, keeps, towers (flat or low pitch) | low | dull grey-green sheet, standing seams |

- Thatch costs a fraction of tile, so **roof material is the strongest wealth cue** and
  separates districts at a glance.
- Gables face the street on narrow plots and eaves face the street on wide ones. Hip roofs
  belong to bigger and better buildings. Use a ridge tile line and chimney stacks for
  silhouette variety.
- Roofs fill most of a building's screen area in isometric view, so give them strong value
  contrast against the walls: dark roof on a pale wall (common), pale stone wall under a near-
  black slate roof (civic).

## 3. Doors and windows at small scale

- **Doors:** a dark rectangle in a lighter surround reads best. Plank doors use vertical boards
  with two strap hinges. Wealthy doors are studded or ledged, with a stone surround or a
  carved head. Civic and church doors are double, sit in a deep reveal, and have steps up.
  Castle gates are huge, iron-bound, with a portcullis.
- **Windows:** small, unglazed in the poor quarter (just shutters and a dark hole), oiled
  cloth or horn for the middling sort, leaded glass for the rich and civic buildings. On
  screen a window is a 6–10 px dark notch with a lighter frame or sill. Shutters (painted dull
  green, red or blue) add colour cheaply.
- **Interior light:** a warm glow in the window at night is a later option, not in this kit.

## 4. Shops, markets, taverns

- **Shop fronts:** a wide ground-floor opening with two horizontal shutters. The upper
  shutter lifts to make an awning and the lower one drops to form the counter (the stall
  board). Goods sit on the board and the customer stays in the street. Closed, it is a
  plain boarded front. This open/closed pair is the main shop sprite.
- **Signs:** hanging boards or symbols on an iron bracket over the street (a boot, a pretzel,
  an anvil, scissors), since few could read. They identify a trade at a glance.
- **Market halls:** an open arcade on posts or stone piers, with a room above (council or
  guild use); stalls and covered booths around the square; a market cross or fountain.
- **Taverns and inns:** bigger timber houses with a wide door, a bush or garland on a pole
  (the ale-stake) or a hanging sign, benches outside, and a yard gate for carts. Inns add
  stables around a yard.

## 5. Trades and workshops

- **Smithy:** an open-fronted forge shed or a ground floor with a wide door, a stone hearth
  with a hood and chimney, an anvil on a stump, a quench tub, tool racks, and soot-darkened
  walls and roof. It reads by its glow and smoke.
- **Workshops** (carpenter, cooper, potter, tanner, dyer): ground-floor workroom with a big
  door, and a yard with timber stacks or vats. Noisome trades (tanner, dyer, butcher) sit at
  the edge and downstream, with stained ground, racks of hides and coloured vats.
- **Guild halls:** the richest secular buildings. Stone ground floor, sometimes an open
  undercroft, a great first-floor hall with tall windows, heraldic banners, a steep roof,
  maybe a small belfry.

## 6. Temple, hospital, jail

- **Temple / church:** the tallest stone building after the castle. A long nave, a tower at
  one end, buttresses (stepped stone piers), tall narrow windows and a slate or lead roof.
  Our walls stay axis-aligned, so use square-headed windows with stepped heads, not curved
  arches.
- **Hospital (almshouse):** a long hall of beds with a chapel at the end, plain stone or
  timber, and a herb garden.
- **Jail:** a small stone blockhouse or the town gate's guardroom, with tiny barred windows,
  an iron-strapped door, stocks and a pillory outside.

## 7. Castles

- **Keep:** a square stone tower, 3+ storeys, with thick walls, a first-floor entrance reached
  by stairs, and a crenellated top. The great hall and the lord's chambers sit inside or
  beside it.
- **Curtain wall:** thick stone walls between flat-sided or square towers, a wall walk with
  crenellations (merlons and crenels) and arrow loops. Battered (sloped) footings are allowed
  as a straight inset step.
- **Gatehouse:** the strongest point. Twin towers flanking a long gate passage with a
  portcullis, heavy doors, murder holes and machicolations (corbelled parapet) over the gate.
  A barbican (an outwork before the gate) is optional.
- **Great hall / throne room:** a tall room with a high table on a dais, a big hearth,
  banners, tall windows and a timber roof.
- At small scale, merlons and towers are what make a castle read as a castle.

## 8. Town walls, docks, edges

- **Town walls:** like curtain walls but lower and plainer. Towers at intervals and corners
  (often open-backed), and gates as twin towers or a simple tower gate with a portcullis.
  A toll house sits near the gate.
- **Docks:** stone quays with mooring posts and iron rings, timber jetties on piles, cranes
  (a tread-wheel or a simple jib), and tall warehouses with loading doors on each floor under
  a hoist beam.
- **Slums:** outside or against the wall, along ditches. Lean-tos against the wall, wattle
  shacks, plank patches, sagging thatch, mud, refuse and no paving. The palette is brown mud,
  grey wood and dark thatch.
- **Farmsteads:** longhouse or farmhouse with barn, byre and yard, all timber with thatch.
  **Barns** have tall double doors in the long side, a big roof, and few or no windows.
  **Windmills** are post mills: a timber body on a post with four sails (an animated sprite).

## 9. Palette and materials by district

| District | Walls | Roof | Doors / accents | Feel |
|---|---|---|---|---|
| Slum | mud-brown daub, grey weathered planks, rough posts | dark, ragged thatch | grey plank, rope, rags | low value, desaturated, dirty |
| Common | limewashed daub in dirty cream, near-black oak frame, rubble plinth | red-brown clay tile (some thatch) | oak, dull green / red shutters | warm, the town's mid-tone |
| Wealthy | dressed sandstone below, close-studded oxblood timber above, ochre infill | blue-grey slate | studded walnut, leaded glass | rich, warm and dark |
| Civic | pale limestone ashlar, lighter quoins, buttresses | near-black slate, lead | double doors, crimson banners | pale, tall, orderly |
| Castle / walls | cold grey granite, dark mortar, soot stains | slate or lead caps; mostly crenellated flat tops | iron, black-crimson banners | cold, heavy, darkest |

Grit: dark grime bands at the foot of every wall, soot above chimneys and forges, moss on
north-facing thatch, and damp streaks under windows. The key light comes from the upper left,
so the lit wall faces the screen's lower left and the right faces are in shade. Every
silhouette needs one strong dark accent (a door, a roof edge or the jetty shadow).

## Sources (brief web survey, Nov 2026)

- [VCH Explore: timber-framed buildings panel](https://ihr-archive.github.io/vch-explore/sites/explore/files/explore_assets/2010/03/22/panel7whole.pdf)
- [York Conservation Trust: 4 Jubbergate (jettied 14th-c. town house)](https://www.yorkconservationtrust.org/our-buildings/4-jubbergate)
- [Bedfordshire Archaeology 14: shop with jettied room over, hall behind](https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-5499-1/dissemination/vol_14/BedsArch14-91-98.pdf)
- [Cambridge Core: "The shop within" (medieval shops)](https://resolve.cambridge.org/core/journals/architectural-history/article/abs/shop-within-an-analysis-of-the-architectural-evidence-for-medieval-shops/870F1729B4647050A0643BFFE4F8C198)
- [Wikipedia: Hall house](https://Www.wikipedia.org/wiki/Hall-house)
- [Medieval Ceramics 1987: roof tile costs vs thatch](https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-5456-1/dissemination/1987/MedievalCeramics_1987-11_3-14.pdf)
- [Wikipedia: Roof tiles / peg tile (tile vs fire in towns)](https://en.Wikipedia.com/wiki/Peg_tile)
- [Mid Suffolk: roof coverings on historic buildings](https://midsuffolk.gov.uk/en/web/babergh/roof-coverings-on-historic-buildings)
- [Great Castles: anatomy of a castle](https://great-castles.com/anatomy.html)
- [Britannica: barbican](https://britannica.com/technology/barbican-architecture)
- [DigVentures: medieval castle gatehouses](https://digventures.com/?p=39951)
