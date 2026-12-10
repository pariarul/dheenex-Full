"""
DheeneX Technology visiting cards: five designs, front and back, print-ready PDFs.

    python build_cards.py

Size: 3.5 x 2 in (88.9 x 50.8 mm, the usual Indian card size) with 3 mm bleed on every side, so each PDF page is
94.9 x 56.8 mm. Keep text inside the 4 mm safe area. Design 5 is portrait (50.8 x 88.9 mm).
To make cards for more people, add them to PEOPLE: one set of PDFs is made per person.
"""
import os
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, Color, white
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# ── Who the cards are for (edit and run again) ───────────────────────────────────────────────────
# designs: which designs to make for the person (all when left out); address: False leaves the address off.
PEOPLE = [
    {"slug": "pari", "name": "PARI", "title": "Founder & CEO",
     "phone": "+91 75488 25840", "email": "pari@dheenex.com",
     "designs": ["02-diagonal-split"], "address": False},
]

# ── Company details (same as the website footer) ─────────────────────────────────────────────────
WEB = "www.dheenex.com"
WEB_URL = "https://www.dheenex.com"
ADDRESS_1 = "1/291, Anna Nagar, Ogalur, Kunnam Tk,"
ADDRESS_2 = "Perambalur, Tamil Nadu 621108"
LINKEDIN = "linkedin.com/company/dheenex"
TAGLINE = "IT Solutions  •  Web & App Development  •  Digital Marketing"

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, "..", "DheeneX_web", "public")
LOGO = os.path.join(PUBLIC, "dheenex-technology-logo.png")          # blue, 1236 x 232
LOGO_WHITE = os.path.join(PUBLIC, "dheenex-technology-logo-white.png")
ICON = os.path.join(PUBLIC, "dheenex-technology-icon.png")          # blue "D", 675 x 675
ICON_WHITE = os.path.join(PUBLIC, "dheenex-technology-icon-white.png")
LOGO_RATIO = 232 / 1236
OUT = os.path.join(HERE, "pdf")

FONTS = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("Reg", f"{FONTS}\\segoeui.ttf"))
pdfmetrics.registerFont(TTFont("Bold", f"{FONTS}\\segoeuib.ttf"))
pdfmetrics.registerFont(TTFont("Semi", f"{FONTS}\\seguisb.ttf"))
pdfmetrics.registerFont(TTFont("Icons", f"{FONTS}\\segmdl2.ttf"))   # Segoe MDL2 Assets
ICON_GLYPH = {"phone": "\ue717", "mail": "\ue715", "web": "\ue774", "pin": "\ue707"}

# Brand colours (from the logo and the website)
NAVY = HexColor("#1D3566")
BLUE = HexColor("#23448A")
BRIGHT = HexColor("#2563EB")
SKY = HexColor("#38BDF8")
YELLOW = HexColor("#FACC15")
INK = HexColor("#111827")
GREY = HexColor("#4B5563")
LIGHT = HexColor("#EEF2FA")

BLEED = 3 * mm
W, H = 88.9 * mm, 50.8 * mm   # trim size, landscape


# ── Helpers ──────────────────────────────────────────────────────────────────────────────────────
def new_page(c, w, h):
    """Starts a page with bleed; the origin is moved to the trim corner."""
    c.setPageSize((w + 2 * BLEED, h + 2 * BLEED))
    c.translate(BLEED, BLEED)


def fill_bleed(c, w, h, colour):
    c.setFillColor(colour)
    c.rect(-BLEED, -BLEED, w + 2 * BLEED, h + 2 * BLEED, stroke=0, fill=1)


def logo(c, x, y, width, white_version=False):
    c.drawImage(LOGO_WHITE if white_version else LOGO, x, y, width, width * LOGO_RATIO, mask="auto")


def icon(c, x, y, size, white_version=False):
    c.drawImage(ICON_WHITE if white_version else ICON, x, y, size, size, mask="auto")


