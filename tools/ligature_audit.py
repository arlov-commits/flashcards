# ligature_audit.py
# Version 1.0
# Audits the printed ligature/numeral cards end to end, independently of the layout code:
#   D  data: IAST labels in book order vs the PDF text layer; components and render reduce to deva.
#   S  shaping: every `render` string shapes in the card font with no .notdef and no stray (visible) virāma glyph.
#   P  pairing: for every card, the front glyph (cropped from the rendered PDF page) is matched by image against all
#      143 expected glyphs drawn alone; the best match must be the row whose IAST is printed on the mirrored back.
#   B  book: each expected glyph is compared by image with the book's own glyph, cropped from PDF p. 3 / p. 2 using the
#      text layer's word boxes; writes a side-by-side montage (book | card) for an eye check, lowest scores first.
# Usage: python3 -I ligature_audit.py <cards.csv> <font.ttf> <cards.pdf> <appendix3.pdf> <outdir>
import csv, os, subprocess, sys, re, unicodedata, importlib.util
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont

csv_p, font_p, cards_p, book_p, out = sys.argv[1:6]
os.makedirs(out, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("lc", os.path.join(here, "ligature_cards_pdf.py"))
sys.argv = ["x", csv_p, font_p, os.path.join(out, "_unused.pdf")]
lc = importlib.util.module_from_spec(spec); spec.loader.exec_module(lc)
rows = list(csv.DictReader(open(csv_p, encoding="utf-8-sig")))
fails = []


def fail(msg):
    fails.append(msg); print("FAIL", msg)


# ---- D: data -----------------------------------------------------------------------------------------------------
raw = subprocess.run(["pdftotext", "-f", "3", "-l", "3", "-raw", book_p, "-"], capture_output=True, text=True).stdout
raw = unicodedata.normalize("NFC", raw)
labels = [t for t in raw.split() if re.fullmatch(r"[a-zāīūṛṅñṭḍṇśṣḥṃ]+", t) and t.endswith("a")]
labels = labels[labels.index("kka"):]
book_iast = [r["iast"] for r in rows if r["kind"] == "ligature"]
if labels[:len(book_iast)] != book_iast:
    fail(f"D: IAST order differs from book text layer: {[(a, b) for a, b in zip(labels, book_iast) if a != b][:5]}")
else:
    print(f"D ok: {len(book_iast)} IAST labels identical to the book text layer, same order")
for r in rows:
    if r["render"].replace("‍", "") != r["deva"]:
        fail(f"D: render != deva for {r['iast']}")
    if r["components"] and r["components"].replace(" + ", "") != r["deva"]:
        fail(f"D: components != deva for {r['iast']}")
print("D ok: render and components reduce to deva for all rows" if not fails else "")

# ---- S: shaping --------------------------------------------------------------------------------------------------
virama_gids = {n for n in lc._order if "halant" in n.lower() or "virama" in n.lower()}
for r in rows:
    glyphs, _ = lc.shape(r["render"])
    names = [g[0] for g in glyphs]
    if ".notdef" in names:
        fail(f"S: .notdef in {r['iast']}")
    stray = [n for n in names if n in virama_gids]
    if stray:
        fail(f"S: visible virāma glyph {stray} in {r['iast']} -> {names}")
print(f"S done: virāma glyph names checked = {sorted(virama_gids)[:6]}...")


# ---- helpers -----------------------------------------------------------------------------------------------------
def norm(a, size=64):
    """Binary ink array -> cropped to ink, padded square, resized."""
    ys, xs = np.nonzero(a)
    if len(xs) == 0:
        return np.zeros((size, size), bool)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape; m = max(h, w)
    sq = np.zeros((m, m), bool); sq[(m - h) // 2:(m - h) // 2 + h, (m - w) // 2:(m - w) // 2 + w] = a
    return np.array(Image.fromarray(sq.astype(np.uint8) * 255).resize((size, size), Image.BILINEAR)) > 100


def iou(a, b):
    return (a & b).sum() / max(1, (a | b).sum())


def render_pdf(path, dpi, page=None):
    base = os.path.join(out, "_pg")
    args = ["pdftoppm", "-r", str(dpi), "-gray"]
    if page:
        args += ["-f", str(page), "-l", str(page)]
    subprocess.run(args + [path, base], check=True)
    files = sorted(f for f in os.listdir(out) if f.startswith("_pg"))
    imgs = [np.array(Image.open(os.path.join(out, f))) for f in files]
    for f in files:
        os.remove(os.path.join(out, f))
    return imgs


# expected glyphs, one per page, same drawing code, independent of card layout
ref_pdf = os.path.join(out, "_ref.pdf")
c = lc.canvas.Canvas(ref_pdf, pagesize=(200, 200))
for r in rows:
    lc.draw_deva(c, r["render"], 100, 100, 90); c.showPage()
c.save()
refs = [norm(im < 128) for im in render_pdf(ref_pdf, 150)]
ref_img = {r["id"]: im for r, im in zip(rows, render_pdf(ref_pdf, 150))}

# ---- P: pairing --------------------------------------------------------------------------------------------------
DPI = 200
pages = render_pdf(cards_p, DPI)
k = DPI / 25.4
bbox_xml = subprocess.run(["pdftotext", "-bbox", cards_p, "-"], capture_output=True, text=True).stdout
page_words = re.split(r"<page ", bbox_xml)[1:]
by_iast = {r["iast"]: i for i, r in enumerate(rows)}
seen = []
per = lc.COLS * lc.ROWS
for s in range(len(pages) // 2):
    front, back_words = pages[2 * s], page_words[2 * s + 1]
    H = front.shape[0]
    words = re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]+)<', back_words)
    for x0, y0, x1, y1, w in words:
        w = unicodedata.normalize("NFC", w)
        if w not in by_iast:
            continue
        cxm, cym = (float(x0) + float(x1)) / 2 / 72 * 25.4, (float(y0) + float(y1)) / 2 / 72 * 25.4
        bcol = int((cxm - lc.X0) // lc.CARD_W)
        brow = int((cym - lc.Y0) // lc.CARD_H)
        fcol = lc.COLS - 1 - bcol                    # short-edge flip mirrors columns
        fx = lc.X0 + fcol * lc.CARD_W; fy = lc.Y0 + brow * lc.CARD_H
        crop = front[int((fy + 1) * k):int((fy + lc.CARD_H - 1) * k), int((fx + 1) * k):int((fx + lc.CARD_W - 1) * k)]
        g = norm(crop < 128)
        scores = [iou(g, rf) for rf in refs]
        best = int(np.argmax(scores))
        want = by_iast[w]
        seen.append(want)
        if best != want:
            fail(f"P: sheet {s + 1} back '{w}' sits behind a front that looks like {rows[best]['iast']} "
                 f"(iou {scores[best]:.2f} vs {scores[want]:.2f})")
missing = set(range(len(rows))) - set(seen)
print(f"P done: {len(seen)} backs located, {len(set(seen))} distinct; missing: {[rows[i]['iast'] for i in missing]}")

# ---- B: book comparison ------------------------------------------------------------------------------------------
BDPI = 300
bk = {3: render_pdf(book_p, BDPI, 3)[0], 2: render_pdf(book_p, BDPI, 2)[0]}
results = []
for pg in (3, 2):
    xml = subprocess.run(["pdftotext", "-f", str(pg), "-l", str(pg), "-bbox", book_p, "-"], capture_output=True,
                         text=True).stdout
    ws = re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]+)<', xml)
    toks = [(unicodedata.normalize("NFC", w), [float(v) for v in (a, b, cc, d)]) for a, b, cc, d, w in ws]
    for i, (w, box) in enumerate(toks):
        if pg == 3:
            if i + 1 >= len(toks) or w not in by_iast or rows[by_iast[w]]["kind"] != "ligature":
                continue
            r = rows[by_iast[w]]; gbox = toks[i + 1][1]
            band = (box[1] - 3, box[3] + 6)          # glyph ink must be centred on its own label's line
        else:
            m = [r for r in rows if r["kind"] == "numeral" and r["deva"] == w]
            if not m:
                continue
            r = m[0]; gbox = box
            band = (box[1], box[3])
        s = BDPI / 72
        X0, Y0 = int((gbox[0] - 3) * s), int((band[0] - 14) * s)
        crop = bk[pg][Y0:int((band[1] + 26) * s), X0:int((gbox[2] + 8) * s)] < 128
        lab_, n = ndimage.label(crop)
        keep = np.zeros_like(crop)
        for j, sl in enumerate(ndimage.find_objects(lab_), 1):
            cy = ((sl[0].start + sl[0].stop) / 2 + Y0) / s
            wpt = (sl[1].stop - sl[1].start) / s
            hpt = (sl[0].stop - sl[0].start) / s
            if band[0] <= cy <= band[1] and not (hpt < 1.5 and wpt > 4 * hpt):   # drop box rules
                keep |= lab_ == j
        g = norm(keep)
        sc = iou(g, refs[rows.index(r)])
        ys, xs = np.nonzero(keep)
        shown = np.where(keep, 0, 255).astype(np.uint8)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        results.append((sc, r, shown))
results.sort(key=lambda t: t[0])
print(f"B: {len(results)} book glyphs located; lowest similarity:")
for sc, r, _ in results[:12]:
    print(f"   {sc:.2f}  {r['iast']}")
# montage: book | card, 4 pairs per row, lowest scores first
cell_w, cell_h, cols = 360, 130, 4
mont = Image.new("L", (cell_w * cols, cell_h * ((len(results) + cols - 1) // cols)), 255)
dr = ImageDraw.Draw(mont)
try:
    lab = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 16)
except OSError:
    lab = None
for n, (sc, r, crop) in enumerate(results):
    X, Y = (n % cols) * cell_w, (n // cols) * cell_h
    b = Image.fromarray(crop); b.thumbnail((140, 100))
    a = ref_img[r["id"]] < 128; ys, xs = np.nonzero(a)
    ri = Image.fromarray(ref_img[r["id"]][ys.min():ys.max() + 1, xs.min():xs.max() + 1]); ri.thumbnail((140, 100))
    mont.paste(b, (X + 5, Y + 25)); mont.paste(ri, (X + 185, Y + 25))
    dr.text((X + 5, Y + 3), f"{r['iast']}  {sc:.2f}", font=lab, fill=0)
    dr.line([(X + cell_w - 1, Y), (X + cell_w - 1, Y + cell_h)], fill=180)
mont.save(os.path.join(out, "book_vs_card_montage.png"))
os.remove(os.path.join(out, "_unused.pdf")) if os.path.exists(os.path.join(out, "_unused.pdf")) else None
print("FAILS:", len(fails))
