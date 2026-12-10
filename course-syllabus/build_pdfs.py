# Builds one branded syllabus PDF per course from courses_data.py.
# Run:  python build_pdfs.py   (writes the PDFs next to this file; add numbers, e.g. 12 13, to build only those)
import os
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

from courses_data import COMMON_ASSESSMENT, COMMON_METHOD, COURSES

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, "..", "DheeneX_web", "public", "dheenex-technology-logo.png")
LOGO_RATIO = 232 / 1236

FONTS = "C:/Windows/Fonts"
pdfmetrics.registerFont(TTFont("Seg", f"{FONTS}/segoeui.ttf"))
pdfmetrics.registerFont(TTFont("SegB", f"{FONTS}/segoeuib.ttf"))
pdfmetrics.registerFont(TTFont("SegSB", f"{FONTS}/seguisb.ttf"))
pdfmetrics.registerFontFamily("Seg", normal="Seg", bold="SegB", italic="Seg", boldItalic="SegB")

BRAND = colors.HexColor("#2B4C8C")
BRAND_DARK = colors.HexColor("#1D3566")
TINT = colors.HexColor("#EEF2FA")
INK = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#5B6472")
LINE = colors.HexColor("#D5DCEA")

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

S = {
    "eyebrow": ParagraphStyle("eyebrow", fontName="SegSB", fontSize=10, textColor=BRAND,
                              alignment=TA_CENTER, leading=14, spaceAfter=4),
    "title": ParagraphStyle("title", fontName="SegB", fontSize=25, textColor=BRAND_DARK,
                            alignment=TA_CENTER, leading=31, spaceAfter=8),
    "tagline": ParagraphStyle("tagline", fontName="Seg", fontSize=11.5, textColor=MUTED,
                              alignment=TA_CENTER, leading=17),
    "h2": ParagraphStyle("h2", fontName="SegB", fontSize=14, textColor=BRAND_DARK, leading=18,
                         spaceBefore=12, spaceAfter=6),
    "body": ParagraphStyle("body", fontName="Seg", fontSize=10, textColor=INK, leading=14.5),
    "bullet": ParagraphStyle("bullet", fontName="Seg", fontSize=10, textColor=INK, leading=14.2,
                             leftIndent=12, bulletIndent=2, spaceAfter=1.5),
    "label": ParagraphStyle("label", fontName="SegSB", fontSize=9, textColor=MUTED, leading=12),
    "value": ParagraphStyle("value", fontName="Seg", fontSize=10, textColor=INK, leading=14),
    "boxhead": ParagraphStyle("boxhead", fontName="SegB", fontSize=12, textColor=BRAND_DARK,
                              leading=16, spaceAfter=4),
    "modnum": ParagraphStyle("modnum", fontName="SegB", fontSize=9, textColor=colors.white,
                             leading=11, alignment=TA_CENTER),
    "modtitle": ParagraphStyle("modtitle", fontName="SegB", fontSize=11.5, textColor=colors.white,
                               leading=14),
    "hands": ParagraphStyle("hands", fontName="Seg", fontSize=9.5, textColor=BRAND_DARK,
                            leading=13.5),
}


def p(text, style="body"):
    return Paragraph(escape(text), S[style])


def bullets(items, style="bullet", char="\u2022"):
    return [Paragraph(escape(t), S[style], bulletText=char) for t in items]


def header_footer(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        w = 42 * mm
        canvas.drawImage(LOGO, MARGIN, PAGE_H - 13 * mm, width=w, height=w * LOGO_RATIO, mask="auto")
        canvas.setFont("Seg", 8.5)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 10.5 * mm, doc.course_title)
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.6)
        canvas.line(MARGIN, PAGE_H - 15 * mm, PAGE_W - MARGIN, PAGE_H - 15 * mm)
    canvas.setStrokeColor(BRAND)
    canvas.setLineWidth(1.2)
    canvas.line(MARGIN, 14 * mm, PAGE_W - MARGIN, 14 * mm)
    canvas.setFont("Seg", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, 9.5 * mm,
                      "DHEENEX TECHNOLOGY  |  www.dheenex.com  |  contact@dheenex.com  |  +91 93614 30865")
    canvas.drawRightString(PAGE_W - MARGIN, 9.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def box(flowables, bg=TINT, border=BRAND, pad=10):
    t = Table([[flowables]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3, border),
        ("LEFTPADDING", (0, 0), (-1, -1), pad + 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
    ]))
    return t


