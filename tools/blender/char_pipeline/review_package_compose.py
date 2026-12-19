import sys
from PIL import Image, ImageDraw
sex, outfit, hs = sys.argv[1:4]
R = "A:/IdleRealm/build/outfit_review/package"; W = f"A:/IdleRealm/art_src/characters/{sex}/working/preview"
rest = Image.open(f"{W}/anim_{outfit}_REST_hair_{hs}.png").convert("RGB"); w = rest.width; h = rest.height // 3
clips = ["Walking", "Run_03", "Roll_Dodge", "Right_Hand_Sword_Slash"]
strips = []
for c in clips:
    im = Image.open(f"{W}/anim_{outfit}_{c}_hair_{hs}.png").convert("RGB")
    strips.append((c, im))
SW = 3 * w
rows = [(f"{sex} {outfit}  (hair: {hs})  front / side / back", None)]
H = 40 + h
for c, im in strips:
    s = SW / im.width; H += 30 + int(im.height * s)
out = Image.new("RGB", (SW, H), (40, 44, 52)); d = ImageDraw.Draw(out)
d.text((10, 12), rows[0][0], fill=(240, 230, 120))
for i in range(3): out.paste(rest.crop((0, i * h, w, (i + 1) * h)), (i * w, 40))
y = 40 + h
for c, im in strips:
    s = SW / im.width; im2 = im.resize((SW, int(im.height * s)))
    d.text((10, y + 8), f"{c}  (8 frames; top front, bottom her/his left side)", fill=(230, 230, 230)); out.paste(im2, (0, y + 30)); y += 30 + im2.height
out.save(f"{R}/{sex}_{outfit}.png")
run = Image.open(f"{R}/run16/{sex}_{outfit}.png").convert("RGB")
cw = 360; ch = run.height // 2; n = run.width // cw; fr = []
for k in range(n):
    f = Image.new("RGB", (cw * 2, ch)); f.paste(run.crop((k * cw, 0, (k + 1) * cw, ch)), (0, 0)); f.paste(run.crop((k * cw, ch, (k + 1) * cw, 2 * ch)), (cw, 0))
    fr.append(f.quantize(colors=200))
fr[0].save(f"{R}/{sex}_{outfit}_run.gif", save_all=True, append_images=fr[1:], duration=70, loop=0)
print("COMPOSE", sex, outfit, out.size, n)
