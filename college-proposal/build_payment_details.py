"""
DheeneX Technology: training fees for colleges (A4 PDF).

    python build_payment_details.py   ->  DheeneX-Training-Fees-and-Payment-Details.pdf

Change the plans, fees and notes in the SETTINGS block below, then run the script again.
Styles and logos are shared with build_proposal.py, so both PDFs look the same.
"""
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, Frame, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle)

from build_proposal import (BRAND, BRIGHT, CONTACT, CONTENT_W, COMPANY, LINE, LOGO, LOGO_RATIO, LOGO_WHITE,
                            ICON_WHITE, MARGIN, MUTED, NAVY, PAGE_H, PAGE_W, TINT, YELLOW, S, E, bullets, tinted)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "DheeneX-Training-Fees-and-Payment-Details.pdf")

# ── SETTINGS: change these ───────────────────────────────────────────────────────────────────────
# (days, name, short line, what is included, highlight this plan?)
PLANS = [
    (6, "Workshop", "A short, hands-on start on one topic.", [
        "Core concepts with live demos",
        "Hands-on lab every day",
        "One mini project",
        "Participation certificate",
    ], False),
    (9, "Skill Training", "The main skills of a program, with practice.", [
        "All main topics of the program",
        "Daily lab exercises and assignments",
        "Mini projects and a final test",
        "Course completion certificate",
    ], False),
    (16, "Certificate Program", "The complete, job-ready program.", [
        "Full program, step by step",
        "Daily labs, assignments and tests",
        "Final live project, demo and viva",
        "Course certificate",
        "Placement preparation: mock interview and resume review",
        "Internship opportunity for eligible students",
    ], True),
    (21, "Professional Program", "The full program with advanced topics and a larger project.", [
        "Everything in the 16-day program",
        "Advanced topics and extra lab practice",
        "A larger live project, demo and viva",
        "More mock interviews and coding practice",
        "Course certificate",
        "Internship opportunity for eligible students",
    ], False),
]

# Fee per student in rupees for each course group, one fee per plan, in the same order as PLANS.
FEES = [
    ("Programming", ["Java Programming", "Python Programming"],
     (1000, 1300, 1800, 2300)),
    ("Data Structures & Algorithms (DSA)", ["Coding practice and problem solving for placements"],
     (1200, 1600, 2200, 2800)),
    ("Full Stack & App Development", ["MERN Stack Development", "Java Full Stack Development",
                                      "Python Full Stack Development", "React & Next.js",
                                      "React Native App Development"],
     (1200, 1600, 2200, 2800)),
    ("AI & Data", ["AI with Full Stack Development", "Artificial Intelligence & Machine Learning (AI/ML)",
                   "Data Science", "Generative AI (Gen AI)", "Agentic AI"],
     (1500, 2000, 2800, 3500)),
]

LONGER_NOTE = ("Need more than 21 days? We also provide <b>1-month, 2-month and semester-long programs</b>, "
               "planned around your academic calendar, with more projects, internship support and placement "
               "training. The fee for a longer program is quoted on request.")

LMS_POINTS = [
    "Every student gets a DheeneX LMS login",
    "Used every training day for notes, labs and assignments",
    "<b>A test once every 3 days</b>, with instant results",
    "Daily attendance marked on the LMS",
    "Test results and a progress report for the college",
    "The faculty coordinator can track each student",
]

BATCH_NOTE = ("These fees are for a batch of <b>55 to 60 students</b>. For <b>100 students or more</b>, we offer "
              "a lower special fee. Please contact us for the price.")
# ─────────────────────────────────────────────────────────────────────────────────────────────────

S.update({
    "badge": ParagraphStyle("badge", fontName="SegB", fontSize=7.5, textColor=NAVY, leading=10),
    "pdays": ParagraphStyle("pdays", fontName="SegB", fontSize=9.5, textColor=BRIGHT, leading=12),
    "pname": ParagraphStyle("pname", fontName="SegB", fontSize=14, textColor=NAVY, leading=17),
    "pline": ParagraphStyle("pline", fontName="Seg", fontSize=8.6, textColor=MUTED, leading=11.5, spaceAfter=5),
    "price": ParagraphStyle("price", fontName="SegB", fontSize=19, textColor=NAVY, leading=23),
    "thc": ParagraphStyle("thc", fontName="SegB", fontSize=9.5, textColor=colors.white, leading=12, alignment=TA_CENTER),
    "thsub": ParagraphStyle("thsub", fontName="Seg", fontSize=7.6, textColor=colors.HexColor("#C7D2FE"), leading=10,
                            alignment=TA_CENTER),
    "group": ParagraphStyle("group", fontName="SegB", fontSize=10.5, textColor=NAVY, leading=13.5, spaceAfter=3),
    "course": ParagraphStyle("course", fontName="Seg", fontSize=8.2, textColor=MUTED, leading=11.2),
    "fee": ParagraphStyle("fee", fontName="SegB", fontSize=13.5, textColor=NAVY, leading=17, alignment=TA_CENTER),
})


