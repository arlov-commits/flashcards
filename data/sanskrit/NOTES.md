# Devanāgarī ligatures + numerals deck — notes and audit trail

Leitner cards for Luke Gibson, *Reading Sanskrit* (Columbia UP, 2025), Appendix 3 "Resources":
§3.3 Devanāgarī Ligatures (133 items) and the numerals row of §3.2 Devanāgarī Letters (10 items). Built 2026-11-29.

## Files
- `data/sanskrit/devanagari-ligatures.csv` — 143 rows, UTF-8 with BOM. Columns: id (L001–L133, N01–N10), kind,
  group (the book's box number 1–7; 0 = numerals), iast, deva (plain Unicode), render (what is drawn; = deva except
  the ZWJ rows below), components (the cluster spelled letter by letter), source, checked.
- `tools/ligature_rows.py` — writes the CSV and runs the text-layer check.
  `python3 -I tools/ligature_rows.py <Reading_Sanskrit_-_Appendix_3_Resources.pdf> data/sanskrit/devanagari-ligatures.csv`
- `tools/ligature_cards_pdf.py` — prints the cards (needs `pip install uharfbuzz`; ReportLab alone cannot shape Indic).
  `python3 -I tools/ligature_cards_pdf.py data/sanskrit/devanagari-ligatures.csv <TiroDevanagariSanskrit-Regular.ttf> out.pdf`
- `tools/ligature_audit.py` — end-to-end audit of the printed PDF (data, shaping, front/back pairing, book glyphs).
  `python3 -I tools/ligature_audit.py data/sanskrit/devanagari-ligatures.csv <font.ttf> <cards.pdf> <appendix3.pdf> <outdir>`
- `tools/proof_grid.py` — the list in the book's own 6-per-row grid, in the card font, for eye comparison with the page.

## Inputs (for re-running)
- Book PDF: `Reading_Sanskrit_-_Appendix_3_Resources.pdf` (20 pp., from readingsanskrit.com resources, uploaded by
  Xiu 2026-11-29), sha256 c51bbc9007b4ceb0f8d9179a3f6f0d022833c737c5fa246a347a114d1bffc3a8. Ligatures on PDF p. 3,
  numerals on PDF p. 2. The book's Devanāgarī font is Adobe Devanagari (pdffonts).
- Card font: Tiro Devanagari Sanskrit Regular, Version 1.52, OFL, from github.com/google/fonts
  `ofl/tirodevanagarisanskrit/` at commit 5026800714d07231937d92eb4cceabf06e05d74e,
  sha256 75ae873e5e3f9c30fb962a3d283b9f5e7bc5bca57822a2aa926753b297b150ca. Chosen because Tiro Typeworks (Hudson &
  Ross) also designed Adobe Devanagari. Shobhika 1.05 (IIT Bombay) was tried first and dropped: more forms differed.
- IAST font: DejaVu Serif Italic 15 pt, as the MSOD Pāli and artful-terms cards.

## Card design
- Geometry from the MSOD Pāli / artful-terms cards: 63.5 x 49 mm, US Letter landscape, 4 x 4, fronts column-first,
  backs mirrored, print duplex FLIP ON SHORT EDGE. Black and white.
- One direction only (Xiu, 2026-11-29): the A "read it" stack, 9 sheets / 18 pages. The B "write it" stack is
  still in the script behind `--both` (it then follows A from a fresh sheet, pp. 19–36).
  A "read it" (PDF pp. 1–18, sheets 1–9): front = Devanāgarī, large, centred on its ink -> back = IAST, centred, + spelled-out
  cluster (e.g. क् + ष for kṣa) in medium-dark grey (0.45), centred 20% up from the bottom edge (Xiu, 2026-11-29). Numerals: front १ -> back 1.
  B "write it" (only with --both; pp. 19–36): front = IAST -> back = Devanāgarī + spelled-out cluster.
  The last sheet of each stack holds 15 cards (143 = 8 x 16 + 15).
- No corner marks on either side (Xiu, 2026-11-29: no class tag, no audit mark).

## Checks
- C1, text: the Devanāgarī is generated from the IAST (consonants joined by virāma) and compared with the PDF's own
  text layer, token after each IAST label. 131/133 match exactly. The two misses are text-layer artifacts, not book
  errors: the layer reads छ्रर for chra and ष्ट्रर for ṣṭra (a stray र from the subscript-r glyph's ActualText); the
  page image at 300 dpi shows छ्र and ष्ट्र, as generated. Numerals: all ten present in the p. 2 text layer.
- C2, glyph shapes: the book page at 300 dpi read box by box beside `proof_grid.py` output. Tiro stacks seven
  clusters that the book prints with a half letter: kta, ktva, kla, gja, cca, pta, lla. For these, `render` inserts
  ZWJ after the first virāma (the Unicode request for an explicit half form); re-proofed, all seven now match. All
  other 126 ligatures and the 10 numeral shapes (incl. the ५ ८ ९ forms) matched the book by eye.
- C3, cards: pages 1, 2, 18, 20 rendered and inspected; pairing logic (column-first fronts, mirrored backs) is the
  same code as tools/term_cards_pdf.py, whose printed output was position-checked on 2026-11-14. This deck's PDF has
  not had its own position check (Devanāgarī is drawn as outlines, so there is no text layer to check by).

- C4, full audit of the printed read-it PDF (v1.3 layout), 2026-11-29, `tools/ligature_audit.py`:
  D: the 133 IAST labels equal the book's text layer in the same order; `render` minus ZWJ and `components` minus
  " + " both equal `deva` for all 143 rows. S: every `render` shapes in Tiro with no .notdef and no visible virāma
  glyph (dHalant etc.), i.e. every cluster forms a real conjunct. P: each front glyph was cropped from the rendered
  PDF and matched by image against all 143 glyphs drawn alone; 142/143 best-matched the row whose IAST is printed on
  the mirrored back, all 143 backs present and distinct. The one non-match was sra, tied with sna (IoU 0.90 each):
  स्र and स्न differ only in the final stroke (diagonal ra-stroke vs na loop); checked by eye at 600 dpi, the card
  shows स्र, and the book draws the same two forms the same way. B: each card glyph set beside the book's own glyph
  (cropped from p. 3 / p. 2 by text-layer word boxes), all 143 pairs reviewed by eye in the montage: every one has
  the same structure (stacking vs half letter, subscript forms, ś and r forms). Lowest image scores were crop
  artifacts (ntya, crop missed the glyph; re-checked at 600 dpi) or Tiro's stroke style in the ha-clusters
  (hla, hva, hṇa, hra), not different forms.

## Print
- Delivered 2026-11-29 as Reading-Sanskrit-ligatures-numerals-cards.pdf (regenerable from the commands above;
  not committed, per durable-workspace rules on regenerable output).

## Open items (provisional until Xiu decides)
- The spelled-out line on the backs (क् + ष) is Claude's addition, not in the book; mechanical, from the IAST.
- Not yet printed on a real printer: check sheet 1 alignment before printing all 9.
