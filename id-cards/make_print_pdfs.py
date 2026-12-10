"""
Print-ready PDFs of the ID cards and the lanyard, from the PNGs in id/.

    python make_print_pdfs.py   ->  id/pdf/*.pdf

Each page is the exact print size: ID cards 54 x 86 mm (front, then back), lanyard 900 x 25 mm.
Images are embedded at full resolution (cards 600 dpi, lanyard 300 dpi).
"""
import pathlib

from PIL import Image
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "id"
OUT = SRC / "pdf"

CARD_W = 54 * mm
LANYARD = (900 * mm, 25 * mm)
BACK = "Intern-Back.png"  # the same back is used on every card

PDFS = {
    "DheeneX-Founder-ID-Card.pdf": ["DheeneX-Founder-ID-Card-Front.png", "DheeneX-Founder-ID-Card-Back.png"],
    "DheeneX-Co-Founder-ID-Card.pdf": ["DheeneX-Co-Founder-ID-Card-Front.png", "DheeneX-Co-Founder-ID-Card-Back.png"],
    "DheeneX-Managing-Director-ID-Card.pdf": ["DheeneX-Managing-Director-Vishnu-ID-Card-Front.png",
                                              "DheeneX-Managing-Director-Vishnu-ID-Card-Back.png"],
    "DheeneX-Intern-ID-Cards.pdf": ["Intern-001-Front.png", "Intern-002-Front.png", BACK],
}
LANYARD_PDF = ("DheeneX-Lanyard-900x25mm.pdf", "DheeneX-Lanyard-Navy-2-Logos-2-Icons-900x25mm.png")


def card_size(path):
    w, h = Image.open(path).size
    return CARD_W, CARD_W * h / w


def make(name, pages, size=None, title=""):
    first = SRC / pages[0]
    c = canvas.Canvas(str(OUT / name), pagesize=size or card_size(first))
    c.setTitle(title or name[:-4].replace("-", " "))
    c.setAuthor("DheeneX Technology")
    for p in pages:
        pw, ph = size or card_size(SRC / p)
        c.setPageSize((pw, ph))
        c.drawImage(str(SRC / p), 0, 0, pw, ph)
        c.showPage()
    c.save()
    print("wrote", OUT / name)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, pages in PDFS.items():
        make(name, pages)
    make(LANYARD_PDF[0], [LANYARD_PDF[1]], size=LANYARD, title="DheeneX Lanyard 900 x 25 mm")
