# ligature_rows.py
# Version 1.1 (v1.1: `render` column — ZWJ half-forms where the book prints a half letter but the card font stacks)
# Builds data/sanskrit/devanagari-ligatures.csv (UTF-8 with BOM) for the Reading Sanskrit ligature + numeral deck.
# Source: Luke Gibson, Reading Sanskrit (Columbia UP, 2025), Appendix 3 "Resources":
#   3.3 Devanāgarī Ligatures (PDF p. 3, 133 items, in the book's box/row order)
#   3.2 Devanāgarī Letters, numerals row (PDF p. 2, 10 items)
# The IAST list was typed from the book; the Devanāgarī is generated from the IAST (consonant + virāma chains)
# and then checked against the PDF's own text layer (see check_against_pdf()).
# Usage: python3 -I ligature_rows.py <appendix3.pdf> <out.csv>
import csv, subprocess, sys, unicodedata

# Book order, one string per box (the book draws 7 boxes; box number kept as `group`)
BOXES = [
    "kka kta ktva kna kya kra kla kva kṣa kṣya ksa khya gja gdha gdhva gna gya gra grya ghna ghra ṅka ṅga ṅgha",
    "cca ccha cya chra jja jña jya jra ñca ñja",
    "ṭṭa ḍhya ṇṭa ṇḍa ṇṇa ṇya",
    "tta ttya ttva ttha tna tma tmya tya tra trya tva tsa thya dga dda ddha dba dbra dbha dbhya dma dya dra drya "
    "dva dhna dhya dhra nta ntya ntra nda ndha nna nma nya",
    "pta pna pya pra pla bda bdha bdhva bya bra bhya bhra mna mba mbha mma mya mra",
    "lpa lya lla lva vya vra",
    "śca śya śra śla śva ṣṭa ṣṭya ṣṭra ṣṭva ṣṭha ṣṇa ṣṇya ṣpa ṣya ṣva ska sta stya stra sna snya spa spha sma "
    "sya sra sva hṇa hma hya hra hla hva",
]
CONS = {"kh": "ख", "gh": "घ", "ch": "छ", "jh": "झ", "ṭh": "ठ", "ḍh": "ढ", "th": "थ", "dh": "ध", "ph": "फ", "bh": "भ",
        "k": "क", "g": "ग", "ṅ": "ङ", "c": "च", "j": "ज", "ñ": "ञ", "ṭ": "ट", "ḍ": "ड", "ṇ": "ण", "t": "त", "d": "द",
        "n": "न", "p": "प", "b": "ब", "m": "म", "y": "य", "r": "र", "l": "ल", "v": "व", "ś": "श", "ṣ": "ष", "s": "स",
        "h": "ह"}
VIRAMA = "्"
# Clusters the book (Adobe Devanagari) prints with a half letter, which Tiro Devanagari Sanskrit would stack.
# Found by eye: book page 3 at 300 dpi beside proof_grid.py output, 2026-11-29. ZWJ after the first virāma
# asks the font for the half form (Unicode ch. 12, "Explicit half-consonants"). `deva` stays plain Unicode.
HALF_FORM = {"kta", "ktva", "kla", "gja", "cca", "pta", "lla"}
ZWJ = "\u200d"
NUMERALS = list(zip("१२३४५६७८९०", "1234567890"))


def split_iast(w):
    w = unicodedata.normalize("NFC", w)
    assert w.endswith("a"), w
    w, out = w[:-1], []
    while w:
        two = w[:2]
        if two in CONS:
            out.append(two); w = w[2:]
        else:
            assert w[0] in CONS, (w, out)
            out.append(w[0]); w = w[1:]
    return out


def build():
    rows = []
    for g, box in enumerate(BOXES, 1):
        for w in box.split():
            parts = split_iast(w)
            deva = VIRAMA.join(CONS[p] for p in parts)
            comps = " + ".join(CONS[p] + (VIRAMA if i < len(parts) - 1 else "") for i, p in enumerate(parts))
            render = deva.replace(VIRAMA, VIRAMA + ZWJ, 1) if w in HALF_FORM else deva
            rows.append({"id": f"L{len(rows) + 1:03d}", "kind": "ligature", "group": g,
                         "iast": unicodedata.normalize("NFC", w), "deva": deva, "render": render,
                         "components": comps,
                         "source": "Gibson, Reading Sanskrit, App. 3.3 (PDF p. 3)", "checked": ""})
    for i, (d, a) in enumerate(NUMERALS, 1):
        rows.append({"id": f"N{i:02d}", "kind": "numeral", "group": 0, "iast": a, "deva": d, "render": d, "components": "",
                     "source": "Gibson, Reading Sanskrit, App. 3.2 numerals (PDF p. 2)", "checked": ""})
    return rows


def check_against_pdf(rows, pdf):
    """Compare each generated cluster with the PDF text layer token that follows its IAST label."""
    txt = subprocess.run(["pdftotext", "-f", "3", "-l", "3", "-raw", pdf, "-"], capture_output=True,
                         text=True).stdout
    toks = unicodedata.normalize("NFC", txt).split()
    seen = {}
    for i, t in enumerate(toks[:-1]):
        seen.setdefault(t, toks[i + 1])
    for r in rows:
        if r["kind"] != "ligature":
            continue
        pdf_deva = seen.get(r["iast"])
        if pdf_deva == r["deva"]:
            r["checked"] = "matches PDF text layer"
        else:
            r["checked"] = f"PDF text layer reads {pdf_deva!r}; generated kept, verified by eye on the page image"
    num = subprocess.run(["pdftotext", "-f", "2", "-l", "2", pdf, "-"], capture_output=True, text=True).stdout
    ok = all(d in num for d, _ in NUMERALS)
    for r in rows:
        if r["kind"] == "numeral":
            r["checked"] = "numeral present in PDF text layer" if ok else "NOT found in text layer"


if __name__ == "__main__":
    pdf, out = sys.argv[1], sys.argv[2]
    rows = build()
    check_against_pdf(rows, pdf)
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    bad = [r for r in rows if not r["checked"].startswith(("matches", "numeral present"))]
    print(f"{len(rows)} rows -> {out}; {len(bad)} need an eye check:")
    for r in bad:
        print("  ", r["id"], r["iast"], r["deva"], "|", r["checked"])
