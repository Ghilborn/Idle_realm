# Female hero from the owner's .glb models (2026-12-10)

Owner-supplied models in `reference_art/models/` (not committed, ~140 MB):
`Female Hero.glb` (body), `Female Hero Outfit Common.glb` (plain), `Female Hero Outfit Common (Split).glb`.

## What the models are

- **Body**: fully textured front, back and sides (8192 base colour + normal + roughness), arms down, bald, in underwear.
  Nothing is invented, so the back-repaint step of the TRELLIS pipeline is not needed and no reference turnaround is required.
- **Both outfits**: sheets of flat-laid garments, **no garment colour at all**. The plain one is untextured; the
  "(Split)" one carries flat per-part ID colours (shirt red, trousers yellow, belt blue, bracers and boots magenta) —
  a segmentation mask, not a look. Its value is that the 8 pieces come pre-separated.
  The two glbs hold the **same geometry** (identical vertex counts per piece); they differ only in how the pieces are identified.

## Owner decisions

- Voxel size **1/500 u**, height **1.65 u** (825 voxels) — for the bodies.
- Colour comes from the **game's dye markers** (254 main dye, 253 second dye, 252 leather), not from the models:
  shirt = main dye, trousers = second dye, belt / bracers / boots = leather. `clothes_*.npz` carries a `zone` array for this.

## Pipeline (tools/blender/female_hero/)

    voxelise_body_f.py   <glb> 500 f500 1.65        # picks the BASE COLOR image (the glb also has normal/roughness maps)
    split_outfit.py      <outfit.glb> pieces_X.blend [--split]
    fit_outfit.py        pieces_X.blend fit_X.glb   # maps each piece onto a target box measured off the body
    voxelise_outfit.py   fit_X.glb <body.glb> f500 X500
    wrap_outfit.py       f500 X500 X_wrap           # shells grown OUT from the body + the garment's own stand-off detail
    compare_ref_f2.py    wrap_X board_rN             # the review board (see the review loop below)
    renorm.py            body_f500 body_f500n 1.9   # into the frame hero_test/rig_body.py's joints assume (figure z -0.5..0.5)
    rig_body_f.py        --label=f500n --clothes=X_wrapn --anims=run
    sheet_anims_f.py     run 6 <out.png> side front

Box-fitting the flat garments alone is not enough: their backs end up inside the body (skin through the seat of the
trousers, bare shoulders). `wrap_outfit.py` grows each garment as a shell from the body surface instead, and unions the
garment's own voxels where they stand clear of the skin (belt pouches, boot laces and fold, hem).

## Review loop (the skill's 4-5 rounds with a reviewer subagent)

`compare_ref_f2.py` builds the board: the owner's garment sheet, our front/back/side, and zoom crops of collar, sleeve
and bracer, boot tops and a three-quarter chest. The reference is a segmentation mask, so only silhouette, proportion,
fit and edge placement can be judged from it — never colour or material.

Five rounds settled these, in order: boat neckline -> small round placket; body printing through the shirt (shell 4->6,
smoothing 16->26; 36 was too far and bridged the bust and shoulder blades into plate-like facets); belt thickened and
moved onto the waist; boot shaft raised and the 2-voxel standoff dropped, which had been discarding the laces; sleeve
run UNDER the bracer instead of abutting it; front placket narrowed, which was what opened a hole at the collarbone.

One reviewer finding was wrong and worth recording: the boot laces and turned-over top looked missing, and were twice
reported as culled geometry. Measuring it showed ~100k boot voxels surviving outside the body and inside the band — the
detail was invisible because every boot voxel carries ONE FLAT DYE COLOUR, so geometry lying flush with the shell has
nothing to read against. `DETAIL_SHADE` now shades the geometry that stands proud of the shell down within its own dye
zone (boots 0.45, belt 0.80) and `DETAIL_WIDEN` thickens a 1-voxel lace rung, which the game's dye multiplies.

Signed off by the reviewer as sheet-ready. Left to live with for a first sheet: a faint chevron crease on the shoulder
blades, a thin skin line at the right collarbone, and boot shafts stopping at the knee rather than over it.

## Rebuild: fit in MESH space, not voxel space (2026-12-10, after the owner rejected the shell result)

The shell approach (`wrap_outfit.py`) was wrong in principle: it invented each garment's shape by inflating the body and
then smoothing it, so the modelled collar, placket, rolled cuffs, pouches and laces were discarded, the shirt read baggy
and pointy, and the belt could never sit on top of the shirt because both grew the same distance from the skin.

