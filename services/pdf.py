"""PDF writer for the report.

make_pdf(report, question="", out_dir="storage/reports", geography="", timeframe="", industry="") -> path or None

Takes the Report (a dict or a Pydantic model) and builds a PDF for readers who are not experts:
a balanced cover page with scope, contents, and verification summary; the sections (sections that
need review carry a visible label, not only a colour); each chart placed next to the section that
discusses it with a plain-language explanation; and a compact evidence appendix with clickable links.
It never raises: on any failure it prints the reason and returns None.
"""
import os
import re
import unicodedata
from datetime import date
from typing import Optional
from urllib.parse import urlparse
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    CondPageBreak,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BLUE = colors.HexColor("#2F5597")
DARK = colors.HexColor("#1F2937")
AMBER = colors.HexColor("#9C5700")
GREY = colors.HexColor("#595959")
LIGHT_BG = colors.HexColor("#F3F6FA")
FOOTER = "AI-generated draft - needs consultant review"

_CHAR_MAP = str.maketrans({
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": " - ",
    "\u2015": " - ",
    "\u2212": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": ",",
    "\u201c": '"',
    "\u201d": '"',
    "\u2026": "...",
    "\u00a0": " ",
    "\u2002": " ",
    "\u2003": " ",
    "\u2009": " ",
    "\u202f": " ",
    "\u200b": "",
    "\u200c": "",
    "\u200d": "",
    "\ufeff": "",
    "\u00ad": "",
    "\u20b9": "INR ",
    "\u20ac": "EUR ",
    "\u00a3": "GBP ",
    "\u00d7": "x",
    "\u2248": "~",
    "\u2264": "<=",
    "\u2265": ">=",
})


def _text(value) -> str:
    """Normalize Unicode punctuation safely for standard PDF fonts without introducing '?'."""
    s = str(value if value is not None else "")
    s = unicodedata.normalize("NFKC", s).translate(_CHAR_MAP)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.encode("cp1252", errors="ignore").decode("cp1252")


def _p(value) -> str:
    return escape(_text(value))


def _as_dict(report) -> dict:
    if isinstance(report, dict):
        return report
    dump = getattr(report, "model_dump", None)
    return dump() if callable(dump) else {}


def _link(url: str, fallback: str) -> str:
    """Clickable site name for the appendix."""
    if not url:
        return _p(fallback)
    host = urlparse(url).netloc.replace("www.", "") or fallback
    return '<a href="%s" color="#2F5597">%s</a>' % (escape(url, {'"': "&quot;"}), _p(host))


def _footer_cover(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawCentredString(A4[0] / 2.0, 1.2 * cm, FOOTER)
    canvas.restoreState()


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, FOOTER)
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, "Page %d" % doc.page)
    canvas.restoreState()


def _chart_image(path: str, width_cm: float = 13.5):
    """The picture at its own proportions."""
    w, h = ImageReader(path).getSize()
    return Image(path, width=width_cm * cm, height=width_cm * cm * h / w)


