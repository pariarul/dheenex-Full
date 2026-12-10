"""
DheeneX Technology: technical training proposal for colleges (one A4 PDF).

    python build_proposal.py   ->  DheeneX-Technical-Training-Proposal.pdf

Course content comes from ../course-syllabus/courses_data.py (the same points as the website and the syllabus
PDFs). No course durations: the schedule is planned with each college.
"""
import os
import sys
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "course-syllabus"))
from courses_data import COURSES  # noqa: E402

PUBLIC = os.path.join(HERE, "..", "DheeneX_web", "public")
LOGO = os.path.join(PUBLIC, "dheenex-technology-logo.png")
LOGO_WHITE = os.path.join(PUBLIC, "dheenex-technology-logo-white.png")
ICON_WHITE = os.path.join(PUBLIC, "dheenex-technology-icon-white.png")
LOGO_RATIO = 232 / 1236
OUT = os.path.join(HERE, "DheeneX-Technical-Training-Proposal.pdf")

FONTS = "C:/Windows/Fonts"
pdfmetrics.registerFont(TTFont("Seg", f"{FONTS}/segoeui.ttf"))
pdfmetrics.registerFont(TTFont("SegB", f"{FONTS}/segoeuib.ttf"))
pdfmetrics.registerFont(TTFont("SegSB", f"{FONTS}/seguisb.ttf"))
pdfmetrics.registerFontFamily("Seg", normal="Seg", bold="SegB", italic="Seg", boldItalic="SegB")

NAVY = colors.HexColor("#1D3566")
BRAND = colors.HexColor("#2B4C8C")
BRIGHT = colors.HexColor("#2563EB")
YELLOW = colors.HexColor("#FACC15")
TINT = colors.HexColor("#EEF2FA")
INK = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#5B6472")
LINE = colors.HexColor("#D5DCEA")

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

COMPANY = "DHEENEX TECHNOLOGY"
CONTACT = {
    "office_email": "contact@dheenex.com", "office_phone": "+91 93614 30865", "web": "www.dheenex.com",
}

BY_TITLE = {c["title"]: c for c in COURSES}

CATEGORIES = [
    ("Full Stack Development", "Job-ready programs to build and deploy complete web and mobile apps.", [
        "AI with Full Stack Development", "Java Full Stack Development", "Python Full Stack Development",
        "MERN Stack Development", "React & Next.js", "React Native App Development",
    ]),
    ("Programming & Problem Solving", "Strong coding foundations for placements and higher studies.", [
        "Java Programming", "Python Programming", "Data Structures & Algorithms (DSA)",
    ]),
    ("AI & Data", "The fastest-growing skills in the industry, taught hands-on.", [
        "Artificial Intelligence & Machine Learning (AI/ML)", "Data Science", "Agentic AI", "Generative AI (Gen AI)",
    ]),
]

