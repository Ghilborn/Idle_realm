---
name: create_pixellab_asset
description: >-
  Create production IdleRealm 2D isometric game art and animations via the PixelLab v2 API
  using the user's PIXELLAB_API_KEY Windows environment variable and provided reference art.
  Handles pre-flight reference validation (cropping, chroma-key green/backdrop removal, despill,
  grid slicing), interactive asset-type intake (enemy, hero, npc, mount/horse, inventory icon,
  ground item, furniture/prop, tree/flora, landmark building, ground tile, magic spell VFX),
  keyframe-guided animation interpolation, 1:1 in-game GIF verification, and Godot atlas export.
---

# Create PixelLab Asset (`/create_pixellab_asset`)

Production workflow for creating IdleRealm 2D isometric sprites, animations, icons, props, and spell VFX via **PixelLab v2** directly from reference art.

---

## 1. Security & Environment Gate (ALWAYS CHECK FIRST)

- **API Key Source:** Always read `PIXELLAB_API_KEY` from the Windows User Environment Variable (`os.environ["PIXELLAB_API_KEY"]`).
- **NEVER** hardcode an API key in any file, script, or commit, and **NEVER** ask the user to paste an API key into chat.
- Before calling PixelLab, run the preflight check:
  ```powershell
  python .agents/skills/create_pixellab_asset/scripts/pixellab_asset_pipeline.py check-env
  ```
- If `PIXELLAB_API_KEY` is missing, stop and give the user this exact PowerShell command:
  ```powershell
  [Environment]::SetEnvironmentVariable("PIXELLAB_API_KEY", "pixl_YOUR_KEY", "User")
  ```
  (Remind them to restart Antigravity once after setting it.)

---

## 2. Interactive Asset Intake (Ask Before Generating!)

Before spending any PixelLab credits, ask the user (using `ask_question` or concise bullet questions) for any missing details below:

1. **Asset Category:**
   - **Enemy / Boss** (animated 8-dir or mirrored SE/SW + NE/NW sprite sheet)
   - **Hero / NPC** (humanoid character with directional animations)
   - **Mount / Horse** (quadruped with `horse` skeleton or keyframe run/idle)
   - **Magic Spell / VFX** (transparent animated projectile, nova, aura, or ground pool)
   - **Furniture / Prop / Standalone Building** (static 1-dir or 4/8-dir N/E/S/W rotations)
   - **Tree / Flora / Ground Item** (static transparent isometric sprite)
   - **Ground Tile** (seamless 2:1 isometric terrain tile)
   - **Inventory / Equipment Icon** (`32×32` or `64×64` crisp UI icon)
2. **Reference Art Input:**
   - Single reference PNG/JPG, a multi-pose **keyframe sheet** (e.g., green-screen 3×4 `RUN / SWING / DIE`), or text-only generation?
3. **Target In-Game Size & Biome Backdrop (for verification preview):**
   - Standard humanoid (`~156 px` tall at `scale: 2`), hulking tank/boss (`~182–210 px`), small critter (`~96–120 px`), or icon (`32×32` / `64×64`).
   - Biome ground for the 1:1 preview GIF: `beach` (wet sand), `meadow` (grass), `swamp` (mud), `desert` (sand), or `dungeon` (dark stone).
4. **Animations / Directions Needed:**
   - For animated actors: which animations (`stance`, `run`/`walk`, `swing`/`cast`, `block`, `die`) and whether `swing` should smoothly **return to its starting frame** (recommended!).
   - For props/buildings/furniture: 1-direction, 4-direction (`N, E, S, W`), or 8-direction?
5. **Prompt Enhancement & Action VFX:**
   - **`enhance_prompt` defaults to `false`** (verbatim action text, preventing unwanted white motion arcs or glowing halos).
   - Always ask the user whether they want to opt into PixelLab's `--enhance` (`enhance_prompt: true`) and whether they want any explicit VFX described in the `action` text (e.g., red blade flare, venom trail, fire glow) or strictly clean motion with no effects.

> [!NOTE]
> **Modular Building Kits Warning:** If the user asks for snapping modular building kits (walls, corners, roofs, cutaways), advise keeping IdleRealm's Blender voxel kit pipeline instead of PixelLab so sub-pixel seam alignment stays exact.

---

## 3. Reference Art Pre-Flight Validation (MANDATORY)

Before sending ANY reference image to PixelLab, inspect and normalize it with:

```powershell
python .agents/skills/create_pixellab_asset/scripts/pixellab_asset_pipeline.py preflight --input <path> --out <out_dir> [--grid 3x4]
```