def make_pdf(
    report,
    question: str = "",
    out_dir: str = "storage/reports",
    geography: str = "",
    timeframe: str = "",
    industry: str = "",
) -> Optional[str]:
    try:
        rep = _as_dict(report)
        if not rep.get("sections"):
            return None
        os.makedirs(out_dir, exist_ok=True)
        job = re.sub(r"[^A-Za-z0-9_.-]", "_", str(rep.get("job_id", "job_demo"))) or "job_demo"
        path = os.path.join(out_dir, job + ".pdf")

        base = getSampleStyleSheet()
        cover_kicker = ParagraphStyle("CK", parent=base["BodyText"], textColor=BLUE, fontSize=10.5,
                                      fontName="Helvetica-Bold", alignment=1, spaceAfter=10)
        cover_title = ParagraphStyle("CT", parent=base["Title"], textColor=DARK, fontSize=23,
                                     leading=29, alignment=1, spaceAfter=16)
        cover_sub = ParagraphStyle("CS", parent=base["BodyText"], textColor=GREY, fontSize=10,
                                   leading=14, alignment=1, spaceAfter=18)
        meta_label = ParagraphStyle("ML", parent=base["BodyText"], fontSize=9.5, leading=13,
                                    fontName="Helvetica-Bold", textColor=BLUE)
        meta_val = ParagraphStyle("MV", parent=base["BodyText"], fontSize=9.5, leading=13, textColor=DARK)
        box_head = ParagraphStyle("BH", parent=base["BodyText"], fontSize=9.5, leading=13,
                                  fontName="Helvetica-Bold", textColor=colors.white)
        heading = ParagraphStyle("H", parent=base["Heading2"], textColor=BLUE, spaceBefore=14, spaceAfter=4, keepWithNext=1)
        sub = ParagraphStyle("Sub", parent=base["BodyText"], fontSize=10.5, leading=14, spaceBefore=4,
                             spaceAfter=2, fontName="Helvetica-Bold", keepWithNext=1)
        body = ParagraphStyle("B", parent=base["BodyText"], fontSize=10.5, leading=15, spaceAfter=6)
        bullet = ParagraphStyle("Bul", parent=body, leftIndent=14, bulletIndent=2, spaceAfter=4)
        review = ParagraphStyle("R", parent=body, textColor=AMBER)
        review_bullet = ParagraphStyle("RB", parent=bullet, textColor=AMBER)
        small = ParagraphStyle("S", parent=base["BodyText"], fontSize=8, leading=10)
        figure = ParagraphStyle("F", parent=base["BodyText"], fontSize=9, leading=12, textColor=GREY, spaceAfter=3)
        fig_title = ParagraphStyle("FT", parent=base["BodyText"], fontSize=10, leading=13, spaceBefore=6, spaceAfter=2,
                                   fontName="Helvetica-Bold", textColor=BLUE, keepWithNext=1)
        insight = ParagraphStyle("FI", parent=base["BodyText"], fontSize=9.5, leading=13, spaceAfter=4, keepWithNext=1)
        source = ParagraphStyle("FS", parent=base["BodyText"], fontSize=8, leading=10, textColor=GREY, spaceBefore=2, spaceAfter=10)

        sections = rep.get("sections", [])
        charts = [c for c in rep.get("charts", []) if c.get("png_path") and os.path.exists(c["png_path"])]
        appendix = rep.get("evidence_appendix", [])
        notes = [w for w in rep.get("warnings", []) if str(w).strip()]

        # ---- Centered, Balanced Cover Page (16.4 cm total width fits inside frame) ----
        story = [
            Spacer(1, 2.0 * cm),
            Paragraph("EVIDENCE-BASED RESEARCH BRIEF", cover_kicker),
            Paragraph(_p(question or "Research Brief"), cover_title),
            Paragraph(
                "Structured synthesis of verified web sources, cross-checked claims, and source citations.",
                cover_sub,
            ),
        ]

        meta_rows = [[Paragraph("Research Scope & Metadata", box_head), ""]]
        if industry:
            meta_rows.append([Paragraph("Industry / Domain", meta_label), Paragraph(_p(industry), meta_val)])
        if geography:
            meta_rows.append([Paragraph("Geography", meta_label), Paragraph(_p(geography), meta_val)])
        if timeframe:
            meta_rows.append([Paragraph("Timeframe", meta_label), Paragraph(_p(timeframe), meta_val)])
        meta_rows.append([Paragraph("Generated", meta_label), Paragraph(date.today().strftime("%d %B %Y"), meta_val)])
        meta_rows.append([Paragraph("Job ID", meta_label), Paragraph(_p(job), meta_val)])

        meta_table = Table(meta_rows, colWidths=[4.6 * cm, 11.8 * cm])
        meta_table.setStyle(TableStyle([
            ("SPAN", (0, 0), (-1, 0)),
            ("BACKGROUND", (0, 0), (-1, 0), BLUE),
            ("BACKGROUND", (0, 1), (-1, -1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.7, BLUE),
            ("LINEBELOW", (0, 1), (-1, -2), 0.3, colors.lightgrey),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 0.7 * cm))

        confirmed_n = sum(1 for a in appendix if a.get("status") == "accepted")
        review_n = sum(1 for a in appendix if a.get("status") == "needs_review")
        sec_titles = [s.get("title", "") for s in sections if s.get("title")]
        if appendix:
            sec_titles.append("Evidence Appendix")

        contents_text = "<br/>".join(
            f"{idx}. {_p(t)}" for idx, t in enumerate(sec_titles, start=1)
        )
        snapshot_lines = [
            f"<b>Appendix Items:</b> {len(appendix)} ({confirmed_n} confirmed, {review_n} needs review)",
            f"<b>Charts Included:</b> {len(charts)}",
            "<b>Citation Rule:</b> Every numbered claim maps directly to a listed source in the appendix.",
        ]
        overview_rows = [
            [Paragraph("Report Contents", box_head), Paragraph("Verification Snapshot", box_head)],
            [Paragraph(contents_text, meta_val), Paragraph("<br/><br/>".join(snapshot_lines), meta_val)],
        ]
        overview_table = Table(overview_rows, colWidths=[8.2 * cm, 8.2 * cm])
        overview_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BLUE),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("BOX", (0, 0), (-1, -1), 0.7, BLUE),
            ("LINEBEFORE", (1, 0), (1, -1), 0.4, colors.lightgrey),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(overview_table)

        if notes:
            story.append(Spacer(1, 0.7 * cm))
            banner = Table([[[Paragraph("<b>Report Notices & Limitations</b>", small)] +
                             [Paragraph("- " + _p(w), small) for w in notes]]], colWidths=[16.4 * cm])
            banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF2CC")),
                                        ("BOX", (0, 0), (-1, -1), 0.6, AMBER),
                                        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6),
                                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
            story.append(banner)

        story.append(PageBreak())

        # ---- Main Content ----
        placed, figure_no = set(), [0]

        def chart_block(c):
            figure_no[0] += 1
            lines = [x for x in str(c.get("description", "")).split("\n") if x.strip()]
            note = next((x for x in lines if x.startswith(("Source", "Sources"))), "")
            sentence = " ".join(x for x in lines if x != note)
            parts = [Paragraph("Figure %d: %s" % (figure_no[0], _p(c.get("title", ""))), fig_title)]
            if sentence:
                parts.append(Paragraph(_p(sentence), insight))
            parts.append(_chart_image(c["png_path"]))
            if note:
                parts.append(Paragraph(_p(note), source))
            else:
                parts.append(Spacer(1, 10))
            return [KeepTogether(parts)]

        for sec in sections:
            needs = bool(sec.get("needs_review"))
            name = _p(sec.get("title", ""))
            tag = ' <font color="#9C5700" size="9">- needs human review</font>' if needs else ""
            story.append(Paragraph(name + tag, heading))
            keyterms = sec.get("title") == "Glossary"
            for para in str(sec.get("content", "")).split("\n"):
                para = para.strip()
                if not para:
                    continue
                if para.startswith(("\u2022", "- ")):
                    text = para.lstrip("\u2022- ").strip()
                    if keyterms and ": " in text:
                        term, meaning = text.split(": ", 1)
                        shown = "<b>%s</b>: %s" % (_p(term), _p(meaning))
                    elif keyterms and " \u2013 " in text:
                        term, meaning = text.split(" \u2013 ", 1)
                        shown = "<b>%s</b> - %s" % (_p(term), _p(meaning))
                    else:
                        shown = _p(text)
                    story.append(Paragraph(shown, review_bullet if needs else bullet, bulletText="\u2022"))
                elif para.endswith(":") and len(para) < 35:
                    story.append(Paragraph(_p(para), sub))
                else:
                    story.append(Paragraph(_p(para), review if needs else body))
            for i, c in enumerate(charts):
                if c.get("section") == sec.get("title") and i not in placed:
                    story.extend(chart_block(c))
                    placed.add(i)

        rest = [c for i, c in enumerate(charts) if i not in placed]
        if rest:
            story.append(Paragraph("Charts", heading))
            for c in rest:
                story.extend(chart_block(c))

        if appendix:
            story.append(CondPageBreak(4 * cm))
            story.append(Paragraph("Evidence Appendix", heading))
            story.append(Paragraph(
                "Each row is a statement cited or listed in this report. The Status column shows whether it was confirmed or still needs review. Click the site name to open the source page.",
                figure,
            ))
            head = [Paragraph("<b>%s</b>" % h, small) for h in ("ID", "Statement", "Source", "Date", "Conf.", "Status")]
            rows = [head]
            for a in appendix:
                rows.append([
                    Paragraph(_p(a.get("id", "")), small),
                    Paragraph(_p(a.get("claim", "")), small),
                    Paragraph(_link(a.get("source_url", ""), a.get("source", "")), small),
                    Paragraph(_p(a.get("date", "")), small),
                    Paragraph("%.2f" % float(a.get("confidence") or 0), small),
                    Paragraph({"accepted": "Confirmed", "needs_review": "Needs review"}.get(a.get("status", ""), _p(a.get("status", ""))), small),
                ])
            # Total width = 16.4 cm (~464.9 pt < 469.89 pt frame width), and NOSPLIT per row
            # so individual rows never break mid-line while the table splits across pages cleanly.
            table = Table(rows, colWidths=[1.0 * cm, 6.0 * cm, 3.8 * cm, 1.8 * cm, 1.5 * cm, 2.3 * cm], repeatRows=1)
            style_cmds = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBF7")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
            for r_idx in range(len(rows)):
                style_cmds.append(("NOSPLIT", (0, r_idx), (-1, r_idx)))
            table.setStyle(TableStyle(style_cmds))
            story.append(table)

        doc = SimpleDocTemplate(
            path,
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
            title=_text(question or "Market Research Brief"),
        )
        doc.build(story, onFirstPage=_footer_cover, onLaterPages=_footer)
        return path
    except Exception as e:
        print(f"[pdf] failed: {type(e).__name__}: {e}")
        return None