# proof_grid.py
# Version 1.1 (draws the `render` column)
# Proof sheet: the ligature list laid out 6 per row in book order (as App. 3.3), IAST + Devanāgarī in a given font,
# for side-by-side comparison with the book page. Reuses the HarfBuzz drawing from ligature_cards_pdf.py.
# Usage: python3 -I proof_grid.py <cards.csv> <font.otf|ttf> <out.pdf>
import csv, sys, importlib.util
from reportlab.lib.pagesizes import letter
spec = importlib.util.spec_from_file_location("lc", __file__.replace("proof_grid.py", "ligature_cards_pdf.py"))
src, font, dst = sys.argv[1:4]
sys.argv = ["x", src, font, "/dev/null"]
lc = importlib.util.module_from_spec(spec); spec.loader.exec_module(lc)
rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
c = lc.canvas.Canvas(dst, pagesize=letter)
W, H = letter
y = H - 40; col = 0; g = None
for r in rows:
    if r["group"] != g and col:
        y -= 34; col = 0
    if r["group"] != g:
        y -= 8; g = r["group"]
    x = 40 + col * 90
    c.setFont("R", 11); c.drawRightString(x + 38, y, r["iast"])
    lc.draw_deva(c, r["render"], x + 62, y + 4, 20)
    col += 1
    if col == 6:
        col = 0; y -= 34
    if y < 40:
        c.showPage(); y = H - 40
c.save()