# ── Styles ────────────────────────────────────────────────────────────────────────────────────────
S = {
    "h1": ParagraphStyle("h1", fontName="SegB", fontSize=20, textColor=NAVY, leading=25, spaceAfter=4),
    "eyebrow": ParagraphStyle("eyebrow", fontName="SegSB", fontSize=9, textColor=BRIGHT, leading=12, spaceAfter=2),
    "lead": ParagraphStyle("lead", fontName="Seg", fontSize=11, textColor=MUTED, leading=16, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="SegB", fontSize=13.5, textColor=NAVY, leading=18, spaceBefore=10, spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName="SegB", fontSize=11, textColor=NAVY, leading=14, spaceAfter=3),
    "body": ParagraphStyle("body", fontName="Seg", fontSize=10, textColor=INK, leading=15, spaceAfter=6),
    "small": ParagraphStyle("small", fontName="Seg", fontSize=9, textColor=MUTED, leading=12.5),
    "bullet": ParagraphStyle("bullet", fontName="Seg", fontSize=9.8, textColor=INK, leading=14, leftIndent=11, bulletIndent=1, spaceAfter=1.5),
    "cbullet": ParagraphStyle("cbullet", fontName="Seg", fontSize=8.8, textColor=INK, leading=12, leftIndent=10, bulletIndent=1, spaceAfter=0.6),
    "ctitle": ParagraphStyle("ctitle", fontName="SegB", fontSize=11, textColor=NAVY, leading=14, spaceAfter=2),
    "ctag": ParagraphStyle("ctag", fontName="Seg", fontSize=8.5, textColor=MUTED, leading=11.5, spaceAfter=4),
    "chip": ParagraphStyle("chip", fontName="SegSB", fontSize=7.5, textColor=BRIGHT, leading=10, spaceAfter=2),
    "th": ParagraphStyle("th", fontName="SegB", fontSize=9, textColor=colors.white, leading=12),
    "td": ParagraphStyle("td", fontName="Seg", fontSize=9, textColor=INK, leading=12),
    "tdb": ParagraphStyle("tdb", fontName="SegSB", fontSize=9, textColor=NAVY, leading=12),
    "stepn": ParagraphStyle("stepn", fontName="SegB", fontSize=12, textColor=colors.white, leading=14, alignment=TA_CENTER),
    "trackno": ParagraphStyle("trackno", fontName="SegB", fontSize=8, textColor=YELLOW, leading=10),
    "trackname": ParagraphStyle("trackname", fontName="SegB", fontSize=11.5, textColor=colors.white, leading=14),
    "rowno": ParagraphStyle("rowno", fontName="SegB", fontSize=13, textColor=BRAND, leading=15, alignment=TA_CENTER),
    "progname": ParagraphStyle("progname", fontName="SegB", fontSize=10.5, textColor=NAVY, leading=13.5, spaceAfter=1.5),
    "progtag": ParagraphStyle("progtag", fontName="Seg", fontSize=8.6, textColor=MUTED, leading=11.5),
    "new": ParagraphStyle("new", fontName="SegB", fontSize=7, textColor=NAVY, leading=9, alignment=TA_CENTER),
}


def P(text, style="body"):
    return Paragraph(text, S[style])


def E(text, style="body"):
    return Paragraph(escape(text), S[style])


def bullets(items, style="bullet"):
    return [Paragraph(escape(t), S[style], bulletText="\u2022") for t in items]


def section_title(eyebrow, title, lead=None):
    out = [E(eyebrow.upper(), "eyebrow"), E(title, "h1")]
    if lead:
        out.append(E(lead, "lead"))
    return out


def tinted(flowables, width=CONTENT_W, pad=10, bg=TINT, border=BRAND):
    t = Table([[flowables]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, border),
        ("LEFTPADDING", (0, 0), (-1, -1), pad + 2), ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
    ]))
    return t


def grid(cells, cols=2, gap=8, pad=9, bg=colors.white, border=LINE):
    """Cards in a grid. cells: list of flowable lists."""
    col_w = (CONTENT_W - gap * (cols - 1)) / cols
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    out = []
    for r in rows:
        r = r + [[]] * (cols - len(r))
        data, widths = [], []
        for i, c in enumerate(r):
            data.append(c)
            widths.append(col_w)
            if i < cols - 1:
                data.append("")
                widths.append(gap)
        t = Table([data], colWidths=widths)
        style = [("VALIGN", (0, 0), (-1, -1), "TOP")]
        for i in range(len(r)):
            ci = i * 2
            if r[i]:
                style += [("BACKGROUND", (ci, 0), (ci, 0), bg), ("BOX", (ci, 0), (ci, 0), 0.6, border),
                          ("LINEABOVE", (ci, 0), (ci, 0), 2.2, BRAND)]
            style += [("LEFTPADDING", (ci, 0), (ci, 0), pad), ("RIGHTPADDING", (ci, 0), (ci, 0), pad),
                      ("TOPPADDING", (ci, 0), (ci, 0), pad), ("BOTTOMPADDING", (ci, 0), (ci, 0), pad)]
        for i in range(cols - 1):
            style += [("LEFTPADDING", (i * 2 + 1, 0), (i * 2 + 1, 0), 0), ("RIGHTPADDING", (i * 2 + 1, 0), (i * 2 + 1, 0), 0)]
        t.setStyle(TableStyle(style))
        out += [t, Spacer(1, gap)]
    return out


