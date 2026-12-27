import numpy as np
import pandas as pd

from agents.base_agent import BaseAgent


class TechnicalAnalysisAgent(BaseAgent):
    """Calculates transparent, reproducible technical indicators from daily prices.

    OOP: INHERITANCE shares the BaseAgent contract; this class specializes
    execute() for technical indicators, demonstrating POLYMORPHISM.
    """

    @staticmethod
    def _number(value, digits=2):
        if value is None or pd.isna(value) or not np.isfinite(value):
            return None
        return round(float(value), digits)

    def execute(self, task):
        history = task["history"]
        close = pd.to_numeric(history["Close"], errors="coerce").dropna()
        high = pd.to_numeric(history["High"], errors="coerce").reindex(close.index) if "High" in history else close
        low = pd.to_numeric(history["Low"], errors="coerce").reindex(close.index) if "Low" in history else close
        if len(close) < 50:
            raise ValueError("Technical analysis needs at least 50 daily closing prices.")

        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        upper = sma20 + 2 * std20
        lower = sma20 - 2 * std20

        delta = close.diff()
        gains = delta.clip(lower=0).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        losses = -delta.clip(upper=0).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        last_gain, last_loss = gains.iloc[-1], losses.iloc[-1]
        rsi = 100.0 if last_loss == 0 and last_gain > 0 else (
            50.0 if last_loss == 0 else 100 - 100 / (1 + last_gain / last_loss)
        )

        tr = pd.concat([
            (high - low).abs(),
            (high - close.shift()).abs(),
            (low - close.shift()).abs(),
        ], axis=1).max(axis=1)
        atr14 = tr.rolling(14).mean()

        latest = float(close.iloc[-1])
        previous = float(close.iloc[-2])
        macd_now = float(macd.iloc[-1])
        signal_now = float(signal.iloc[-1])
        metrics = {
            "latest_close": self._number(latest),
            "sma_20": self._number(sma20.iloc[-1]),
            "sma_50": self._number(close.rolling(50).mean().iloc[-1]),
            "ema_12": self._number(ema12.iloc[-1]),
            "ema_26": self._number(ema26.iloc[-1]),
            "rsi_14": self._number(rsi),
            "macd": self._number(macd_now, 4),
            "macd_signal": self._number(signal_now, 4),
            "macd_histogram": self._number(macd_now - signal_now, 4),
            "bollinger_upper_20": self._number(upper.iloc[-1]),
            "bollinger_middle_20": self._number(sma20.iloc[-1]),
            "bollinger_lower_20": self._number(lower.iloc[-1]),
            "atr_14": self._number(atr14.iloc[-1]),
            "daily_change_percent": self._number((latest / previous - 1) * 100 if previous else None),
            "price_above_sma20": bool(latest > sma20.iloc[-1]),
            "price_above_sma50": bool(latest > close.rolling(50).mean().iloc[-1]),
            "macd_above_signal": bool(macd_now > signal_now),
            "calculation_period": f"{close.index[0].date()} to {close.index[-1].date()}",
            "observations": int(len(close)),
        }

        interpretation = []
        interpretation.append(
            "Price is above both 20-day and 50-day averages."
            if metrics["price_above_sma20"] and metrics["price_above_sma50"]
            else "Price is below both 20-day and 50-day averages."
            if not metrics["price_above_sma20"] and not metrics["price_above_sma50"]
            else "Price is above one moving average and below the other; the trend signals are mixed."
        )
        interpretation.append(
            "RSI is above 70 (commonly considered overbought)."
            if rsi > 70 else "RSI is below 30 (commonly considered oversold)."
            if rsi < 30 else "RSI is between 30 and 70; it is not in the usual overbought or oversold zone."
        )
        interpretation.append(
            "MACD is above its signal line, indicating positive recent momentum."
            if macd_now > signal_now else
            "MACD is below its signal line, indicating negative recent momentum."
        )
        interpretation.append(
            "The latest close is above the upper Bollinger Band."
            if latest > upper.iloc[-1] else
            "The latest close is below the lower Bollinger Band."
            if latest < lower.iloc[-1] else
            "The latest close is within the 20-day Bollinger Bands."
        )
        try:
            explanation = self.ask_ai(
                "You are a technical-analysis educator. Explain the supplied calculated indicators "
                "in plain English for a complete beginner. Do not change any numbers, invent support "
                "or resistance, predict prices, or give buy/sell signals. Explain that indicators can "
                "give false signals and must be combined with business fundamentals. RSI above 70 is "
                "commonly overbought and below 30 oversold.",
                f"Ticker: {task['ticker']}\nCalculated technical indicators: {metrics}\n"
                f"Rule-based observations: {interpretation}\n"
                "Explain each indicator's meaning, what the current reading suggests, and its limitations.",
                max_completion_tokens=900,
            )
        except Exception:
            explanation = "AI interpretation is unavailable. The numerical indicators and rule-based observations above were calculated locally; they are not forecasts or buy/sell signals."
        return {"metrics": metrics, "interpretation": interpretation, "analysis": explanation}
