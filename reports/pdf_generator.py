from io import BytesIO
from xml.sax.saxutils import escape
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    KeepTogether,
)


NAVY = colors.HexColor("#17365D")
BLUE = colors.HexColor("#245B78")
PALE = colors.HexColor("#EEF3F8")
GRID = colors.HexColor("#D7E0EA")
MUTED = colors.HexColor("#526174")


def _inline_markdown(value):
    safe = escape(str(value))
    safe = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", safe)
    safe = re.sub(r"\*(.+?)\*", r"<i>\1</i>", safe)
    return safe


def _markdown_table(lines, styles):
    rows = []
    for line in lines:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
            continue
        rows.append([Paragraph(_inline_markdown(cell), styles["TableCell"]) for cell in cells])
    if not rows:
        return None
    columns = max(len(row) for row in rows)
    rows = [row + [""] * (columns - len(row)) for row in rows]
    table = Table(rows, colWidths=[174 * mm / columns] * columns, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), .35, GRID),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def _add_markdown_text(story, text, styles):
    lines = str(text or "").splitlines()
    index = 0
    while index < len(lines):
        raw = lines[index]
        line = raw.strip()
        if not line:
            story.append(Spacer(1, 3))
            index += 1
            continue
        if line.startswith("|"):
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            table = _markdown_table(table_lines, styles)
            if table:
                story.extend([Spacer(1, 4), table, Spacer(1, 7)])
            continue
        if line.startswith("### "):
            story.append(Paragraph(_inline_markdown(line[4:]), styles["SubSection"]))
        elif line.startswith("## "):
            story.append(Paragraph(_inline_markdown(line[3:]), styles["Section"]))
        elif line.startswith("# "):
            story.append(Paragraph(_inline_markdown(line[2:]), styles["ReportHeading"]))
        elif re.match(r"^[-*]\s+", line):
            story.append(Paragraph("• " + _inline_markdown(re.sub(r"^[-*]\s+", "", line)), styles["BodyReport"]))
        elif re.match(r"^\d+[.)]\s+", line):
            story.append(Paragraph(_inline_markdown(line), styles["BodyReport"]))
        else:
            story.append(Paragraph(_inline_markdown(line), styles["BodyReport"]))
        index += 1


