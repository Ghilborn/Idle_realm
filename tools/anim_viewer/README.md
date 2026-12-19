# Hero animation comparison viewer

Three panes play the same animation side by side: **Current** (the body's own clip from the .glb, or the game sprite sheet
where the .glb has no clip), **From scratch** and **Library-based** (KayKit, CC0). Shared camera, scrub, speed, female/male.

The `data/` folder is generated, not committed: see `docs/animation/rebuild_bow_pick_pole.md` (export_viewer.py,
sprites_current.py, viewer_pack.py). three.js r147 loads from cdn.jsdelivr.net.
