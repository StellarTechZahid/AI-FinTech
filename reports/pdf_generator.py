from io import BytesIO
from xml.sax.saxutils import escape
import re
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


def _safe_text(value):
    return escape(str(value)).replace("\n", "<br/>")


def _add_markdown_text(story, text, styles):
    """Convert basic Markdown headings and bullets to readable PDF elements."""
    for raw in str(text or "").splitlines():
        line = raw.strip()
        if not line:
            story.append(Spacer(1, 3))
        elif line.startswith("### "):
            story.append(Paragraph(_safe_text(line[4:]), styles["SubSection"]))
        elif line.startswith("## "):
            story.append(Paragraph(_safe_text(line[3:]), styles["Section"]))
        elif line.startswith("# "):
            story.append(Paragraph(_safe_text(line[2:]), styles["Section"]))
        elif re.match(r"^[-*]\s+", line):
            story.append(Paragraph("• " + _safe_text(re.sub(r"^[-*]\s+", "", line)), styles["BodyReport"]))
        elif re.match(r"^\d+[.)]\s+", line):
            story.append(Paragraph(_safe_text(line), styles["BodyReport"]))
        else:
            # Preserve simple bold markers without attempting full Markdown parsing.
            safe = _safe_text(line).replace("**", "")
            story.append(Paragraph(safe, styles["BodyReport"]))


def build_pdf_report(results, settings):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
        topMargin=17*mm, bottomMargin=17*mm,
        title=f"{results.get('ticker', 'Stock')} Detailed Investment Research Report",
        author="AI FinTech Multi-Agent Investment Intelligence System",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER, fontSize=21, leading=26, textColor=colors.HexColor("#17365D"), spaceAfter=7))
    styles.add(ParagraphStyle(name="SubTitle", parent=styles["Normal"], alignment=TA_CENTER, textColor=colors.HexColor("#526174"), spaceAfter=15))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], textColor=colors.HexColor("#17365D"), spaceBefore=12, spaceAfter=6, keepWithNext=True))
    styles.add(ParagraphStyle(name="SubSection", parent=styles["Heading3"], textColor=colors.HexColor("#245B78"), spaceBefore=8, spaceAfter=4, keepWithNext=True))
    styles.add(ParagraphStyle(name="BodyReport", parent=styles["BodyText"], fontSize=9, leading=13, spaceAfter=5, splitLongWords=True))

    data = results.get("financial_data", {})
    story = [
        Paragraph("AI FinTech", styles["ReportTitle"]),
        Paragraph("Detailed Multi-Agent Investment Research Report", styles["SubTitle"]),
        Paragraph(f"<b>Company:</b> {_safe_text(data.get('company_name') or results.get('ticker', 'N/A'))} &nbsp;&nbsp; <b>Symbol:</b> {_safe_text(results.get('ticker', 'N/A'))}", styles["BodyReport"]),
        Paragraph(f"<b>Generated:</b> {_safe_text(results.get('report_generated_at', 'N/A'))}", styles["BodyReport"]),
        Paragraph(f"<b>Holding period selected:</b> {_safe_text(settings.get('horizon', 'Not provided'))}", styles["BodyReport"]),
        Paragraph(f"<b>Risk comfort selected:</b> {_safe_text(settings.get('risk_profile', 'Not provided'))}", styles["BodyReport"]),
        Spacer(1, 8),
        Paragraph("How this report was prepared", styles["Section"]),
        Paragraph("Five specialist AI agents worked in sequence: Company Research, Fundamental Analysis, Market Analysis, Risk Assessment, and a separate Final Investment Report Agent. The figures below come from the available data source; the explanations are AI-generated and may contain errors.", styles["BodyReport"]),
    ]

    rows = [["Company / market information", "Available value"]]
    labels = [
        ("current_price", "Latest available share price"), ("currency", "Currency"),
        ("exchange", "Exchange"), ("sector", "Business sector"), ("industry", "Industry"),
        ("market_cap", "Company market value"), ("trailing_pe", "Price-to-earnings (P/E)"),
        ("forward_pe", "Forward P/E"), ("trailing_eps", "Earnings per share"),
        ("return_on_equity", "Return on equity"), ("debt_to_equity", "Debt-to-equity"),
        ("revenue_growth", "Revenue growth"), ("profit_margins", "Profit margin"),
        ("dividend_yield", "Dividend yield"), ("fifty_two_week_low", "52-week low"),
        ("fifty_two_week_high", "52-week high"), ("data_as_of", "Price data date"),
        ("price_observations", "Number of daily price observations"), ("data_source", "Data source"),
    ]
    for key, label in labels:
        if data.get(key) is not None:
            rows.append([label, str(data[key])])
    if len(rows) > 1:
        story.append(Paragraph("Available company information", styles["Section"]))
        table = Table(rows, colWidths=[70*mm, 100*mm], repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
            ("TEXTCOLOR", (0,0), (-1,0), colors.white),
            ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F3F6FA")]),
            ("FONTSIZE", (0,0), (-1,-1), 8), ("PADDING", (0,0), (-1,-1), 6),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
        ]))
        story.append(table)

    metrics = results.get("market_metrics", {})
    if metrics:
        story.append(Paragraph("Calculated share-price indicators", styles["Section"]))
        metric_rows = [["Indicator", "Measured value"]] + [[str(k).replace("_", " ").title(), str(v)] for k, v in metrics.items() if v is not None]
        table = Table(metric_rows, colWidths=[85*mm, 85*mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
            ("TEXTCOLOR", (0,0), (-1,0), colors.white),
            ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F3F6FA")]),
            ("FONTSIZE", (0,0), (-1,-1), 8), ("PADDING", (0,0), (-1,-1), 6),
        ]))
        story.append(table)

    sections = [
        ("1. Final detailed investment report", "final_report"),
        ("2. Company Research Agent findings", "research_summary"),
        ("3. Fundamental Analysis Agent findings", "fundamental_analysis"),
        ("4. Market Analysis Agent findings", "market_analysis"),
        ("5. Risk Assessment Agent findings", "risk_analysis"),
    ]
    for heading, key in sections:
        if results.get(key):
            story.append(Paragraph(heading, styles["Section"]))
            _add_markdown_text(story, results[key], styles)

    story.append(Paragraph("Important notes", styles["Section"]))
    story.append(Paragraph(
        "This is an educational research report, not personalized financial advice. It does not know your income, savings, debts, goals or ability to absorb losses. Yahoo Finance data may be delayed, incomplete or incorrect. Verify important figures against official company statements and exchange filings. You can lose some or all of the money invested. Past performance does not guarantee future results. The final research label is not an instruction to buy or sell.",
        styles["BodyReport"],
    ))
    doc.build(story)
    return buffer.getvalue()
