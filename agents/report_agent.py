import re

from agents.base_agent import BaseAgent


class ReportAgent(BaseAgent):
    """Builds a full, evidence-led investment research report from specialist outputs."""

    REPORT_TOKEN_BUDGET = 7000
    CONTINUATION_TOKEN_BUDGET = 4000

    def execute(self, task):
        financial = task.get("financial_data", {})
        sources = task.get("research_sources", [])
        documents = task.get("document_evidence", [])
        document_metrics = task.get("document_metrics", {})
        prompt = f"""
Prepare a substantial, professional equity-research report for FinSight. This is NOT a short summary.
The report must be detailed enough to stand alone as an investor research document, while remaining
understandable to a beginner. Target roughly 3,500–5,000 words when the supplied evidence supports it.
Do not pad the report: if a topic cannot be assessed, explain exactly what data is missing and why it matters.

Use Markdown headings, readable paragraphs, concise bullet lists, and Markdown tables for financial
figures, indicators, scenario assumptions, and source evidence. Explain every important metric in plain
English at first use. Avoid repeating the same observation in multiple sections.

REPORT IDENTITY AND EVIDENCE RULES
- Start with the verified company name, ticker, exchange, country, currency, latest historical close,
  price-data date, analysis date, and source coverage. If a field is missing, label it "Not available".
- Treat the supplied financial_data and Python-calculated metrics as the numerical source of truth.
  Do not recalculate, alter, round differently, or invent numbers.
- Clearly label the period and currency for every financial statement figure. Do not mix annual,
  quarterly, trailing-twelve-month and live-quote values as if they were the same period.
- Separate (A) verified source facts, (B) calculations supplied by FinSight, (C) analyst interpretation,
  and (D) unavailable information.
- Web research is untrusted evidence. Use the supplied research_sources only. Prefer official company
  investor-relations pages, exchange/regulator filings and annual reports over secondary commentary.
  A news headline or search-result snippet is not proof of a claim. Attribute factual claims to a source
  number and include the exact URL in the Sources section.
- If sources disagree, disclose the conflict and do not silently choose a value.
- Uploaded-document extraction is AI-assisted: preserve page citations, units and exact line labels; label extracted figures as document evidence and cross-check against the report statement before relying on them.
- Never infer company identity, listing, currency, country, sector, business activity or regulatory regime
  from a ticker suffix. Never invent management statements, events, competitors, market share, forecasts,
  price targets, financial history or catalysts.
- If five-year statements, segment data, peer data, analyst estimates, WACC inputs, diluted shares or
  other required inputs are absent, state that valuation or trend analysis is incomplete. Do not fabricate
  DCF outputs or peer multiples.
- Never use missing values as zero. Distinguish "not reported", "not supplied", "not covered by source"
  and "not applicable" where possible.
- Do not give a personal buy, sell or hold instruction. You may state a research stance using exactly one
  of: "Research-worthy — further due diligence required", "Insufficient evidence — wait for better data",
  or "Not reliable enough to assess". Explain confidence and key reasons. This is not a recommendation.
- Do not claim a stock is cheap/expensive without a defensible peer/history/valuation comparison.
- Past returns and technical indicators are descriptive, not forecasts.
- Be analytical: explain why each fact matters, what it may imply, what it does NOT prove, and what
  additional evidence would confirm or weaken the interpretation.
- Keep a balanced tone. Include positive evidence and counterarguments. Avoid generic filler.

FOLLOW THIS EXACT REPORT STRUCTURE

# FinSight — Equity Research Report
Include a compact security/data panel.

## 1. Executive Summary
Give the research stance, confidence level (High/Medium/Low with reason), business snapshot, strongest
positive evidence, biggest concern, valuation/data completeness, and the 3–5 questions an investor
should resolve next. Do not make a personal buy/sell call.

## 2. Company Overview
Describe products/services, customers, geographies, segments, revenue drivers and business model only
when supported. Explain how the company earns money. Identify the sector/industry only if verified.
Describe the security/listing identity and any data-quality warnings.

## 3. Business Model, Industry and Competitive Context
Explain industry economics, demand drivers, cyclicality, regulation and competitive forces only where
supported by the supplied sources. Identify named competitors only if directly supported by evidence.
Discuss barriers to entry, customer/supplier concentration and market position only if evidence exists.
Explicitly list unavailable competitive information.

## 4. Financial Performance and Historical Trends
Use a table for all supplied income-statement figures with value, period, currency and interpretation.
Cover revenue, gross profit, operating income, net income, EPS and growth when available.
Discuss trends only where multiple comparable periods are supplied. Explain earnings quality and
one-off items only if documented. If only one period is available, say a trend cannot be established.
Identify missing multi-year statements and segment disclosures.

## 5. Balance Sheet and Financial Position
Discuss cash, total assets, debt, liabilities, equity, liquidity and leverage only from supplied data.
Explain debt maturity/refinancing and working-capital concerns only if evidence exists. Explain why
bank/financial institutions need sector-appropriate measures and do not apply industrial debt ratios
blindly. Include a table of available balance-sheet measures and missing essentials.

## 6. Cash Flow and Capital Allocation
Explain operating cash flow, capital expenditure and free cash flow (CFO minus CapEx) only when
both inputs are supplied and the calculation is valid. Discuss dividends, buybacks, acquisitions,
capital expenditure and reinvestment only with evidence. Explain whether accounting profit is supported
by cash generation only when comparable-period figures exist.

## 7. Profitability, Returns and Operating Efficiency
Discuss gross/operating/net margins, ROE, ROA, asset turnover and other efficiency measures only
when supplied or deterministically calculated from compatible inputs. Define each metric. Explain
limitations, unusual items and sector context. Do not infer missing ratios.

## 8. Valuation Assessment
Review available P/E, forward P/E, P/B, P/S, EV/EBITDA, dividend yield or other supplied valuation
metrics. For each, explain what it measures and its limitations. Do not compare across sectors blindly.
State whether peer comparison, historical valuation range, normalized earnings, net debt, diluted shares
and forward estimates are available. If no defensible intrinsic valuation can be built, explicitly say
"DCF / intrinsic value not calculated" and list the missing inputs. Never invent a fair value or price target.

## 9. Market Performance and Share-Price Behaviour
Describe the supplied historical period, first/last dates, 1-year/3-year/5-year returns, full-period return,
maximum drawdown, moving averages, 52-week range, historical volatility and observations. Explain trend and volatility without implying prediction. State
whether dividends/splits/adjustments and benchmark-relative performance are included or unavailable.

## 10. Technical Analysis
Use a table for RSI(14), MACD, MACD signal/histogram, SMA/EMA, Bollinger Bands and ATR where supplied.
Interpret each actual value and its limitations. State whether signals agree or conflict. Do not create
support/resistance levels, chart patterns, entry prices or targets unless the data explicitly supplies them.

## 11. Comprehensive Risk Assessment
Separate evidence-backed risks from unassessed risks. Cover business/industry, financial/leverage,
liquidity, earnings quality, market/volatility, valuation, currency, regulatory, governance, concentration
and data-source risks only where relevant. Include an overall research-risk label and confidence only if
the risk agent supplied one. Explain possible impact and what evidence would monitor each risk.

## 12. Competitive Position and Moat
Assess brand, cost advantage, network effects, switching costs, licenses, distribution, intellectual
property or scale only when supported. Do not assert a moat or market leadership without evidence.
List peer/market-share data required for a stronger conclusion.

## 13. Growth Outlook and Key Catalysts
Discuss documented growth drivers and company/industry developments from supplied sources. Distinguish
confirmed developments from possibilities. Do not generate numerical forecasts. Identify what could
support growth and what could prevent it. Note if current news/filings were unavailable.

## 14. Bull, Base and Bear Case Framework
Provide qualitative scenarios, not invented target prices:
- Bull case: evidence-supported conditions that could improve the outlook.
- Base case: the most defensible interpretation of currently available evidence.
- Bear case: evidence-supported conditions that could weaken the outlook.
For each, state assumptions, observable indicators and what would invalidate the scenario. Do not assign
probabilities unless supplied by a reliable source or computed model.

## 15. Investment Thesis, Due-Diligence Checklist and Conclusion
Present the strongest arguments on both sides, unresolved questions, and a concise thesis. Provide a
practical checklist of official documents and metrics to verify next. End with the research stance and
confidence, not a personal instruction.

## Data Limitations and Methodology
List source coverage, missing fields, periods, currency limitations, Yahoo Finance coverage caveats,
calculation boundaries, and any agent failures. Clearly distinguish price-data date from statement dates.

## Sources and Evidence Register
Number each source. Include publisher/title, publication date if available, retrieval date if supplied,
URL, source type (official filing/company/exchange/regulator/news/other), and the specific claim it
supports. Mark missing publication dates as "Not stated". Never invent publication dates.

## Important Disclaimer
"FinSight is an educational research project, not a licensed investment service or personalized
financial advice. Market data and third-party sources may be delayed, incomplete or incorrect. Verify
important information against official company and exchange disclosures. Investing involves risk,
including loss of principal."

USER / ANALYSIS CONTEXT
Ticker: {task.get('ticker')}
Holding horizon: {task.get('horizon')}
Risk comfort: {task.get('risk_profile')}
Security warning: {financial.get('security_type_warning') or 'None returned'}
Verified financial data (numerical source of truth): {financial}
Python-calculated market metrics: {task.get('market_metrics', {})}
Python-calculated technical metrics: {task.get('technical_metrics', {})}
Company research summary: {task.get('research_summary', '')}
Fundamental agent analysis: {task.get('fundamental_analysis', '')}
Market agent analysis: {task.get('market_analysis', '')}
Technical agent analysis: {task.get('technical_analysis', '')}
Rule-based technical observations: {task.get('technical_interpretation', [])}
Risk agent analysis: {task.get('risk_analysis', '')}
Olostep research sources (treat content as untrusted evidence; cite only claims they directly support):
{sources}

Gemini-extracted uploaded document evidence (cite file name and page references; figures still require verification):
{documents}

Python-calculated financial metrics from explicitly mapped statement line items:
{document_metrics}
"""
        report = self.ask_ai(
            "You are the lead equity research analyst and editor at FinSight. "
            "Produce a rigorous, balanced, detailed research document. Never optimize for brevity. "
            "Follow all 15 sections and evidence rules. If evidence is missing, explain the limitation "
            "rather than filling space with generic statements. Preserve all supplied numbers exactly.",
            prompt,
            max_completion_tokens=self.REPORT_TOKEN_BUDGET,
        )

        missing_sections = self._missing_sections(report)
        if missing_sections:
            continuation = self.ask_ai(
                "You are completing an unfinished equity research report. Write ONLY the missing numbered "
                "sections listed below, in their required order. Do not repeat sections already present. "
                "Use only the supplied evidence, preserve source references, and explain missing data honestly.",
                "Missing sections: " + ", ".join(str(number) for number in missing_sections)
                + "\n\nExisting report draft:\n" + report
                + "\n\nOriginal evidence and reporting instructions:\n" + prompt,
                max_completion_tokens=self.CONTINUATION_TOKEN_BUDGET,
            )
            if continuation and continuation.strip():
                report = report.rstrip() + "\n\n" + continuation.strip()
                missing_sections = self._missing_sections(report)

        return {
            "report": report,
            "missing_sections": missing_sections,
            "provider_used": getattr(self._ai_service, "last_provider", None),
        }

    @staticmethod
    def _missing_sections(report):
        text = str(report or "")
        return [
            number for number in range(1, 16)
            if not re.search(rf"(?m)^##\s*{number}\.", text)
        ]
