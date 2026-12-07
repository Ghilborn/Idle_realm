"""IdleRealm PixelLab v2 Asset Pipeline (Zero-Hardcoded-Secrets CLI).

Reads `PIXELLAB_API_KEY` strictly from the Windows User Environment Variable.
Pure Python + Pillow (no numpy/Blender required for preflight, generation, or GIF previews).

Subcommands:
    check-env   Verify PIXELLAB_API_KEY is set and check remaining PixelLab credits.
    preflight   Validate, chroma-key/remove backdrop, despill, slice grids, and pad to square PNGs.
    animate     Keyframe-guided / looping / auto-return animations via /v2/animate-with-text-v3.
    rotate      Generate 4- or 8-direction isometric rotations via /v2/generate-8-rotations-v3.
    static      Generate inventory icons, ground items, trees/props, isometric tiles, or spell VFX.
    make-gif    Build a 1:1 IdleRealm verification GIF on biome ground with grounded shadows.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections import deque
from PIL import Image, ImageDraw

API_BASE = "https://api.pixellab.ai/v2"

BIOME_BG = {
    "beach":   (0x7E, 0x78, 0x6A, 255),
    "meadow":  (0x5E, 0x78, 0x46, 255),
    "swamp":   (0x46, 0x52, 0x41, 255),
    "desert":  (0xC8, 0xA8, 0x6B, 255),
    "dungeon": (0x2D, 0x30, 0x36, 255),
}


def _require_token() -> str:
    token = os.environ.get("PIXELLAB_API_KEY", "").strip()
    if not token:
        print(
            "ERROR: PIXELLAB_API_KEY environment variable is not set.\n"
            "Set it once in PowerShell (outside the repo), then restart Antigravity:\n"
            '  [Environment]::SetEnvironmentVariable("PIXELLAB_API_KEY", "pixl_YOUR_KEY", "User")',
            file=sys.stderr,
        )
        sys.exit(1)
    return token


def _api(method: str, path: str, token: str, payload: dict | None = None) -> dict:
    url = f"{API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "IdleRealm/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"PixelLab {method} {path} HTTP {e.code}: {body}") from e


def _poll_job(jid: str, token: str, label: str) -> dict:
    t0 = time.time()
    while True:
        st = _api("GET", f"/background-jobs/{jid}", token)
        status = st.get("status", "unknown")
        print(f"[pixellab] {label}: {status} ({time.time() - t0:.0f}s)", flush=True)
        if status in ("completed", "done", "succeeded"):
            return st
        if status in ("failed", "error"):
            raise RuntimeError(f"Job {label} ({jid}) failed: {json.dumps(st)[:500]}")
        time.sleep(4.0)


def _img_to_b64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _decode_img(item) -> Image.Image:
    if isinstance(item, dict):
        if item.get("base64"):
            return Image.open(io.BytesIO(base64.b64decode(item["base64"]))).convert("RGBA")
        if item.get("url"):
            req = urllib.request.Request(item["url"], headers={"User-Agent": "IdleRealm/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGBA")
        if "image" in item:
            return _decode_img(item["image"])
    elif isinstance(item, str):
        if item.startswith("http"):
            req = urllib.request.Request(item, headers={"User-Agent": "IdleRealm/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGBA")
        return Image.open(io.BytesIO(base64.b64decode(item))).convert("RGBA")
    raise ValueError(f"Unrecognized image item: {str(item)[:120]}")


# -----------------------------------------------------------------------------
# Pre-Flight Reference Art Cleanup & Grid Slicing
# -----------------------------------------------------------------------------

def _detect_bg_mode(pil_rgba: Image.Image) -> str:
    """Auto-detect whether input is already transparent, chroma-key green, or solid backdrop."""
    w, h = pil_rgba.size
    px = pil_rgba.load()
    corners = [px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3]]
    if sum(1 for c in corners if c[3] < 30) >= 3:
        return "transparent"
    avg_r = sum(c[0] for c in corners) / 4.0
    avg_g = sum(c[1] for c in corners) / 4.0
    avg_b = sum(c[2] for c in corners) / 4.0
    if avg_g > 140 and (avg_g - max(avg_r, avg_b)) > 65:
        return "green"
    return "solid"


def remove_background(pil_rgba: Image.Image, mode: str = "auto", strip_left_labels: bool = False) -> Image.Image:
    """Clean background matte supporting chroma-key green (with despill) or solid studio backdrops."""
    if mode == "auto":
        mode = _detect_bg_mode(pil_rgba)
    if mode == "transparent":
        return pil_rgba.copy()

    w, h = pil_rgba.size
    px = pil_rgba.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()

    if mode == "green":
        label_x = int(w * 0.085) if strip_left_labels else 0
        is_bg = [[False] * w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                r, g, b, _ = px[x, y]
                mx = r if r > b else b
                if ((g - mx) > 56 and g > 115) or (x < label_x and r < 80 and g < 90 and b < 80):
                    is_bg[y][x] = True
        for y in range(h):
            for x in range(w):
                if is_bg[y][x]:
                    continue
                r, g, b, _ = px[x, y]
                mx = r if r > b else b
                gr = g - mx
                near_bg = False
                for dy in (-2, -1, 0, 1, 2):
                    yy = y + dy
                    if 0 <= yy < h:
                        for dx in (-2, -1, 0, 1, 2):
                            xx = x + dx
                            if 0 <= xx < w and is_bg[yy][xx]:
                                near_bg = True
                                break
                    if near_bg:
                        break
                a = 255
                if near_bg and gr > 20:
                    g = min(g, mx + 10)
                    if gr > 28:
                        a = max(0, min(255, int(255 * (1.0 - (gr - 28) / 34.0))))
                opx[x, y] = (r, g, b, a)
        return out

    # Solid studio backdrop: border flood-fill so dark interior coats are never punched out
    samples = [px[x, y][:3] for x in range(min(12, w)) for y in range(min(12, h))]
    bg_r = sorted(s[0] for s in samples)[len(samples) // 2]
    bg_g = sorted(s[1] for s in samples)[len(samples) // 2]
    bg_b = sorted(s[2] for s in samples)[len(samples) // 2]

    def _is_bg_px(x: int, y: int) -> bool:
        r, g, b, _ = px[x, y]
        d = ((r - bg_r) ** 2 + (g - bg_g) ** 2 + (b - bg_b) ** 2) ** 0.5
        return d < 26.0

    visited = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if _is_bg_px(x, y) and not visited[y][x]:
                visited[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if _is_bg_px(x, y) and not visited[y][x]:
                visited[y][x] = True
                q.append((x, y))
    while q:
        cx, cy = q.popleft()
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and _is_bg_px(nx, ny):
                visited[ny][nx] = True
                q.append((nx, ny))

    for y in range(h):
        for x in range(w):
            if not visited[y][x]:
                opx[x, y] = (px[x, y][0], px[x, y][1], px[x, y][2], 255)
    return out


def pad_to_square(crop: Image.Image, size: int = 128, char_h: int = 92, bottom_pad: int = 10) -> Image.Image:
    bbox = crop.getbbox()
    if bbox:
        crop = crop.crop(bbox)
    cw, ch = crop.size
    sc = min((size - 8) / float(max(cw, 1)), char_h / float(max(ch, 1)))
    nw, nh = max(1, int(round(cw * sc))), max(1, int(round(ch * sc)))
    res = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = (size - nw) // 2
    py = max(2, min(size - nh - 2, size - bottom_pad - nh))
    canvas.alpha_composite(res, (px, py))
    return canvas


def slice_grid_by_gaps(sheet: Image.Image, n_rows: int, n_cols: int) -> list[list[Image.Image]]:
    W, H = sheet.size
    rh = H // n_rows
    rows_out = []
    for r in range(n_rows):
        y0 = r * rh
        y1 = H if r == n_rows - 1 else (r + 1) * rh
        band = sheet.crop((0, y0, W, y1))
        bw, bh = band.size
        bpx = band.load()
        col_fg = [any(bpx[x, y][3] > 50 for y in range(bh)) for x in range(bw)]
        spans, in_sp, s0 = [], False, 0
        for x, fg in enumerate(col_fg):
            if fg and not in_sp:
                s0, in_sp = x, True
            elif not fg and in_sp:
                if x - s0 >= 16:
                    spans.append((s0, x))
                in_sp = False
        if in_sp and bw - s0 >= 16:
            spans.append((s0, bw))
        merged = []
        for a, b in spans:
            if merged and (a - merged[-1][1]) < 14:
                merged[-1] = (merged[-1][0], b)
            else:
                merged.append((a, b))
        if len(merged) != n_cols:
            xs0 = int(W * 0.05)
            cw = (W - xs0) / float(n_cols)
            merged = [(int(xs0 + c * cw), int(xs0 + (c + 1) * cw)) for c in range(n_cols)]
        row_imgs = []
        for cx0, cx1 in merged:
            cell = band.crop((cx0, 0, cx1, bh))
            bb = cell.getbbox()
            row_imgs.append(cell.crop(bb) if bb else Image.new("RGBA", (32, 32), (0, 0, 0, 0)))
        rows_out.append(row_imgs)
    return rows_out


# -----------------------------------------------------------------------------
# Subcommand Handlers
# -----------------------------------------------------------------------------

def cmd_check_env(_args):
    token = _require_token()
    bal = _api("GET", "/balance", token)
    print("PIXELLAB_API_KEY: OK")
    print("Balance:", json.dumps(bal))


def cmd_preflight(args):
    os.makedirs(args.out, exist_ok=True)
    raw = Image.open(args.input).convert("RGBA")
    detected = _detect_bg_mode(raw)
    clean = remove_background(raw, mode=args.bg, strip_left_labels=bool(args.grid))
    print(f"[preflight] Input: {raw.size[0]}x{raw.size[1]}, detected_bg={detected}")

    if args.grid:
        nr, nc = (int(v) for v in args.grid.lower().split("x"))
        grid = slice_grid_by_gaps(clean, nr, nc)
        for r_i, row in enumerate(grid):
            for c_i, cell in enumerate(row):
                sq = pad_to_square(cell, size=args.size, char_h=args.char_h)
                p = os.path.join(args.out, f"r{r_i}_c{c_i}.png")
                sq.save(p)
        print(f"[preflight] Sliced {nr}x{nc} grid -> {args.out}/r*_c*.png ({args.size}x{args.size})")
    else:
        sq = pad_to_square(clean, size=args.size, char_h=args.char_h)
        out_p = os.path.join(args.out, "clean_ref.png")
        sq.save(out_p)
        print(f"[preflight] Saved clean padded cutout -> {out_p} ({args.size}x{args.size})")


def cmd_animate(args):
    token = _require_token()
    os.makedirs(args.out, exist_ok=True)

    f_img = Image.open(args.first).convert("RGBA")
    f_b64 = _img_to_b64(f_img)
    l_b64 = f_b64 if args.loop else (_img_to_b64(Image.open(args.last).convert("RGBA")) if args.last else None)

    payload = {
        "first_frame": {"type": "base64", "base64": f_b64, "format": "png"},
        "action": args.action,
        "frame_count": args.frames,
        "no_background": True,
        "enhance_prompt": bool(args.enhance),
        "seed": args.seed,
    }
    if l_b64:
        payload["last_frame"] = {"type": "base64", "base64": l_b64, "format": "png"}

    resp = _api("POST", "/animate-with-text-v3", token, payload)
    jid = resp.get("background_job_id") or resp.get("job_id") or resp.get("id")
    st = _poll_job(jid, token, args.name)
    lr = st.get("last_response") or st.get("result") or st
    raw_imgs = lr.get("images") or lr.get("frames") or (lr.get("data", {}) or {}).get("images")
    frames = [_decode_img(x) for x in raw_imgs]

    # Optional smooth return interpolation back to first_frame (ideal for SWING!)
    if args.return_frames > 0 and l_b64 and not args.loop:
        ret_payload = {
            "first_frame": {"type": "base64", "base64": l_b64, "format": "png"},
            "last_frame": {"type": "base64", "base64": f_b64, "format": "png"},
            "action": args.return_action or f"smoothly recovering back to starting stance from {args.action}",
            "frame_count": args.return_frames,
            "no_background": True,
            "enhance_prompt": bool(args.enhance),
            "seed": args.seed + 1,
        }
        r_resp = _api("POST", "/animate-with-text-v3", token, ret_payload)
        r_jid = r_resp.get("background_job_id") or r_resp.get("job_id") or r_resp.get("id")
        r_st = _poll_job(r_jid, token, f"{args.name}_return")
        r_lr = r_st.get("last_response") or r_st.get("result") or r_st
        r_raw = r_lr.get("images") or r_lr.get("frames") or (r_lr.get("data", {}) or {}).get("images")
        ret_frames = [_decode_img(x) for x in r_raw]
        frames = frames + ret_frames[1:-1]

    for i, fr in enumerate(frames):
        fr.save(os.path.join(args.out, f"{args.name}_{i:02d}.png"))
    print(f"[animate] Saved {len(frames)} frames -> {args.out}/{args.name}_*.png")


def cmd_rotate(args):
    token = _require_token()
    os.makedirs(args.out, exist_ok=True)
    ref_b64 = _img_to_b64(Image.open(args.input).convert("RGBA"))
    payload = {
        "first_frame": {"type": "base64", "base64": ref_b64, "format": "png"},
        "first_frame_direction": args.direction,
        "view": "low top-down",
        "description": args.description,
        "no_background": True,
        "seed": args.seed,
    }
    resp = _api("POST", "/generate-8-rotations-v3", token, payload)
    jid = resp.get("background_job_id") or resp.get("job_id") or resp.get("id")
    st = _poll_job(jid, token, "rotate_8dir")
    lr = st.get("last_response") or st.get("result") or st
    imgs = lr.get("images") or lr.get("rotations") or {}
    if isinstance(imgs, dict):
        for dname, item in imgs.items():
            _decode_img(item).save(os.path.join(args.out, f"{args.name}_{dname}.png"))
    elif isinstance(imgs, list):
        for i, item in enumerate(imgs):
            _decode_img(item).save(os.path.join(args.out, f"{args.name}_dir{i}.png"))
    print(f"[rotate] Saved directional rotations -> {args.out}")


def cmd_static(args):
    token = _require_token()
    os.makedirs(args.out, exist_ok=True)
    if args.kind == "icon":
        payload = {
            "description": args.description,
            "image_size": {"width": args.size, "height": args.size},
            "no_background": True,
            "seed": args.seed,
        }
        resp = _api("POST", "/create-image-pixflux", token, payload)
        img = _decode_img(resp.get("image") or resp)
        out_p = os.path.join(args.out, f"{args.name}.png")
        img.save(out_p)
        print(f"[static] Saved icon -> {out_p}")
    elif args.kind == "tile":
        payload = {
            "description": args.description,
            "image_size": {"width": args.size, "height": args.size},
            "seed": args.seed,
        }
        resp = _api("POST", "/create-isometric-tile", token, payload)
        jid = resp.get("background_job_id") or resp.get("job_id")
        st = _poll_job(jid, token, "tile") if jid else resp
        lr = st.get("last_response") or st.get("result") or st
        img = _decode_img(lr.get("image") or lr)
        out_p = os.path.join(args.out, f"{args.name}.png")
        img.save(out_p)
        print(f"[static] Saved isometric tile -> {out_p}")
    else:
        endpoint = "/vfx" if args.kind == "vfx" else "/create-1-direction-object"
        payload = {
            "description": args.description,
            "image_size": {"width": args.size, "height": args.size},
            "no_background": True,
            "seed": args.seed,
        }
        resp = _api("POST", endpoint, token, payload)
        jid = resp.get("background_job_id") or resp.get("job_id")
        st = _poll_job(jid, token, args.kind) if jid else resp
        lr = st.get("last_response") or st.get("result") or st
        if isinstance(lr.get("images"), list):
            for i, it in enumerate(lr["images"]):
                _decode_img(it).save(os.path.join(args.out, f"{args.name}_{i:02d}.png"))
        else:
            _decode_img(lr.get("image") or lr).save(os.path.join(args.out, f"{args.name}.png"))
        print(f"[static] Saved {args.kind} -> {args.out}")


def cmd_make_gif(args):
    files = sorted(f for f in os.listdir(args.frames_dir) if f.startswith(args.prefix) and f.endswith(".png"))
    if not files:
        sys.exit(f"No PNGs matching {args.prefix}*.png in {args.frames_dir}")

    bg_col = BIOME_BG.get(args.biome, BIOME_BG["beach"])
    cell = 256
    foot_y = 212
    gif_frames = []
    for fn in files:
        fr = Image.open(os.path.join(args.frames_dir, fn)).convert("RGBA")
        up = fr.resize((args.display_px, args.display_px), Image.Resampling.NEAREST)
        bbox = up.getbbox()
        board = Image.new("RGBA", (cell, cell), bg_col)
        # Contact shadow
        sh = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        spx = sh.load()
        cx = cell * 0.5
        bw = (bbox[2] - bbox[0]) if bbox else 80
        bh = (bbox[3] - bbox[1]) if bbox else 140
        sh_rx = max(34.0, bw * 0.44) if bh < 95 else 42.0
        sh_ry = 14.0
        for y in range(int(foot_y - 18), int(foot_y + 18)):
            dy = (y - (foot_y - 2.0)) / sh_ry
            if dy * dy >= 1.0:
                continue
            for x in range(int(cx - sh_rx - 4), int(cx + sh_rx + 4)):
                dx = (x - cx) / sh_rx
                d2 = dx * dx + dy * dy
                if d2 < 1.0:
                    spx[x, y] = (0, 0, 0, int(((1.0 - d2) ** 1.6) * 105))
        board.alpha_composite(sh, (0, 0))
        if bbox:
            tight = up.crop(bbox)
            tw, th = tight.size
            board.alpha_composite(tight, (max(2, min(cell - tw - 2, (cell - tw) // 2)), max(2, min(cell - th - 2, foot_y - th))))
        gif_frames.append(board.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT))

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    gif_frames[0].save(args.out, save_all=True, append_images=gif_frames[1:], duration=args.ms, loop=0, optimize=True)
    print(f"[make-gif] Saved {args.out} ({len(gif_frames)} frames)")


def main():
    p = argparse.ArgumentParser(description="IdleRealm PixelLab v2 Asset Pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check-env", help="Verify PIXELLAB_API_KEY and print credit balance")

    pf = sub.add_parser("preflight", help="Clean, chroma-key/despill, slice grid, and pad reference art")
    pf.add_argument("--input", required=True)
    pf.add_argument("--out", required=True)
    pf.add_argument("--bg", default="auto", choices=["auto", "green", "solid", "transparent"])
    pf.add_argument("--grid", default="", help="Optional RxC grid to slice (e.g. 3x4)")
    pf.add_argument("--size", type=int, default=128)
    pf.add_argument("--char-h", type=int, default=92)

    an = sub.add_parser("animate", help="Run keyframe-guided / looping / auto-return animation")
    an.add_argument("--name", required=True)
    an.add_argument("--first", required=True)
    an.add_argument("--last", default="")
    an.add_argument("--loop", action="store_true", help="Set last_frame == first_frame for seamless loop")
    an.add_argument("--action", required=True)
    an.add_argument("--frames", type=int, default=6)
    an.add_argument("--return-frames", type=int, default=0, help="Optional recovery frames back to first_frame")
    an.add_argument("--return-action", default="")
    an.add_argument("--enhance", action="store_true", help="Enable PixelLab enhance_prompt (default: False)")
    an.add_argument("--seed", type=int, default=42)
    an.add_argument("--out", required=True)

    rt = sub.add_parser("rotate", help="Generate 8-direction isometric rotations from a clean cutout")
    rt.add_argument("--name", required=True)
    rt.add_argument("--input", required=True)
    rt.add_argument("--direction", default="south-east")
    rt.add_argument("--description", default="")
    rt.add_argument("--seed", type=int, default=42)
    rt.add_argument("--out", required=True)

    st = sub.add_parser("static", help="Generate icon, object/prop/tree, isometric tile, or spell VFX")
    st.add_argument("--kind", required=True, choices=["icon", "object", "tile", "vfx"])
    st.add_argument("--name", required=True)
    st.add_argument("--description", required=True)
    st.add_argument("--size", type=int, default=64)
    st.add_argument("--seed", type=int, default=42)
    st.add_argument("--out", required=True)

    mg = sub.add_parser("make-gif", help="Build a 1:1 IdleRealm verification GIF on biome ground")
    mg.add_argument("--frames-dir", required=True)
    mg.add_argument("--prefix", required=True)
    mg.add_argument("--biome", default="beach", choices=list(BIOME_BG.keys()))
    mg.add_argument("--display-px", type=int, default=216)
    mg.add_argument("--ms", type=int, default=135)
    mg.add_argument("--out", required=True)

    args = p.parse_args()
    {"check-env": cmd_check_env, "preflight": cmd_preflight, "animate": cmd_animate, "rotate": cmd_rotate, "static": cmd_static, "make-gif": cmd_make_gif}[args.cmd](args)


if __name__ == "__main__":
    main()
