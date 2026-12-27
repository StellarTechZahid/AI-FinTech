import math
import pandas as pd
import yfinance as yf
from agents.base_agent import BaseAgent


class ResearchAgent(BaseAgent):
    """Resolves a Yahoo Finance symbol and collects evidence-backed company data.

    OOP: INHERITANCE reuses BaseAgent's shared AI interface; this subclass
    specializes execute() for market-data collection and company research.
    """

    # STATIC METHOD: utility belongs to the ResearchAgent class but needs no self/instance state.
    @staticmethod
    def _clean_history(frame):
        if frame is None or frame.empty:
            return None
        frame = frame.copy()
        if isinstance(frame.columns, pd.MultiIndex):
            for level in range(frame.columns.nlevels):
                values = frame.columns.get_level_values(level)
                if "Close" in values:
                    frame.columns = values
                    break
        if "Close" not in frame.columns:
            return None
        frame["Close"] = pd.to_numeric(frame["Close"], errors="coerce")
        frame = frame.dropna(subset=["Close"])
        return frame if not frame.empty else None

    @staticmethod
    def _safe_number(value):
        try:
            number = float(value)
            return number if math.isfinite(number) else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _search_symbols(query):
        """Use Yahoo's own symbol search; never guess an exchange from a suffix."""
        try:
            quotes = yf.Search(query, max_results=12, news_count=0).quotes or []
        except Exception:
            return []
        results = []
        query_upper = query.upper()
        for quote in quotes:
            symbol = str(quote.get("symbol") or "").upper()
            quote_type = str(quote.get("quoteType") or "").upper()
            if not symbol or quote_type not in ("EQUITY", "ETF"):
                continue
            # For ticker input, only accept an exact symbol or an exact base-symbol
            # match (e.g. FFC -> FFC.KA), not a vaguely similar company.
            base = symbol.split(".")[0]
            if query_upper in (symbol, base):
                results.append(quote)
        return results

    def _download_history(self, symbol):
        ticker = yf.Ticker(symbol)
        for period in ("5y", "max", "2y", "1y"):
            try:
                history = self._clean_history(
                    ticker.history(period=period, interval="1d", auto_adjust=False, timeout=20)
                )
                if history is not None:
                    return ticker, history
            except Exception:
                continue
        try:
            downloaded = yf.download(
                symbol, period="5y", interval="1d", auto_adjust=False,
                progress=False, threads=False, timeout=20
            )
            return ticker, self._clean_history(downloaded)
        except Exception:
            return ticker, None

    @staticmethod
    def _latest_statement_value(statement, possible_names):
        if statement is None or statement.empty:
            return None
        for name in possible_names:
            if name in statement.index:
                values = statement.loc[name].dropna()
                if not values.empty:
                    value = values.iloc[0]
                    try:
                        return float(value)
                    except (TypeError, ValueError):
                        return None
        return None

    @staticmethod
    def _latest_statement_period(statement):
        if statement is None or statement.empty or len(statement.columns) == 0:
            return None
        period = statement.columns[0]
        try:
            return str(pd.Timestamp(period).date())
        except Exception:
            return str(period)

    def _collect_statements(self, ticker):
        """Extract a small, transparent snapshot from Yahoo's reported statements."""
        try:
            income = ticker.financials
        except Exception:
            income = None
        try:
            balance = ticker.balance_sheet
        except Exception:
            balance = None
        try:
            cashflow = ticker.cashflow
        except Exception:
            cashflow = None

        return {
            "income_statement_period": self._latest_statement_period(income),
            "balance_sheet_period": self._latest_statement_period(balance),
            "cash_flow_period": self._latest_statement_period(cashflow),
            "total_revenue": self._latest_statement_value(income, ["Total Revenue", "Operating Revenue"]),
            "gross_profit": self._latest_statement_value(income, ["Gross Profit"]),
            "operating_income": self._latest_statement_value(income, ["Operating Income"]),
            "net_income": self._latest_statement_value(income, ["Net Income", "Net Income Common Stockholders"]),
            "basic_eps": self._latest_statement_value(income, ["Basic EPS", "Diluted EPS"]),
            "total_assets": self._latest_statement_value(balance, ["Total Assets"]),
            "total_debt": self._latest_statement_value(balance, ["Total Debt", "Long Term Debt"]),
            "stockholders_equity": self._latest_statement_value(balance, ["Stockholders Equity", "Total Equity Gross Minority Interest"]),
            "operating_cashflow": self._latest_statement_value(cashflow, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"]),
            "capital_expenditure": self._latest_statement_value(cashflow, ["Capital Expenditure"]),
        }

    def execute(self, task):
        entered = task["ticker"].strip().upper()
        if not entered:
            raise ValueError("Please enter a stock ticker.")

        search_quotes = self._search_symbols(entered)
        search_symbols = list(dict.fromkeys(q["symbol"] for q in search_quotes))
        if "." in entered:
            # An explicit exchange suffix is the strongest user-provided signal.
            candidates = [entered] + search_symbols
        else:
            # Prefer Yahoo's exact symbol-search resolution over an unsuffixed
            # guess; e.g. FFC should resolve to the exchange-qualified FFC.KA.
            matching_symbols = [
                symbol for symbol in search_symbols
                if symbol.split(".")[0] == entered
            ]
            if len(matching_symbols) > 1:
                raise ValueError(
                    f"'{entered}' matches multiple Yahoo Finance listings: "
                    f"{', '.join(matching_symbols)}. Please enter the full ticker "
                    "including its exchange suffix so the correct company is selected."
                )
            candidates = matching_symbols + [entered]
        candidates = list(dict.fromkeys(candidates))

        ticker_obj, history, resolved = None, None, None
        for symbol in candidates:
            obj, prices = self._download_history(symbol)
            if prices is not None and not prices.empty:
                ticker_obj, history, resolved = obj, prices, symbol
                break

        if history is None:
            raise ValueError(
                f"No usable daily price history was found for '{entered}'. "
                f"Yahoo Finance symbols tried: {', '.join(candidates)}. "
                "The listing may not be covered by Yahoo Finance or may be temporarily unavailable. "
                "Try the exact Yahoo Finance symbol; the app will not substitute a different company."
            )

        try:
            info = ticker_obj.get_info() or {}
        except Exception:
            try:
                info = ticker_obj.info or {}
            except Exception:
                info = {}

        matching_quote = next(
            (q for q in search_quotes if str(q.get("symbol", "")).upper() == resolved),
            {},
        )
        latest_close = float(history["Close"].iloc[-1])
        statement_data = self._collect_statements(ticker_obj)
        fields = {
            "ticker": resolved,
            "entered_ticker": entered,
            "company_name": info.get("longName") or info.get("shortName")
                or matching_quote.get("longname") or matching_quote.get("shortname"),
            "exchange": info.get("fullExchangeName") or info.get("exchange")
                or matching_quote.get("exchDisp") or matching_quote.get("exchange"),
            "currency": info.get("currency"),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "website": info.get("website"),
            "country": info.get("country"),
            "quote_type": info.get("quoteType") or matching_quote.get("quoteType"),
            "security_type_warning": (
                "Yahoo Finance returned quote type "
                f"'{info.get('quoteType') or matching_quote.get('quoteType')}'. "
                "This is a data-provider classification warning, not proof that the exchange listing is invalid. "
                "Verify the instrument type against the official exchange before interpreting equity-specific ratios."
                if (info.get("quoteType") or matching_quote.get("quoteType"))
                and str(info.get("quoteType") or matching_quote.get("quoteType")).upper() not in ("EQUITY", "ETF")
                else None
            ),
            "market_cap": info.get("marketCap"),
            # Keep the dated historical close as the report's primary price so it
            # matches data_as_of. Store any intraday quote separately.
            "current_price": latest_close,
            "live_market_price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "previous_close": info.get("previousClose"),
            "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
            "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
            "trailing_pe": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "price_to_book": info.get("priceToBook"),
            "price_to_sales": info.get("priceToSalesTrailing12Months"),
            "enterprise_value": info.get("enterpriseValue"),
            "enterprise_to_ebitda": info.get("enterpriseToEbitda"),
            "enterprise_to_revenue": info.get("enterpriseToRevenue"),
            "trailing_eps": info.get("trailingEps"),
            "book_value_per_share": info.get("bookValue"),
            "shares_outstanding": info.get("sharesOutstanding"),
            "return_on_equity": info.get("returnOnEquity"),
            "return_on_assets": info.get("returnOnAssets"),
            "debt_to_equity": info.get("debtToEquity"),
            "current_ratio": info.get("currentRatio"),
            "quick_ratio": info.get("quickRatio"),
            "beta": info.get("beta"),
            "revenue_growth": info.get("revenueGrowth"),
            "profit_margins": info.get("profitMargins"),
            "operating_margins": info.get("operatingMargins"),
            "gross_margins": info.get("grossMargins"),
            "earnings_growth": info.get("earningsGrowth"),
            "quarterly_earnings_growth": info.get("earningsQuarterlyGrowth"),
            "dividend_yield": info.get("dividendYield"),
            "dividend_rate": info.get("dividendRate"),
            "trailing_annual_dividend_yield": info.get("trailingAnnualDividendYield"),
            "total_revenue": info.get("totalRevenue"),
            "operating_cashflow": info.get("operatingCashflow"),
            "total_cash": info.get("totalCash"),
            "total_debt": info.get("totalDebt"),
            "average_volume": info.get("averageVolume"),
            "price_observations": int(len(history)),
            "data_as_of": str(history.index[-1].date()),
            "data_source": "Yahoo Finance",
            "financial_statement_source": "Yahoo Finance reported statements",
        }
        fields.update({key: value for key, value in statement_data.items() if value is not None})
        data = {
            key: value for key, value in fields.items()
            if value is not None and not (isinstance(value, float) and not math.isfinite(value))
        }

        if not data.get("company_name"):
            data["company_identity_status"] = "Unverified by Yahoo Finance"
        else:
            data["company_identity_status"] = "Company name returned by Yahoo Finance"

        try:
            summary = self.ask_ai(
                "You are a careful company research explainer. Use only the supplied facts. "
                "Never infer a company's country or exchange from a ticker suffix. Never guess exchange suffixes for an unsuffixed ticker. "
                "Never invent a business description, current news, financial figures or currency. "
                "If identity, exchange, currency or business details are missing, label them unverified. "
                "Explain the company only when the supplied company name and sector support it.",
                f"Explain this listed company for a beginner. Clearly distinguish verified facts from missing information. "
                f"Do not guess what the suffix means. Data: {data}",
                max_completion_tokens=650,
            )
        except Exception:
            summary = (
                "The source data was collected, but the AI-written company summary is unavailable. "
                "Use the verified fields below and confirm company identity through official sources."
            )
        return {
            "ticker": resolved,
            "financial_data": data,
            "history": history,
            "research_summary": summary,
        }