# ── Page decoration ──────────────────────────────────────────────────────────────────────────────
def cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_H * 0.42, PAGE_W, PAGE_H * 0.58, stroke=0, fill=1)
    # soft grid like the website hero
    canvas.setStrokeColor(colors.Color(1, 1, 1, alpha=0.06))
    canvas.setLineWidth(0.4)
    step = 9 * mm
    x = 0
    while x < PAGE_W:
        canvas.line(x, PAGE_H * 0.42, x, PAGE_H)
        x += step
    y = PAGE_H * 0.42
    while y < PAGE_H:
        canvas.line(0, y, PAGE_W, y)
        y += step
    canvas.setStrokeAlpha(1)
    canvas.setFillColor(YELLOW)
    canvas.rect(0, PAGE_H * 0.42 - 2.2 * mm, PAGE_W, 2.2 * mm, stroke=0, fill=1)
    canvas.drawImage(ICON_WHITE, PAGE_W - 78 * mm, PAGE_H - 92 * mm, 64 * mm, 64 * mm, mask="auto")
    w = 78 * mm
    canvas.drawImage(LOGO_WHITE, MARGIN, PAGE_H - 30 * mm, w, w * LOGO_RATIO, mask="auto")

    canvas.setFillColor(YELLOW)
    canvas.setFont("SegSB", 11)
    canvas.drawString(MARGIN, PAGE_H - 118 * mm, "PROPOSAL")
    canvas.setFillColor(colors.white)
    canvas.setFont("SegB", 34)
    canvas.drawString(MARGIN, PAGE_H - 133 * mm, "Technical Training")
    canvas.drawString(MARGIN, PAGE_H - 147 * mm, "& Industry Readiness")
    canvas.setFillColor(colors.HexColor("#C7D2FE"))
    canvas.setFont("Seg", 12.5)
    canvas.drawString(MARGIN, PAGE_H - 159 * mm, "13 hands-on programs in Full Stack, Programming, AI and Data,")
    canvas.drawString(MARGIN, PAGE_H - 165.5 * mm, "with live projects, certificates and internships for your students.")

    # lower half: the three tracks
    canvas.setFillColor(BRIGHT)
    canvas.setFont("SegSB", 9.5)
    canvas.drawString(MARGIN, 104 * mm, "OUR TRAINING PROGRAMS")
    canvas.setFillColor(NAVY)
    canvas.setFont("SegB", 17)
    canvas.drawString(MARGIN, 95 * mm, "13 programs in three tracks")
    gap = 6 * mm
    tw = (CONTENT_W - 2 * gap) / 3
    th = 40 * mm
    ty = 42 * mm
    for i, (t, _, ts) in enumerate(CATEGORIES):
        x = MARGIN + i * (tw + gap)
        canvas.setFillColor(TINT)
        canvas.roundRect(x, ty, tw, th, 2.5 * mm, stroke=0, fill=1)
        canvas.setFillColor(BRAND)
        canvas.rect(x + 5 * mm, ty + th - 6 * mm, 10 * mm, 1.3 * mm, stroke=0, fill=1)
        canvas.setFillColor(NAVY)
        canvas.setFont("SegB", 30)
        canvas.drawString(x + 5 * mm, ty + 17 * mm, str(len(ts)))
        canvas.setFillColor(MUTED)
        canvas.setFont("Seg", 9.5)
        canvas.drawString(x + 5 * mm + canvas.stringWidth(str(len(ts)), "SegB", 30) + 2.5 * mm, ty + 17.5 * mm, "programs")
        canvas.setFillColor(NAVY)
        canvas.setFont("SegSB", 9)
        canvas.drawString(x + 5 * mm, ty + 8 * mm, t)
    canvas.setFillColor(TINT)
    canvas.rect(0, 0, PAGE_W, 24 * mm, stroke=0, fill=1)
    canvas.setFillColor(MUTED)
    canvas.setFont("Seg", 9)
    canvas.drawCentredString(PAGE_W / 2, 10.5 * mm,
                             f"{CONTACT['office_email']}   •   {CONTACT['office_phone']}   •   {CONTACT['web']}")
    canvas.restoreState()