def fit_text(c, text, font, size, max_width, x, y, colour, align="left", min_size=6):
    while size > min_size and pdfmetrics.stringWidth(text, font, size) > max_width:
        size -= 0.25
    c.setFillColor(colour)
    c.setFont(font, size)
    {"left": c.drawString, "center": c.drawCentredString, "right": c.drawRightString}[align](x, y, text)


def qr(c, x, y, size, dark=INK, light=white):
    widget = QrCodeWidget(WEB_URL, barLevel="M", barFillColor=dark, barStrokeColor=dark)
    bx0, by0, bx1, by1 = widget.getBounds()
    d = Drawing(size, size, transform=[size / (bx1 - bx0), 0, 0, size / (by1 - by0), 0, 0])
    d.add(widget)
    c.setFillColor(light)
    c.rect(x, y, size, size, stroke=0, fill=1)
    renderPDF.draw(d, c, x, y)


def contact_lines(c, p, x, y, colour, icon_colour, size=6.6, gap=4.6 * mm, address=True, max_width=46 * mm):
    """Phone, email, website (and address) with small icons, top line at y. Returns the y below the last line."""
    rows = [("phone", p["phone"]), ("mail", p["email"]), ("web", WEB)] + ([("pin", ADDRESS_1)] if address else [])
    for i, (kind, text) in enumerate(rows):
        c.setFillColor(icon_colour)
        c.setFont("Icons", size)
        c.drawString(x, y + 0.2, ICON_GLYPH[kind])
        fit_text(c, text, "Reg", size, max_width, x + 3.6 * mm, y, colour)
        if kind == "pin":   # the address takes two lines
            y -= 3.0 * mm
            fit_text(c, ADDRESS_2, "Reg", size, max_width, x + 3.6 * mm, y, colour)
        y -= gap
    return y


def name_block(c, p, x, y, name_colour, title_colour, size=12, align="left", max_width=50 * mm):
    fit_text(c, p["name"], "Bold", size, max_width, x, y, name_colour, align)
    fit_text(c, p["title"].upper(), "Semi", 6.2, max_width, x, y - 4.3 * mm, title_colour, align)


def pixel_squares(c, x, y, unit, colour, pattern):
    """Small squares like the pixels in the logo. pattern: list of (col, row)."""
    c.setFillColor(colour)
    for col, row in pattern:
        c.rect(x + col * unit * 1.35, y + row * unit * 1.35, unit, unit, stroke=0, fill=1)


PIXELS = [(0, 2), (1, 3), (2, 2), (1, 1), (3, 1), (2, 0)]


# ── Design 1: Navy Classic ───────────────────────────────────────────────────────────────────────
def classic_front(c, p):
    fill_bleed(c, W, H, NAVY)
    logo(c, (W - 62 * mm) / 2, 22 * mm, 62 * mm, white_version=True)
    c.setFillColor(YELLOW)
    c.rect(W / 2 - 9 * mm, 18.2 * mm, 18 * mm, 0.7 * mm, stroke=0, fill=1)
    fit_text(c, TAGLINE, "Reg", 6, W - 10 * mm, W / 2, 12.5 * mm, HexColor("#C7D2FE"), "center")


def classic_back(c, p):
    fill_bleed(c, W, H, white)
    c.setFillColor(NAVY)
    c.rect(-BLEED, -BLEED, W + 2 * BLEED, BLEED + 3.2 * mm, stroke=0, fill=1)
    c.setFillColor(YELLOW)
    c.rect(-BLEED, 3.2 * mm, W + 2 * BLEED, 0.6 * mm, stroke=0, fill=1)
    name_block(c, p, 6 * mm, 40 * mm, NAVY, BRIGHT)
    c.setStrokeColor(HexColor("#D5DCEA"))
    c.setLineWidth(0.4)
    c.line(6 * mm, 32.6 * mm, 52 * mm, 32.6 * mm)
    contact_lines(c, p, 6 * mm, 27.6 * mm, INK, BLUE)
    qr(c, 62 * mm, 15 * mm, 21 * mm, dark=NAVY)
    fit_text(c, "Scan to visit", "Semi", 5.4, 21 * mm, 72.5 * mm, 11.2 * mm, GREY, "center")
    icon(c, 67.5 * mm, 37.5 * mm, 10 * mm)


