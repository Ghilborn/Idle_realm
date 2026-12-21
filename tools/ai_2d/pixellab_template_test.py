"""PixelLab v2 Template Animation Test (/create-character-v3 -> /animate-character mode='template').

Creates a 4-direction 96x96 Drowned Mariner character from our approved reference cutout,
then runs PixelLab's built-in skeleton-driven motion templates (`walking`, `attack`,
`falling-back-death`) on the SE/South direction and builds a 1:1 IdleRealm looping GIF!

Usage:
    $env:PIXELLAB_API_KEY="pixl_..."
    python tools/ai_2d/pixellab_template_test.py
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
OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "pixellab_template")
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
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"PixelLab {method} {path} HTTP {e.code}: {body}") from e


def _prep_ref(cutout_path: str, size: int = 96, char_h: int = 76) -> str:
    img = Image.open(cutout_path).convert("RGBA")
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    w, h = img.size
    sc = char_h / float(max(h, 1))
    nw, nh = max(1, int(round(w * sc))), max(1, int(round(h * sc)))
    res = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(res, ((size - nw) // 2, size - nh - 8))
    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _poll_job(jid: str, token: str, label: str) -> dict:
    t0 = time.time()
    while True:
        st = _api("GET", f"/background-jobs/{jid}", token)
        status = st.get("status", "unknown")
        print(f"[pixellab_tpl] {label}: {status} ({time.time() - t0:.0f}s)", flush=True)
        if status in ("completed", "done", "succeeded"):
            return st
        if status in ("failed", "error"):
            raise RuntimeError(f"Job {label} ({jid}) failed: {json.dumps(st)[:500]}")
        time.sleep(4.0)


def _download_img(url_or_b64) -> Image.Image:
    if isinstance(url_or_b64, dict):
        if url_or_b64.get("base64"):
            return Image.open(io.BytesIO(base64.b64decode(url_or_b64["base64"]))).convert("RGBA")
        if url_or_b64.get("url"):
            req = urllib.request.Request(url_or_b64["url"], headers={"User-Agent": "IdleRealm/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return Image.open(io.BytesIO(resp.read())).convert("RGBA")
    elif isinstance(url_or_b64, str):
        if url_or_b64.startswith("http"):
            req = urllib.request.Request(url_or_b64, headers={"User-Agent": "IdleRealm/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return Image.open(io.BytesIO(resp.read())).convert("RGBA")
        return Image.open(io.BytesIO(base64.b64decode(url_or_b64))).convert("RGBA")
    raise ValueError(f"Cannot decode image: {str(url_or_b64)[:120]}")


def _extract_anim_frames(char_data: dict, anim_name: str, direction: str) -> list[Image.Image]:
    anims = char_data.get("animations") or []
    for a in anims:
        name = a.get("name") or a.get("animation_name") or a.get("template_animation_id") or ""
        if anim_name in name.lower():
            # Check files / frames dict keyed by direction
            for key in ("files", "frames", "directions"):
                val = a.get(key)
                if isinstance(val, dict):
                    dframes = val.get(direction) or next(iter(val.values()), [])
                    if isinstance(dframes, list) and dframes:
                        return [_download_img(x) for x in dframes]
                elif isinstance(val, list) and val:
                    return [_download_img(x) for x in val]
    raise RuntimeError(f"Could not locate frames for {anim_name} in character payload: {json.dumps(char_data)[:600]}")


def _place_on_sand(frame: Image.Image, cell: int = 256, foot_y: int = 212) -> Image.Image:
    up = frame.resize((192, 192), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    sh = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    spx = sh.load()
    cx = cell * 0.5
    for y in range(int(foot_y - 18), int(foot_y + 18)):
        dy = (y - (foot_y - 2.0)) / 14.0
        dy2 = dy * dy
        if dy2 >= 1.0:
            continue
        for x in range(int(cx - 48), int(cx + 48)):
            dx = (x - cx) / 42.0
            d2 = dx * dx + dy2
            if d2 < 1.0:
                spx[x, y] = (0, 0, 0, int(((1.0 - d2) ** 1.6) * 105))
    canvas.alpha_composite(sh, (0, 0))
    canvas.alpha_composite(up, ((cell - 192) // 2, foot_y - 176))
    return canvas


def main():
    token = os.environ.get("PIXELLAB_API_KEY", "").strip()
    if not token:
        sys.exit("Missing PIXELLAB_API_KEY")
    os.makedirs(OUT_DIR, exist_ok=True)

    ref_b64 = _prep_ref(CUTOUT_PNG, size=96, char_h=76)

    # 1. Create 4-direction character from reference cutout (96x96 -> 1 credit per template anim!)
    char_id = os.environ.get("PIXELLAB_CHAR_ID", "").strip()
    if not char_id:
        resp = _api("POST", "/create-character-v3", token, {
            "name": "Drowned Mariner",
            "description": "dark gothic undead medieval sailor in hooded tattered dark oilskin coat with rusted iron anchor in right hand, glowing teal lantern on left hip, cuffed right boot, bare pale-blue left foot",
            "reference_image": {"type": "base64", "base64": ref_b64, "format": "png"},
            "n_directions": 4,
            "image_size": {"width": 96, "height": 96},
            "view": "low top-down",
            "detail": "high detail",
            "no_background": True,
            "seed": 42,
        })
        char_id = resp.get("character_id") or resp.get("id")
        jid = resp.get("background_job_id") or resp.get("job_id")
        print(f"[pixellab_tpl] Created character_id={char_id}, job_id={jid}", flush=True)
        if jid:
            _poll_job(jid, token, "create_character")

    # 2. Trigger built-in skeleton template animations on south direction (skip any already completed!)
    templates = [
        ("walk",  "walking"),
        ("swing", "cross-punch"),
        ("die",   "falling-back-death"),
    ]
    existing_char = _api("GET", f"/characters/{char_id}", token)
    done_names = set()
    for a in (existing_char.get("animations") or []):
        for k in ("name", "animation_name", "template_animation_id"):
            if a.get(k):
                done_names.add(str(a[k]).lower())

    for label, tpl_id in templates:
        if label in done_names or tpl_id in done_names:
            print(f"[pixellab_tpl] Skipping already-completed {label} ({tpl_id})", flush=True)
            continue
        payload = {
            "character_id": char_id,
            "mode": "template",
            "template_animation_id": tpl_id,
            "animation_name": label,
            "directions": ["south"],
            "isometric": True,
            "async_mode": True,
        }
        aresp = _api("POST", "/animate-character", token, payload)
        ajids = aresp.get("background_job_ids") or ([aresp.get("background_job_id")] if aresp.get("background_job_id") else [])
        print(f"[pixellab_tpl] Submitted {label} ({tpl_id}) -> jobs={ajids}", flush=True)
        for j in ajids:
            if j:
                _poll_job(j, token, f"anim_{label}")

    # 3. Fetch full character JSON + animation frames
    char_data = _api("GET", f"/characters/{char_id}", token)
    with open(os.path.join(OUT_DIR, "character.json"), "w", encoding="utf-8") as f:
        json.dump(char_data, f, indent=2)

    seqs = {}
    for label, _ in templates:
        frs = _extract_anim_frames(char_data, label, "south")
        for idx, fr in enumerate(frs):
            fr.save(os.path.join(OUT_DIR, f"{label}_{idx:02d}.png"))
        seqs[label] = [_place_on_sand(fr) for fr in frs]

    # Build looping 3-column GIF (WALK | ATTACK | DEATH) on wet coastal sand
    n_ticks = max(len(seqs["walk"]), len(seqs["swing"]), len(seqs["die"]) + 2)
    cell, hdr = 256, 36
    W, H = cell * 3, hdr + cell
    sand = (0x7E, 0x78, 0x6A, 255)
    bar = (26, 31, 35, 255)
    titles = ["PIXELLAB TEMPLATE WALK", "PIXELLAB TEMPLATE ATTACK", "PIXELLAB TEMPLATE DEATH"]

    die_pad = seqs["die"] + [seqs["die"][-1]] * 2
    gif_frames = []
    for t in range(n_ticks):
        board = Image.new("RGBA", (W, H), sand)
        draw = ImageDraw.Draw(board)
        draw.rectangle([0, 0, W, hdr], fill=bar)
        for ci, ttl in enumerate(titles):
            bb = draw.textbbox((0, 0), ttl)
            draw.text((ci * cell + (cell - (bb[2] - bb[0])) // 2, 12), ttl, fill=(224, 242, 240))
        board.alpha_composite(seqs["walk"][t % len(seqs["walk"])], (0, hdr))
        board.alpha_composite(seqs["swing"][t % len(seqs["swing"])], (cell, hdr))
        board.alpha_composite(die_pad[min(t, len(die_pad) - 1)], (cell * 2, hdr))
        gif_frames.append(board.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT))

    out_gif = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "pixellab_template_anim.gif")
    gif_frames[0].save(out_gif, save_all=True, append_images=gif_frames[1:], duration=130, loop=0, optimize=True)
    print(f"[pixellab_tpl] SAVED GIF -> {out_gif}")


if __name__ == "__main__":
    main()
