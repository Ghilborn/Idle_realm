"""PixelLab v2 Modular Hero Paperdoll Test:
  1. Create a bald Male Hero base (4 directions, 96x96, low top-down dark gothic voxel-pixel style)
  2. Animate `walking` (south direction, template mode)
  3. Create modular `hair` item (`spiky brown medieval hair`) via /equipment/items
  4. If credits allow, create modular `top` item (`dark medieval leather adventurer tunic with belt`)
  5. Dress the `walking` animation via /equipment/animations/{group_id}
  6. Download the equipment ZIP & build a side-by-side 1:1 GIF:
     [Bald Base Walk | Base + Modular Hair (+ Tunic) Walk]

Usage:
    python tools/ai_2d/pixellab_hero_layer_test.py
"""

from __future__ import annotations

import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile
from PIL import Image, ImageDraw

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "hero_pixellab_test")
API_BASE = "https://api.pixellab.ai/v2"


def _api(method: str, path: str, token: str, payload: dict | None = None):
    url = f"{API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "IdleRealm/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            ctype = resp.headers.get("Content-Type", "")
            raw = resp.read()
            if "json" in ctype:
                return json.loads(raw.decode("utf-8"))
            return raw
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"PixelLab {method} {path} HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}") from e


def _poll(jid: str, token: str, label: str) -> dict:
    t0 = time.time()
    while True:
        st = _api("GET", f"/background-jobs/{jid}", token)
        status = st.get("status", "unknown")
        print(f"[hero_test] {label}: {status} ({time.time() - t0:.0f}s)", flush=True)
        if status in ("completed", "done", "succeeded"):
            return st
        if status in ("failed", "error"):
            raise RuntimeError(f"Job {label} ({jid}) failed: {json.dumps(st)[:500]}")
        time.sleep(4.0)


def _balance(token: str) -> float:
    b = _api("GET", "/balance", token)
    return float((b.get("subscription") or {}).get("generations", 0.0))


