"""The review document for the owner's phone as a PDF: its photos show without a tap (the app's .md viewer puts a "Load image" button on every picture).

  python tools/blender/outfit56/review_pdf.py "<FOLDER>"       (run review_md.py first; needs Edge or Chrome)

Reads <FOLDER>/REVIEW_<folder name>.md (pictures embedded), writes <FOLDER>/REVIEW_<folder name>.pdf in phone-sized pages. Fails if a picture is missing from the PDF."""
import html, os, re, subprocess, sys, tempfile
folder = os.path.abspath(sys.argv[1]); src = os.path.join(folder, f"REVIEW_{os.path.basename(folder)}.md"); pdf = src[:-3] + ".pdf"; tmp = tempfile.mkdtemp(); out = os.path.join(tmp, "review.html")
L=open(src,encoding="utf8").read().split("\n"); o=[]; ul=tb=False
def inl(s):
    s=re.sub(r"!\[(.*?)\]\((data:[^)]*)\)",lambda m:f'\0<img src="{m[2]}">\0',s); p=s.split("\0")
    return "".join(x if x.startswith("<img") else re.sub(r"`(.+?)`",r"<code>\1</code>",re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",html.escape(x))) for x in p)
for l in L:
    if ul and not l.startswith("- "): o.append("</ul>"); ul=False
    if tb and not l.startswith("|"): o.append("</table>"); tb=False
    if m:=re.match(r"(#+) (.*)",l): o.append(f"<h{len(m[1])}>{inl(m[2])}</h{len(m[1])}>")
    elif l.startswith("- "):
        if not ul: o.append("<ul>"); ul=True
        o.append(f"<li>{inl(l[2:])}</li>")
    elif l.startswith("|"):
        if re.match(r"^\|[-|]+$",l): continue
        t="td" if tb else "th"
        if not tb: o.append("<table>"); tb=True
        o.append("<tr>"+"".join(f"<{t}>{inl(c.strip())}</{t}>" for c in l.strip("|").split("|"))+"</tr>")
    elif l.strip(): o.append(f"<p>{inl(l)}</p>")
open(out,"w",encoding="utf8").write("""<meta charset=utf8><style>@page{size:100mm 200mm;margin:5mm}body{font:12pt/1.4 Segoe UI,sans-serif;margin:0}img{width:100%;display:block;break-inside:avoid}h1{font-size:18pt}h2{font-size:15pt}h3{font-size:13pt}h1,h2,h3{break-after:avoid;margin:10pt 0 4pt}p{margin:5pt 0}ul{padding-left:14pt;margin:4pt 0}table{border-collapse:collapse;font-size:10pt}td,th{border:1px solid #999;padding:3pt;text-align:left}code{font-size:10pt;overflow-wrap:anywhere}</style>"""+"\n".join(o))

exe = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe") if os.path.exists(p))
if os.path.exists(pdf):
    os.remove(pdf)
subprocess.run([exe, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}/profile", f"--print-to-pdf={pdf}", "file:///" + out.replace("\\", "/")], capture_output=True, timeout=120)
b = open(pdf, "rb").read(); have = len(re.findall(rb"/Subtype\s*/Image", b)); want = len(set(re.findall(r"\]\((data:[^)]*)\)", "\n".join(L))))
print(f"{pdf}: {have} of {want} pictures, {len(b) / 1e6:.1f} MB")
sys.exit(have < want)
