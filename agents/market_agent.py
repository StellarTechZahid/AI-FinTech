import numpy as np
import pandas as pd
from agents.base_agent import BaseAgent


class MarketAgent(BaseAgent):
    """Calculates price indicators and explains them in plain language.

    OOP: this subclass inherits BaseAgent and provides its own execute()
    implementation, demonstrating POLYMORPHISM across specialist agents.
    """

    def execute(self, task):
        history = task["history"]
        close = history["Close"].dropna()
        if len(close) < 20:
            raise ValueError(f"Only {len(close)} daily prices were returned. At least 20 are needed for a basic trend check.")

        daily_returns = close.pct_change().dropna()
        sma20 = close.rolling(20).mean().iloc[-1]
        sma50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else None
        delta = close.diff()
        gain = delta.clip(lower=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        loss = -delta.clip(upper=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        if len(close) >= 15:
            gl, ll = gain.iloc[-1], loss.iloc[-1]
            rsi = 100.0 if ll == 0 and gl > 0 else (50.0 if ll == 0 else float(100 - 100/(1 + gl/ll)))
        else:
            rsi = None
        latest_date = close.index[-1]

        def trailing_return(years):
            cutoff = latest_date - pd.DateOffset(years=years)
            eligible = close.loc[close.index >= cutoff]
            if eligible.empty or eligible.iloc[0] == 0:
                return None
            return round(float((close.iloc[-1] / eligible.iloc[0] - 1) * 100), 2)

        drawdown = close / close.cummax() - 1
        metrics = {
            "latest_close": round(float(close.iloc[-1]), 2),
            "sma_20": round(float(sma20), 2),
            "sma_50": round(float(sma50), 2) if sma50 is not None else None,
            "rsi_14": round(float(rsi), 2) if rsi is not None else None,
            "period_price_return_percent": round(float((close.iloc[-1]/close.iloc[0]-1)*100), 2),
            "one_year_price_return_percent": trailing_return(1),
            "three_year_price_return_percent": trailing_return(3),
            "five_year_price_return_percent": trailing_return(5),
            "maximum_drawdown_percent": round(float(drawdown.min() * 100), 2),
            "annualized_historical_volatility_percent": round(float(daily_returns.std()*np.sqrt(252)*100), 2) if len(daily_returns)>1 else None,
            "observations": int(len(close)),
            "first_price_date": str(close.index[0].date()),
            "last_price_date": str(close.index[-1].date()),
        }
        try:
            analysis = self.ask_ai(
                "You explain stock charts to beginners in plain language. Define moving averages, RSI and volatility simply. "
                "Use RSI thresholds carefully: above 70 is commonly overbought and below 30 oversold; do not call a value "
                "between 30 and 70 overbought. Do not compare volatility with the market unless a benchmark is supplied. "
                "Explain 1-year, 3-year and 5-year returns and maximum drawdown if supplied. Do not treat indicators as predictions. If SMA50 is unavailable, say so. Never invent support levels or price targets.",
                f"Explain these measured historical indicators and what they can/cannot tell an investor. Horizon: {task['horizon']}. Risk comfort: {task['risk_profile']}. Data: {metrics}",
                max_completion_tokens=650,
            )
        except Exception:
            analysis = "AI commentary is unavailable. The historical metrics below were calculated locally from the returned price series."
        return {"metrics": metrics, "analysis": analysis, "price_history": history[["Close"]].dropna().copy()}
