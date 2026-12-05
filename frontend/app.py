import sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.orchestrator import Orchestrator
from reports.pdf_generator import build_pdf_report

st.set_page_config(page_title="AI FinTech | Investment Intelligence", page_icon="📊", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
.block-container{padding-top:1.6rem;padding-bottom:3rem;max-width:1250px}
.hero{padding:1.5rem 1.7rem;border-radius:18px;background:linear-gradient(115deg,#10243e,#174f67);color:white;margin-bottom:1.2rem}
.hero h1{color:white;margin:0;font-size:2.1rem}.hero p{color:#d9e8f1;margin:.45rem 0 0 0}
.agent-card{border:1px solid rgba(128,145,165,.35);border-radius:13px;padding:14px 16px;margin:8px 0;background:rgba(128,145,165,.06)}
.agent-title{font-weight:700;font-size:1rem}.muted{opacity:.75;font-size:.9rem}
div[data-testid="stMetric"]{border:1px solid rgba(128,145,165,.25);padding:12px;border-radius:12px}
.stButton>button,.stDownloadButton>button{border-radius:10px}
</style>
<div class="hero"><h1>📊 AI FinTech</h1><p>Multi-Agent Investment Intelligence · Understand a company, explore a stock, and ask questions in plain language.</p></div>
""", unsafe_allow_html=True)

if "analysis_results" not in st.session_state: st.session_state.analysis_results = None
if "chat_messages" not in st.session_state: st.session_state.chat_messages = []
if "agent_status" not in st.session_state: st.session_state.agent_status = []

@st.cache_resource
def get_orchestrator():
    return Orchestrator()

with st.sidebar:
    st.markdown("### 🔎 Stock analysis")
    st.caption("You can run a stock analysis directly, or skip it and use the chat.")
    ticker = st.text_input("Stock ticker", placeholder="e.g. MSFT, AAPL or MEBL").strip().upper()
    horizon = st.selectbox("How long are you thinking of holding?", ["Short term (up to 1 year)", "Medium term (1–3 years)", "Long term (3+ years)"], index=2)
    risk_profile = st.selectbox("How comfortable are you with ups and downs?", ["Low — I prefer stability", "Medium — I can accept some ups and downs", "High — I can accept large ups and downs"], index=1)
    run = st.button("🚀 Analyse this stock", type="primary", use_container_width=True, disabled=not bool(ticker))
    st.divider()
    st.markdown("**Or just chat**")
    st.caption("Ask what a stock metric means, compare ideas, or learn about investing without entering a ticker.")
    st.caption("Data source: Yahoo Finance · AI: Groq")

if run:
    progress = st.progress(0)
    status_container = st.container()
    st.session_state.agent_status = []
    def on_progress(event):
        step = event["step"]
        progress.progress(min(step / 5, 1.0), text=f"Agent {step} of 5 · {event['title']}")
        st.session_state.agent_status.append(event)
        with status_container:
            st.markdown(f"<div class='agent-card'><div class='agent-title'>🤖 Agent {step}: {event['title']}</div><div class='muted'>{event['detail']}</div></div>", unsafe_allow_html=True)
    try:
        with st.spinner("Your agents are working together. This may take a little while..."):
            result = get_orchestrator().analyze(ticker, horizon, risk_profile, on_progress)
        st.session_state.analysis_results = result
        st.session_state.analysis_settings = {"ticker": ticker, "horizon": horizon, "risk_profile": risk_profile}
        st.success("The five-agent analysis is complete. Your final report is ready below.")
    except Exception as exc:
        st.error(f"The analysis stopped: {exc}")
        st.info("Check the ticker, internet connection, Yahoo Finance availability, and your Groq settings. You can still use the Chat tab.")

results = st.session_state.analysis_results
if results:
    settings = st.session_state.get("analysis_settings", {})
    data = results["financial_data"]
    st.markdown("### Analysis overview")
    a,b,c,d = st.columns(4)
    a.metric("Company", data.get("company_name") or results["ticker"])
    price = data.get("current_price")
    b.metric("Latest available price", f"{price:,.2f} {data.get('currency') or ''}" if isinstance(price,(int,float)) else "Not available")
    c.metric("Price data date", data.get("data_as_of", "Unknown"))
    d.metric("Price observations", data.get("price_observations", "—"))
    st.caption(f"Selected horizon: {settings.get('horizon')} · Risk comfort: {settings.get('risk_profile')} · Yahoo Finance symbol: {results['ticker']}")

    st.markdown("### How the agents worked")
    agent_items = [
        ("1", "Company Research Agent", "Found the company, collected available company facts and downloaded share-price history."),
        ("2", "Fundamental Analysis Agent", "Reviewed the business numbers and explained what they may mean."),
        ("3", "Market Analysis Agent", "Calculated price indicators and explained the share-price movement."),
        ("4", "Risk Assessment Agent", "Reviewed possible risks and important missing information."),
        ("5", "Final Investment Report Agent", "Combined all four specialist outputs into one detailed, easy-to-read report."),
    ]
    cols = st.columns(5)
    for col, (num, name, detail) in zip(cols, agent_items):
        with col:
            st.markdown(f"<div class='agent-card'><div class='agent-title'>✅ Agent {num}</div><b>{name}</b><p class='muted'>{detail}</p></div>", unsafe_allow_html=True)

    tabs = st.tabs(["📘 Final Report", "🏢 Company", "💼 Fundamentals", "📈 Market", "⚠️ Risks", "💬 Chat", "🧾 Data"])
    with tabs[0]:
        st.markdown(results["final_report"])
        pdf = build_pdf_report(results, settings)
        st.download_button("⬇️ Download complete detailed report (PDF)", pdf, f"{results['ticker']}_detailed_investment_report.pdf", "application/pdf", type="primary", use_container_width=True)
        st.download_button("Download report as text", results["final_report"], f"{results['ticker']}_report.md", "text/markdown")
    with tabs[1]: st.markdown(results["research_summary"])
    with tabs[2]: st.markdown(results["fundamental_analysis"])
    with tabs[3]:
        st.line_chart(results["price_history"])
        st.markdown("**Indicators calculated from historical prices**")
        st.json(results["market_metrics"])
        st.markdown(results["market_analysis"])
    with tabs[4]: st.markdown(results["risk_analysis"])
    with tabs[5]:
        st.info("Ask follow-up questions about this company's report, or ask general investing questions.")
        for msg in st.session_state.chat_messages:
            with st.chat_message(msg["role"]): st.markdown(msg["content"])
        prompt = st.chat_input("Ask a question about this stock or investing...")
        if prompt:
            st.session_state.chat_messages.append({"role":"user","content":prompt})
            with st.chat_message("user"): st.markdown(prompt)
            context = f"Ticker: {results['ticker']}\nFinancial data: {data}\nFinal report: {results['final_report']}"
            with st.chat_message("assistant"):
                with st.spinner("Chat Assistant is thinking..."):
                    answer = get_orchestrator().chat(prompt, st.session_state.chat_messages, context)
                st.markdown(answer)
            st.session_state.chat_messages.append({"role":"assistant","content":answer})
    with tabs[6]:
        st.json(data)
        st.caption("Unavailable values are omitted; missing information is not treated as zero.")
else:
    st.markdown("### 💬 Start with a conversation")
    st.write("You do not have to analyse a stock first. Ask a question below and the Chat Assistant will help you understand investing in simple language.")
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]): st.markdown(msg["content"])
    prompt = st.chat_input("For example: Explain how stock investing works, or what P/E means...")
    if prompt:
        st.session_state.chat_messages.append({"role":"user","content":prompt})
        with st.chat_message("user"): st.markdown(prompt)
        try:
            with st.chat_message("assistant"):
                with st.spinner("Chat Assistant is thinking..."):
                    answer = get_orchestrator().chat(prompt, st.session_state.chat_messages)
                st.markdown(answer)
            st.session_state.chat_messages.append({"role":"assistant","content":answer})
        except Exception as exc:
            st.error(f"Chat could not respond: {exc}")

st.divider()
st.caption("Educational research tool only. It does not know your full financial circumstances and cannot guarantee investment outcomes. Always verify figures and make independent decisions.")