# ── Design 2: Diagonal Split ─────────────────────────────────────────────────────────────────────
def diagonal_front(c, p):
    fill_bleed(c, W, H, white)
    path = c.beginPath()
    path.moveTo(52 * mm, H + BLEED)
    path.lineTo(W + BLEED, H + BLEED)
    path.lineTo(W + BLEED, -BLEED)
    path.lineTo(34 * mm, -BLEED)
    path.close()
    c.setFillColor(BLUE)
    c.drawPath(path, stroke=0, fill=1)
    path = c.beginPath()
    path.moveTo(49 * mm, H + BLEED)
    path.lineTo(51.4 * mm, H + BLEED)
    path.lineTo(33.4 * mm, -BLEED)
    path.lineTo(31 * mm, -BLEED)
    path.close()
    c.setFillColor(YELLOW)
    c.drawPath(path, stroke=0, fill=1)
    logo(c, 5.5 * mm, 30 * mm, 38 * mm)
    fit_text(c, "Empowering Businesses", "Semi", 6, 28 * mm, 5.5 * mm, 24.5 * mm, GREY)
    fit_text(c, "Through Technology", "Semi", 6, 28 * mm, 5.5 * mm, 21.5 * mm, GREY)
    icon(c, 58 * mm, 13 * mm, 25 * mm, white_version=True)


def diagonal_back(c, p):
    fill_bleed(c, W, H, white)
    path = c.beginPath()
    path.moveTo(-BLEED, -BLEED)
    path.lineTo(26 * mm, -BLEED)
    path.lineTo(14 * mm, H + BLEED)
    path.lineTo(-BLEED, H + BLEED)
    path.close()
    c.setFillColor(BLUE)
    c.drawPath(path, stroke=0, fill=1)
    icon(c, 2.5 * mm, 37 * mm, 10 * mm, white_version=True)
    qr(c, 3.5 * mm, 5 * mm, 15 * mm, dark=NAVY)
    if p.get("address", True):
        name_block(c, p, 31 * mm, 40 * mm, NAVY, BRIGHT, max_width=52 * mm)
        c.setFillColor(YELLOW)
        c.rect(31 * mm, 32.3 * mm, 10 * mm, 0.7 * mm, stroke=0, fill=1)
        contact_lines(c, p, 31 * mm, 27.4 * mm, INK, BLUE, max_width=50 * mm)
    else:   # three contact lines: more room, so a larger name and spacing, centred on the card
        name_block(c, p, 31 * mm, 36.5 * mm, NAVY, BRIGHT, size=14, max_width=52 * mm)
        c.setFillColor(YELLOW)
        c.rect(31 * mm, 28.6 * mm, 10 * mm, 0.7 * mm, stroke=0, fill=1)
        contact_lines(c, p, 31 * mm, 22.6 * mm, INK, BLUE, size=7.2, gap=5.4 * mm, address=False, max_width=50 * mm)


# ── Design 3: Minimal White ──────────────────────────────────────────────────────────────────────
def minimal_front(c, p):
    fill_bleed(c, W, H, white)
    logo(c, (W - 58 * mm) / 2, 21 * mm, 58 * mm)
    fit_text(c, WEB, "Semi", 7, W, W / 2, 13 * mm, GREY, "center")
    c.setFillColor(YELLOW)
    c.rect(-BLEED, -BLEED, W + 2 * BLEED, BLEED + 2.2 * mm, stroke=0, fill=1)
    c.setFillColor(BLUE)
    c.rect(-BLEED, 2.2 * mm, W + 2 * BLEED, 0.8 * mm, stroke=0, fill=1)


