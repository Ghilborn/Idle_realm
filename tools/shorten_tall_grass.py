"""Squashes the blades of assets/rendered/tall_grass.png towards the ground so meadow grass stands about waist
high on the hero (owner, 2026-12-04). Run it once after the sheet is re-rendered:
    python tools/shorten_tall_grass.py [share=0.5]
Tiles are 128 x 256 px, the ground line 32 px above a tile's bottom."""
import sys

from PIL import Image

PATH = "assets/rendered/tall_grass.png"
TILE_W, TILE_H, GROUND = 128, 256, 256 - 32

share = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
sheet = Image.open(PATH).convert("RGBA")
out = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
for y in range(0, sheet.height, TILE_H):
    for x in range(0, sheet.width, TILE_W):
        tile = sheet.crop((x, y, x + TILE_W, y + TILE_H))
        # (premultiplied while resizing, or the clear pixels' colour bleeds into the blade edges)
        small = tile.convert("RGBa").resize((TILE_W, round(TILE_H * share)), Image.BOX).convert("RGBA")
        holder = Image.new("RGBA", (TILE_W, TILE_H), (0, 0, 0, 0))
        holder.paste(small, (0, round(GROUND * (1.0 - share))))
        out.paste(holder, (x, y))
out.save(PATH)
print("shortened", PATH, "to", share)