def inr(n):
    """Indian digit grouping: 132000 -> 1,32,000."""
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


# ── Pages ────────────────────────────────────────────────────────────────────────────────────────
BAND_H = 66 * mm


def first_page(canvas, doc):
    canvas.saveState()
    top = PAGE_H - BAND_H
    canvas.setFillColor(NAVY)
    canvas.rect(0, top, PAGE_W, BAND_H, stroke=0, fill=1)
    canvas.setStrokeColor(colors.Color(1, 1, 1, alpha=0.06))
    canvas.setLineWidth(0.4)
    step = 9 * mm
    x = 0
    while x < PAGE_W:
        canvas.line(x, top, x, PAGE_H)
        x += step
    y = top
    while y < PAGE_H:
        canvas.line(0, y, PAGE_W, y)
        y += step
    canvas.setStrokeAlpha(1)
    canvas.setFillColor(YELLOW)
    canvas.rect(0, top - 1.8 * mm, PAGE_W, 1.8 * mm, stroke=0, fill=1)
    canvas.drawImage(ICON_WHITE, PAGE_W - 56 * mm, top + 8 * mm, 40 * mm, 40 * mm, mask="auto")
    w = 60 * mm
    canvas.drawImage(LOGO_WHITE, MARGIN, PAGE_H - 23 * mm, w, w * LOGO_RATIO, mask="auto")
    canvas.setFillColor(YELLOW)
    canvas.setFont("SegSB", 10)
    canvas.drawString(MARGIN, top + 30 * mm, "TRAINING FEES")
    canvas.setFillColor(colors.white)
    canvas.setFont("SegB", 26)
    canvas.drawString(MARGIN, top + 18.5 * mm, "Technical Training Fees")
    canvas.setFillColor(colors.HexColor("#C7D2FE"))
    canvas.setFont("Seg", 11)
    canvas.drawString(MARGIN, top + 9.5 * mm, "For colleges  ·  Fee per student")
    footer(canvas, doc)
    canvas.restoreState()


def other_page(canvas, doc):
    canvas.saveState()
    w = 40 * mm
    canvas.drawImage(LOGO, MARGIN, PAGE_H - 13.5 * mm, w, w * LOGO_RATIO, mask="auto")
    canvas.setFont("Seg", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 10.5 * mm, "Technical Training Fees")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN, PAGE_H - 16 * mm, PAGE_W - MARGIN, PAGE_H - 16 * mm)
    footer(canvas, doc)
    canvas.restoreState()


def footer(canvas, doc):
    canvas.setStrokeColor(BRAND)
    canvas.setLineWidth(1.2)
    canvas.line(MARGIN, 14 * mm, PAGE_W - MARGIN, 14 * mm)
    canvas.setFont("Seg", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, 9.5 * mm, f"{COMPANY}  |  {CONTACT['web']}  |  {CONTACT['office_email']}  |  {CONTACT['office_phone']}")
    canvas.drawRightString(PAGE_W - MARGIN, 9.5 * mm, f"Page {doc.page}")


# ── Content ──────────────────────────────────────────────────────────────────────────────────────
def intro():
    return [
        E("Dear Sir / Madam,"),
        E("Thank you for your interest in our technical training programs. As discussed, here are our fees. "
          "Your college can choose any of our 13 programs in any of the four plans below. The fee depends on "
          "the course and the length of the plan, and is charged per student."),
    ]


