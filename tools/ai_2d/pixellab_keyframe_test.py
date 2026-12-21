"""PixelLab v2 Keyframe-Guided Interpolation Test (`first_frame` + `last_frame` on /animate-with-text-v3).

Uses the clean chroma-keyed keyframes from the user's 3x4 green-screen sheet:
  - SWING: overhead anchor raise (first_frame) -> heavy ground slam (last_frame), 6 frames
  - DIE:   standing Drowned Mariner (first_frame) -> lying flat corpse (last_frame), 6 frames

Usage:
    $env:PIXELLAB_API_KEY="pixl_..."
    python tools/ai_2d/pixellab_keyframe_test.py <green_sheet.jpg>
"""

from __future__ import annotations

import base64
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from PIL import Image, ImageDraw

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
sys.path.insert(0, os.path.join(_REPO_ROOT, "tools", "blender", "beach_enemies"))
from slice_green_sheet_to_gif import chroma_key_green, extract_row_frames  # noqa: E402

OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "pixellab_keyframe")
API_BASE = "https://api.pixellab.ai/v2"


def _api(method: str, path: str, token: str, payload: dict | None = None) -> dict:
    url = f"{API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "IdleRealm/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"PixelLab {method} {path} HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}") from e


def _to_canvas_b64(crop: Image.Image, ref_scale: float, size: int = 128, foot_y: int = 118) -> tuple[Image.Image, str]:
    cw, ch = crop.size
    nw = max(1, min(size - 4, int(round(cw * ref_scale))))
    nh = max(1, min(size - 4, int(round(ch * ref_scale))))
    res = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = (size - nw) // 2
    py = max(2, min(size - nh - 2, foot_y - nh))
    canvas.alpha_composite(res, (px, py))
    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return canvas, base64.b64encode(buf.getvalue()).decode("ascii")


