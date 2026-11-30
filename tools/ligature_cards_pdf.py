# ligature_cards_pdf.py
# Version 1.3 (v1.1: Tiro Devanagari Sanskrit, `render` column, no corner marks; v1.2: read-it stack only by default,
#   per Xiu 2026-11-29; add --both to also print the write-it stack; v1.3: spelled-out line 20% from the bottom,
#   medium-dark grey)
# Prints double-sided Leitner cards for the Reading Sanskrit Devanāgarī ligatures (App. 3.3) and numerals (App. 3.2).
# Each CSV row gives two cards; all A cards print first, then all B cards from a fresh sheet, so they cut into two stacks:
#   A "read it":  front = Devanāgarī (large, centred on its ink)  ->  back = IAST (italic 15 pt, as the MSOD Pāli deck)
#                 + the cluster spelled out letter by letter (द् + ध)
#   B "write it": front = IAST (italic 15 pt)  ->  back = Devanāgarī + the spelled-out cluster
# No corner marks on either side (Xiu, 2026-11-29): no class tag, no audit mark.
# Geometry kept from the MSOD Pāli / artful-terms cards (63.5 x 49 mm, US Letter landscape, 4 x 4 per sheet, fronts
# column-first, back columns mirrored). Print double-sided, FLIP ON SHORT EDGE. Black and white only.
# Devanāgarī is shaped with HarfBuzz (ReportLab cannot shape Indic scripts) and drawn as outlines from the font, so
# conjuncts appear as in the book. Font: Tiro Devanagari Sanskrit (Tiro Typeworks, OFL, from github.com/google/fonts
# ofl/tirodevanagarisanskrit) — same designers (Hudson & Ross) as the book's Adobe Devanagari; where it stacks a
# cluster the book writes with a half letter, the CSV `render` column carries a ZWJ (see ligature_rows.py).
# Usage: python3 -I ligature_cards_pdf.py <cards.csv> <TiroDevanagariSanskrit-Regular.ttf> <out.pdf> [--both]
import csv, sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont as FTFont
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

src, deva_font, dst = sys.argv[1], sys.argv[2], sys.argv[3]
KINDS = ("A", "B") if "--both" in sys.argv[4:] else ("A",)
CARD_W, CARD_H = 2.5 * 25.4, 49.0
PAGE_W, PAGE_H = [v / mm for v in landscape(letter)]
COLS, ROWS = 4, 4
X0, Y0 = (PAGE_W - COLS * CARD_W) / 2, (PAGE_H - ROWS * CARD_H) / 2
PAD = 4.0
FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("R", FD + "DejaVuSerif.ttf"))
pdfmetrics.registerFont(TTFont("I", FD + "DejaVuSerif-Italic.ttf"))

# ---- Devanāgarī via HarfBuzz + outlines -------------------------------------------------------------------------
_blob = hb.Blob.from_file_path(deva_font)
_hbfont = hb.Font(hb.Face(_blob))
_ft = FTFont(deva_font)
_gs = _ft.getGlyphSet()
_order = _ft.getGlyphOrder()
UPM = _ft["head"].unitsPerEm


def shape(text):
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(_hbfont, buf, {})
    x, out = 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        out.append((_order[info.codepoint], x + pos.x_offset, pos.y_offset))
        x += pos.x_advance
    return out, x


def ink_bounds(glyphs):
    xs, ys = [], []
    for name, dx, dy in glyphs:
        bp = BoundsPen(_gs); _gs[name].draw(bp)
        if bp.bounds:
            x0, y0, x1, y1 = bp.bounds
            xs += [x0 + dx, x1 + dx]; ys += [y0 + dy, y1 + dy]
    return min(xs), min(ys), max(xs), max(ys)


class CanvasPen(BasePen):
    def __init__(self, gs, path, ox, oy, k):
        super().__init__(gs); self.p, self.ox, self.oy, self.k = path, ox, oy, k

    def _t(self, pt):
        return self.ox + pt[0] * self.k, self.oy + pt[1] * self.k

    def _moveTo(self, pt): self.p.moveTo(*self._t(pt))
    def _lineTo(self, pt): self.p.lineTo(*self._t(pt))
    def _curveToOne(self, a, b, c): self.p.curveTo(*self._t(a), *self._t(b), *self._t(c))
    def _closePath(self): self.p.close()


