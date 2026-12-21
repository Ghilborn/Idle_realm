"""Self-test of tools/cut_frames.py on a made-up two-layer sheet set (prints OK, exit 1 on failure). Run: python tools/test_cut_frames.py"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import cut_frames as C

CLIPS = {"walk": 13, "slash": 22, "shoot": 32, "stance": 10, "fish_fight": 6}


def make(folder, layer, shade):
    os.makedirs(folder, exist_ok=True)
    page = Image.new("RGBA", (4096, 300))
    anims, head = {}, {}
    x = 0
    for clip, n in CLIPS.items():
        rows = []
        for r in range(2):
            row = []
            for i in range(n):
                w, h = 20 + r, 30 + i % 5
                if x + w > 4096:
                    raise SystemExit("fixture too wide")
                # every frame carries its index in the colour so the test can see which one was kept
                page.paste(Image.new("RGBA", (w, h), (i, shade, 7, 255)), (x, 0))
                row.append([0, x, 0, w, h, -w // 2, -h])
                x += w + 2
            rows.append(row)
        anims[clip] = rows
        head[clip] = [[[i, 0, 0, 2, 0] for i in range(n)] for _ in range(2)]
    page.crop((0, 0, x, 40)).save(f"{folder}/{layer}.png")
    json.dump({"scale": 1.0, "pages": [f"{layer}.png"], "anims": anims, "head": head}, open(f"{folder}/{layer}.json", "w"))


def kept_of(folder, layer, clip):
    d = json.load(open(f"{folder}/{layer}.json"))
    pages = [Image.open(f"{folder}/{p}").convert("RGBA") for p in d["pages"]]
    out = []
    for e in d["anims"][clip][0]:
        out.append(pages[e[0]].getpixel((e[1] + 1, e[2] + 1))[0])   # the original frame index, read from the pixels
    return out, d


def main():
    tmp = tempfile.mkdtemp()
    src, out = tmp + "/src", tmp + "/out"
    make(src, "body", 10)
    make(src, "outfit", 200)
    C.cut_folder(src, out, "*=0.5,fish_fight=1")
    keys = C.load_keys()
    for clip, n in CLIPS.items():
        a, da = kept_of(out, "body", clip)
        b, db = kept_of(out, "outfit", clip)
        assert a == b, f"{clip}: layers out of step {a} {b}"            # same frames in every layer
        assert len(a) == (n if n <= 6 else max(5, round(n * 0.5))) or clip == "fish_fight", f"{clip}: count {len(a)}"
        assert len(a) >= min(n, C.MIN_FRAMES), f"{clip}: below the minimum"
        assert a == sorted(set(a)) and a[0] == 0, f"{clip}: {a}"
        info = C.key_info(clip, keys)
        if info["mode"] == "once":
            assert a[-1] == n - 1, f"{clip}: last frame dropped {a}"
        for k in info.get("keys", []):
            assert int(round(k * (n - 1))) in a, f"{clip}: key frame {k} dropped {a}"
        assert [h[0] for h in da["head"][clip][0]] == a, f"{clip}: head track not cut with it"
        for p in da["pages"]:
            im = Image.open(f"{out}/{p}")
            assert max(im.size) <= C.PAGE, f"{p} too big {im.size}"
    assert kept_of(out, "body", "fish_fight")[0] == list(range(6)), "a clip at 1.0 must stay whole"
    assert C.kept_indices("stance", 10, 0.3, keys) == [0, 2, 4, 6, 8], "min 5 frames"
    assert C.kept_indices("walk", 4, 0.3, keys) == [0, 1, 2, 3], "below the minimum stays as it is"
    try:
        C.cut_folder(src, src, "*=0.5")
        raise AssertionError("cut in place must be refused")
    except SystemExit:
        pass
    print("OK")


main()