def plan_rows():
    """One full-width card per plan: name and starting fee on the left, what is included on the right."""
    left_w = 60 * mm
    right_w = CONTENT_W - left_w
    out = [E("Choose a plan", "h2")]
    for i, (days, name, line, inc, star) in enumerate(PLANS):
        lowest = min(f[2][i] for f in FEES)
        left = ([E("MOST COMPLETE", "badge")] if star else []) + [
            E(f"{days} DAYS", "pdays"),
            E(name, "pname"),
            E(line, "pline"),
            Paragraph(f"<font name='SegSB' size='8' color='#5B6472'>FROM&nbsp;&nbsp;</font>₹{inr(lowest)}"
                      f"<font name='Seg' size='8.5' color='#5B6472'>&nbsp;&nbsp;per student</font>", S["price"]),
        ]
        half = (len(inc) + 1) // 2
        cols = Table([[bullets(inc[:half], "cbullet"), bullets(inc[half:], "cbullet")]],
                     colWidths=[(right_w - 24) / 2] * 2)
        cols.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                  ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
        t = Table([[left, cols]], colWidths=[left_w, right_w])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BACKGROUND", (0, 0), (-1, -1), TINT if star else colors.white),
            ("BOX", (0, 0), (-1, -1), 1.2 if star else 0.6, BRIGHT if star else LINE),
            ("LINEBEFORE", (0, 0), (0, 0), 4, YELLOW if star else BRAND),
            ("LINEAFTER", (0, 0), (0, 0), 0.6, LINE),
            ("LEFTPADDING", (0, 0), (0, 0), 12), ("RIGHTPADDING", (0, 0), (0, 0), 10),
            ("LEFTPADDING", (1, 0), (1, 0), 14), ("RIGHTPADDING", (1, 0), (1, 0), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        out += [t, Spacer(1, 3 * mm)]
    return out


def lms_box():
    pts = [Paragraph(p, S["bullet"], bulletText="•") for p in LMS_POINTS]
    half = (len(pts) + 1) // 2
    t = Table([[pts[:half], pts[half:]]], colWidths=[(CONTENT_W - 26) / 2] * 2)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    head = Paragraph("Learning and tests on DheeneX LMS"
                     "<font name='Seg' size='8.5' color='#5B6472'>   ·   part of DheeneX One, our own platform</font>",
                     S["h3"])
    return [tinted([head, Spacer(1, 3), t], pad=10, border=BRIGHT)]


def fee_table():
    head = [E("Course", "th")] + [[E(f"{p[0]} days", "thc"), E(p[1].replace(" Program", ""), "thsub")]
                                  for p in PLANS]
    rows = [head]
    for group, courses, fees in FEES:
        names = [E(group, "group")] + [E(c, "course") for c in courses]
        rows.append([names] + [Paragraph(f"₹{inr(f)}", S["fee"]) for f in fees])
    first = 74 * mm
    rest = (CONTENT_W - first) / len(PLANS)
    t = Table(rows, colWidths=[first] + [rest] * len(PLANS))
    star_col = 1 + next(i for i, p in enumerate(PLANS) if p[4])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, 0), 7), ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
        ("TOPPADDING", (0, 1), (-1, -1), 7), ("BOTTOMPADDING", (0, 1), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING", (1, 0), (-1, -1), 3), ("RIGHTPADDING", (1, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 1), (-1, -1), 0.6, LINE), ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("BACKGROUND", (star_col, 1), (star_col, -1), TINT),
        ("LINEABOVE", (star_col, 0), (star_col, 0), 3, YELLOW),
    ]))
    return [E("FEES", "eyebrow"), E("Fee per student, by course", "h1"),
            E("Find the course group, then the plan length. All fees are per student.", "lead"), t]


def notes():
    pts = [Paragraph(f"<b>Batch size:</b> {BATCH_NOTE}", S["bullet"], bulletText="•"),
           Paragraph(f"<b>Longer programs:</b> {LONGER_NOTE}", S["bullet"], bulletText="•")]
    return [Spacer(1, 8), tinted([E("Good to know", "h3"), Spacer(1, 3)] + pts, pad=10, border=YELLOW)]


def included():
    left = bullets([
        "Expert trainers from our development team",
        "Live, instructor-led classes with demos",
        "Study material and lab exercises",
    ])
    right = bullets([
        "Doubt-clearing sessions",
        "Code reviews and feedback on assignments",
        "On campus, online or a mix of both",
    ])
    t = Table([[left, right]], colWidths=[(CONTENT_W - 26) / 2] * 2)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return [Spacer(1, 8), tinted([E("Included in every plan", "h3"), Spacer(1, 3), t], pad=11)]


def build():
    doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                          title="Technical Training Fees", author=COMPANY,
                          subject="Training fees for colleges")
    first = Frame(MARGIN, 20 * mm, CONTENT_W, PAGE_H - BAND_H - 28 * mm, id="f1", leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    body = Frame(MARGIN, 20 * mm, CONTENT_W, PAGE_H - 42 * mm, id="body", leftPadding=0, rightPadding=0,
                 topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="first", frames=[first], onPage=first_page),
                          PageTemplate(id="page", frames=[body], onPage=other_page)])
    story = intro() + plan_rows()
    story += [NextPageTemplate("page"), PageBreak()]
    story += fee_table() + [Spacer(1, 10)] + lms_box() + notes() + included()
    doc.build(story)
    return OUT


if __name__ == "__main__":
    print(build())