def page(canvas, doc):
    canvas.saveState()
    w = 40 * mm
    canvas.drawImage(LOGO, MARGIN, PAGE_H - 13.5 * mm, w, w * LOGO_RATIO, mask="auto")
    canvas.setFont("Seg", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 10.5 * mm, "Technical Training Proposal")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN, PAGE_H - 16 * mm, PAGE_W - MARGIN, PAGE_H - 16 * mm)
    canvas.setStrokeColor(BRAND)
    canvas.setLineWidth(1.2)
    canvas.line(MARGIN, 14 * mm, PAGE_W - MARGIN, 14 * mm)
    canvas.setFont("Seg", 8)
    canvas.drawString(MARGIN, 9.5 * mm, f"{COMPANY}  |  {CONTACT['web']}  |  {CONTACT['office_email']}  |  {CONTACT['office_phone']}")
    canvas.drawRightString(PAGE_W - MARGIN, 9.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


# ── Content ──────────────────────────────────────────────────────────────────────────────────────
def intro():
    s = section_title("Introduction", "Technical Training for Your Students")
    s += [
        E("Dear Sir / Madam,"),
        E("Companies today hire graduates who can build real software from day one: write clean code, work with "
          "databases and APIs, use Git, deploy to the cloud and, more and more, use AI. Most students learn the "
          "theory in class but get little chance to build complete projects the way the industry does."),
        E(f"{COMPANY} is an IT solutions company in Perambalur, Tamil Nadu. We build websites, mobile apps, "
          "custom software and our own SaaS platform, DheeneX One, for businesses across India. Our training "
          "programs are taught by the same developers who build these products, so students learn current tools "
          "and real working practices, not just textbook examples."),
        E("We would like to partner with your college to offer hands-on technical training to your students. This "
          "proposal lists our programs, how we deliver them and how we work with your Training & Placement team. "
          "Every program can be shaped around your curriculum, departments and academic calendar."),
        Spacer(1, 4),
        P("<b>What your students get</b>", "h2"),
    ]
    gets = [
        ("Hands-on learning", "Live, instructor-led classes with a lab exercise after every topic, on real tools."),
        ("Live projects", "Students build and deploy complete projects they can show in interviews."),
        ("Certificate & internship", "A course certificate, and internship opportunities for eligible students."),
        ("Placement preparation", "Coding practice, interview questions, mock interviews and resume support."),
        ("Industry mentors", "Trainers who work on live client and product projects every day."),
        ("Progress tracking", "Assessments, attendance and results on our DheeneX One platform."),
    ]
    s += grid([[E(t, "h3"), E(d, "small")] for t, d in gets], cols=3, pad=8)
    return s


def why_us():
    s = [E("Why partner with us", "h2")]
    pts = [
        "<b>We are a working software company.</b> Our trainers build client websites, apps and SaaS products, so "
        "what students learn is what companies use now.",
        "<b>Practical from the first class.</b> Every topic ends with hands-on practice; every program ends with a "
        "project demo and review.",
        "<b>Shaped for your college.</b> Programs are planned around your departments, semesters and lab "
        "timetable: on campus, online or a mix of both.",
        "<b>Clear reporting.</b> Your Training & Placement team gets attendance, assessment results and progress "
        "reports for every batch.",
        "<b>Local and reachable.</b> Based in Perambalur, Tamil Nadu, with trainers who teach in English and Tamil.",
    ]
    s += [Paragraph(t, S["bullet"], bulletText="\u2022") for t in pts]
    return s


def catalogue_table():
    s = section_title("Programs", "Our training programs at a glance",
                      "13 programs in three tracks, as a certificate course, workshop or semester training.")
    rows, style, n = [], [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ], 0
    for k, (track, _, titles) in enumerate(CATEGORIES, 1):
        r = len(rows)
        rows.append([P(f"{escape(track)}"
                     f"<font name='Seg' size='9' color='#C7D2FE'>   ·   {len(titles)} programs</font>", "trackname"), ""])
        style += [("BACKGROUND", (0, r), (-1, r), NAVY), ("SPAN", (0, r), (-1, r)), ("TOPPADDING", (0, r), (-1, r), 7),
                  ("BOTTOMPADDING", (0, r), (-1, r), 7)]
        for i, t in enumerate(titles):
            n += 1
            name = escape(t)
            rows.append([P(f"{n:02d}", "rowno"), [Paragraph(name, S["progname"]), E(BY_TITLE[t]["tagline"], "progtag")]])
            r = len(rows) - 1
            style.append(("LINEBELOW", (0, r), (-1, r), 0.5, LINE))
            if i % 2:
                style.append(("BACKGROUND", (0, r), (-1, r), TINT))
        rows.append(["", ""])
        style += [("TOPPADDING", (0, len(rows) - 1), (-1, len(rows) - 1), 3),
                  ("BOTTOMPADDING", (0, len(rows) - 1), (-1, len(rows) - 1), 3)]
    rows.pop()
    t = Table(rows, colWidths=[18 * mm, CONTENT_W - 18 * mm])
    t.setStyle(TableStyle(style))
    s += [t]
    return s


def course_card(title):
    c = BY_TITLE[title]
    return [E(title, "ctitle")] + [E(c["tagline"], "ctag")] + bullets(c["highlights"], "cbullet")


def catalogue_details():
    s = []
    for i, (track, blurb, titles) in enumerate(CATEGORIES):
        if i:
            s.append(PageBreak())
        s += section_title("Programs", track, blurb)
        s += grid([course_card(t) for t in titles], cols=3 if len(titles) == 3 else 2, pad=10)
        s += TRACK_EXTRA.get(i, lambda: [])()
    return s


def included_in_every_program():
    s = [E("Included in every program", "h2")]
    left = bullets([
        "Live, instructor-led classes with step-by-step demos",
        "Hands-on lab after every topic, on real tools",
        "Assignments and practice problems after each module",
        "Mini projects and a final project demo and viva",
    ])
    right = bullets([
        "Doubt-clearing sessions and code reviews on GitHub",
        "Regular tests and coding challenges on DheeneX One",
        "Attendance and progress reports for the college",
        "Certificate on completing assignments and the project",
    ])
    t = Table([[left, right]], colWidths=[CONTENT_W / 2, CONTENT_W / 2])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    s += [t, Spacer(1, 8), E("How students are assessed", "h2")]
    rows = [[E("Assessment", "th"), E("What it checks", "th")]]
    for a, b in [
        ("Module tests", "Short tests after each module on the concepts just covered"),
        ("Lab assignments", "Practical tasks, checked for working code and good practice"),
        ("Mini projects", "Small applications that combine several modules"),
        ("Final project & viva", "A complete project, demonstrated and explained by the student"),
    ]:
        rows.append([E(a, "tdb"), E(b, "td")])
    tt = Table(rows, colWidths=[48 * mm, CONTENT_W - 48 * mm])
    st = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
          ("LEFTPADDING", (0, 0), (-1, -1), 6), ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINE)]
    st += [("BACKGROUND", (0, i), (-1, i), TINT) for i in range(2, len(rows), 2)]
    tt.setStyle(TableStyle(st))
    return s + [tt]


