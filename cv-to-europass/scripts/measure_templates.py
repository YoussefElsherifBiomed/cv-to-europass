"""Measure how long a CV comes out in each of the 4 Europass templates, recommend one, and
write the Europass XML to import on the official site.

The page count comes from laying the CV out in memory in imitations of the site's four
layouts (calibrated against real site PDFs at Medium text size). No PDF is delivered: the
applicant sees the real templates, chooses one and downloads the official PDF on the
Europass site after importing the XML.

Usage:
  python measure_templates.py cv.json OUTDIR [--limit 2] [--font Small|Medium|Large]
                              [--template N] [--font-file some.ttf] [--debug-pdfs]
Writes OUTDIR/europass_cv.xml (preselects the recommended template, or --template N),
OUTDIR/length_report.json and OUTDIR/length_report.md.
--debug-pdfs also writes OUTDIR/debug_layout_template{N}.pdf, for developers checking
the calibration; never give those to the applicant.
"""
import io
import json
import os
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle, KeepTogether, Flowable, FrameBreak, NextPageTemplate)
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(__file__))
from build_xml import build, DEFAULT_ORDER, lang_code  # noqa: E402

W, H = A4
# Base body size per site text-size option. Calibrated so the previews reproduce the page
# counts of real site PDFs (see references/calibration.md).
BASE = {"Small": 9.2, "Medium": 10.2, "Large": 11.3}  # Medium calibrated; Small/Large scaled, not yet calibrated
FONT, BOLD, ITAL, BOLDITAL = "Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique"

NAMES = {"education": "Education and training", "work": "Work experience", "languages": "Language skills",
         "skills": "Skills", "publications": "Publications", "conferences": "Conferences and seminars",
         "honours": "Honours and awards", "memberships": "Networks and memberships",
         "certifications": "Certifications", "projects": "Projects", "volunteering": "Volunteering",
         "recommendations": "Recommendations", "creative_works": "Creative works",
         "social_political": "Social and political activities", "hobbies": "Hobbies and interests",
         "driving_licences": "Driving licence"}
LANG_NAMES = {"ara": "Arabic", "eng": "English", "fre": "French", "ger": "German", "spa": "Spanish",
              "ita": "Italian", "por": "Portuguese", "dut": "Dutch", "rus": "Russian", "chi": "Chinese",
              "jpn": "Japanese", "kor": "Korean", "tur": "Turkish", "per": "Persian", "gre": "Greek",
              "pol": "Polish", "rum": "Romanian", "swe": "Swedish", "dan": "Danish", "fin": "Finnish",
              "nor": "Norwegian", "cze": "Czech", "slo": "Slovak", "hun": "Hungarian", "ukr": "Ukrainian",
              "heb": "Hebrew", "hin": "Hindi", "urd": "Urdu", "ben": "Bengali", "ind": "Indonesian",
              "may": "Malay", "swa": "Swahili", "bul": "Bulgarian", "hrv": "Croatian", "srp": "Serbian",
              "slv": "Slovenian", "lit": "Lithuanian", "lav": "Latvian", "est": "Estonian", "gle": "Irish",
              "mlt": "Maltese", "alb": "Albanian", "arm": "Armenian", "geo": "Georgian", "ice": "Icelandic",
              "mac": "Macedonian", "wel": "Welsh", "baq": "Basque", "cat": "Catalan", "tha": "Thai",
              "vie": "Vietnamese", "tam": "Tamil", "amh": "Amharic", "glg": "Galician"}


def e(s):
    return escape(str(s)) if s else ""


def when(it):
    s, en = it.get("start") or it.get("date") or it.get("year"), it.get("end")
    if not s and not en:
        return ""
    if "end" in it and en in (None, "", "present", "current"):
        return f"{s} – Current"
    if en and en != s:
        return f"{s} – {en}"
    return str(s)