A second attempt sized the garments per z-slice in voxel space and SHREDDED them into horizontal slabs: each slice takes
its component's centre from that slice's own bounding box, and that centre jumps when a sleeve merges into the torso or a
boot's section changes shape, so neighbouring slices slide apart. **No per-slice transform is safe** — voxel slices carry
no continuity between them. Kept in `dress.py` behind a flag only for looking at a raw garment set.

What works (`fit_mesh.py` -> `voxelise_outfit.py` -> `dress.py --nofit`):

1. Place each piece on its measured target box, then ONE uniform `--loose` scale (1.06), so the garment keeps the
   bagginess it was modelled with.
2. A Blender **shrinkwrap in `OUTSIDE` mode** against the body mesh: it moves only the vertices that ended up inside the
   body, out to the surface plus `--ease`. Everything that already clears is untouched, so the modelled detail survives.
   A light corrective smooth follows, so pushed-out vertices leave no faceted dents. Continuous by construction.
3. `dress.py --nofit` layers inner to outer (trousers, shirt, belt, bracers, boots) and **hides the skin the garments
   enclose** instead of inflating anything to cover it. That is what removes poke-through, and why no shell is needed.

**Layered fitting (owner: "the belt is under the shirt and the boots are under the pants").** Wrapping every piece onto
the BARE body is why: nothing told the belt to clear the shirt or the boot shaft to clear the trouser leg. `fit_mesh.py`
now fits in STAGES, each layer shrinkwrapped onto the body PLUS everything already worn — belt onto body+shirt+trousers,
bracers onto body+shirt, boots onto body+trousers. With `--loose=1.0 --ease=0.004` the clothes hug the body shape.

Traps found, all of which cost a render each:
- Trousers must be tucked into the boots by GEOMETRY (trouser voxels inside the boot's filled cross-section), not by
  cutting at the boot's highest voxel: a few stray boot voxels reach above the shaft and that left a band of bare leg.
- A horizontal slice through the toes is not a closed ring, so the slice test leaves the feet bare inside the boots.
  Skin below a boot's top IN THE SAME COLUMN is hidden separately.
- The body wears underwear. It must be repainted as skin (it is the body's surface, so it cannot just be deleted), found
  by WHITENESS (red close to blue) rather than low saturation, in a band z -0.10..0.82 — the bra sits at z 0.45..0.81 and
  a band stopping at 0.45 missed all of it. Sample the replacement tone as a high percentile of LIT skin: the median over
  all torso skin is dragged dark by shadowed voxels and repaints the bra brown.
- The shirt's target top must reach the base of the neck (0.655). Lower, and it slides off the shoulders.
- A garment voxelised at a TIGHT fit is one or two voxels thick and has pinholes; in a cell the garment misses, the body
  wins, which put patches of skin and brown interior fill on the chest. Garments are thickened INWARD by 2 voxels, so the
  outer silhouette - all you see - is unchanged and the fit stays tight. Skin lying against a garment is hidden too.
- `fill2d` needs a CLOSED cross-section; the shirt's front placket breaks the ring, so the covered chest was never
  detected. A bracket test (garment on both sides along x AND along y) covers it, and keeps the open V showing skin.
- The "is this skin?" test was red >= 1.4 x blue. The brown interior fill (0.133, 0.064, 0.040 linear) PASSES that, so
  the skin tone was sampled from the fill and the repaint painted brown over brown. A brightness floor fixes it.
- Below the boot tops, skin is hidden outright: the toe reaches past the boot's own footprint, so hiding by column left
  a sliver of foot poking through the toe and sole.
- Hiding the feet makes the BODY shorter, so a camera scaled off body height zoomed into the legs. `render_dressed_f.py`
  measures the DRESSED figure instead.

Meshy (checked 2026-12-10): no feature fits a supplied garment to a supplied character. Meshy Edit adds a worn part to an
existing model by prompt (body preserved), but its docs call it most reliable for hats, glasses and jewellery. Auto Split
is what produced the "(Split)" file. Generation is stochastic, so regenerating would give a DIFFERENT body.

## State

Done: both versions voxelised, wrapped, dressed stills (front/side/back/iso) and a rigged 6-frame run (side, front).
The run deforms cleanly — no tearing, belt and boots follow the legs.

Not done: hair (this outfit has no hair piece; hero hair is its own layer), the alpha markers are only recorded as a
`zone` array and not yet written at sheet-pack time, no 8-direction sheets, nothing wired into the game, no APK measurement.
Known rough edges: see the three the reviewer signed off on above.
