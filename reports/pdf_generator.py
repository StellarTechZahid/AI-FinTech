from io import BytesIO
from xml.sax.saxutils import escape
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
)


NAVY = colors.HexColor("#17324D")
TEAL = colors.HexColor("#16817A")
GREY = colors.HexColor("#64748B")
PALE = colors.HexColor("#EDF3F7")


def _format_text(text):
    """Convert basic Markdown inline formatting into PDF-safe ReportLab markup."""
    text = escape(str(text))
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    return text.replace("\n", "<br/>")


def _split_table_row(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_table_separator(line):
    cells = _split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def _append_markdown_table(story, lines, styles, available_width):
    rows = []
    for line in lines:
        if _is_table_separator(line):
            continue
        cells = _split_table_row(line)
        rows.append([
            Paragraph(_format_text(cell), styles["TableHeader" if not rows else "TableCell"])
            for cell in cells
        ])
    if not rows:
        return
    column_count = max(len(row) for row in rows)
    for row in rows:
        row.extend([Paragraph("", styles["TableCell"])] * (column_count - len(row)))
    table = Table(
        rows,
        colWidths=[available_width / column_count] * column_count,
        repeatRows=1,
        hAlign="LEFT",
        splitByRow=1,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALE),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(Spacer(1, 5))
    story.append(table)
    story.append(Spacer(1, 8))


def _add_report_text(story, report, styles, available_width):
    """Render headings, bullets, paragraphs and Markdown tables in the PDF."""
    lines = str(report or "").splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            story.append(Spacer(1, 4))
            index += 1
        elif line.startswith("|"):
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            _append_markdown_table(story, table_lines, styles, available_width)
        elif line.startswith("# "):
            story.append(Paragraph(_format_text(line[2:]), styles["ReportTitle"]))
            index += 1
        elif line.startswith("## "):
            story.append(Paragraph(_format_text(line[3:]), styles["Section"]))
            index += 1
        elif line.startswith("### "):
            story.append(Paragraph(_format_text(line[4:]), styles["Subsection"]))
            index += 1
        elif line.startswith(("- ", "* ")):
            story.append(Paragraph("• " + _format_text(line[2:]), styles["BodyTextCustom"]))
            index += 1
        else:
            story.append(Paragraph(_format_text(line), styles["BodyTextCustom"]))
            index += 1


def build_pdf_report(results, settings):
    """Create a readable multi-page PDF with rendered report tables."""
    buffer = BytesIO()
    ticker = results.get("ticker", "Stock")
    left_margin = right_margin = 18 * mm
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=right_margin,
        leftMargin=left_margin,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=f"FinSight Stock Report - {ticker}",
        author="FinSight",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="Brand", parent=styles["Title"], fontSize=25, leading=30,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="Subtitle", parent=styles["Normal"], fontSize=9, leading=13,
        textColor=GREY, alignment=TA_CENTER, spaceAfter=18,
    ))
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Heading1"], fontSize=16, leading=20,
        textColor=NAVY, spaceBefore=8, spaceAfter=9,
    ))
    styles.add(ParagraphStyle(
        name="Section", parent=styles["Heading2"], fontSize=12, leading=15,
        textColor=TEAL, spaceBefore=13, spaceAfter=6, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="Subsection", parent=styles["Heading3"], fontSize=10, leading=13,
        textColor=NAVY, spaceBefore=8, spaceAfter=4, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="BodyTextCustom", parent=styles["BodyText"], fontSize=9.2, leading=13.2,
        textColor=colors.HexColor("#263746"), spaceAfter=6, splitLongWords=True,
    ))
    styles.add(ParagraphStyle(
        name="TableHeader", parent=styles["BodyText"], fontSize=7.6, leading=9.2,
        textColor=NAVY, fontName="Helvetica-Bold", splitLongWords=True,
    ))
    styles.add(ParagraphStyle(
        name="TableCell", parent=styles["BodyText"], fontSize=7.2, leading=9,
        textColor=colors.HexColor("#263746"), splitLongWords=True,
    ))

    story = [
        Paragraph("FinSight", styles["Brand"]),
        Paragraph("EQUITY RESEARCH REPORT", styles["Subtitle"]),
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

    _add_report_text(
        story,
        results.get("final_report", ""),
        styles,
        A4[0] - left_margin - right_margin,
    )

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "FinSight is an educational project, not personal financial advice. "
        "Market data can be delayed or incomplete. Verify important information "
        "against official company and exchange disclosures. Investing involves risk.",
        styles["BodyTextCustom"],
    ))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#DCE4EA"))
        canvas.line(left_margin, 14 * mm, A4[0] - right_margin, 14 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREY)
        canvas.drawString(left_margin, 9 * mm, "FinSight | Educational equity research")
        canvas.drawRightString(A4[0] - right_margin, 9 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