def placement_support():
    inner = [
        E("Placement preparation, built in", "h3"),
        E("Every program can include placement support so students are ready for campus drives and off-campus "
          "hiring, tracked on the DheeneX One platform with each student's DheeneX ID.", "small"),
        Spacer(1, 4),
    ]
    pts = bullets([
        "Aptitude and coding tests with instant results",
        "Company-style interview questions for each technology",
        "Mock technical and HR interviews with feedback",
        "Resume, GitHub and LinkedIn profile review",
        "Project portfolio students can show to recruiters",
        "Placement readiness report for the T&P team",
    ])
    half = len(pts) // 2
    t = Table([[pts[:half], pts[half:]]], colWidths=[(CONTENT_W - 26) / 2] * 2)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return [Spacer(1, 4), tinted(inner + [t], pad=12)]


TRACK_EXTRA = {1: included_in_every_program, 2: placement_support}


def formats():
    s = section_title("Delivery", "Training formats and delivery",
                      "Choose the format that fits your students and calendar. We can combine formats across years.")
    fm = [
        ("Value-added certificate course", "A full program for a selected batch, alongside regular classes, ending with a project and certificate."),
        ("Workshops & bootcamps", "Short, intensive hands-on sessions on one topic, such as Gen AI, React or DSA, for a whole department."),
        ("Semester-long training", "Regular weekly sessions planned with your academic calendar, with assessments and reports."),
        ("Placement training", "DSA, coding practice, aptitude support, mock interviews and resume reviews before the placement season."),
        ("Internship program", "Internships with live project work, on campus, online or at our office, with an internship certificate."),
        ("Faculty development", "Sessions for faculty on current tools such as Full Stack, AI and Gen AI, on request."),
    ]
    s += grid([[E(t, "h3"), E(d, "small")] for t, d in fm], cols=2, pad=9)
    s.append(E("Delivery modes", "h2"))
    modes = [
        ("On campus", "Our trainers teach in your computer lab."),
        ("Online live", "Live interactive classes, with recordings for revision."),
        ("Hybrid", "Online classes with on-campus labs, reviews and project demos."),
    ]
    s += grid([[E(t, "h3"), E(d, "small")] for t, d in modes], cols=3, pad=8, bg=TINT, border=TINT)
    s.append(E("What we need from the college", "h2"))
    s += bullets([
        "A computer lab with internet access and a projector (for on-campus sessions)",
        "The list of students for each batch, and a faculty coordinator",
        "Agreed class timings within the academic timetable",
    ])
    s.append(E("Fees", "h2"))
    s.append(E("Fees depend on the program, format, number of students and schedule. After our first discussion we "
               "will send a clear written quotation per student or per batch, with no hidden charges. Special "
               "pricing is available for multi-program and full-year partnerships."))
    return s


