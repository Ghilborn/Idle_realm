"""PixelLab v2 API — Generate Run, Swing, and Die animations directly from a 2D cutout PNG.

Reads `PIXELLAB_API_KEY` from the environment (never hardcoded).
Outputs individual transparent frames + a 3-column 1:1 IdleRealm looping GIF on wet sand.

Usage:
    $env:PIXELLAB_API_KEY="pixl_..."
    python tools/ai_2d/pixellab_animate.py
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

CUTOUT_PNG = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "option3_drowned_mariner_cutout.png")
OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "pixellab_mariner")
API_BASE = "https://api.pixellab.ai/v2"


def _api_request(method: str, path: str, token: str, payload: dict | None = None) -> dict:
    url = f"{API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "IdleRealm/1.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"PixelLab {method} {path} HTTP {e.code}: {body}") from e


def prepare_square_first_frame(cutout_path: str, size: int = 128, char_h: int = 96) -> tuple[Image.Image, str]:
    """Center the cutout on a transparent square canvas with headroom for swings & death fall."""
    img = Image.open(cutout_path).convert("RGBA")
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    w, h = img.size
    scale = char_h / float(max(h, 1))
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = (size - nw) // 2
    py = size - nh - 12  # 12px bottom margin, ~20px top headroom
    canvas.alpha_composite(resized, (px, py))

    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return canvas, b64


def decode_b64_image(item) -> Image.Image:
    """Handle either {'base64': ...} dict, raw base64 string, or {'url': ...}."""
    if isinstance(item, dict):
        if "base64" in item and item["base64"]:
            raw = base64.b64decode(item["base64"])
            return Image.open(io.BytesIO(raw)).convert("RGBA")
        if "url" in item and item["url"]:
            req = urllib.request.Request(item["url"], headers={"User-Agent": "IdleRealm/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return Image.open(io.BytesIO(resp.read())).convert("RGBA")
        if "image" in item:
            return decode_b64_image(item["image"])
    elif isinstance(item, str):
        if item.startswith("http"):
            req = urllib.request.Request(item, headers={"User-Agent": "IdleRealm/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return Image.open(io.BytesIO(resp.read())).convert("RGBA")
        raw = base64.b64decode(item)
        return Image.open(io.BytesIO(raw)).convert("RGBA")
    raise ValueError(f"Unrecognized PixelLab image payload: {type(item)} {str(item)[:120]}")


def extract_frames_from_job(job_resp: dict) -> list[Image.Image]:
    lr = job_resp.get("last_response") or job_resp.get("result") or job_resp
    if isinstance(lr, dict):
        for key in ("images", "frames", "animation_frames"):
            if key in lr and isinstance(lr[key], list) and lr[key]:
                return [decode_b64_image(x) for x in lr[key]]
        # Check nested data dict
        if "data" in lr and isinstance(lr["data"], dict):
            for key in ("images", "frames"):
                if key in lr["data"] and isinstance(lr["data"][key], list):
                    return [decode_b64_image(x) for x in lr["data"][key]]
    raise RuntimeError(f"Could not find frames in PixelLab response: {json.dumps(job_resp)[:500]}")


def composite_on_sand(frame: Image.Image, cell: int = 256, foot_y: int = 212) -> Image.Image:
    """Upscale 128x128 PixelLab frame cleanly to 1:1 IdleRealm scale (256x256) with ground shadow."""
    # Nearest-neighbor 1.75x or Lanczos 1.8x so crisp voxel/pixel detail stays super sharp!
    target = 216
    up = frame.resize((target, target), Image.Resampling.NEAREST)

    canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    # Subtle grounded shadow
    sh = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    spx = sh.load()
    cx = cell * 0.5
    sh_rx, sh_ry = 44.0, 14.0
    for y in range(int(foot_y - 18), int(foot_y + 18)):
        dy = (y - (foot_y - 2.0)) / sh_ry
        dy2 = dy * dy
        if dy2 >= 1.0:
            continue
        for x in range(int(cx - 48), int(cx + 48)):
            dx = (x - cx) / sh_rx
            d2 = dx * dx + dy2
            if d2 < 1.0:
                spx[x, y] = (0, 0, 0, int(((1.0 - d2) ** 1.6) * 105))
    canvas.alpha_composite(sh, (0, 0))
    px = (cell - target) // 2
    py = foot_y - int(target * (116.0 / 128.0))
    canvas.alpha_composite(up, (px, py))
    return canvas


def main():
    token = os.environ.get("PIXELLAB_API_KEY", "").strip()
    if not token:
        print("ERROR: Set PIXELLAB_API_KEY environment variable first.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(OUT_DIR, exist_ok=True)
    first_img, first_b64 = prepare_square_first_frame(CUTOUT_PNG, size=128, char_h=96)
    first_img.save(os.path.join(OUT_DIR, "input_first_frame_128.png"))

    jobs_spec = [
        ("run",   8, "heavy shambling undead sailor walking forward, alternating footsteps, dragging rusted iron ship anchor in right hand, glowing teal lantern swaying on left hip"),
        ("swing", 6, "heavy melee attack: raising rusted iron ship anchor overhead with right arm and slamming it down forward with force, then recovering"),
        ("die",   6, "defeated death animation: staggering backward, dropping to knees, and collapsing flat onto the ground motionless"),
    ]

    existing_jobs = {}
    if os.environ.get("PIXELLAB_RUN_JOB_ID"):
        existing_jobs["run"] = os.environ["PIXELLAB_RUN_JOB_ID"].strip()

    results: dict[str, list[Image.Image]] = {}
    t0 = time.time()
    for aname, fcount, prompt in jobs_spec:
        if aname in existing_jobs:
            jid = existing_jobs[aname]
            print(f"[pixellab] Reusing existing {aname} job_id={jid}")
        else:
            payload = {
                "first_frame": {"type": "base64", "base64": first_b64, "format": "png"},
                "action": prompt,
                "frame_count": fcount,
                "no_background": True,
                "enhance_prompt": True,
                "seed": 42,
            }
            resp = _api_request("POST", "/animate-with-text-v3", token, payload)
            jid = resp.get("background_job_id") or resp.get("job_id") or resp.get("id")
            print(f"[pixellab] Submitted {aname} ({fcount}f) -> job_id={jid}", flush=True)

        # Sequential polling (Tier 0 allows 1 concurrent job)
        while True:
            st = _api_request("GET", f"/background-jobs/{jid}", token)
            status = st.get("status", "unknown")
            print(f"[pixellab] {aname}: {status} ({time.time() - t0:.0f}s)", flush=True)
            if status in ("completed", "done", "succeeded"):
                frames = extract_frames_from_job(st)
                for idx, fr in enumerate(frames):
                    fr.save(os.path.join(OUT_DIR, f"{aname}_{idx:02d}.png"))
                results[aname] = frames
                break
            elif status in ("failed", "error"):
                raise RuntimeError(f"PixelLab job {aname} ({jid}) failed: {json.dumps(st)[:400]}")
            time.sleep(4.0)

    # Build 3-column 1:1 IdleRealm looping GIF on wet coastal sand
    run_tiles = [composite_on_sand(f) for f in results["run"]]
    swing_tiles = [composite_on_sand(f) for f in results["swing"]]
    die_tiles = [composite_on_sand(f) for f in results["die"]]

    # Sync all 3 columns to 8 ticks (run=8f, swing=6f+2 recover, die=6f+2 hold)
    run8 = run_tiles[:8]
    swing8 = swing_tiles + [swing_tiles[-1], swing_tiles[0]]
    die8 = die_tiles + [die_tiles[-1], die_tiles[-1]]

    cell, hdr = 256, 36
    W, H = cell * 3, hdr + cell
    sand = (0x7E, 0x78, 0x6A, 255)
    bar = (26, 31, 35, 255)
    titles = ["PIXELLAB RUN (8F)", "PIXELLAB SWING (6F)", "PIXELLAB DIE (6F)"]

    gif_frames = []
    for t in range(8):
        board = Image.new("RGBA", (W, H), sand)
        draw = ImageDraw.Draw(board)
        draw.rectangle([0, 0, W, hdr], fill=bar)
        for ci, ttl in enumerate(titles):
            bb = draw.textbbox((0, 0), ttl)
            draw.text((ci * cell + (cell - (bb[2] - bb[0])) // 2, 12), ttl, fill=(224, 242, 240))
        board.alpha_composite(run8[t], (0, hdr))
        board.alpha_composite(swing8[t], (cell, hdr))
        board.alpha_composite(die8[t], (cell * 2, hdr))
        gif_frames.append(board.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT))

    out_gif = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "pixellab_mariner_anim.gif")
    gif_frames[0].save(
        out_gif,
        save_all=True,
        append_images=gif_frames[1:],
        duration=130,
        loop=0,
        optimize=True,
    )
    print(f"[pixellab] SAVED GIF -> {out_gif}")


if __name__ == "__main__":
    main()
