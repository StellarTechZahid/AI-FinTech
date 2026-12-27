from io import BytesIO
from xml.sax.saxutils import escape
import re
import unicodedata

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
INK = colors.HexColor("#263746")
GRID = colors.HexColor("#CBD5E1")


def _pdf_safe_text(value):
    """Normalize punctuation unsupported by ReportLab's built-in Helvetica fonts."""
    text = unicodedata.normalize("NFKC", str(value))
    text = text.replace("■", "-").replace("□", "-").replace("�", "?")
    replacements = {
        "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-",
        "\u2014": "-", "\u2212": "-", "\u00a0": " ",
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2022": "-", "\u00d7": "x", "\u2264": "<=", "\u2265": ">=",
        "\u2192": "->", "\u2026": "...", "\u25cf": "-",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    return text


def _format_text(value):
    """Escape source text, then apply a safe subset of Markdown inline formatting."""
    text = _pdf_safe_text(value)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", text)
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"`([^`]+)`", r"<font name='Courier'>\1</font>", text)
    return text


def _split_table_row(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_table_separator(line):
    cells = _split_table_row(line)
    return bool(cells) and all(
        re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells
    )


def _column_widths(column_count, available_width):
    """Give the descriptor column more room while preserving a readable numeric grid."""
    if column_count <= 1:
        weights = [1]
    elif column_count == 2:
        weights = [0.34, 0.66]
    elif column_count == 3:
        weights = [0.24, 0.38, 0.38]
    elif column_count == 4:
        weights = [0.20, 0.27, 0.27, 0.26]
    else:
        first = 0.16
        remaining = (1 - first) / (column_count - 1)
        weights = [first] + [remaining] * (column_count - 1)
    return [available_width * weight for weight in weights]


def _append_markdown_table(story, lines, styles, available_width):
    rows = []
    for line in lines:
        if _is_table_separator(line):
            continue
        cells = _split_table_row(line)
        if not cells:
            continue
        style_name = "TableHeader" if not rows else "TableCell"
        rows.append([Paragraph(_format_text(cell), styles[style_name]) for cell in cells])
    if not rows:
        return

    column_count = max(len(row) for row in rows)
    for row in rows:
        row.extend([Paragraph("", styles["TableCell"])] * (column_count - len(row)))

    table = Table(
        rows,
        colWidths=_column_widths(column_count, available_width),
        repeatRows=1,
        hAlign="LEFT",
        splitByRow=1,
        spaceBefore=3,
        spaceAfter=8,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALE),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
        ("GRID", (0, 0), (-1, -1), 0.35, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(Spacer(1, 3))
    story.append(table)
    story.append(Spacer(1, 8))


def _add_report_text(story, report, styles, available_width):
    """Render Markdown headings, lists, paragraphs and tables as native PDF elements."""
    lines = str(report or "").splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line or line in ("---", "***", "___"):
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
        elif re.match(r"^\d+[.)]\s+", line):
            item = re.sub(r"^\d+[.)]\s+", "", line)
            story.append(Paragraph("&#8226; " + _format_text(item), styles["ListText"]))
            index += 1
        elif line.startswith(("- ", "* ")):
            story.append(Paragraph("&#8226; " + _format_text(line[2:]), styles["ListText"]))
            index += 1
        else:
            story.append(Paragraph(_format_text(line), styles["BodyTextCustom"]))
            index += 1


def _build_pdf_report(results, settings):
    """Build a professional, paginated equity-research PDF with readable tables."""
    buffer = BytesIO()
    ticker = results.get("ticker", "Stock")
    left_margin = right_margin = 18 * mm
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=right_margin,
        leftMargin=left_margin,
        topMargin=19 * mm,
        bottomMargin=21 * mm,
        title=f"FinSight Equity Research Report - {ticker}",
        author="FinSight",
        subject="Educational equity research and financial analysis",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="Brand", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=25, leading=29, textColor=NAVY, alignment=TA_CENTER, spaceAfter=3,
    ))
    styles.add(ParagraphStyle(
        name="Subtitle", parent=styles["Normal"], fontSize=8.5, leading=12,
        textColor=GREY, alignment=TA_CENTER, spaceAfter=14,
    ))
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Heading1"], fontSize=17, leading=21,
        textColor=NAVY, spaceBefore=8, spaceAfter=10, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="Section", parent=styles["Heading2"], fontSize=12.5, leading=16,
        textColor=TEAL, spaceBefore=14, spaceAfter=6, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="Subsection", parent=styles["Heading3"], fontSize=10.2, leading=13,
        textColor=NAVY, spaceBefore=9, spaceAfter=4, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="BodyTextCustom", parent=styles["BodyText"], fontSize=9.1, leading=13.2,
        textColor=INK, spaceAfter=6, splitLongWords=True, allowWidows=0, allowOrphans=0,
    ))
    styles.add(ParagraphStyle(
        name="ListText", parent=styles["BodyTextCustom"], leftIndent=12,
        firstLineIndent=-8, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="TableHeader", parent=styles["BodyText"], fontSize=7.6, leading=9.3,
        textColor=NAVY, fontName="Helvetica-Bold", splitLongWords=True,
    ))
    styles.add(ParagraphStyle(
        name="TableCell", parent=styles["BodyText"], fontSize=7.25, leading=9.1,
        textColor=INK, splitLongWords=True,
    ))

    data = results.get("financial_data", {})
    company = data.get("company_name") or "Company identity not verified"
    details = (
        f"<b>{escape(_pdf_safe_text(company))}</b><br/>"
        f"Ticker: {escape(_pdf_safe_text(ticker))} &nbsp; | &nbsp; "
        f"Exchange: {escape(_pdf_safe_text(data.get('exchange') or 'Not available'))}<br/>"
        f"Currency: {escape(_pdf_safe_text(data.get('currency') or 'Not available'))} &nbsp; | &nbsp; "
        f"Price data date: {escape(_pdf_safe_text(data.get('data_as_of') or 'Not available'))}<br/>"
        f"Analysis date: {escape(_pdf_safe_text(results.get('report_generated_at') or 'Not available'))}"
    )
    story = [
        Paragraph("FinSight", styles["Brand"]),
        Paragraph("EQUITY RESEARCH REPORT", styles["Subtitle"]),
        Paragraph(details, styles["BodyTextCustom"]),
        Spacer(1, 8),
    ]

    warnings = []
    if not data.get("company_name"):
        warnings.append("Company identity was not verified by the connected data source.")
    if not data.get("exchange"):
        warnings.append("Exchange information is unavailable; verify the exact listing.")
    if results.get("analysis_status") == "partial":
        warnings.append("One or more analysis components did not complete. Review the report limitations.")
    if results.get("report_missing_sections"):
        warnings.append(
            "Report sections were not fully generated: "
            + ", ".join(map(str, results["report_missing_sections"]))
        )
    for warning in warnings:
        story.append(Paragraph("<b>Research quality notice:</b> " + escape(_pdf_safe_text(warning)), styles["BodyTextCustom"]))

    _add_report_text(
        story,
        results.get("final_report", "The report was not returned."),
        styles,
        A4[0] - left_margin - right_margin,
    )

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(GRID)
        canvas.line(left_margin, 15 * mm, A4[0] - right_margin, 15 * mm)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GREY)
        canvas.drawString(left_margin, 10 * mm, "FinSight | Educational equity research")
        canvas.drawRightString(A4[0] - right_margin, 10 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


class PDFReportGenerator:
    """Object-oriented PDF report generation service.

    OOP: ENCAPSULATION keeps PDF document construction behind generate().
    The class can be instantiated and injected into other backend components
    if report-export configuration later becomes customizable.
    """

    # INSTANCE METHOD: delegates PDF creation using this generator object's interface.
    def generate(self, results, settings):
        return _build_pdf_report(results, settings)


def build_pdf_report(results, settings):
    """Backward-compatible function API backed by the PDF generator object."""
    return PDFReportGenerator().generate(results, settings)