def _decode_img(item) -> Image.Image:
    if isinstance(item, dict):
        if item.get("base64"):
            return Image.open(io.BytesIO(base64.b64decode(item["base64"]))).convert("RGBA")
        if item.get("url"):
            req = urllib.request.Request(item["url"], headers={"User-Agent": "IdleRealm/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGBA")
    elif isinstance(item, str):
        if item.startswith("http"):
            req = urllib.request.Request(item, headers={"User-Agent": "IdleRealm/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGBA")
        return Image.open(io.BytesIO(base64.b64decode(item))).convert("RGBA")
    raise ValueError(f"Unknown image item: {str(item)[:100]}")


def _run_keyframe_job(name: str, first_b64: str, last_b64: str, action: str, fcount: int, token: str) -> list[Image.Image]:
    payload = {
        "first_frame": {"type": "base64", "base64": first_b64, "format": "png"},
        "last_frame": {"type": "base64", "base64": last_b64, "format": "png"},
        "action": action,
        "frame_count": fcount,
        "no_background": True,
        "enhance_prompt": True,
        "seed": 42,
    }
    resp = _api("POST", "/animate-with-text-v3", token, payload)
    jid = resp.get("background_job_id") or resp.get("job_id") or resp.get("id")
    print(f"[pixellab_kf] Submitted {name} ({fcount}f) -> job_id={jid}", flush=True)
    t0 = time.time()
    while True:
        st = _api("GET", f"/background-jobs/{jid}", token)
        status = st.get("status", "unknown")
        print(f"[pixellab_kf] {name}: {status} ({time.time() - t0:.0f}s)", flush=True)
        if status in ("completed", "done", "succeeded"):
            lr = st.get("last_response") or st.get("result") or st
            imgs = lr.get("images") or lr.get("frames") or (lr.get("data", {}) or {}).get("images")
            return [_decode_img(x) for x in imgs]
        if status in ("failed", "error"):
            raise RuntimeError(f"Job {name} failed: {json.dumps(st)[:400]}")
        time.sleep(4.0)


def _place_tile(fr: Image.Image, cell: int = 256, foot_y: int = 212) -> Image.Image:
    # Snap bottom opaque pixel cleanly onto foot_y so fallen corpse never hovers!
    up = fr.resize((216, 216), Image.Resampling.NEAREST)
    bbox = up.getbbox()
    canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    sh = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    spx = sh.load()
    cx = cell * 0.5
    bw = (bbox[2] - bbox[0]) if bbox else 80
    bh = (bbox[3] - bbox[1]) if bbox else 140
    sh_rx = max(36.0, bw * 0.44) if bh < 95 else 42.0
    sh_ry = 15.0 if bh < 95 else 13.0
    for y in range(int(foot_y - 18), int(foot_y + 18)):
        dy = (y - (foot_y - 2.0)) / sh_ry
        if dy * dy >= 1.0:
            continue
        for x in range(int(cx - sh_rx - 4), int(cx + sh_rx + 4)):
            dx = (x - cx) / sh_rx
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                spx[x, y] = (0, 0, 0, int(((1.0 - d2) ** 1.6) * 105))
    canvas.alpha_composite(sh, (0, 0))
    if bbox:
        tight = up.crop(bbox)
        tw, th = tight.size
        canvas.alpha_composite(tight, (max(2, min(cell - tw - 2, (cell - tw) // 2)), max(2, min(cell - th - 2, foot_y - th))))
    return canvas


def main():
    token = os.environ.get("PIXELLAB_API_KEY", "").strip()
    if not token:
        sys.exit("Missing PIXELLAB_API_KEY")
    sheet_path = sys.argv[1]
    os.makedirs(OUT_DIR, exist_ok=True)

    sheet = chroma_key_green(Image.open(sheet_path).convert("RGB"))
    swing_crops = extract_row_frames(sheet, 1)
    die_crops = extract_row_frames(sheet, 2)

    standing_h = max(swing_crops[0].size[1], die_crops[0].size[1])
    ref_scale = 92.0 / float(max(standing_h, 1))

    sw_f0_img, sw_f0 = _to_canvas_b64(swing_crops[0], ref_scale)
    sw_f2_img, sw_f2 = _to_canvas_b64(swing_crops[2], ref_scale)
    di_f0_img, di_f0 = _to_canvas_b64(die_crops[0], ref_scale)
    di_f2_img, di_f2 = _to_canvas_b64(die_crops[2], ref_scale)
    sw_f0_img.save(os.path.join(OUT_DIR, "kf_swing_start.png"))
    sw_f2_img.save(os.path.join(OUT_DIR, "kf_swing_end.png"))
    di_f0_img.save(os.path.join(OUT_DIR, "kf_die_start.png"))
    di_f2_img.save(os.path.join(OUT_DIR, "kf_die_end.png"))

    swing_frs = _run_keyframe_job(
        "swing", sw_f0, sw_f2,
        "heavy overhead melee cleave slamming rusted iron anchor down onto the ground",
        6, token,
    )
    die_frs = _run_keyframe_job(
        "die", di_f0, di_f2,
        "undead sailor collapsing to knees and falling flat dead onto the ground",
        6, token,
    )

    for i, fr in enumerate(swing_frs):
        fr.save(os.path.join(OUT_DIR, f"swing_{i:02d}.png"))
    for i, fr in enumerate(die_frs):
        fr.save(os.path.join(OUT_DIR, f"die_{i:02d}.png"))

    sw_tiles = [_place_tile(f) for f in swing_frs]
    di_tiles = [_place_tile(f) for f in die_frs]

    # Build 2-column looping GIF (SWING | DIE) with 2-frame hold on end
    sw_loop = sw_tiles + [sw_tiles[-1], sw_tiles[0]]
    di_loop = di_tiles + [di_tiles[-1], di_tiles[-1]]
    cell, hdr = 256, 36
    W, H = cell * 2, hdr + cell
    sand = (0x7E, 0x78, 0x6A, 255)
    bar = (26, 31, 35, 255)
    titles = ["PIXELLAB KEYFRAME SWING (6F)", "PIXELLAB KEYFRAME DIE (6F)"]

    gif_frames = []
    for t in range(len(sw_loop)):
        b = Image.new("RGBA", (W, H), sand)
        dr = ImageDraw.Draw(b)
        dr.rectangle([0, 0, W, hdr], fill=bar)
        for ci, ttl in enumerate(titles):
            bb = dr.textbbox((0, 0), ttl)
            dr.text((ci * cell + (cell - (bb[2] - bb[0])) // 2, 12), ttl, fill=(224, 242, 240))
        b.alpha_composite(sw_loop[t], (0, hdr))
        b.alpha_composite(di_loop[t], (cell, hdr))
        gif_frames.append(b.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT))

    out_gif = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "pixellab_keyframe_anim.gif")
    gif_frames[0].save(out_gif, save_all=True, append_images=gif_frames[1:], duration=135, loop=0, optimize=True)
    print(f"[pixellab_kf] SAVED GIF -> {out_gif}")


if __name__ == "__main__":
    main()