def draw_deva(c, text, cx, cy, size, gray=0):
    """Draw text centred (by ink) on (cx, cy) in points."""
    glyphs, _ = shape(text)
    x0, y0, x1, y1 = ink_bounds(glyphs)
    k = size / UPM
    ox, oy = cx - (x0 + x1) / 2 * k, cy - (y0 + y1) / 2 * k
    path = c.beginPath()
    for name, dx, dy in glyphs:
        _gs[name].draw(CanvasPen(_gs, path, ox + dx * k, oy + dy * k, k))
    c.setFillGray(gray); c.drawPath(path, stroke=0, fill=1, fillMode=1); c.setFillGray(0)


def deva_size(text, size, max_w, max_h):
    glyphs, _ = shape(text)
    x0, y0, x1, y1 = ink_bounds(glyphs)
    k = size / UPM
    s = min(1.0, max_w / ((x1 - x0) * k), max_h / ((y1 - y0) * k))
    return size * s, (y1 - y0) * k * s


# ---- cards ------------------------------------------------------------------------------------------------------
rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
BIG = 44          # Devanāgarī face size, pt (shrinks to fit)
IAST = 15         # as the MSOD Pāli lemma
SPELL = 15        # spelled-out cluster, pt
SPELL_Y = 0.20    # read-it backs: spelled-out line centred this far up from the card's bottom edge
SPELL_GRAY = 0.45 # spelled-out line: medium-dark grey (0 = black)
box_w, box_h = (CARD_W - 2 * PAD) * mm, (CARD_H - 2 * PAD - 3.0) * mm


def frame(c, x, y):
    c.setStrokeGray(0.78); c.setLineWidth(0.2)
    c.rect(x * mm, y * mm, CARD_W * mm, CARD_H * mm)


def draw_iast(c, text, cx, base):
    c.setFont("I" if not text.isdigit() else "R", IAST if not text.isdigit() else 22)
    c.drawCentredString(cx, base, text)


def front(c, x, y, r, kind):
    frame(c, x, y)
    cx, cy = (x + CARD_W / 2) * mm, (y + CARD_H / 2 + 1.0) * mm
    if kind == "A":
        s, _ = deva_size(r["render"], BIG, box_w, box_h)
        draw_deva(c, r["render"], cx, cy, s)
    else:
        size = IAST if r["kind"] == "ligature" else 22
        draw_iast(c, r["iast"], cx, cy - size * 0.3)


def back(c, x, y, r, kind):
    frame(c, x, y)
    cx = (x + CARD_W / 2) * mm
    spell = r["components"].replace(" + ", "\u2002+\u2002")
    if kind == "A":
        # IAST centred on the card; spelled-out cluster centred 20% up from the bottom edge (Xiu, 2026-11-29)
        if spell:
            ss, _ = deva_size(spell, SPELL, box_w, box_h * 0.4)
            draw_iast(c, r["iast"], cx, (y + CARD_H / 2) * mm - IAST * 0.3)
            draw_deva(c, spell, cx, (y + CARD_H * SPELL_Y) * mm, ss, gray=SPELL_GRAY)
        else:
            draw_iast(c, r["iast"], cx, (y + CARD_H / 2 + 1.0) * mm - 22 * 0.3)
    else:
        if spell:
            bs, bh = deva_size(r["render"], BIG, box_w, box_h * 0.62)
            ss, sh = deva_size(spell, SPELL, box_w, box_h * 0.3)
            gap = 6 * mm
            top = (y + CARD_H / 2 + 1.0) * mm + (bh + gap + sh) / 2
            draw_deva(c, r["render"], cx, top - bh / 2, bs)
            draw_deva(c, spell, cx, top - bh - gap - sh / 2, ss, gray=SPELL_GRAY)
        else:
            s, _ = deva_size(r["render"], BIG, box_w, box_h)
            draw_deva(c, r["render"], cx, (y + CARD_H / 2 + 1.0) * mm, s)


def cell_xy(i):
    col, row = divmod(i, ROWS)
    return X0 + col * CARD_W, PAGE_H - Y0 - (row + 1) * CARD_H, col


per = COLS * ROWS
c = canvas.Canvas(dst, pagesize=landscape(letter))
c.setTitle("Reading Sanskrit: Devanāgarī ligatures and numerals, Leitner cards")
sheets = 0
for kind in KINDS:                               # each stack starts on a fresh sheet
    for p in range(0, len(rows), per):
        sheet = rows[p:p + per]
        for i, r in enumerate(sheet):
            x, y, _ = cell_xy(i); front(c, x, y, r, kind)
        c.showPage()
        for i, r in enumerate(sheet):
            _, y, col = cell_xy(i); back(c, X0 + (COLS - 1 - col) * CARD_W, y, r, kind)
        c.showPage()
        sheets += 1
c.save()
print(f"{len(KINDS) * len(rows)} cards on {sheets} sheets ({2 * sheets} pages) -> {dst}")
