import time
import pandas as pd
import yfinance as yf
from agents.base_agent import BaseAgent


class ResearchAgent(BaseAgent):
    """Collects company facts and price history from Yahoo Finance."""

    @staticmethod
    def _clean_history(frame):
        if frame is None or frame.empty:
            return None
        # yfinance can return MultiIndex columns depending on version/options.
        if isinstance(frame.columns, pd.MultiIndex):
            for level in range(frame.columns.nlevels):
                if "Close" in frame.columns.get_level_values(level):
                    frame.columns = frame.columns.get_level_values(level)
                    break
        if "Close" not in frame.columns:
            return None
        frame = frame.copy()
        frame["Close"] = pd.to_numeric(frame["Close"], errors="coerce")
        frame = frame.dropna(subset=["Close"])
        return frame if not frame.empty else None

    def _download_history(self, symbol):
        ticker = yf.Ticker(symbol)
        # Try progressively broader ranges; Yahoo may not provide a full year
        # for newer listings or may transiently return an empty response.
        for period in ("1y", "2y", "5y", "max"):
            try:
                history = self._clean_history(
                    ticker.history(period=period, interval="1d", auto_adjust=True, timeout=20)
                )
                if history is not None:
                    return ticker, history
            except Exception:
                pass
        try:
            downloaded = yf.download(
                symbol, period="5y", interval="1d", auto_adjust=True,
                progress=False, threads=False, timeout=20
            )
            history = self._clean_history(downloaded)
            if history is not None:
                return ticker, history
        except Exception:
            pass
        return ticker, None

    def execute(self, task):
        entered = task["ticker"].strip().upper()
        if not entered:
            raise ValueError("Please enter a stock ticker.")

        candidates = [entered]
        # PSX listings generally use .KA on Yahoo. Try common symbol variants
        # without assuming that every unsuffixed symbol is a PSX listing.
        if "." not in entered:
            candidates += [f"{entered}.KA", f"{entered}.KAR"]
        candidates = list(dict.fromkeys(candidates))

        ticker_obj, history, resolved = None, None, None
        failures = []
        for symbol in candidates:
            obj, prices = self._download_history(symbol)
            if prices is not None:
                ticker_obj, history, resolved = obj, prices, symbol
                break
            failures.append(symbol)

        if history is None:
            raise ValueError(
                f"Yahoo Finance did not return daily prices for {entered}. Tried {', '.join(candidates)}. "
                "This can happen when a symbol is unsupported, temporarily unavailable, "
                "newly listed, or blocked by Yahoo. Try the exact Yahoo Finance symbol."
            )

        try:
            info = ticker_obj.get_info() or {}
        except Exception:
            try:
                info = ticker_obj.info or {}
            except Exception:
                info = {}

        latest_close = float(history["Close"].iloc[-1])
        fields = {
            "ticker": resolved, "entered_ticker": entered,
            "data_source": "Yahoo Finance", "data_as_of": str(history.index[-1].date()),
            "company_name": info.get("longName") or info.get("shortName"),
            "exchange": info.get("exchange") or info.get("fullExchangeName"),
            "currency": info.get("currency"), "sector": info.get("sector"),
            "industry": info.get("industry"), "website": info.get("website"),
            "country": info.get("country"), "market_cap": info.get("marketCap"),
            "current_price": info.get("currentPrice") or info.get("regularMarketPrice") or latest_close,
            "previous_close": info.get("previousClose"),
            "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
            "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
            "trailing_pe": info.get("trailingPE"), "forward_pe": info.get("forwardPE"),
            "trailing_eps": info.get("trailingEps"), "return_on_equity": info.get("returnOnEquity"),
            "debt_to_equity": info.get("debtToEquity"), "revenue_growth": info.get("revenueGrowth"),
            "profit_margins": info.get("profitMargins"), "dividend_yield": info.get("dividendYield"),
            "total_revenue": info.get("totalRevenue"), "operating_cashflow": info.get("operatingCashflow"),
            "price_observations": int(len(history)),
        }
        data = {k: v for k, v in fields.items() if v is not None}
        summary = self.ask_ai(
            "You are a careful company research explainer. Use only supplied facts. Explain in plain everyday language, define finance terms, and clearly label missing information. Never invent company facts or current news.",
            f"Explain this company for an ordinary beginner. What does it appear to do, what do the available facts tell us, and what is missing?\n\nData: {data}",
        )
        return {"ticker": resolved, "financial_data": data, "history": history, "research_summary": summary}