def two_col_bullets(items):
    half = (len(items) + 1) // 2
    left, right = items[:half], items[half:]
    t = Table([[bullets(left), bullets(right)]], colWidths=[CONTENT_W / 2 - 12, CONTENT_W / 2 - 12])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def module_block(n, title, topics, hands_on):
    head = Table([[Paragraph(f"MODULE {n}", S["modnum"]), Paragraph(escape(title), S["modtitle"])]],
                 colWidths=[24 * mm, CONTENT_W - 24 * mm])
    head.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), BRAND_DARK),
        ("BACKGROUND", (1, 0), (1, 0), BRAND),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (1, 0), (1, 0), 10),
    ]))
    body = [Paragraph("<b>Teaching topics</b>", S["label"]), Spacer(1, 3)]
    body += bullets(topics)
    body += [Spacer(1, 5),
             Paragraph(f"<b>Hands-on practice:</b> {escape(hands_on)}", S["hands"])]
    inner = Table([[body]], colWidths=[CONTENT_W])
    inner.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    return KeepTogether([head, inner, Spacer(1, 10)])


def build(course):
    out = os.path.join(HERE, course["slug"] + ".pdf")
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=21 * mm, bottomMargin=20 * mm,
                            title=f"{course['title']} - Course Syllabus",
                            author="DHEENEX TECHNOLOGY",
                            subject="Course syllabus and teaching plan")
    doc.course_title = course["title"]
    st = []

    # Cover
    logo_w = 95 * mm
    st += [Spacer(1, 6 * mm), Image(LOGO, width=logo_w, height=logo_w * LOGO_RATIO), Spacer(1, 9 * mm)]
    st += [p("COURSE SYLLABUS & TEACHING PLAN", "eyebrow"), p(course["title"], "title"),
           p(course["tagline"], "tagline"), Spacer(1, 8 * mm)]

    info = Table([
        [p("Level", "label"), p(course["level"], "value")],
        [p("Who it is for", "label"), p(course["for_whom"], "value")],
        [p("Prerequisites", "label"), p(course["prereq"], "value")],
        [p("Mode", "label"), p("Live classes with hands-on labs, projects and mentor support", "value")],
    ], colWidths=[34 * mm, CONTENT_W - 34 * mm])
    info.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    st += [info, Spacer(1, 7 * mm)]

    st.append(box([p("Course highlights", "boxhead"), two_col_bullets(course["highlights"])]))
    st.append(Spacer(1, 6 * mm))
    st.append(p("What you will be able to do", "h2"))
    st += bullets(course["outcomes"], char="\u2713")
    st.append(PageBreak())

    # Modules
    st.append(p("Module-wise teaching topics", "h2"))
    st.append(p(f"The course is taught in {len(course['modules'])} modules, in the order below. "
                "Every module ends with hands-on practice so students build while they learn."))
    st.append(Spacer(1, 8))
    for i, (title, topics, hands) in enumerate(course["modules"], 1):
        st.append(module_block(i, title, topics, hands))

    # Projects, tools, method, assessment
    st.append(KeepTogether([p("Projects you will build", "h2")] + bullets(course["projects"])))
    st.append(KeepTogether([p("Tools you will use", "h2"), p(course["tools"])]))
    st.append(KeepTogether([p("How we teach", "h2")] + bullets(COMMON_METHOD)))
    st.append(KeepTogether([p("Assessment & certificate", "h2")] + bullets(COMMON_ASSESSMENT)))
    st.append(Spacer(1, 8 * mm))
    st.append(KeepTogether(box([
        p("Enroll now", "boxhead"),
        Paragraph("Call or WhatsApp <b>+91 93614 30865</b>  |  Email <b>contact@dheenex.com</b>  |  "
                  "Visit <b>www.dheenex.com</b>", S["body"]),
        Spacer(1, 3),
        p("DHEENEX TECHNOLOGY", "label"),
    ])))

    doc.build(st, onFirstPage=header_footer, onLaterPages=header_footer)
    return out


if __name__ == "__main__":
    import sys
    only = sys.argv[1:]  # e.g. `python build_pdfs.py 12 13` builds only those courses
    for c in COURSES:
        if not only or c["slug"].split("-")[0] in only:
            print(build(c))
