"""Dev: a GIF of each trade station in use in game. python tools/station_gifs.py [building ...]
Starts the game inside the building (throwaway game, --start=<building>), records frames with --write-movie, crops around the
centre and builds build/shots/gif_<building>.gif. Needs Godot 4.7 and PIL."""
import os, subprocess, sys, glob
from PIL import Image
G = "C:/Godot/Godot_v4.7.2-stable_win64_console.exe"
BUILD = sys.argv[1:] or ["blacksmith", "smelter", "carpenter", "bowyer", "tailor"]
os.makedirs("build/shots/g", exist_ok=True)
for b in BUILD:
    for f in glob.glob("build/shots/g/*.png"): os.remove(f)
    open("override.cfg", "w").write("[display]\n\nwindow/size/window_width_override=0\nwindow/size/window_height_override=0\n")
    try:
        subprocess.run([G, "--path", ".", "--resolution", "720x1280", "--write-movie", "build/shots/g/f.png", "--fixed-fps", "30",
                        "--quit-after", "450", "--", "--start=" + b, "--demo=craft", "--station=" + b, "--seed=7", "--zoom=1.0"], capture_output=True, timeout=600)
    finally:
        os.remove("override.cfg")
    fr = sorted(glob.glob("build/shots/g/f*.png"))[20::6]
    ims = [Image.open(p).convert("RGB").crop((0, 200, 720, 1000)).resize((540, 600)) for p in fr]
    if ims:
        ims[0].save("build/shots/gif_%s.gif" % b, save_all=True, append_images=ims[1:], duration=100, loop=0, optimize=True)
        print(b, len(ims), "frames")
