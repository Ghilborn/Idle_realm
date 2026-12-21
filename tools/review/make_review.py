"""Owner review package for the Meshy voxel heroes (dev tool, PIL only).

  python tools/review/make_review.py plan       -> build/review/spec_<sex>_<outfits|mix>.json, build/review/layers/rvt__*, build/review/plan.json
  (run Godot for each spec: see docs/plans/review.md)
  python tools/review/make_review.py assemble  -> GIFs, fronts, contact sheets under build/review/, docs/plans/review.md
"""
import colorsys, hashlib, json, os, random, re, sys
from PIL import Image, ImageChops

ROOT = "A:/IdleRealm"
LAYERS = ROOT + "/assets/rendered/layers"
OUT = ROOT + "/build/review"
TINTED = OUT + "/layers"
ORDER = ["feet", "legs", "ARMS", "chest", "neck", "waist", "HAIR", "hands", "ring", "head"]  # between body and weapon
SLOTS = ["feet", "legs", "chest", "waist", "hands", "head", "neck", "ring"]
SEED = 20261216


def on_disk():
    names = set()
    for f in os.listdir(LAYERS):
        if f.startswith("meshy_") and f.endswith(".json"):
            names.add(f[:-5])
    return names


def pieces(sex, names):
    """{game outfit: {slot: layer}}"""
    out = {}
    for n in sorted(names):
        m = re.fullmatch(r"meshy_%s_([a-z0-9]+)_(feet|legs|chest|waist|hands|head|neck|ring)" % sex, n)
        if m:
            out.setdefault(m.group(1), {})[m.group(2)] = n
    return out


def hair_for(sex, outfit, names, style=None):
    """hair layer that matches the outfit's head piece, or None (head hides the hair)"""
    styles = ["loose_ponytail"] if sex == "f" else ["short", "long", "shaggy", "spiky", "swept", "braids"]
    st = style or styles[0]
    on = "meshy_%s_hair_%s_on_%s" % (sex, st, outfit)
    bare = "meshy_%s_hair_%s" % (sex, st)
    return on, bare


def outfit_layers(sex, outfit, slots, names):
    layers = ["meshy_%s_body" % sex]
    hair = None
    if "head" in slots:
        on, _ = hair_for(sex, outfit, names)
        hair = on if on in names else None
    else:
        hair = hair_for(sex, outfit, names)[1]
    for s in ORDER:
        if s == "HAIR":
            if hair:
                layers.append(hair)
        elif s == "ARMS":
            layers.append("meshy_%s_arms" % sex)
        elif s in slots:
            layers.append(slots[s])
    return layers, hair


# ---- recolouring (same formula as shaders/ore_tint.gdshader, baked per piece) -----------------
def _shade(lum_img, hair):
    k0, k1 = (0.45, 2.1) if hair else (0.35, 1.6)
    return lum_img.point(lambda v: min(255, round(min(1.6, k0 + v / 255.0 * k1) / 1.6 * 255)))


def tint_layer(src, colours, tag):
    """colours: {alpha marker: (r,g,b)}; writes build/review/layers/rvt__<src>__<tag>.* and returns the new name."""
    new = "rvt__%s__%s" % (src, tag)
    os.makedirs(TINTED, exist_ok=True)
    meta = json.load(open("%s/%s.json" % (LAYERS, src)))
    pages = []
    for p in meta["pages"]:
        im = Image.open("%s/%s" % (LAYERS, p)).convert("RGBA")
        r, g, b, a = im.split()
        hist = a.histogram()
        dom = max(colours, key=lambda z: hist[z])
        lum = im.convert("L")
        chans = [r, g, b]
        for z, col in colours.items():
            mask = a.point(lambda v, z=z: 255 if v == z else 0)
            if z == dom:
                edge = a.point(lambda v: 255 if 0 < v < 247 else 0)  # soft outer edge carries no marker
                mask = ImageChops.lighter(mask, edge)
            shade = _shade(lum, z == 247)
            for i in range(3):
                t = ImageChops.multiply(Image.new("L", im.size, col[i]), shade).point(lambda v: min(255, int(v * 1.6)))
                t = Image.blend(chans[i], t, 0.9)
                chans[i] = Image.composite(t, chans[i], mask)
        pn = "%s%s" % (new, p[len(src):])
        Image.merge("RGBA", (chans[0], chans[1], chans[2], a)).save("%s/%s" % (TINTED, pn))
        pages.append(pn)
    meta["pages"] = pages
    masks = []
    for m in meta.get("masks", []):
        mn = "%s%s" % (new, m[len(src):])
        Image.open("%s/%s" % (LAYERS, m)).save("%s/%s" % (TINTED, mn))
        masks.append(mn)
    meta["masks"] = masks
    json.dump(meta, open("%s/%s.json" % (TINTED, new), "w"))
    return new