def entries(cv, key):
    """Normalise every section into generic entries the layouts can draw."""
    out = []
    for it in cv.get(key, []):
        g = {"date": when(it), "title": "", "org": "", "place": "", "details": [], "bullets": it.get("bullets") or [],
             "text": it.get("text") or it.get("description") or ""}
        if key == "work":
            g.update(title=it.get("title"), org=it.get("employer"),
                     place=", ".join(x for x in (it.get("city"), (it.get("country_code") or "").upper()) if x))
        elif key == "education":
            g.update(title=it.get("degree"), org=it.get("organisation"),
                     place=", ".join(x for x in (it.get("city"), (it.get("country_code") or "").upper()) if x))
            for lab, k in (("Website", "website"), ("Final grade", "grade"), ("Thesis", "thesis")):
                if it.get(k):
                    g["details"].append((lab, it[k]))
            if it.get("eqf"):
                g["details"].insert(0, ("Level in EQF", f"EQF level {it['eqf']}"))
        elif key == "publications":
            g.update(date=str(it.get("year") or ""), title=it.get("title"))
            if it.get("reference"):
                g["text"] = it["reference"]
            for lab, k in (("Authors", "authors"), ("Journal Name", "journal"), ("Publisher", "publisher"),
                           ("Volume, Issue and Pages", "volume")):
                if it.get(k):
                    g["details"].append((lab, it[k]))
        elif key == "honours":
            g.update(title=it.get("title"), org=it.get("issuer"))
        elif key == "certifications":
            g.update(title=it.get("title"), org=it.get("issuer"))
            if it.get("mode"):
                g["details"].append(("Mode of learning", it["mode"]))
        elif key == "recommendations":
            g.update(title=it.get("name"), org=it.get("role"))
            if it.get("email"):
                g["details"].append(("Email", it["email"]))
        else:
            g.update(title=it.get("title"), place=it.get("location") or "")
        if it.get("link"):
            g["details"].append(("Link", it["link"]))
        out.append(g)
    return out


def section_list(cv):
    order = cv.get("order") or DEFAULT_ORDER + [s["title"] for s in cv.get("custom_sections", [])]
    customs = {s["title"]: s for s in cv.get("custom_sections", [])}
    for key in order:
        if key in customs:
            yield key, customs[key]["title"], entries({"x": customs[key]["entries"]}, "x")
        elif key in NAMES and cv.get(key):
            if key in ("languages", "skills", "driving_licences"):
                yield key, NAMES[key], None
            else:
                yield key, NAMES[key], entries(cv, key)


def precise(doc):
    """Pages used as a decimal, e.g. 2.3 = two full pages plus about 30% of the third."""
    fr = doc.frame
    used = (fr._y1 + fr._height - fr._y) / fr._height
    return round(doc.page - 1 + max(0.05, min(used, 1.0)), 1)


class Rule(Flowable):
    def __init__(self, width, color, thick=0.8, space=2):
        super().__init__()
        self.width, self.color, self.thick, self.space = width, color, thick, space

    def wrap(self, aw, ah):
        return min(self.width, aw), self.thick + 2 * self.space

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thick)
        self.canv.line(0, self.space, min(self.width, self._frame_width if hasattr(self, "_frame_width") else self.width), self.space)


