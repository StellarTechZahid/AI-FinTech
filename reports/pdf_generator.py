from io import BytesIO
from xml.sax.saxutils import escape
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer


NAVY = colors.HexColor("#17324D")
TEAL = colors.HexColor("#16817A")
GREY = colors.HexColor("#64748B")


def _format_text(text):
    """Convert a small amount of Markdown formatting into PDF-safe text."""
    text = escape(str(text))
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    return text


def _add_report_text(story, report, styles):
    """Turn report headings and bullet points into readable PDF paragraphs."""
    for raw_line in str(report or "").splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 4))
        elif line.startswith("# "):
            story.append(Paragraph(_format_text(line[2:]), styles["ReportTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(_format_text(line[3:]), styles["Section"]))
        elif line.startswith("### "):
            story.append(Paragraph(_format_text(line[4:]), styles["Subsection"]))
        elif line.startswith(("- ", "* ")):
            story.append(Paragraph("• " + _format_text(line[2:]), styles["BodyTextCustom"]))
        elif line.startswith("|"):
            continue
        else:
            story.append(Paragraph(_format_text(line), styles["BodyTextCustom"]))


def build_pdf_report(results, settings):
    """Create a simple, readable PDF version of the final report."""
    buffer = BytesIO()
    ticker = results.get("ticker", "Stock")
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=f"FinSight Stock Report - {ticker}",
        author="FinSight",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="Brand",
        parent=styles["Title"],
        fontSize=25,
        leading=30,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="Subtitle",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=GREY,
        alignment=TA_CENTER,
        spaceAfter=18,
    ))
    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=20,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=9,
    ))
    styles.add(ParagraphStyle(
        name="Section",
        parent=styles["Heading2"],
        fontSize=12,
        leading=15,
        textColor=TEAL,
        spaceBefore=13,
        spaceAfter=6,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="Subsection",
        parent=styles["Heading3"],
        fontSize=10,
        leading=13,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="BodyTextCustom",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#263746"),
        spaceAfter=6,
        splitLongWords=True,
    ))

    story = [
        Paragraph("FinSight", styles["Brand"]),
        Paragraph("A SIMPLE GUIDE TO STOCK RESEARCH", styles["Subtitle"]),
    ]

    data = results.get("financial_data", {})
    company = data.get("company_name") or "Company name not verified"
    details = (
        f"<b>{escape(str(company))}</b><br/>"
        f"Ticker: {escape(str(ticker))} &nbsp; | &nbsp; "
        f"Exchange: {escape(str(data.get('exchange') or 'Not available'))}<br/>"
        f"Currency: {escape(str(data.get('currency') or 'Not available'))} &nbsp; | &nbsp; "
        f"Price data date: {escape(str(data.get('data_as_of') or 'Not available'))}"
    )
    story.append(Paragraph(details, styles["BodyTextCustom"]))

    if not data.get("company_name") or not data.get("exchange"):
        story.append(Paragraph(
            "<b>Important:</b> Company identity or exchange information is incomplete. "
            "Verify the exact listing before relying on this report.",
            styles["BodyTextCustom"],
        ))

    _add_report_text(story, results.get("final_report", ""), styles)

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "FinSight is an educational project, not personal financial advice. "
        "Market data can be delayed or incomplete. Check official company and exchange "
        "information before making financial decisions. Investing involves risk.",
        styles["BodyTextCustom"],
    ))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#DCE4EA"))
        canvas.line(20 * mm, 14 * mm, 190 * mm, 14 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREY)
        canvas.drawString(20 * mm, 9 * mm, "FinSight | Educational stock research")
        canvas.drawRightString(190 * mm, 9 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