def _page_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(GRID)
    canvas.line(18 * mm, 14 * mm, 192 * mm, 14 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 9 * mm, "AI FinTech · Educational investment research")
    canvas.drawRightString(192 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(results, settings):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=17 * mm, bottomMargin=20 * mm,
        title=f"{results.get('ticker', 'Stock')} Investment Research",
        author="AI FinTech Multi-Agent Investment Intelligence System",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER,
        fontSize=23, leading=28, textColor=NAVY, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="SubTitle", parent=styles["Normal"], alignment=TA_CENTER,
        fontSize=9, textColor=MUTED, spaceAfter=15,
    ))
    styles.add(ParagraphStyle(
        name="ReportHeading", parent=styles["Heading1"], fontSize=16,
        leading=20, textColor=NAVY, spaceBefore=8, spaceAfter=7,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="Section", parent=styles["Heading2"], fontSize=12,
        leading=15, textColor=NAVY, spaceBefore=12, spaceAfter=6,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="SubSection", parent=styles["Heading3"], fontSize=10,
        leading=13, textColor=BLUE, spaceBefore=8, spaceAfter=4,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="BodyReport", parent=styles["BodyText"], fontSize=9,
        leading=13, spaceAfter=5, textColor=colors.HexColor("#263445"),
        splitLongWords=True,
    ))
    styles.add(ParagraphStyle(
        name="TableCell", parent=styles["BodyText"], fontSize=7.5,
        leading=10, textColor=colors.HexColor("#263445"),
    ))

    data = results.get("financial_data", {})
    ticker = results.get("ticker", "N/A")
    company = data.get("company_name") or "Company identity not verified"
    story = [
        Paragraph("AI FinTech", styles["ReportTitle"]),
        Paragraph("MULTI-AGENT INVESTMENT RESEARCH", styles["SubTitle"]),
        Paragraph(_inline_markdown(company), styles["ReportHeading"]),
        Paragraph(
            f"<b>Ticker:</b> {_inline_markdown(ticker)} &nbsp;&nbsp; "
            f"<b>Exchange:</b> {_inline_markdown(data.get('exchange') or 'Not verified')} &nbsp;&nbsp; "
            f"<b>Currency:</b> {_inline_markdown(data.get('currency') or 'Not available')}",
            styles["BodyReport"],
        ),
        Paragraph(
            f"<b>Price data date:</b> {_inline_markdown(data.get('data_as_of', 'Not available'))} "
            f"&nbsp;&nbsp; <b>Generated:</b> {_inline_markdown(results.get('report_generated_at', 'N/A'))}",
            styles["BodyReport"],
        ),
        Paragraph(
            "<b>Data source:</b> Yahoo Finance. Company identity and exchange details are shown "
            "only when returned by the source; ticker suffixes are not treated as proof of an exchange.",
            styles["BodyReport"],
        ),
        Spacer(1, 8),
    ]

    snapshot = [["Company data", "Available value"]]
    labels = [
        ("current_price", "Latest historical close"),
        ("live_market_price", "Latest quote returned by Yahoo"),
        ("previous_close", "Previous close"),
        ("income_statement_period", "Income statement period"),
        ("balance_sheet_period", "Balance sheet period"),
        ("cash_flow_period", "Cash flow statement period"),
        ("market_cap", "Market capitalization"), ("trailing_pe", "Trailing P/E"),
        ("forward_pe", "Forward P/E"), ("trailing_eps", "Trailing EPS"),
        ("basic_eps", "Latest reported basic EPS"), ("total_revenue", "Latest reported revenue"),
        ("gross_profit", "Latest reported gross profit"), ("operating_income", "Latest reported operating income"),
        ("net_income", "Latest reported net income"), ("total_assets", "Latest reported total assets"),
        ("total_debt", "Latest reported total debt"), ("stockholders_equity", "Latest reported equity"),
        ("operating_cashflow", "Latest reported operating cash flow"),
        ("dividend_yield", "Dividend yield"), ("profit_margins", "Profit margin"),
        ("sector", "Sector"), ("industry", "Industry"),
    ]
    for key, label in labels:
        value = data.get(key)
        if value is not None:
            if isinstance(value, (int, float)):
                value = f"{value:,.2f}"
            snapshot.append([label, str(value)])
    if len(snapshot) > 1:
        story.append(Paragraph("Verified data snapshot", styles["Section"]))
        table = Table(snapshot, colWidths=[75 * mm, 99 * mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), .35, GRID),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.extend([table, Spacer(1, 8)])

    metrics = results.get("market_metrics", {})
    if metrics:
        story.append(Paragraph("Price indicators calculated from history", styles["Section"]))
        metric_rows = [["Indicator", "Measured value"]] + [
            [str(key).replace("_", " ").title(), str(value)]
            for key, value in metrics.items() if value is not None
        ]
        table = Table(metric_rows, colWidths=[85 * mm, 89 * mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), .35, GRID),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.extend([table, Spacer(1, 8)])

    story.append(Paragraph("Research report", styles["Section"]))
    _add_markdown_text(story, results.get("final_report", ""), styles)

    story.extend([
        Spacer(1, 10),
        Paragraph("Important notice", styles["Section"]),
        Paragraph(
            "This is an educational research tool, not personalized financial advice. "
            "Market data may be delayed, incomplete or incorrect. Verify important information "
            "against official exchange disclosures and company filings. You can lose some or all "
            "of the money invested. Past performance does not guarantee future results.",
            styles["BodyReport"],
        ),
    ])
    doc.build(story, onFirstPage=_page_footer, onLaterPages=_page_footer)
    return buffer.getvalue()