class Layout:
    """Shared styles; each template subclass decides how sections and entries look."""
    accent = colors.HexColor("#3F3F3F")
    text = colors.HexColor("#4A4A4A")
    light = colors.HexColor("#6B6B6B")

    def __init__(self, base):
        b = self.b = base
        self.st = {
            "body": ParagraphStyle("body", fontName=FONT, fontSize=b, leading=b * 1.32, textColor=self.text),
            "small": ParagraphStyle("small", fontName=FONT, fontSize=b * 0.85, leading=b * 1.15, textColor=self.light),
            "bullet": ParagraphStyle("bullet", fontName=FONT, fontSize=b, leading=b * 1.28, textColor=self.text,
                                     leftIndent=b * 3.3, bulletIndent=b * 2.4, bulletFontName=FONT),
            "detail": ParagraphStyle("detail", fontName=FONT, fontSize=b * 0.9, leading=b * 1.25, textColor=self.text),
            "name": ParagraphStyle("name", fontName=BOLD, fontSize=b * 1.75, leading=b * 2.2, textColor=self.accent),
        }

    def bullets(self, g, style="bullet"):
        out = []
        if g["text"]:
            out += [Paragraph(e(p), self.st["body"]) for p in str(g["text"]).split("\n") if p.strip()]
        out += [Paragraph(e(x), self.st[style], bulletText="•") for x in g["bullets"]]
        return out

    def details(self, g):
        if not g["details"]:
            return []
        txt = "  |  ".join(f"<font name='{BOLD}'>{e(k)}:</font> {e(v)}" for k, v in g["details"])
        return [Paragraph(txt, self.st["detail"])]

    def skills(self, cv):
        return [Paragraph("  |  ".join(e(s) for s in cv["skills"]), self.st["body"])]

    def licences(self, cv):
        return [Paragraph("Driving Licence: " + ", ".join(e(s) for s in cv["driving_licences"]), self.st["body"])]

    def languages(self, cv, width):
        out = []
        mt = ", ".join(LANG_NAMES.get(lang_code(m), m).upper() for m in cv.get("mother_tongues", []))
        if mt:
            out.append(Paragraph(f"Mother tongue(s): <font name='{BOLD}'>{e(mt)}</font>", self.st["body"]))
        langs = cv.get("languages", [])
        if langs:
            out += [Spacer(1, self.b * 0.5), Paragraph("Other language(s):", self.st["body"]), Spacer(1, self.b * 0.6)]
            hs = ParagraphStyle("h", parent=self.st["body"], fontName=BOLD, alignment=1)
            cs = ParagraphStyle("c", parent=self.st["body"], alignment=1)
            rows = [["", Paragraph("UNDERSTANDING", hs), "", Paragraph("SPEAKING", hs), "", Paragraph("WRITING", hs)],
                    ["", Paragraph("Listening", cs), Paragraph("Reading", cs), Paragraph("Spoken production", cs),
                     Paragraph("Spoken interaction", cs), ""]]
            for l in langs:
                rows.append([Paragraph(f"<b>{e(LANG_NAMES.get(lang_code(l['code']), l['code']).upper())}</b>", self.st["body"])] +
                            [Paragraph(e(l.get(k) or l.get("level") or ""), cs) for k in
                             ("listening", "reading", "spoken_production", "spoken_interaction", "writing")])
            cw = width / 6
            t = Table(rows, colWidths=[cw * 1.1] + [cw * 0.98] * 5)
            t.setStyle(TableStyle([("SPAN", (1, 0), (2, 0)), ("SPAN", (3, 0), (4, 0)),
                                   ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDDDDD")),
                                   ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                   ("TOPPADDING", (0, 0), (-1, -1), self.b * 0.35),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), self.b * 0.35)]))
            out += [t, Spacer(1, self.b * 0.4),
                    Paragraph("<i>Levels: A1 and A2: Basic user; B1 and B2: Independent user; C1 and C2: Proficient user</i>",
                              self.st["small"])]
        return out

    def special(self, key, cv, width):
        return {"languages": lambda: self.languages(cv, width), "skills": lambda: self.skills(cv),
                "driving_licences": lambda: self.licences(cv)}[key]()