Verify every item on this checklist visually (with `read_file`):
1. **No text labels or borders:** Trim out any headers/captions (`RUN`, `SWING`, `DIE`, character names) and neighbor slivers.
2. **Clean background removal:**
   - **Chroma-key green (`#00FF00`):** Remove bright green + run 2px **green despill** on edges so zero neon-green halo remains.
   - **Solid dark studio backdrop:** Border flood-fill + enclosed-hole punch (e.g., between weapon & leg, inside wheel spokes) while preserving dark interior clothing.
   - **Already transparent PNG:** Verify no stray semi-transparent floor shadows are baked into the alpha.
3. **Square padded canvas with headroom:** Center the tight cutout on a square transparent canvas (`128×128` for `/animate-with-text-v3`, `96×96` for `/animate-character` templates to stay at 1 credit/direction) with **~15–20% top headroom** (for overhead weapon swings) and **~10% bottom margin** (so feet aren't clipped).
4. **Consistent facing & handedness:** If slicing a multi-frame keyframe sheet, verify every keyframe faces the same isometric direction and keeps the weapon in the same hand.

---

## 4. PixelLab Generation Best Practices (Proven on IdleRealm's Drowned Mariner)

### A. Animated Enemies, Heroes, NPCs & Mounts
- **Always run jobs sequentially (1 at a time)** to avoid Tier 0 HTTP 429 concurrency errors.
- **`enhance_prompt` is OFF (`false`) by default** — only pass `--enhance` if the user explicitly asks for PixelLab prompt enhancement during intake. Specify any desired VFX (such as a red blade flare) directly in `--action`.
- **Keyframe-Guided Interpolation (`/animate-with-text-v3` with `first_frame` + `last_frame`) is the #1 quality method:**
  - **Seamless `WALK` / `RUN` / `STANCE` loop:** Pass the **same** stride/idle keyframe as both `--first` AND `--last` (`first_frame == last_frame`, `8` frames) — mathematically guarantees a zero-pop seamless loop!
  - **Big `SWING` / `ATTACK` with smooth return:**
    1. Interpolate `first_frame` (raised wind-up) → `last_frame` (impact/ground slam) in `6` frames.
    2. Chain `--return-frames 4` (`last_frame` → `first_frame`) and drop the duplicate endpoint frames so the attack smoothly returns to its starting pose (`8` frames total).
  - **`DIE` animation:** Always provide `first_frame` (standing) AND `last_frame` (lying flat corpse) in `6` frames — **never** run text-only `DIE` without `last_frame` (otherwise PixelLab melts the standing character in place!).
- **Quadrupeds / Horses:** Use `/create-character-v3` (`template_id: "horse"`) or keyframe-guided `/animate-with-text-v3` (`first_frame == last_frame` for `run`).

### B. Rotations (Furniture, Props, Standalone Buildings, 8-Dir Characters)
- Use `rotate` mode (`/generate-8-rotations-v3` with `no_background: true`, `first_frame_direction: "south-east"` or `"south"`).
- Pick `N, E, S, W` (4-dir) or all 8 isometric directions.

### C. Static Assets (Inventory Icons, Ground Items, Trees, Tiles, Spell VFX)
- **Inventory / UI Icons (`32×32` or `64×64`):** `static --kind icon` (`/create-image-pixflux`, `no_background: true`).
- **Trees / Flora / Ground Items / 1-Dir Props:** `static --kind object` (`/create-1-direction-object`).
- **Isometric Ground Tiles:** `static --kind tile` (`/create-isometric-tile`).
- **Magic Spell VFX:** `static --kind vfx` (`/vfx` or `/animate-with-text-v3` with `no_background: true`).

---

## 5. Verification GIF & Godot Atlas Export

1. **Always generate a 1:1 in-game verification GIF first** on the target biome's ground color with crisp bottom-pixel foot anchoring (`foot_y = 212` on `256×256` at `scale: 2`) and grounded isometric shadow, then **embed it in a user-facing artifact** so the user can watch the animations live inline and approve before wiring into the game!
2. Once approved, pack into IdleRealm's native Godot layer format:
   - `assets/rendered/layers/<name>.png` + `assets/rendered/layers/<name>.json` (via `tools/blender/render_layers.py`'s `RL.pack`, `scale: 2`, anchor `(128, 212)`).
   - For static icons/props/tiles, save to `assets/rendered/items/`, `assets/rendered/`, or the requested project folder.
3. Optionally wire the new entry into `data/monsters.json`, `data/items.json`, `data/spells.json`, or `data/pois.json` if the user asks.
