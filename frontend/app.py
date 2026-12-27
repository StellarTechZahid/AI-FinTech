import html
import os
import sys
from pathlib import Path

import streamlit as st


# Make Streamlit Community Cloud secrets available to services that use os.getenv().
# Keep existing environment variables (including local .env values) unchanged.
for key in (
    "GROQ_API_KEY", "GEMINI_API_KEY", "OLOSTEP_API_KEY",
    "GROQ_MODEL", "GROQ_TIMEOUT_SECONDS", "GROQ_MAX_RETRIES",
    "GEMINI_MODEL", "GEMINI_DOCUMENT_MODEL", "AI_PROVIDER_ORDER",
    "AI_PROVIDER_RATE_LIMIT_COOLDOWN_SECONDS", "AI_PROVIDER_MODEL_ERROR_COOLDOWN_SECONDS",
):
    try:
        value = st.secrets.get(key)
        if value and not os.environ.get(key):
            os.environ[key] = str(value)
    except Exception:
        # Local development may not have a Streamlit secrets file.
        pass


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.orchestrator import Orchestrator
from reports.pdf_generator import build_pdf_report


st.set_page_config(
    page_title="FinSight | Investment Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
:root { --ink:#14263d; --muted:#62748a; --line:#dce5ee; --panel:#f5f8fb; }
.block-container { padding-top:1.25rem; padding-bottom:3rem; max-width:1380px; }
.hero {
  padding:1.65rem 1.8rem; border-radius:18px;
  background:linear-gradient(115deg,#10243e 0%,#174f67 100%);
  color:#fff; margin-bottom:1.25rem;
}
.hero h1 { color:#fff; margin:0; font-size:2.15rem; letter-spacing:-.5px; }
.hero p { color:#d9e8f1; margin:.45rem 0 0 0; font-size:1rem; }
.eyebrow { color:#b9d9e8; text-transform:uppercase; letter-spacing:1.5px;
  font-size:.72rem; font-weight:700; margin-bottom:.45rem; }
.section-note { color:var(--muted); font-size:.9rem; margin-top:-.4rem; }
.agent-card {
  border:1px solid var(--line); border-radius:13px; padding:13px 14px;
  height:100%; background:var(--panel);
}
.agent-title { font-weight:700; color:var(--ink); margin-bottom:5px; }
.agent-detail { color:var(--muted); font-size:.83rem; line-height:1.4; }
div[data-testid="stMetric"] {
  border:1px solid var(--line); border-radius:13px;
  padding:13px 15px; background:#fff;
}
div[data-testid="stMetricLabel"] { color:var(--muted); }
.stButton>button,.stDownloadButton>button { border-radius:10px; min-height:2.7rem; }
[data-testid="stSidebar"] { border-right:1px solid var(--line); }
div[data-testid="stTabs"] button { font-weight:600; }
.small-muted { color:var(--muted); font-size:.82rem; }
</style>
<div class="hero">
  <div class="eyebrow">Multi-agent investment research</div>
  <h1>📊 FinSight</h1>
  <p>Evidence-led company research with financial calculations, market analysis and specialist AI agents.</p>
</div>
""", unsafe_allow_html=True)


if "analysis_results" not in st.session_state:
    st.session_state.analysis_results = None
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "agent_status" not in st.session_state:
    st.session_state.agent_status = []


@st.cache_resource
def get_orchestrator():
    return Orchestrator()


with st.sidebar:
    st.markdown("### 🔎 Analyse a company")
    st.caption("Enter a ticker. If you know its Yahoo Finance suffix, include it (for example, FFC.KA).")
    ticker = st.text_input(
        "Ticker symbol",
        placeholder="e.g. AAPL, MSFT, FFC.KA, MEBL.KA",
        help="Ticker symbols can differ between exchanges. Include the exchange suffix when the symbol is ambiguous.",
    ).strip().upper()
    horizon = st.selectbox(
        "Investment horizon",
        ["Short term (up to 1 year)", "Medium term (1–3 years)", "Long term (3+ years)"],
        index=2,
    )
    risk_profile = st.selectbox(
        "Risk comfort",
        ["Low — I prefer stability", "Medium — I can accept some ups and downs", "High — I can accept large ups and downs"],
        index=1,
    )
    uploaded_documents = st.file_uploader(
        "Upload annual / quarterly reports (optional)",
        type=["pdf", "png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        help="Gemini will inspect up to 3 PDFs or statement images. Files are sent to the Gemini API for analysis.",
    )
    st.caption("Upload up to 3 company reports or scanned statement images for Gemini document analysis.")
    run = st.button(
        "🚀 Run stock analysis",
        type="primary",
        use_container_width=True,
        disabled=not bool(ticker),
    )
    st.divider()
    st.markdown("**Research pipeline**")
    st.caption("Company data → Olostep web research → Fundamentals → Market → Technicals → Risk → Detailed report")
    st.caption("Market data: Yahoo Finance · Text AI: Groq with Gemini fallback · Web evidence: Olostep")
    st.caption("Educational research only; not a personal trading recommendation.")


if run:
    st.session_state.chat_messages = []
    st.session_state.agent_status = []
    progress = st.progress(0, text="Preparing the research workflow...")
    status_container = st.container()

    def on_progress(event):
        step = event["step"]
        progress.progress(min(step / 6, 1.0), text=f"Research stage {step} of 6 · {event['title']}")
        st.session_state.agent_status.append(event)
        with status_container:
            st.markdown(
                f"<div class='agent-card'><div class='agent-title'>"
                f"{'✓' if event['status'] == 'complete' else '◌'} "
                f"{event['title']}</div>"
                f"<div class='agent-detail'>{html.escape(str(event['detail']))}</div></div>",
                unsafe_allow_html=True,
            )

    try:
        with st.spinner("Collecting financial data, web evidence and specialist analysis..."):
            result = get_orchestrator().analyze(
                ticker, horizon, risk_profile, on_progress,
                uploaded_documents=[
                    {"name": file.name, "mime_type": file.type, "content": file.getvalue()}
                    for file in (uploaded_documents or [])[:3]
                ],
            )
        st.session_state.analysis_results = result
        st.session_state.analysis_settings = {
            "ticker": ticker,
            "horizon": horizon,
            "risk_profile": risk_profile,
        }
        progress.progress(1.0, text="Research workflow complete")
        st.success("Research completed. Check listing identity, evidence sources and data dates before relying on conclusions.")
        if result.get("analysis_status") == "partial":
            st.warning("This report is partial because one or more components could not complete. Review the warnings and do not treat missing sections as positive findings.")
            for warning in result.get("agent_errors", []):
                st.caption("• " + warning)
        if result.get("web_research_status") in ("disabled", "unavailable"):
            st.info("Olostep web research was not available for this run. The report should disclose this limitation.")
        if result.get("document_analysis_status") in ("disabled", "unavailable", "partial"):
            st.warning("Some uploaded documents could not be analysed by Gemini. Check the report limitations before relying on extracted figures.")
    except Exception as exc:
        st.session_state.analysis_results = None
        st.error(f"Analysis could not be completed: {exc}")
        st.info(
            "Check the ticker format, Yahoo Finance coverage, internet connection and provider configuration. "
            "A ticker not covered by the connected market-data source cannot be analysed reliably by this pipeline."
        )


results = st.session_state.analysis_results

if results:
    settings = st.session_state.get("analysis_settings", {})
    data = results.get("financial_data", {})
    company = data.get("company_name") or "Company identity not verified"
    price = data.get("current_price")
    currency = data.get("currency") or ""

    st.markdown("## Research overview")
    st.caption(
        f"{company} · {results['ticker']} · "
        f"{data.get('exchange') or 'Exchange not verified'} · "
        f"{data.get('data_source', 'Market data source not identified')}"
    )

    if data.get("security_type_warning"):
        st.warning(data["security_type_warning"])
    if not data.get("company_name") or not data.get("exchange"):
        st.warning(
            "Company identity or exchange information is incomplete. Do not rely on the AI company description "
            "until you verify the ticker against the official exchange or issuer website."
        )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Latest historical close", f"{price:,.2f} {currency}" if isinstance(price, (int, float)) else "Unavailable")
    m2.metric("Price data date", data.get("data_as_of", "Unavailable"))
    m3.metric("Market cap", f"{data['market_cap']:,.0f}" if isinstance(data.get("market_cap"), (int, float)) else "Unavailable")
    m4.metric("Price observations", f"{data.get('price_observations', '—')}")
    if isinstance(data.get("live_market_price"), (int, float)):
        st.caption(f"Latest quote separately returned by Yahoo Finance: {data['live_market_price']:,.2f} {currency}")

    st.caption(
        f"Entered ticker: {data.get('entered_ticker', settings.get('ticker', '—'))} · "
        f"Resolved Yahoo symbol: {results['ticker']} · "
        f"Horizon: {settings.get('horizon', '—')} · "
        f"Risk comfort: {settings.get('risk_profile', '—')}"
    )

    with st.expander("Research workflow details", expanded=False):
        agent_items = [
            ("1", "Company Research", "Resolved the listing and collected available company facts, statements and prices."),
            ("2", "Olostep Web Research", "Searched for filings, issuer material, exchange disclosures and industry evidence."),
            ("3", "Gemini Document Analysis", "Read uploaded PDF reports and statement images, with page-level evidence extraction."),
            ("4", "Fundamental Analysis", "Reviewed profitability, financial position, cash flow and valuation data."),
            ("5", "Market Analysis", "Calculated historical trend, returns and volatility."),
            ("6", "Technical Analysis", "Calculated RSI, MACD, moving averages, Bollinger Bands and ATR."),
            ("7", "Risk Assessment", "Separated evidence-backed risks from unassessed risks."),
            ("8", "FinSight Report", "Prepared the detailed 15-section research document."),
        ]
        cols = st.columns(3)
        for col, (num, name, detail) in zip(cols, agent_items):
            with col:
                st.markdown(
                    f"<div class='agent-card'><div class='agent-title'>✓ {num}. {name}</div>"
                    f"<div class='agent-detail'>{detail}</div></div>",
                    unsafe_allow_html=True,
                )

    tabs = st.tabs([
        "📘 Executive report", "🏢 Company", "💼 Financials",
        "📈 Market", "📉 Technical", "⚠️ Risk", "💬 Assistant", "🧾 Raw data",
    ])

    with tabs[0]:
        provider = results.get("report_provider")
        if provider:
            st.caption("Final report generated by: " + str(provider).upper())
        missing_sections = results.get("report_missing_sections", [])
        generation_errors = results.get("report_generation_errors", [])
        if generation_errors:
            with st.expander("Report-generation diagnostics", expanded=True):
                for warning in generation_errors:
                    st.write("- " + str(warning))
        if missing_sections:
            st.warning("The report writer could not complete these sections: " + ", ".join(map(str, missing_sections)))
        st.markdown(results.get("final_report", "The report was not returned."))
        documents = results.get("document_evidence", [])
        if documents:
            with st.expander(f"Gemini document extractions ({len(documents)})", expanded=False):
                for document in documents:
                    st.markdown("**" + document.get("file_name", "Uploaded document") + "** · " + document.get("processing_model", "Gemini"))
                    st.json(document.get("extraction", {}))
        sources = results.get("research_sources", [])
        with st.expander(f"External research sources ({len(sources)})", expanded=False):
            if sources:
                for index, source in enumerate(sources, start=1):
                    st.markdown(
                        f"{index}. **[{source.get('title', 'Source')}]({source.get('url', '')})**  "
                        f"— {source.get('source_type', 'source type not classified')}  "
                        f"— Retrieved: {source.get('retrieved_at', 'date unavailable')}"
                    )
                    if source.get("description"):
                        st.caption(source["description"])
            else:
                st.caption("No external research sources were collected for this run.")
        pdf = build_pdf_report(results, settings)
        c1, c2 = st.columns(2)
        with c1:
            st.download_button(
                "⬇️ Download formatted PDF",
                pdf,
                f"FinSight_{results['ticker']}_research.pdf",
                "application/pdf",
                type="primary",
                use_container_width=True,
            )
        with c2:
            st.download_button(
                "Download report as Markdown",
                results.get("final_report", ""),
                f"FinSight_{results['ticker']}_research.md",
                "text/markdown",
                use_container_width=True,
            )

    with tabs[1]:
        st.markdown("### Company profile")
        profile_cols = st.columns(2)
        profile_fields = [
            ("Company", data.get("company_name")),
            ("Ticker", results.get("ticker")),
            ("Exchange", data.get("exchange")),
            ("Country", data.get("country")),
            ("Sector", data.get("sector")),
            ("Industry", data.get("industry")),
            ("Website", data.get("website")),
            ("Quote type", data.get("quote_type")),
        ]
        for index, (label, value) in enumerate(profile_fields):
            with profile_cols[index % 2]:
                st.markdown(f"**{label}**")
                st.write(value if value is not None else "Not available from source")
        st.divider()
        st.markdown(results.get("research_summary", ""))

    with tabs[2]:
        st.markdown("### Financial information")
        st.caption("Values are displayed only when returned by Yahoo Finance. Reporting periods may differ.")
        financial_keys = [
            ("Total revenue", "total_revenue"),
            ("Gross profit", "gross_profit"),
            ("Operating income", "operating_income"),
            ("Net income", "net_income"),
            ("Basic EPS", "basic_eps"),
            ("Total assets", "total_assets"),
            ("Total debt", "total_debt"),
            ("Shareholders' equity", "stockholders_equity"),
            ("Operating cash flow", "operating_cashflow"),
            ("P/E ratio", "trailing_pe"),
            ("Forward P/E", "forward_pe"),
            ("Price / Book", "price_to_book"),
            ("Price / Sales", "price_to_sales"),
            ("EV / EBITDA", "enterprise_to_ebitda"),
            ("Return on assets", "return_on_assets"),
            ("Current ratio", "current_ratio"),
            ("Quick ratio", "quick_ratio"),
            ("Beta", "beta"),
            ("Dividend yield", "dividend_yield"),
            ("Dividend rate", "dividend_rate"),
            ("Profit margin", "profit_margins"),
        ]
        available = [(label, data[key]) for label, key in financial_keys if data.get(key) is not None]
        if available:
            for start in range(0, len(available), 3):
                cols = st.columns(3)
                for col, (label, value) in zip(cols, available[start:start + 3]):
                    with col:
                        if isinstance(value, (int, float)):
                            col.metric(label, f"{value:,.2f}")
                        else:
                            col.metric(label, str(value))
        else:
            st.warning("No fundamental financial statement figures were returned by the connected data source.")
        st.markdown(results.get("fundamental_analysis", ""))
        document_metrics = results.get("document_metrics", {})
        if document_metrics.get("periods"):
            with st.expander("Python-calculated metrics from uploaded reports", expanded=True):
                for period in document_metrics["periods"]:
                    st.markdown("**" + period.get("period", "Period not stated") + "**")
                    st.json({
                        "currency": period.get("currency"),
                        "statement_values": period.get("values", {}),
                        "calculated_metrics": period.get("calculated_metrics", {}),
                        "source_pages": period.get("source_pages", {}),
                    })
                if document_metrics.get("limitations"):
                    st.warning(" · ".join(document_metrics["limitations"]))
        elif document_metrics.get("limitations"):
            st.info("Uploaded-report calculations: " + " · ".join(document_metrics["limitations"]))

    with tabs[3]:
        st.markdown("### Historical share-price movement")
        history = results.get("price_history")
        if history is not None and not history.empty:
            st.line_chart(history, use_container_width=True)
        metrics = results.get("market_metrics", {})
        if metrics:
            metric_labels = {
                "latest_close": "Latest close",
                "sma_20": "20-day average",
                "sma_50": "50-day average",
                "rsi_14": "14-day RSI",
                "period_price_return_percent": "Full-history return (%)",
                "one_year_price_return_percent": "1-year return (%)",
                "three_year_price_return_percent": "3-year return (%)",
                "five_year_price_return_percent": "5-year return (%)",
                "maximum_drawdown_percent": "Maximum drawdown (%)",
                "annualized_historical_volatility_percent": "Annualized volatility (%)",
            }
            cols = st.columns(3)
            for index, (key, label) in enumerate(metric_labels.items()):
                with cols[index % 3]:
                    value = metrics.get(key)
                    st.metric(label, f"{value:,.2f}" if isinstance(value, (int, float)) else "Unavailable")
        st.markdown(results.get("market_analysis", ""))
        st.caption("Historical indicators describe past prices; they do not predict future performance.")

    with tabs[4]:
        st.markdown("### Technical analysis")
        st.caption("Indicators use historical prices. They are not forecasts or automatic buy/sell signals.")
        st.markdown(results.get("technical_analysis", "Technical analysis was not returned."))
        st.json(results.get("technical_metrics", {}))

    with tabs[5]:
        st.markdown("### Risk assessment")
        st.markdown(results.get("risk_analysis", ""))

    with tabs[6]:
        st.info("Ask questions about this report or request plain-language explanations of the financial metrics.")
        for msg in st.session_state.chat_messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
        prompt = st.chat_input("Ask about the company, financials, risks or report...")
        if prompt:
            st.session_state.chat_messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            context = (
                f"Ticker: {results['ticker']}\n"
                f"Financial data: {data}\n"
                f"Market metrics: {results.get('market_metrics', {})}\n"
                f"Final report: {results.get('final_report', '')}"
            )
            try:
                with st.chat_message("assistant"):
                    with st.spinner("The assistant is reviewing your question..."):
                        answer = get_orchestrator().chat(
                            prompt, st.session_state.chat_messages, context
                        )
                    st.markdown(answer)
                st.session_state.chat_messages.append({"role": "assistant", "content": answer})
            except Exception as exc:
                st.error(f"Chat could not respond: {exc}")

    with tabs[7]:
        st.json(data)
        st.caption("Raw source values for transparency. Missing values are not treated as zero.")

else:
    st.markdown("## Start your research")
    st.write(
        "Enter a stock ticker in the sidebar to run the research workflow. "
        "The report includes financial analysis, source evidence, risk assessment and data limitations."
    )
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    prompt = st.chat_input("For example: Explain P/E ratio or how stock investing works...")
    if prompt:
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        try:
            with st.chat_message("assistant"):
                with st.spinner("The assistant is preparing an explanation..."):
                    answer = get_orchestrator().chat(prompt, st.session_state.chat_messages)
                st.markdown(answer)
            st.session_state.chat_messages.append({"role": "assistant", "content": answer})
        except Exception as exc:
            st.error(f"Chat could not respond: {exc}")

st.divider()
st.caption(
    "FinSight is an educational research prototype, not personalized financial advice. "
    "Market data may be delayed, incomplete or unavailable for some exchanges. "
    "Always Verify important figures using official exchange disclosures and company filings."
)
