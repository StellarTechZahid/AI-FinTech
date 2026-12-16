from io import BytesIO
from xml.sax.saxutils import escape
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether,
)

NAVY = colors.HexColor("#142B45")
TEAL = colors.HexColor("#167C80")
PALE = colors.HexColor("#F1F5F8")
GRID = colors.HexColor("#D9E2EA")
INK = colors.HexColor("#25364A")
MUTED = colors.HexColor("#62748A")
WHITE = colors.white


def _inline_markdown(value):
    value = escape(str(value))
    value = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", value)
    value = re.sub(r"\*(.+?)\*", r"<i>\1</i>", value)
    value = re.sub(r"`([^`]+)`", r"<font name='Courier'>\1</font>", value)
    return value


def _make_markdown_table(lines, styles, usable_width):
    raw_rows = []
    for line in lines:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells):
            continue
        raw_rows.append(cells)
    if not raw_rows:
        return None

    columns = max(len(row) for row in raw_rows)
    raw_rows = [row + [""] * (columns - len(row)) for row in raw_rows]
    # Give the first column a little more room for metric names; distribute the rest.
    if columns == 2:
        widths = [usable_width * .34, usable_width * .66]
    elif columns == 3:
        widths = [usable_width * .24, usable_width * .34, usable_width * .42]
    elif columns == 4:
        widths = [usable_width * .19, usable_width * .21, usable_width * .27, usable_width * .33]
    else:
        widths = [usable_width / columns] * columns

    rows = []
    for row_index, row in enumerate(raw_rows):
        style = styles["TableHeader"] if row_index == 0 else styles["TableCell"]
        rows.append([Paragraph(_inline_markdown(cell), style) for cell in row])

    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT", splitByRow=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("GRID", (0, 0), (-1, -1), .45, GRID),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PALE]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def _render_markdown(story, markdown, styles, usable_width):
    lines = str(markdown or "").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line or re.fullmatch(r"[-*_]{3,}", line):
            i += 1
            continue
        if line.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            table = _make_markdown_table(table_lines, styles, usable_width)
            if table:
                story.extend([Spacer(1, 4), table, Spacer(1, 9)])
            continue
        if line.startswith("### "):
            story.append(Paragraph(_inline_markdown(line[4:]), styles["SubHeading"]))
        elif line.startswith("## "):
            story.append(Paragraph(_inline_markdown(line[3:]), styles["Section"]))
        elif line.startswith("# "):
            # The PDF has its own cover title; keep report's first heading as a subtitle.
            story.append(Paragraph(_inline_markdown(line[2:]), styles["ReportHeading"]))
        elif line.startswith("> "):
            story.append(Paragraph(_inline_markdown(line[2:]), styles["Callout"]))
        elif re.match(r"^[-*]\s+", line):
            story.append(Paragraph("• " + _inline_markdown(re.sub(r"^[-*]\s+", "", line)), styles["BodyReport"]))
        elif re.match(r"^\d+[.)]\s+", line):
            story.append(Paragraph(_inline_markdown(line), styles["BodyReport"]))
        else:
            story.append(Paragraph(_inline_markdown(line), styles["BodyReport"]))
        i += 1


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(GRID)
    canvas.line(18 * mm, 14 * mm, 192 * mm, 14 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 9 * mm, "FinSight | Educational investment research")
    canvas.drawRightString(192 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(results, settings):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=17 * mm, bottomMargin=21 * mm,
        title=f"FinSight | {results.get('ticker', 'Stock')} Investment Research",
        author="FinSight",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="BrandTitle", parent=styles["Title"], alignment=TA_CENTER,
        fontSize=25, leading=30, textColor=NAVY, spaceAfter=3,
    ))
    styles.add(ParagraphStyle(
        name="BrandSubtitle", parent=styles["Normal"], alignment=TA_CENTER,
        fontSize=9, leading=13, textColor=MUTED, spaceAfter=13,
    ))
    styles.add(ParagraphStyle(
        name="ReportHeading", parent=styles["Heading1"], fontSize=16,
        leading=20, textColor=NAVY, spaceBefore=9, spaceAfter=7, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="Section", parent=styles["Heading2"], fontSize=12,
        leading=15, textColor=TEAL, spaceBefore=13, spaceAfter=6, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="SubHeading", parent=styles["Heading3"], fontSize=10,
        leading=13, textColor=NAVY, spaceBefore=8, spaceAfter=4, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="BodyReport", parent=styles["BodyText"], fontSize=9,
        leading=13.5, spaceAfter=6, textColor=INK, splitLongWords=True,
    ))
    styles.add(ParagraphStyle(
        name="TableCell", parent=styles["BodyText"], fontSize=7.4,
        leading=9.5, textColor=INK, splitLongWords=True,
    ))
    styles.add(ParagraphStyle(
        name="TableHeader", parent=styles["BodyText"], fontSize=7.5,
        leading=9.5, textColor=WHITE, fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="Callout", parent=styles["BodyText"], fontSize=9.5,
        leading=14, textColor=NAVY, backColor=PALE,
        borderColor=TEAL, borderWidth=1, borderPadding=8,
        spaceBefore=5, spaceAfter=9,
    ))

    data = results.get("financial_data", {})
    ticker = results.get("ticker", "N/A")
    company = data.get("company_name") or "Company identity not verified"
    meta = (
        f"<b>{escape(str(company))}</b><br/>"
        f"Ticker: {escape(str(ticker))} &nbsp; | &nbsp; "
        f"Exchange: {escape(str(data.get('exchange') or 'Not verified'))} &nbsp; | &nbsp; "
        f"Currency: {escape(str(data.get('currency') or 'Not available'))}<br/>"
        f"Price data date: {escape(str(data.get('data_as_of') or 'Not available'))} &nbsp; | &nbsp; "
        f"Generated: {escape(str(results.get('report_generated_at') or 'Not available'))}"
    )
    story = [
        Paragraph("FinSight", styles["BrandTitle"]),
        Paragraph("STOCK RESEARCH, EXPLAINED CLEARLY", styles["BrandSubtitle"]),
        Paragraph(meta, styles["BodyReport"]),
        Spacer(1, 8),
    ]
    if not data.get("company_name") or not data.get("exchange") or not data.get("currency"):
        story.append(Paragraph(
            "<b>Data verification warning:</b> Some company identity, exchange or currency details "
            "were not confirmed by the connected source. Verify the listing before relying on this report.",
            styles["Callout"],
        ))
    _render_markdown(story, results.get("final_report", ""), styles, 174 * mm)
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "<b>Important:</b> FinSight is an educational research prototype, not personalized financial advice. "
        "Market data may be delayed, incomplete or incorrect. Verify facts against official exchange disclosures "
        "and company filings. Investing involves risk, including possible loss of principal. Past performance "
        "does not guarantee future results.",
        styles["BodyReport"],
    ))
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