def rand_colours(rng, layer):
    def hsv(h, s, v):
        return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h % 1.0, s, v))
    h = rng.random()
    main = hsv(h, rng.uniform(0.35, 0.8), rng.uniform(0.55, 0.95))
    second = hsv(h + rng.uniform(-0.12, 0.12), rng.uniform(0.3, 0.75), rng.uniform(0.6, 1.0))
    leather = hsv(rng.random(), rng.uniform(0.3, 0.7), rng.uniform(0.35, 0.7))
    if "_hair_" in layer:
        return {247: hsv(h, rng.uniform(0.45, 0.9), rng.uniform(0.5, 0.95))}, main
    return {254: main, 253: second, 252: leather}, main


def hexc(c):
    return "#%02x%02x%02x" % c


def plan():
    names = on_disk()
    os.makedirs(OUT, exist_ok=True)
    info = {"outfits": {}, "mix": {}}
    rng = random.Random(SEED)
    for sex in "fm":
        P = pieces(sex, names)
        jobs = []
        for outfit, slots in P.items():
            layers, hair = outfit_layers(sex, outfit, slots, names)
            for s in names and layers:
                assert s in names, s
            info["outfits"]["%s_%s" % (sex, outfit)] = {"sex": sex, "outfit": outfit, "layers": layers, "slots": sorted(slots), "hair": hair}
            jobs.append({"id": "%s_%s" % (sex, outfit), "mode": "front", "layers": layers})
            jobs.append({"id": "%s_%s" % (sex, outfit), "mode": "run", "layers": layers})
        json.dump({"out": OUT + "/frames", "jobs": jobs}, open("%s/spec_%s_outfits.json" % (OUT, sex), "w"))
        # mix and match
        jobs = []
        for i in range(1, 6):
            chosen = {}
            for s in SLOTS:
                avail = sorted(l for o in P.values() for sl, l in o.items() if sl == s)
                p = 1.0 if s in ("chest", "legs") else 0.5 if s in ("neck", "ring") else 0.85
                if avail and rng.random() < p:
                    chosen[s] = rng.choice(avail)
            hair = None
            if "head" in chosen:
                om = re.fullmatch(r"meshy_%s_([a-z0-9]+)_head" % sex, chosen["head"])
                styles = ["loose_ponytail"] if sex == "f" else ["short", "long", "shaggy", "spiky", "swept", "braids"]
                st = rng.choice(styles)
                on = "meshy_%s_hair_%s_on_%s" % (sex, st, om.group(1))
                hair = on if on in names else None
            else:
                styles = ["loose_ponytail"] if sex == "f" else ["short", "long", "shaggy", "spiky", "swept", "braids"]
                hair = "meshy_%s_hair_%s" % (sex, rng.choice(styles))
            used, desc, final = {}, [], ["meshy_%s_body" % sex]
            worn = dict(chosen)
            for s in ORDER:
                if s == "HAIR":
                    lay = hair
                elif s == "ARMS":
                    final.append("meshy_%s_arms" % sex)
                    continue
                else:
                    lay = worn.get(s)
                if not lay:
                    continue
                cols, main = rand_colours(rng, lay)
                tag = hashlib.md5(json.dumps(sorted(cols.items())).encode()).hexdigest()[:6]
                nn = tint_layer(lay, cols, tag)
                final.append(nn)
                desc.append({"layer": lay, "colours": {str(k): hexc(v) for k, v in cols.items()}})
            mid = "%s_mix%d" % (sex, i)
            info["mix"][mid] = {"sex": sex, "pieces": desc, "bare": [s for s in SLOTS if s not in chosen], "hair": hair}
            jobs.append({"id": mid, "mode": "front", "layers": final})
        json.dump({"out": OUT + "/frames", "jobs": jobs}, open("%s/spec_%s_mix.json" % (OUT, sex), "w"))
    json.dump(info, open(OUT + "/plan.json", "w"), indent=1)
    print("planned", len(info["outfits"]), "outfits,", len(info["mix"]), "mixes")