# ----------------------------------------------------------------------------- Template 1
class T1(Layout):
    """Classic: grey header band, bold capital section titles with a dot and rule."""
    margin = 28

    def header(self, cv, width):
        p = cv.get("person", {})
        st = self.st
        name = f"{e(p.get('first_name'))} {e(p.get('last_name'))}"
        bits = []
        if p.get("phone"):
            bits.append(("Phone number", f"(+{p.get('phone_country_dialing', '')}) {p['phone']}"))
        if p.get("email"):
            bits.append(("Email address", p["email"]))
        for w in p.get("websites", []):
            bits.append(("Website", w["url"] if isinstance(w, dict) else w))
        if p.get("linkedin"):
            bits.append(("LinkedIn", p["linkedin"].rstrip("/").split("/")[-1]))
        ad = p.get("address") or {}
        if ad:
            bits.append(("Address", ", ".join(x for x in (ad.get("line"), ad.get("postcode"), ad.get("city"),
                                                          (ad.get("country_code") or "").upper()) if x)))
        contact = "  |  ".join(f"<font name='{BOLD}'>{e(k)}:</font> {e(v)}" for k, v in bits)
        cs = ParagraphStyle("c", parent=st["body"], leading=self.b * 2.05)
        out = [Spacer(1, 44), Paragraph(name, st["name"]), Rule(width, colors.HexColor("#A0A0A0"), 1.2, 3),
               Paragraph(contact, cs)]
        if cv.get("about"):
            out += [Spacer(1, 4), Paragraph(e(cv["about"]), st["body"])]
        return out

    def title(self, name, width):
        s = ParagraphStyle("t", fontName=BOLD, fontSize=self.b * 1.15, leading=self.b * 1.4, textColor=colors.HexColor("#1A1A1A"),
                           leftIndent=12, bulletIndent=0, bulletFontSize=self.b * 1.6, bulletColor=colors.HexColor("#9A9A9A"))
        return [Spacer(1, self.b * 1.0), Paragraph(e(name).upper(), s, bulletText="•"),
                Rule(width, colors.HexColor("#8A8A8A"), 0.8, 1), Spacer(1, self.b * 0.5)]

    def entry(self, key, g, width):
        st = self.st
        top = " ".join(x for x in (g["date"], g["place"]) if x)
        head = f"<font name='{BOLD}' color='#3A3A3A'>{e(g['title']).upper()}</font>"
        if g["org"]:
            head += f" {e(g['org'])}"
        hs = ParagraphStyle("h", parent=st["body"], fontSize=self.b * 1.05, leading=self.b * 1.35)
        out = []
        if top:
            out.append(Paragraph(e(top), st["small"]))
        out += [Paragraph(head, hs), Rule(width, colors.HexColor("#A8A8A8"), 0.8, 2)]
        out += self.details(g) + self.bullets(g)
        return [KeepTogether(out[:3])] + out[3:] + [Spacer(1, self.b * 0.8)]

    def onpage(self, c, doc):
        if doc.page == 1:
            c.setFillColor(colors.HexColor("#F2F2F2"))
            c.rect(0, H - self.band_h, W, self.band_h, stroke=0, fill=1)

    def build(self, cv, buf):
        width = W - 2 * self.margin
        story = self.header(cv, width)
        # header band height = header content height + padding
        hh = sum(f.wrap(width, H)[1] for f in story) + 16
        self.band_h = hh
        story.append(Spacer(1, 18))
        for key, name, ents in section_list(cv):
            story += self.title(name, width)
            if ents is None:
                story += self.special(key, cv, width)
            else:
                for g in ents:
                    story += self.entry(key, g, width)
        doc = BaseDocTemplate(buf, pagesize=A4, leftMargin=self.margin, rightMargin=self.margin,
                              topMargin=self.margin, bottomMargin=self.margin)
        fr = Frame(self.margin, self.margin, width, H - 2 * self.margin, id="f", leftPadding=0, rightPadding=0,
                   topPadding=0, bottomPadding=0)
        doc.addPageTemplates([PageTemplate("p", [fr], onPage=self.onpage)])
        doc.build(story)
        return precise(doc)