def minimal_back(c, p):
    fill_bleed(c, W, H, white)
    c.setFillColor(BLUE)
    c.rect(-BLEED, -BLEED, BLEED + 2.4 * mm, H + 2 * BLEED, stroke=0, fill=1)
    c.setFillColor(YELLOW)
    c.rect(2.4 * mm, -BLEED, 0.8 * mm, H + 2 * BLEED, stroke=0, fill=1)
    name_block(c, p, 9 * mm, 40 * mm, INK, BLUE)
    contact_lines(c, p, 9 * mm, 30.5 * mm, GREY, BLUE)
    icon(c, 70 * mm, 34 * mm, 13 * mm)
    qr(c, 68 * mm, 6 * mm, 16 * mm, dark=INK)


# ── Design 4: Tech Grid (dark) ───────────────────────────────────────────────────────────────────
def grid_background(c, w, h):
    c.linearGradient(-BLEED, -BLEED, w + BLEED, h + BLEED, (HexColor("#0B1A3D"), HexColor("#1E3A8A")), extend=True)
    c.setStrokeColor(Color(1, 1, 1, alpha=0.06))
    c.setLineWidth(0.3)
    step = 4 * mm
    x = -BLEED
    while x < w + BLEED:
        c.line(x, -BLEED, x, h + BLEED)
        x += step
    y = -BLEED
    while y < h + BLEED:
        c.line(-BLEED, y, w + BLEED, y)
        y += step
    c.setFillColor(Color(0.22, 0.74, 0.97, alpha=0.18))
    c.circle(w + 2 * mm, h + 2 * mm, 22 * mm, stroke=0, fill=1)
    c.setFillAlpha(1)   # see-through only for the grid and glow, not the logo drawn on top
    c.setStrokeAlpha(1)


def grid_front(c, p):
    grid_background(c, W, H)
    logo(c, (W - 60 * mm) / 2, 22.5 * mm, 60 * mm, white_version=True)
    pixel_squares(c, 6 * mm, 6 * mm, 1.6 * mm, SKY, PIXELS)
    fit_text(c, "Web  •  Apps  •  Digital  •  IT  •  Training", "Semi", 6.2, 60 * mm, W / 2, 14.5 * mm, HexColor("#BFDBFE"), "center")
    fit_text(c, WEB, "Semi", 6.4, 40 * mm, W - 6 * mm, 6 * mm, YELLOW, "right")


def grid_back(c, p):
    grid_background(c, W, H)
    name_block(c, p, 6 * mm, 40 * mm, white, YELLOW)
    contact_lines(c, p, 6 * mm, 29.5 * mm, HexColor("#E0E7FF"), SKY)
    c.setFillColor(white)
    c.roundRect(62.5 * mm, 13 * mm, 21 * mm, 21 * mm, 2 * mm, stroke=0, fill=1)
    qr(c, 64 * mm, 14.5 * mm, 18 * mm, dark=NAVY)
    fit_text(c, "Scan to visit", "Semi", 5.4, 21 * mm, 73 * mm, 9.5 * mm, HexColor("#BFDBFE"), "center")
    icon(c, 68.5 * mm, 38 * mm, 9 * mm, white_version=True)


# ── Design 5: Vertical (portrait) ────────────────────────────────────────────────────────────────
VW, VH = H, W


def vertical_front(c, p):
    fill_bleed(c, VW, VH, white)
    c.setFillColor(NAVY)
    c.rect(-BLEED, 34 * mm, VW + 2 * BLEED, VH - 34 * mm + BLEED, stroke=0, fill=1)
    path = c.beginPath()
    path.moveTo(-BLEED, 34 * mm)
    path.lineTo(VW + BLEED, 34 * mm)
    path.lineTo(VW + BLEED, 28 * mm)
    path.close()
    c.drawPath(path, stroke=0, fill=1)
    c.setFillColor(YELLOW)
    c.rect(-BLEED, 33.4 * mm, VW + 2 * BLEED, 0.6 * mm, stroke=0, fill=1)
    icon(c, (VW - 24 * mm) / 2, 56 * mm, 24 * mm, white_version=True)
    logo(c, (VW - 40 * mm) / 2, 44 * mm, 40 * mm, white_version=True)
    name_block(c, p, VW / 2, 18 * mm, NAVY, BRIGHT, size=11.5, align="center", max_width=VW - 8 * mm)
    fit_text(c, WEB, "Semi", 6.4, VW, VW / 2, 6 * mm, GREY, "center")