def process_and_terms():
    s = section_title("Partnership", "How we work with your college")
    steps = [
        ("Discussion", "We meet your Principal and T&P team to understand departments, batches and goals."),
        ("Training plan", "We propose programs, format, schedule and batch sizes matched to your calendar."),
        ("Agreement", "We confirm the plan in writing; an MoU can be signed for a longer partnership."),
        ("Training", "Classes, labs, assessments and projects, with attendance on DheeneX One."),
        ("Certificates & reports", "Final project demos, certificates, internship offers and a batch report."),
    ]
    rows = []
    for i, (t, d) in enumerate(steps, 1):
        rows.append([E(str(i), "stepn"), [E(t, "h3"), E(d, "small")]])
    t = Table(rows, colWidths=[12 * mm, CONTENT_W - 12 * mm])
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (1, 0), (1, -1), 10),
          ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
          ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE)]
    for i in range(len(rows)):
        st.append(("BACKGROUND", (0, i), (0, i), BRAND if i % 2 == 0 else NAVY))
    t.setStyle(TableStyle(st))
    s += [t, Spacer(1, 6)]
    return s


def closing():
    return [E("Next steps", "h2"),
            E("We would be glad to meet you, present the programs in detail and plan a free introductory session or "
              "demo class for your students. Please contact us to fix a convenient date."),
            NextPageTemplate("back"), PageBreak(), Spacer(1, 1)]


def icon(canvas, kind, cx, cy):
    """White line icon inside a brand circle."""
    canvas.setFillColor(BRAND)
    canvas.circle(cx, cy, 6 * mm, stroke=0, fill=1)
    canvas.setStrokeColor(colors.white)
    canvas.setFillColor(colors.white)
    canvas.setLineWidth(1.1)
    canvas.setLineJoin(1)
    canvas.setLineCap(1)
    u = mm
    if kind == "mail":
        canvas.rect(cx - 3 * u, cy - 2.1 * u, 6 * u, 4.2 * u, stroke=1, fill=0)
        p = canvas.beginPath()
        p.moveTo(cx - 3 * u, cy + 2.1 * u); p.lineTo(cx, cy - 0.3 * u); p.lineTo(cx + 3 * u, cy + 2.1 * u)
        canvas.drawPath(p, stroke=1, fill=0)
    elif kind == "phone":
        canvas.roundRect(cx - 1.9 * u, cy - 3.2 * u, 3.8 * u, 6.4 * u, 0.7 * u, stroke=1, fill=0)
        canvas.line(cx - 0.6 * u, cy - 2.2 * u, cx + 0.6 * u, cy - 2.2 * u)
    elif kind == "web":
        canvas.circle(cx, cy, 3 * u, stroke=1, fill=0)
        canvas.ellipse(cx - 1.3 * u, cy - 3 * u, cx + 1.3 * u, cy + 3 * u, stroke=1, fill=0)
        canvas.line(cx - 3 * u, cy, cx + 3 * u, cy)
    elif kind == "pin":
        p = canvas.beginPath()
        p.moveTo(cx, cy - 3.3 * u)
        p.curveTo(cx - 3.4 * u, cy + 0.2 * u, cx - 2.4 * u, cy + 3.2 * u, cx, cy + 3.2 * u)
        p.curveTo(cx + 2.4 * u, cy + 3.2 * u, cx + 3.4 * u, cy + 0.2 * u, cx, cy - 3.3 * u)
        canvas.drawPath(p, stroke=0, fill=1)
        canvas.setFillColor(BRAND)
        canvas.circle(cx, cy + 0.9 * u, 1 * u, stroke=0, fill=1)