def _dl(url: str) -> Image.Image:
    req = urllib.request.Request(url, headers={"User-Agent": "IdleRealm/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGBA")


def _place(fr: Image.Image, cell: int = 256, foot_y: int = 212) -> Image.Image:
    up = fr.resize((192, 192), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    sh = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    spx = sh.load()
    cx = cell * 0.5
    for y in range(int(foot_y - 18), int(foot_y + 18)):
        dy = (y - (foot_y - 2.0)) / 13.0
        if dy * dy >= 1.0:
            continue
        for x in range(int(cx - 44), int(cx + 44)):
            dx = (x - cx) / 38.0
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                spx[x, y] = (0, 0, 0, int(((1.0 - d2) ** 1.6) * 100))
    canvas.alpha_composite(sh, (0, 0))
    bb = up.getbbox()
    if bb:
        tight = up.crop(bb)
        tw, th = tight.size
        canvas.alpha_composite(tight, (max(2, min(cell - tw - 2, (cell - tw) // 2)), max(2, min(cell - th - 2, foot_y - th))))
    return canvas


def main():
    token = os.environ.get("PIXELLAB_API_KEY", "").strip()
    if not token:
        sys.exit("Missing PIXELLAB_API_KEY")
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"[hero_test] Starting balance: {_balance(token):.1f} gens", flush=True)

    # 1. Create bald Male Hero base (4 directions, 96x96)
    char_resp = _api("POST", "/create-character-v3", token, {
        "name": "IdleRealm Bald Hero Male",
        "description": "bald athletic medieval fantasy male adventurer base body in plain linen underwear and bare feet, dark gothic voxel-pixel art style, clean neutral lighting, no hair, no armor, no weapons",
        "image_size": {"width": 96, "height": 96},
        "view": "low top-down",
        "detail": "high detail",
        "no_background": True,
        "seed": 101,
    })
    char_id = char_resp.get("character_id") or char_resp.get("id")
    jid = char_resp.get("background_job_id") or char_resp.get("job_id")
    print(f"[hero_test] Created bald hero char_id={char_id}, job={jid}", flush=True)
    if jid:
        _poll(jid, token, "create_bald_hero")

    # 2. Animate base `walking` on south direction
    aresp = _api("POST", "/animate-character", token, {
        "character_id": char_id,
        "mode": "template",
        "template_animation_id": "walking",
        "animation_name": "walk",
        "directions": ["south"],
        "isometric": True,
        "async_mode": True,
    })
    ajids = aresp.get("background_job_ids") or ([aresp.get("background_job_id")] if aresp.get("background_job_id") else [])
    for j in ajids:
        if j:
            _poll(j, token, "base_walk")

    char_data = _api("GET", f"/characters/{char_id}", token)
    with open(os.path.join(OUT_DIR, "bald_hero.json"), "w", encoding="utf-8") as f:
        json.dump(char_data, f, indent=2)

    # Grab base walking frames & animation_group_id
    walk_anim = char_data["animations"][0]
    anim_group_id = walk_anim["animation_group_id"]
    base_walk_frs = [_dl(u) for u in walk_anim["directions"][0]["frames"]]
    for i, fr in enumerate(base_walk_frs):
        fr.save(os.path.join(OUT_DIR, f"base_walk_{i:02d}.png"))
    print(f"[hero_test] Base walk ready ({len(base_walk_frs)}f), group={anim_group_id}, rem={_balance(token):.1f}", flush=True)

    # 3. Create modular HAIR item
    item_ids = []
    for slot, name, desc in [
        ("hair", "Spiky Brown Hair", "spiky dark brown medieval adventurer hair"),
        ("top",  "Leather Tunic",    "dark weathered medieval leather adventurer tunic with stitched seams and brass buckle belt"),
    ]:
        est = _api("POST", f"/characters/{char_id}/equipment/items", token, {"slot": slot, "name": name, "description": desc, "estimate": True})
        cost = float(est.get("generations", 6.0))
        rem = _balance(token)
        print(f"[hero_test] Estimate for {slot}: {cost} gens (remaining: {rem:.1f})", flush=True)
        # Reserve ~4 gens for dressing the walk animation
        if rem - cost < 3.0 and len(item_ids) >= 1:
            print(f"[hero_test] Skipping {slot} to keep credits for animation dressing.", flush=True)
            break
        iresp = _api("POST", f"/characters/{char_id}/equipment/items", token, {"slot": slot, "name": name, "description": desc})
        ijid = iresp.get("background_job_id") or iresp.get("job_id")
        iid = iresp.get("item_id") or iresp.get("id")
        print(f"[hero_test] Creating {slot} item_id={iid}, job={ijid}", flush=True)
        if ijid:
            st = _poll(ijid, token, f"item_{slot}")
            if not iid:
                iid = (st.get("last_response") or {}).get("item_id") or (st.get("last_response") or {}).get("id")
        if iid:
            item_ids.append(iid)

    # 4. Dress the `walking` animation with the worn modular equipment!
    dresp = _api("POST", f"/characters/{char_id}/equipment/animations/{anim_group_id}", token, {"item_ids": item_ids or None})
    djids = dresp.get("background_job_ids") or ([dresp.get("background_job_id")] if dresp.get("background_job_id") else [])
    print(f"[hero_test] Dressing walk animation -> jobs={djids}", flush=True)
    for j in djids:
        if j:
            _poll(j, token, "dress_walk")

    # 5. Export equipment ZIP and extract dressed frames
    zip_bytes = _api("GET", f"/characters/{char_id}/equipment/export", token)
    zip_path = os.path.join(OUT_DIR, "hero_equipment_export.zip")
    with open(zip_path, "wb") as f:
        f.write(zip_bytes)

    extract_dir = os.path.join(OUT_DIR, "exported")
    os.makedirs(extract_dir, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)
        names = zf.namelist()
    print(f"[hero_test] Exported ZIP files ({len(names)}): {names[:20]}", flush=True)

    # Also re-fetch character JSON to grab any dressed animation URLs directly
    eq_data = _api("GET", f"/characters/{char_id}/equipment", token)
    with open(os.path.join(OUT_DIR, "equipment.json"), "w", encoding="utf-8") as f:
        json.dump(eq_data, f, indent=2)
    print(f"[hero_test] Final balance: {_balance(token):.1f} gens", flush=True)


if __name__ == "__main__":
    main()
