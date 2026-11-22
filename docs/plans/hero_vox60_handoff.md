# handoff_hero_vox60

Round reached: 3 (round_3 rendered with --row=6, front view, NOT yet looked at; rounds 1-2 SE row 5 viewed).
Files: tools/blender/hero_vox_hand60.py (new, procedural voxel rules: tubes, front-surface face, strand hair, locks; round-5 file kept).
Pictures: build/mockups/char_vox60/round_<n>.png (reference | 768 | face close-up | 256). Helper scripts in scratchpad: run.sh <n> [--row=..], comp.py.
Run: bash <scratchpad>/run.sh 4 [--row=5]   (3 renders ~ 1 min + composite; absolute out paths are required)

Count: 2,999 voxels, 58 tall (SURFACE only: hollow() removes interior; solid-filled would be ~3x). 6,000 not reached as surface count.
To raise: thicken hair to 2 layers (skip hollow for tag head), larger scale (VOX smaller, ~0.022 for 72 tall), or count solid.

Remaining differences vs reference:
- Face reads wrong at SE: eyes huge/blobby, hair fringe shadows them, mouth/nose unclear. Check round_3 front view first, then size/position eyes (4 wide x 5 tall now, z 42-46, cols 2-5).
- Hair is a blocky cap with few visible strands; needs more swept layering (tone streaks by strand id, longer tapered locks, more distinct tufts), head+hair is wider than shoulders (head ~1.7x shoulder width; ref ~1.3x).
- Arms read as rigid blocks, gap at shoulders (stance pose pivots differ from my part split z: shoulder>=27, elbow 21-26, hand<21; hip>=11, knee 5-10, ankle<5). Hand/thumb small.
- Shorts: better (hem at z10, waistband, folds) but still grey and flat; feet chunkier but still thin-looking.
- Light direction --lx=0.55 unverified (flip sign if shading looks from the wrong side).
