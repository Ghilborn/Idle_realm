"""Stack several look-and-fix boards into one image: python tools/blender/stations_stack.py out.png board1.png board2.png ..."""
import sys
from PIL import Image
ims = [Image.open(p).convert("RGB") for p in sys.argv[2:]]
W = max(i.width for i in ims)
k = min(1.0, 1500 / W)
ims = [i.resize((int(i.width * k), int(i.height * k)), Image.LANCZOS) for i in ims]
o = Image.new("RGB", (max(i.width for i in ims), sum(i.height + 6 for i in ims)), (10, 10, 10))
y = 0
for i in ims:
    o.paste(i, (0, y)); y += i.height + 6
o.save(sys.argv[1]); print(o.size)
