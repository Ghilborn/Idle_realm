"""The review document for the owner's phone: one .md with its pictures inside it.

  python tools/blender/outfit56/review_md.py "<FOLDER>"        (system Python: needs Pillow)

Reads <FOLDER>/REVIEW.md (relative picture links), writes <FOLDER>/REVIEW_<folder name>.md with every picture embedded as a small JPEG. Fails on a missing picture; warns about
pictures too wide to read on a phone (more than two views side by side) and about a file over 3 MB."""
import base64, io, os, re, sys
from PIL import Image

WIDTH, HEIGHT, QUALITY = 900, 1600, 78


def main(folder):
    folder = folder.rstrip("/\\"); out = os.path.join(folder, f"REVIEW_{os.path.basename(folder)}.md"); n = 0

    def embed(m):
        nonlocal n
        im = Image.open(os.path.join(folder, m[2])).convert("RGB")
        if im.width > 1.7 * im.height:
            print(f"WARNING too wide for a phone: {m[2]} ({im.width} x {im.height})")
        im.thumbnail((WIDTH, HEIGHT)); b = io.BytesIO(); im.save(b, "JPEG", quality=QUALITY, optimize=True); n += 1
        return f"![{m[1]}](data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()})"

    with open(os.path.join(folder, "REVIEW.md"), encoding="utf8") as f:
        text = re.sub(r"!\[(.*?)\]\((.*?)\)", embed, f.read())
    with open(out, "w", encoding="utf8", newline="\n") as f:
        f.write(text)
    mb = os.path.getsize(out) / 1e6; print(f"{out}: {n} pictures, {mb:.1f} MB" + ("  WARNING over 3 MB" if mb > 3 else ""))


if __name__ == "__main__":
    main(sys.argv[1])
