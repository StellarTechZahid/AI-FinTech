"""Deterministic calculations from Gemini-extracted financial statement line items."""

import math
import re


ALIASES = {
    "revenue": {
        "revenue", "total revenue", "net revenue", "sales", "net sales",
        "revenue from contracts with customers",
    },
    "gross_profit": {"gross profit"},
    "operating_income": {"operating income", "operating profit"},
    "net_income": {"net income", "profit for the year", "profit for the period", "profit after tax", "profit after taxation"},
    "basic_eps": {"basic earnings per share", "earnings per share basic", "basic eps"},
    "total_assets": {"total assets"},
    "total_equity": {"total equity", "total shareholders equity", "shareholders equity"},
    "total_debt": {"total debt", "total borrowings", "borrowings"},
    "current_assets": {"total current assets", "current assets"},
    "current_liabilities": {"total current liabilities", "current liabilities"},
    "operating_cash_flow": {
        "net cash from operating activities", "cash flows from operating activities",
        "operating cash flow", "net cash generated from operating activities",
    },
    "capital_expenditure": {
        "capital expenditure", "purchase of property plant and equipment",
        "payments to acquire property plant and equipment", "purchase of fixed assets",
        "additions to property plant and equipment",
    },
}


def _normalize_label(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def _canonical_metric(label):
    normalized = _normalize_label(label)
    for metric, aliases in ALIASES.items():
        if normalized in {_normalize_label(alias) for alias in aliases}:
            return metric
    return None


def _parse_number(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        raw = str(value).strip().replace(",", "").replace(" ", "")
        if not raw or raw.lower() in {"-", "—", "n/a", "na", "nil", "none"}:
            return None
        negative = raw.startswith("(") and raw.endswith(")")
        raw = raw.strip("()")
        raw = raw.replace("%", "")
        try:
            number = float(raw)
        except ValueError:
            return None
        if negative:
            number = -abs(number)
    return number if math.isfinite(number) else None


def _scale_multiplier(unit):
    unit = str(unit or "").lower()
    if "billion" in unit:
        return 1_000_000_000
    if "million" in unit:
        return 1_000_000
    if "thousand" in unit:
        return 1_000
    return 1


def _period_year(period):
    text = str(period or "")
    if re.search(r"\b(q[1-4]|quarter|three months|six months|nine months)\b", text, re.I):
        return None
    match = re.search(r"\b(19\d{2}|20\d{2}|21\d{2})\b", text)
    return int(match.group(1)) if match else None


def calculate_document_metrics(documents):
    """Calculate ratios only from explicitly labelled, period-matched document values."""
    if not documents:
        return {
            "periods": [],
            "conflicts": [],
            "limitations": [],
            "methodology": "No uploaded financial documents were supplied for statement calculations.",
            "status": "skipped",
        }

    grouped = {}
    conflicts = []
    skipped_items = 0
    conflicted_keys = set()

    for document in documents or []:
        extraction = document.get("extraction") or {}
        default_currency = extraction.get("currency")
        file_name = document.get("file_name", "uploaded document")
        for item in extraction.get("financial_line_items") or []:
            metric = _canonical_metric(item.get("line_item"))
            value = _parse_number(item.get("value"))
            if not metric or value is None:
                skipped_items += 1
                continue

            period = str(item.get("period") or "Period not stated")
            currency = item.get("currency") or default_currency
            scale = _scale_multiplier(item.get("unit_or_scale"))
            normalized_value = value if metric == "basic_eps" else value * scale
            key = (period, currency)
            record = grouped.setdefault(key, {
                "period": period,
                "currency": currency,
                "values": {},
                "source_pages": {},
                "source_files": [],
            })
            if file_name not in record["source_files"]:
                record["source_files"].append(file_name)

            conflict_key = (key, metric)
            if conflict_key in conflicted_keys:
                continue
            existing = record["values"].get(metric)
            if existing is not None and not math.isclose(existing, normalized_value, rel_tol=1e-6, abs_tol=1e-6):
                conflicts.append({
                    "period": period,
                    "metric": metric,
                    "values": [existing, normalized_value],
                    "files": record["source_files"] + [file_name],
                    "message": "Conflicting extracted values; metric omitted from calculations.",
                })
                record["values"][metric] = None
                conflicted_keys.add(conflict_key)
                continue
            if metric not in record["values"]:
                record["values"][metric] = normalized_value
                record["source_pages"][metric] = {
                    "page": item.get("page"),
                    "line_item": item.get("line_item"),
                    "file_name": file_name,
                }

    periods = []
    for record in grouped.values():
        values = record["values"]
        ratios = {}
        revenue = values.get("revenue")
        if revenue not in (None, 0):
            for source_metric, ratio_name in (
                ("gross_profit", "gross_margin_percent"),
                ("operating_income", "operating_margin_percent"),
                ("net_income", "net_margin_percent"),
            ):
                amount = values.get(source_metric)
                if amount is not None:
                    ratios[ratio_name] = round(amount / revenue * 100, 4)

        equity = values.get("total_equity")
        debt = values.get("total_debt")
        if equity not in (None, 0) and debt is not None:
            ratios["debt_to_equity"] = round(debt / equity, 4)

        current_liabilities = values.get("current_liabilities")
        current_assets = values.get("current_assets")
        if current_liabilities not in (None, 0) and current_assets is not None:
            ratios["current_ratio"] = round(current_assets / current_liabilities, 4)

        operating_cash = values.get("operating_cash_flow")
        capex = values.get("capital_expenditure")
        if operating_cash is not None and capex is not None:
            ratios["free_cash_flow"] = round(operating_cash - abs(capex), 4)

        periods.append({
            "period": record["period"],
            "year": _period_year(record["period"]),
            "currency": record["currency"],
            "values": values,
            "calculated_metrics": ratios,
            "source_pages": record["source_pages"],
            "source_files": record["source_files"],
        })

    periods.sort(key=lambda item: (item["year"] is None, item["year"] or 0, item["period"]))
    annual = [item for item in periods if item["year"] is not None]
    for index in range(1, len(annual)):
        previous, current = annual[index - 1], annual[index]
        if current["year"] != previous["year"] + 1 or current["currency"] != previous["currency"]:
            continue
        for balance_metric, return_name in (("total_equity", "return_on_equity_percent"), ("total_assets", "return_on_assets_percent")):
            current_income = current["values"].get("net_income")
            previous_balance = previous["values"].get(balance_metric)
            current_balance = current["values"].get(balance_metric)
            if current_income is not None and previous_balance is not None and current_balance is not None:
                average_balance = (previous_balance + current_balance) / 2
                if average_balance != 0:
                    current["calculated_metrics"][return_name] = round(current_income / average_balance * 100, 4)
        for metric, growth_name in (
            ("revenue", "revenue_growth_percent"),
            ("net_income", "net_income_growth_percent"),
        ):
            old_value = previous["values"].get(metric)
            new_value = current["values"].get(metric)
            if old_value not in (None, 0) and new_value is not None:
                current["calculated_metrics"][growth_name] = round(
                    (new_value / old_value - 1) * 100, 4
                )

    limitations = []
    if not periods:
        limitations.append("No financial line items could be mapped confidently from the uploaded documents.")
    if skipped_items:
        limitations.append(
            f"{skipped_items} extracted line item(s) were not mapped to a supported metric or had unreadable values."
        )
    if conflicts:
        limitations.append("Conflicting extracted values were excluded from calculations.")
    if len(annual) < 2:
        limitations.append("At least two comparable annual periods are needed for year-over-year growth.")
    return {
        "status": "complete" if periods else "unavailable",
        "periods": periods,
        "conflicts": conflicts,
        "limitations": limitations,
        "methodology": (
            "Calculated in Python from exact-label matches in Gemini-extracted document line items. "
            "Currency scales are normalized where explicitly stated. No missing value is treated as zero."
        ),
    }


class FinancialMetricsCalculator:
    """Object-oriented service facade for uploaded-statement calculations.

    OOP: ENCAPSULATION groups the financial-metric operation behind one service
    object. The calculation remains deterministic and stateless, so it is easy
    to test and safe to reuse from the Orchestrator.
    """

    # INSTANCE METHOD: called through a FinancialMetricsCalculator object; this
    # keeps the calculation service's public operation behind one class interface.
    def calculate_document_metrics(self, documents):
        """Return period-matched ratios and data-quality limitations."""
        return calculate_document_metrics(documents)