def vertical_back(c, p):
    fill_bleed(c, VW, VH, white)
    c.setFillColor(NAVY)
    c.rect(-BLEED, VH - 10 * mm, VW + 2 * BLEED, 10 * mm + BLEED, stroke=0, fill=1)
    logo(c, (VW - 34 * mm) / 2, VH - 7.6 * mm, 34 * mm, white_version=True)
    qr(c, (VW - 24 * mm) / 2, 48 * mm, 24 * mm, dark=NAVY)
    fit_text(c, "Scan to visit our website", "Semi", 5.4, VW, VW / 2, 44.5 * mm, GREY, "center")
    c.setStrokeColor(HexColor("#D5DCEA"))
    c.setLineWidth(0.4)
    c.line(5 * mm, 40.5 * mm, VW - 5 * mm, 40.5 * mm)
    contact_lines(c, p, 5 * mm, 35 * mm, INK, BLUE, max_width=VW - 13 * mm)
    c.setFillColor(YELLOW)
    c.rect(-BLEED, -BLEED, VW + 2 * BLEED, BLEED + 1.6 * mm, stroke=0, fill=1)


DESIGNS = [
    ("01-navy-classic", (W, H), classic_front, classic_back),
    ("02-diagonal-split", (W, H), diagonal_front, diagonal_back),
    ("03-minimal-white", (W, H), minimal_front, minimal_back),
    ("04-tech-grid", (W, H), grid_front, grid_back),
    ("05-vertical", (VW, VH), vertical_front, vertical_back),
]


def build():
    os.makedirs(OUT, exist_ok=True)
    made = []
    for person in PEOPLE:
        for name, (w, h), front, back in DESIGNS:
            if person.get("designs") and name not in person["designs"]:
                continue
            path = os.path.join(OUT, f"{name}-{person['slug']}.pdf")
            c = canvas.Canvas(path)
            c.setTitle(f"DheeneX Technology visiting card - {name} - {person['name']}")
            c.setAuthor("DheeneX Technology")
            for draw in (front, back):
                c.saveState()
                new_page(c, w, h)
                draw(c, person)
                c.restoreState()
                c.showPage()
            c.save()
            made.append(path)
    return made


def preview(pdfs, out_png, dpi=300):
    """One PNG with every design (front and back, trimmed: what the printed card looks like)."""
    import pypdfium2 as pdfium
    from PIL import Image, ImageDraw, ImageFont

    scale = dpi / 72
    cut = round(BLEED * scale)
    rows = []
    for path in pdfs:
        pdf = pdfium.PdfDocument(path)
        sides = []
        for page in pdf:
            img = page.render(scale=scale).to_pil()
            sides.append(img.crop((cut, cut, img.width - cut, img.height - cut)))
        rows.append((os.path.basename(path)[:-4], sides))
    gap, label_h = 60, 70
    width = max(sum(s.width for s in sides) + gap * 3 for _, sides in rows)
    height = sum(max(s.height for s in sides) + label_h + gap for _, sides in rows) + gap
    sheet = Image.new("RGB", (width, height), "#E5E7EB")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(f"{FONTS}\\seguisb.ttf", 34)
    y = gap
    for label, sides in rows:
        draw.text((gap, y), f"{label}   (front  |  back)", fill="#111827", font=font)
        x, y = gap, y + label_h
        for s in sides:
            sheet.paste(s, (x, y))
            x += s.width + gap
        y += max(s.height for s in sides) + gap
    sheet.save(out_png)
    return out_png


if __name__ == "__main__":
    made = build()
    for f in made:
        print(os.path.relpath(f, HERE))
    for person in PEOPLE:   # one preview per person: what their printed cards look like
        mine = [f for f in made if f.endswith(f"-{person['slug']}.pdf")]
        print(os.path.relpath(preview(mine, os.path.join(HERE, f"preview-{person['slug']}.png")), HERE))