def crop_up(png, dst, scale=2):
    im = Image.open(png).convert("RGB")
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(dst)


def make_gif(frames, dst, max_mb=2.4):
    ims = [Image.open(f).convert("RGB") for f in frames]
    for colors, scale in ((256, 1.0), (128, 1.0), (64, 1.0), (64, 0.8)):
        # palette from the hero crops of every frame (+ one full frame for the ground), so skin tones are not lost to grass greens
        crops = [im.crop((60, 150, 300, 430)) for im in ims]
        mont = Image.new("RGB", (240 * len(crops) + ims[0].width, max(280, ims[0].height)))
        for i, c in enumerate(crops):
            mont.paste(c, (240 * i, 0))
        mont.paste(ims[0], (240 * len(crops), 0))
        pal = mont.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
        out = []
        for im in ims:
            if scale != 1.0:
                im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
            out.append(im.quantize(colors=colors, palette=pal if scale == 1.0 else None, dither=Image.Dither.NONE))
        out[0].save(dst, save_all=True, append_images=out[1:], duration=39, loop=0, optimize=False, disposal=1)
        if os.path.getsize(dst) < max_mb * 1e6:
            return
    print("WARNING gif over size", dst, os.path.getsize(dst))


def assemble():
    info = json.load(open(OUT + "/plan.json"))
    fr = OUT + "/frames"
    for d in ("gif", "front", "mix"):
        os.makedirs("%s/%s" % (OUT, d), exist_ok=True)
    for oid in info["outfits"]:
        runs = sorted(f for f in os.listdir("%s/%s" % (fr, oid)) if f.startswith("r"))
        make_gif(["%s/%s/%s" % (fr, oid, f) for f in runs], "%s/gif/%s.gif" % (OUT, oid))
        crop_up("%s/%s/front.png" % (fr, oid), "%s/front/%s.png" % (OUT, oid))
    for mid in info["mix"]:
        crop_up("%s/%s/front.png" % (fr, mid), "%s/mix/%s.png" % (OUT, mid))
    for sex in "fm":
        ids = [o for o in info["outfits"] if o.startswith(sex + "_")]
        cols = 6
        rows = (len(ids) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 360, rows * 480), (30, 30, 30))
        for i, oid in enumerate(ids):
            sheet.paste(Image.open("%s/%s/front.png" % (fr, oid)).convert("RGB"), ((i % cols) * 360, (i // cols) * 480))
        sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS).save("%s/contact_%s.png" % (OUT, sex))
    print("assembled")



def write_md():
    info = json.load(open(OUT + "/plan.json"))
    rel = "../../build/review"
    L = []
    L.append("# Review: Meshy voxel heroes in game (2026-12-16)\n")
    L.append("Everything below is captured in the live game (Godot, Mobile renderer, camera zoom 1.5, `--seed=7 --start=open`: an open meadow clearing with trees further off; HUD, NPCs and monsters hidden or absent). "
             "Outfit = the kept pieces that share one game name (`meshy_<f|m>_<outfit>_<slot>`), plus the matching hair layer (`hair_<style>_on_<outfit>` when the outfit has a head piece that shows hair, no hair when the head piece hides it, the bare hair layer when there is no head piece: female `loose_ponytail`, male `short`). "
             "Slots with no piece are the bare body / arms (underwear shows). No weapon is drawn. Layer order: body, feet, legs, arms, chest, neck, waist, hair, hands, ring, head (neck/ring position is my assumption). Class 1h animations only.\n")
    L.append("* Run GIFs: 16 frames, one run cycle (`run_se`), the hero really moves, ground scrolls; crop 360x480. Fronts: stance facing the camera (`stance_s`), upscaled 2x.")
    L.append("* Colours of the outfit pictures are the raw Meshy texture colours (the hero's skin/hair tint is switched off for the capture).")
    L.append("* Regenerate: `python tools/review/make_review.py plan`, run `build/review/run.sh <f|m> <outfits|mix>` (4 Godot runs), `python tools/review/make_review.py assemble`, `... md`.\n")
    names = {"f": "Female", "m": "Male"}
    for sex in "fm":
        L.append("## %s outfits\n" % names[sex])
        L.append("Contact sheet of all fronts:\n\n![%s fronts](%s/contact_%s.png)\n" % (names[sex], rel, sex))
        L.append("| outfit | run | front | slots worn | slots bare (missing) | hair layer |")
        L.append("|---|---|---|---|---|---|")
        for oid, o in info["outfits"].items():
            if o["sex"] != sex:
                continue
            miss = [s for s in ["feet", "legs", "chest", "waist", "hands", "head"] if s not in o["slots"]]
            hair = (o["hair"] or "none (head piece hides hair)").replace("meshy_%s_" % sex, "")
            L.append("| `%s` | <img src=\"%s/gif/%s.gif\" width=\"200\"> | <img src=\"%s/front/%s.png\" width=\"200\"> | %s | %s | `%s` |"
                     % (o["outfit"], rel, oid, rel, oid, ", ".join(o["slots"]), ", ".join(miss) or "-", hair))
        L.append("")
    L.append("## Mix and match (random pieces, random hues, seed %d)\n" % SEED)
    L.append("Each slot gets a random piece from all pieces of that sex on disk (chest and legs always, the others with 85% chance, neck/ring 50%); the hair follows the head piece. "
             "Hues are baked per piece into recoloured copies of the sheets (`build/review/layers/rvt__*`, source art untouched) with the same formula as `shaders/ore_tint.gdshader`: "
             "marker 254 main dye, 253 second dye, 252 leather, 247 hair; unmarked (alpha 255) voxels keep their texture colour, which gives the speckle. The game's own tint is one set of zones for the whole figure, so per-piece hues needed this offline step.\n")
    for sex in "fm":
        L.append("### %s\n" % names[sex])
        for mid, m in info["mix"].items():
            if m["sex"] != sex:
                continue
            L.append("**%s**\n\n![%s](%s/mix/%s.png)\n" % (mid, mid, rel, mid))
            parts = []
            for p in m["pieces"]:
                cols = ", ".join("%s=%s" % ({"254": "main", "253": "2nd", "252": "leather", "247": "hair"}[k], v) for k, v in p["colours"].items())
                parts.append("`%s` (%s)" % (p["layer"].replace("meshy_%s_" % sex, ""), cols))
            L.append("Pieces: " + "; ".join(parts) + ". Bare: " + (", ".join(m["bare"]) or "-") + ".\n")
    open(ROOT + "/docs/plans/review.md", "w", newline="\n").write("\n".join(L) + "\n")
    print("md lines", len(L))


if __name__ == "__main__":
    {"plan": plan, "assemble": assemble, "md": write_md}[sys.argv[1]]()