# ----------------------------------------------------------------------------- Template 2
class T2(Layout):
    """Sidebar: grey left column with name + contact, timeline on the right."""
    accent = colors.HexColor("#1E4B9B")
    side = 190

    def onpage(self, c, doc):
        c.setFillColor(colors.HexColor("#F3F3F3"))
        c.rect(0, 0, self.side, H, stroke=0, fill=1)
        c.setStrokeColor(self.accent)
        c.setLineWidth(1.2)
        c.line(self.side + 10, 30, self.side + 10, H - 70 if doc.page == 1 else H - 30)

    def sidebar(self, cv):
        p, st = cv.get("person", {}), self.st
        ns = ParagraphStyle("n", parent=st["name"], alignment=1, textColor=colors.HexColor("#3F3F3F"))
        hs = ParagraphStyle("h", fontName=BOLD, fontSize=self.b * 1.45, leading=self.b * 2, textColor=colors.HexColor("#3F3F3F"))
        out = [Spacer(1, 22), Paragraph(f"{e(p.get('first_name'))} {e(p.get('last_name'))}", ns), Spacer(1, 18),
               Paragraph("CONTACT", hs), Spacer(1, 6)]
        items = []
        ad = p.get("address") or {}
        if ad:
            items.append(", ".join(x for x in (ad.get("line"), ad.get("postcode"), ad.get("city"),
                                               (ad.get("country_code") or "").upper()) if x))
        items += [p.get("email"), f"(+{p.get('phone_country_dialing', '')}) {p['phone']}" if p.get("phone") else None]
        items += [w["url"] if isinstance(w, dict) else w for w in p.get("websites", [])]
        if p.get("linkedin"):
            items.append(p["linkedin"].rstrip("/").split("/")[-1])
        for it in items:
            if it:
                out += [Paragraph(e(it).replace("/", "/<wbr/>") if False else e(it), st["body"]), Spacer(1, 7)]
        if cv.get("about"):
            out += [Spacer(1, 8), Paragraph("ABOUT ME", hs), Paragraph(e(cv["about"]), st["body"])]
        return out

    def title(self, name):
        s = ParagraphStyle("t", fontName=FONT, fontSize=self.b * 1.45, leading=self.b * 1.9, textColor=colors.HexColor("#3F3F3F"))
        return [Spacer(1, self.b * 0.6), Paragraph(e(name).upper(), s), Spacer(1, self.b * 0.3)]

    def entry(self, key, g):
        st = self.st
        ds = ParagraphStyle("d", parent=st["body"], textColor=self.accent)
        hs = ParagraphStyle("h", parent=st["body"], fontSize=self.b * 1.12, leading=self.b * 1.45, leftIndent=0,
                            bulletIndent=-17, bulletFontSize=self.b * 1.5, bulletColor=self.accent)
        out = []
        if key == "work":
            out.append(Paragraph(f"<font name='{BOLD}'>{e(g['org'])}</font>  <font size='{self.b*0.85}'>{e(g['place'])}</font>",
                                 hs, bulletText="●"))
            out += [Spacer(1, 4), Paragraph(f"<font name='{BOLD}'>{e(g['title'])}</font>", st["body"])]
            if g["date"]:
                out.append(Paragraph(e(g["date"]), ds))
        else:
            if g["date"] or g["place"]:
                out.append(Paragraph(f"<font name='{BOLD}'>{e(g['date'])}</font> {e(g['place'])}", ds))
            out.append(Paragraph(f"<font name='{BOLD}'>{e(g['title'])}</font> {e(g['org'])}", hs, bulletText="●"))
        out += self.details(g) + self.bullets(g)
        return [KeepTogether(out[:3])] + out[3:] + [Spacer(1, self.b * 0.9)]

    def build(self, cv, buf):
        x0 = self.side + 26
        width = W - x0 - 20
        story = self.sidebar(cv) + [FrameBreak()]
        story.append(Spacer(1, 30))
        for key, name, ents in section_list(cv):
            story += self.title(name)
            if ents is None:
                story += self.special(key, cv, width)
            else:
                for g in ents:
                    story += self.entry(key, g)
        doc = BaseDocTemplate(buf, pagesize=A4)
        side = Frame(12, 20, self.side - 24, H - 40, id="side", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        main1 = Frame(x0, 30, width, H - 60, id="m1", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        main = Frame(x0, 30, width, H - 60, id="m", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        doc.addPageTemplates([PageTemplate("first", [side, main1], onPage=self.onpage, autoNextPageTemplate="rest"),
                              PageTemplate("rest", [main], onPage=self.onpage)])
        doc.build(story)
        return precise(doc)


# ----------------------------------------------------------------------------- Template 3
class T3(Layout):
    """Framed: light blue border, blue headings, dates in brackets, organisation in italics."""
    accent = colors.HexColor("#0E5BA8")
    margin = 36

    def onpage(self, c, doc):
        c.setFillColor(colors.HexColor("#86AEDB"))
        c.rect(0, 0, W, 16, stroke=0, fill=1)
        c.rect(0, H - 16, W, 16, stroke=0, fill=1)
        c.rect(0, 0, 16, H, stroke=0, fill=1)
        c.rect(W - 16, 0, 16, H, stroke=0, fill=1)

    def header(self, cv, width):
        p, st = cv.get("person", {}), self.st
        ns = ParagraphStyle("n", parent=st["name"], textColor=self.accent)
        ls = ParagraphStyle("l", parent=st["body"], leading=self.b * 1.95)
        out = [Spacer(1, 36), Paragraph(f"{e(p.get('first_name'))} {e(p.get('last_name'))}", ns)]
        lines = []
        pe = []
        if p.get("phone"):
            pe.append(f"<font name='{BOLD}'>Phone number:</font> (+{e(p.get('phone_country_dialing', ''))}) {e(p['phone'])}")
        if p.get("email"):
            pe.append(f"<font name='{BOLD}'>Email address:</font> {e(p['email'])}")
        if pe:
            lines.append("   ".join(pe))
        if p.get("linkedin"):
            lines.append(f"<font name='{BOLD}'>LinkedIn:</font> {e(p['linkedin'].rstrip('/').split('/')[-1])}")
        for w in p.get("websites", []):
            lines.append(f"<font name='{BOLD}'>Website:</font> {e(w['url'] if isinstance(w, dict) else w)}")
        ad = p.get("address") or {}
        if ad:
            lines.append(f"<font name='{BOLD}'>Home:</font> " + e(", ".join(
                x for x in (ad.get("line"), ad.get("postcode"), ad.get("city"), (ad.get("country_code") or "").upper()) if x)))
        out += [Paragraph(l, ls) for l in lines]
        if cv.get("about"):
            out += [Spacer(1, 4), Paragraph(e(cv["about"]), st["body"])]
        return out

    def title(self, name, width):
        s = ParagraphStyle("t", fontName=BOLD, fontSize=self.b * 1.02, leading=self.b * 1.3, textColor=self.accent)
        return [Spacer(1, self.b * 1.2), Paragraph(e(name).upper(), s), Rule(width, colors.HexColor("#9A9A9A"), 0.6, 2),
                Spacer(1, self.b * 0.6)]

    def entry(self, key, g, width):
        st = self.st
        ts = ParagraphStyle("t", parent=st["body"], fontName=BOLD, fontSize=self.b * 1.1, leading=self.b * 1.5, textColor=self.accent)
        out = []
        date = f" <font color='#777777'>[ {e(g['date'])} ]</font>" if g["date"] else ""
        if key == "work":
            out.append(Paragraph(f"<font name='{BOLDITAL}'>{e(g['org'])}</font> <font color='#0E5BA8'>– {e(g['place'])}</font>", ts if False else st["body"]))
            out += [Spacer(1, self.b * 0.6), Paragraph(e(g["title"]), ts), Spacer(1, self.b * 0.3)]
            if g["date"]:
                out.append(Paragraph(f"<font color='#777777'>[ {e(g['date'])} ]</font>", st["body"]))
            out.append(Spacer(1, self.b * 0.4))
        else:
            out.append(Paragraph(e(g["title"]), ts))
            sub = (f"<font name='{BOLDITAL}'>{e(g['org'])}</font>" if g["org"] else "") + date
            if sub:
                out.append(Paragraph(sub, st["body"]))
            if g["place"]:
                g["details"] = [("Location", g["place"])] + g["details"]
        out += self.details(g) + self.bullets(g)
        return [KeepTogether(out[:4])] + out[4:] + [Spacer(1, self.b * 0.8)]

    def build(self, cv, buf):
        width = W - 2 * self.margin
        story = self.header(cv, width)
        for key, name, ents in section_list(cv):
            story += self.title(name, width)
            if ents is None:
                story += self.special(key, cv, width)
            else:
                for g in ents:
                    story += self.entry(key, g, width)
        doc = BaseDocTemplate(buf, pagesize=A4)
        fr = Frame(self.margin, 30, width, H - 60, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        doc.addPageTemplates([PageTemplate("p", [fr], onPage=self.onpage)])
        doc.build(story)
        return precise(doc)


# ----------------------------------------------------------------------------- Template 4
class T4(Layout):
    """Label column: section titles and dates right-aligned on the left, content on the right."""
    accent = colors.HexColor("#1F5FAE")
    left = 152

    def header(self, cv, width):
        return T3.header(self, cv, width)

    def row(self, label, content, label_style=None):
        ls = label_style or ParagraphStyle("l", parent=self.st["body"], alignment=TA_RIGHT, textColor=colors.HexColor("#777777"))
        t = Table([[Paragraph(label, ls) if label else "", content]], colWidths=[self.left, self.cw])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (0, 0), 10), ("RIGHTPADDING", (1, 0), (1, 0), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        return t

    def build(self, cv, buf):
        margin = 26
        width = W - 2 * margin
        self.cw = width - self.left
        st = self.st
        story = self.header(cv, width) + [Spacer(1, 8)]
        ts = ParagraphStyle("t", parent=st["body"], fontName=BOLD, alignment=TA_RIGHT, textColor=self.accent)
        hs = ParagraphStyle("h", parent=st["body"], fontName=BOLD, fontSize=self.b * 1.1, leading=self.b * 1.5, textColor=self.accent)
        org = ParagraphStyle("o", parent=st["body"], fontName=BOLDITAL, leading=self.b * 1.7)
        for key, name, ents in section_list(cv):
            story += [Spacer(1, self.b * 0.6), self.row(e(name).upper(), Rule(self.cw, colors.HexColor("#DDDDDD"), 0.6, 4), ts),
                      Spacer(1, self.b * 0.4)]
            if ents is None:
                for f in self.special(key, cv, self.cw):
                    story.append(self.row("", f))
                continue
            for g in ents:
                block = []
                if key == "work" and g["org"]:
                    story.append(self.row("", Paragraph(e(g["org"]), org)))
                    if g["place"]:
                        story.append(self.row("", Paragraph(f"<font name='{BOLD}'>City:</font> {e(g['place'])}", st["detail"])))
                    story.append(Spacer(1, self.b * 0.6))
                    block.append(self.row(f"[ {e(g['date'])} ]" if g["date"] else "", Paragraph(e(g["title"]), hs)))
                else:
                    block.append(self.row(f"[ {e(g['date'])} ]" if g["date"] else "", Paragraph(e(g["title"]), hs)))
                    if g["org"]:
                        block.append(self.row("", Paragraph(e(g["org"]), org)))
                    if g["place"]:
                        g["details"] = [("City", g["place"])] + g["details"]
                story.append(KeepTogether(block))
                for f in self.details(g) + self.bullets(g):
                    story.append(self.row("", f))
                story.append(Spacer(1, self.b * 0.8))
        doc = BaseDocTemplate(buf, pagesize=A4)
        fr = Frame(margin, 30, width, H - 60, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        doc.addPageTemplates([PageTemplate("p", [fr])])
        doc.build(story)
        return precise(doc)


LAYOUTS = {"1": T1, "2": T2, "3": T3, "4": T4}
DESCRIPTIONS = {"1": "Classic: grey header band, bold capital section titles. Dense and formal.",
                "2": "Sidebar: grey contact column and a timeline. Modern look, but the sidebar costs width, so it is usually the longest.",
                "3": "Framed: light-blue border, blue headings, dates in brackets. Clean and readable.",
                "4": "Label column: section titles and dates on the left. Very scannable, slightly longer than 1 and 3."}


def section_weights(cv):
    """Rough share of text per section, to tell the applicant where the length comes from."""
    def size(v):
        return len(json.dumps(v, ensure_ascii=False))
    w = {NAMES.get(k, k): size(cv[k]) for k in NAMES if cv.get(k)}
    for s in cv.get("custom_sections", []):
        w[s["title"]] = size(s["entries"])
    tot = sum(w.values()) or 1
    return sorted(((k, round(100 * v / tot)) for k, v in w.items()), key=lambda kv: -kv[1])


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        sys.exit(1)
    cv = json.load(open(argv[1], encoding="utf-8"))
    outdir = argv[2]
    os.makedirs(outdir, exist_ok=True)

    def opt(n, d):
        return argv[argv.index(n) + 1] if n in argv else d
    font = opt("--font", "Medium")
    limit = int(opt("--limit", "2"))
    temps = ["1", "2", "3", "4"]
    debug = "--debug-pdfs" in argv
    if "--font-file" in argv:  # for non-Latin scripts (Arabic, Cyrillic, CJK ...)
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        global FONT, BOLD, ITAL, BOLDITAL
        pdfmetrics.registerFont(TTFont("CVFont", opt("--font-file", "")))
        FONT = BOLD = ITAL = BOLDITAL = "CVFont"
    results = []
    for t in temps:
        buf = io.BytesIO()
        used = LAYOUTS[t](BASE[font]).build(cv, buf)
        pages = int(-(-used // 1))
        if debug:
            open(os.path.join(outdir, f"debug_layout_template{t}.pdf"), "wb").write(buf.getvalue())
        results.append({"template": int(t), "pages": pages, "pages_used": used, "fits": pages <= limit,
                        "style": DESCRIPTIONS[t]})
        print(f"Template {t}: {pages} page(s) ({used} pages of content)")
    fitting = [r for r in results if r["fits"]]
    best = min(results, key=lambda r: r["pages_used"])
    # Recommend the shortest template that fits; if none fits, the shortest overall.
    recommended = min(fitting or results, key=lambda r: r["pages_used"])["template"]
    chosen = int(opt("--template", str(recommended)))
    xml = build(cv, template=str(chosen), font=font)
    open(os.path.join(outdir, "europass_cv.xml"), "w", encoding="utf-8", newline="\n").write(xml)
    report = {"font_size": font, "page_limit": limit, "templates": results,
              "shortest": best["template"], "recommended": recommended, "xml_template": chosen,
              "any_fit": bool(fitting), "where_the_length_is": section_weights(cv)}
    json.dump(report, open(os.path.join(outdir, "length_report.json"), "w", encoding="utf-8"), indent=2)
    md = [f"# Length report ({font} text, limit {limit} page{'s' if limit > 1 else ''})", "",
          "| Template | Expected pages | Content length | Within limit | Style |", "|---|---|---|---|---|"]
    md += [f"| {r['template']} | {r['pages']} | {r['pages_used']} pages | {'yes' if r['fits'] else 'no'} | {r['style']} |"
           for r in results]
    md += ["", f"Recommended: Template {recommended}. `europass_cv.xml` opens with Template {chosen} "
           "selected; any of the four can be chosen on the Europass site's Select template step."]
    near = [r for r in results if not r["fits"] and r["pages_used"] - limit <= 0.25]
    if near:
        md += ["", "Nearly fits: " + ", ".join(f"Template {r['template']} spills {round((r['pages_used'] - limit) * 100)}% "
                                               "of a page over the limit" for r in near) +
               ". Small text size or trimming a few lines would bring it within the limit."]
    md += ["", "Page counts are estimates and may differ from the official Europass PDF by about half a page. "
           "The site's preview and downloaded PDF are the final word.", "", "## Where the length comes from", ""]
    md += [f"- {k}: about {v}% of the text" for k, v in report["where_the_length_is"]]
    open(os.path.join(outdir, "length_report.md"), "w", encoding="utf-8").write("\n".join(md))
    print("wrote", outdir)


if __name__ == "__main__":
    main(sys.argv)