def back(canvas, doc):
    """Closing page: thank-you panel and the office contact details."""
    canvas.saveState()
    split = PAGE_H * 0.5
    canvas.setFillColor(NAVY)
    canvas.rect(0, split, PAGE_W, PAGE_H - split, stroke=0, fill=1)
    canvas.setStrokeColor(colors.Color(1, 1, 1, alpha=0.06))
    canvas.setLineWidth(0.4)
    step = 9 * mm
    x = 0
    while x < PAGE_W:
        canvas.line(x, split, x, PAGE_H)
        x += step
    y = split
    while y < PAGE_H:
        canvas.line(0, y, PAGE_W, y)
        y += step
    canvas.setStrokeAlpha(1)
    canvas.setFillColor(YELLOW)
    canvas.rect(0, split - 2.2 * mm, PAGE_W, 2.2 * mm, stroke=0, fill=1)
    w = 78 * mm
    canvas.drawImage(LOGO_WHITE, MARGIN, PAGE_H - 30 * mm, w, w * LOGO_RATIO, mask="auto")
    canvas.drawImage(ICON_WHITE, PAGE_W - 70 * mm, PAGE_H - 82 * mm, 52 * mm, 52 * mm, mask="auto")

    canvas.setFillColor(YELLOW)
    canvas.setFont("SegSB", 11)
    canvas.drawString(MARGIN, split + 62 * mm, "LET'S WORK TOGETHER")
    canvas.setFillColor(colors.white)
    canvas.setFont("SegB", 44)
    canvas.drawString(MARGIN, split + 44 * mm, "Thank You")
    canvas.setFillColor(colors.HexColor("#C7D2FE"))
    canvas.setFont("Seg", 12.5)
    canvas.drawString(MARGIN, split + 32 * mm, "We look forward to building job-ready students with your college.")
    canvas.drawString(MARGIN, split + 25.5 * mm, "Contact us to plan a free demo class for your students.")

    canvas.setFillColor(BRIGHT)
    canvas.setFont("SegSB", 9.5)
    canvas.drawString(MARGIN, split - 18 * mm, "CONTACT US")
    canvas.setFillColor(NAVY)
    canvas.setFont("SegB", 18)
    canvas.drawString(MARGIN, split - 27 * mm, "Get in touch")

    items = [
        ("mail", "EMAIL", [CONTACT["office_email"]]),
        ("phone", "PHONE", [CONTACT["office_phone"]]),
        ("web", "WEBSITE", [CONTACT["web"]]),
    ]
    gap = 6 * mm
    cw = (CONTENT_W - 2 * gap) / 3
    ch = 46 * mm
    y = split - 38 * mm - ch
    for i, (kind, label, lines) in enumerate(items):
        x = MARGIN + i * (cw + gap)
        cx = x + cw / 2
        canvas.setFillColor(TINT)
        canvas.roundRect(x, y, cw, ch, 2.5 * mm, stroke=0, fill=1)
        icon(canvas, kind, cx, y + ch - 14 * mm)
        canvas.setFillColor(MUTED)
        canvas.setFont("SegSB", 8)
        canvas.drawCentredString(cx, y + 17 * mm, label)
        canvas.setFillColor(NAVY)
        canvas.setFont("SegB", 11)
        canvas.drawCentredString(cx, y + 10 * mm, lines[0])

    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, PAGE_W, 16 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("SegB", 10)
    canvas.drawCentredString(PAGE_W / 2, 6.8 * mm, COMPANY)
    canvas.restoreState()


def build():
    doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=22 * mm,
                          bottomMargin=20 * mm, title="Technical Training Proposal for Colleges",
                          author=COMPANY, subject="Technical training programs for colleges")
    frame = Frame(MARGIN, 20 * mm, CONTENT_W, PAGE_H - 42 * mm, id="body", leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[Frame(0, 0, PAGE_W, PAGE_H, id="c")], onPage=cover),
        PageTemplate(id="page", frames=[frame], onPage=page),
        PageTemplate(id="back", frames=[Frame(0, 0, PAGE_W, PAGE_H, id="b")], onPage=back),
    ])
    story = [NextPageTemplate("page"), PageBreak()]
    story += intro() + [Spacer(1, 4)] + why_us() + [PageBreak()]
    story += catalogue_table() + [PageBreak()]
    story += catalogue_details() + [PageBreak()]
    story += formats() + [PageBreak()]
    story += process_and_terms() + closing()
    doc.build(story)
    return OUT


if __name__ == "__main__":
    print(build())
