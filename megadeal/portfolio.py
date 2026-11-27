"""Pure portfolio math and a paper-only virtual account; no broker connection.

No live trading, payment, or remote execution. Virtual fills model ONLY fixed
0.05% commission and 0.05% adverse slippage, not complete venue fee schedules.
"""

from datetime import datetime, timedelta, timezone
import math

from .utils import parse_date, timestamp


def portfolio_summary(positions):
    cost = sum(row["quantity"] * row["cost_basis"] for row in positions)
    priced = [row for row in positions if row.get("price") is not None]
    market = sum(row["quantity"] * row["price"] for row in priced)
    return {"cost_basis": cost, "market_value": market, "pnl": market - sum(row["quantity"] * row["cost_basis"] for row in priced),
            "unpriced_count": len(positions) - len(priced), "allocation": {row["symbol"]: row["quantity"] * row["price"] / market if market else 0 for row in priced}}


def mrr(subscriptions):
    from .ledger import normalize_monthly

    return sum(normalize_monthly(row["amount"], row.get("cycle", "monthly")) for row in subscriptions if row.get("status", "active") == "active")


def churn_rate(lost, starting):
    return lost / starting if starting else None


def trial_conversion(converted, trials):
    return converted / trials if trials else None


def roai(investments, returns, dividends=0, window="Max", now=None):
    if window not in {"Today", "WTD", "MTD", "YTD", "1Y", "5Y", "Max"}:
        raise ValueError("Invalid ROAI window")
    average = sum(investments) / len(investments) if investments else 0
    return {"window": window, "roai": (returns + dividends) / average if average else None,
            "average_investment": average, "dividends": dividends, "scope": "caller supplies observations for the selected window"}


class VirtualAccount:
    def __init__(self, cash=10000):
        if type(cash) not in (int, float) or not math.isfinite(cash) or cash < 0:
            raise ValueError("Finite nonnegative virtual cash required")
        self.cash, self.positions, self.fills, self.equity_curve = float(cash), {}, [], []

    def fill(self, symbol, quantity, price, side="buy", now=None):
        if side not in {"buy", "sell"} or not math.isfinite(quantity) or not math.isfinite(price) or quantity <= 0 or price <= 0:
            raise ValueError("Invalid virtual fill")
        fill_price = price * (1.0005 if side == "buy" else .9995)
        gross = fill_price * quantity
        commission = gross * .0005
        held = self.positions.get(symbol, {"quantity": 0, "cost_basis": 0})
        if side == "buy":
            if gross + commission > self.cash:
                raise ValueError("Insufficient virtual cash")
            average = (held["quantity"] * held["cost_basis"] + gross + commission) / (held["quantity"] + quantity)
            self.cash -= gross + commission
            self.positions[symbol] = {"quantity": held["quantity"] + quantity, "cost_basis": average, "price": price}
        else:
            if quantity > held["quantity"]:
                raise ValueError("No virtual short selling")
            self.cash += gross - commission
            self.positions[symbol] = {**held, "quantity": held["quantity"] - quantity, "price": price}
        fill = {"symbol": symbol, "quantity": quantity, "price": fill_price, "commission": commission, "side": side, "at": timestamp(now), "paper_only": True}
        self.fills.append(fill)
        self.mark({symbol: price}, now)
        return fill

    def mark(self, prices, now=None):
        for symbol, price in prices.items():
            if not math.isfinite(price) or price < 0:
                raise ValueError("Invalid virtual quote")
            if symbol in self.positions:
                self.positions[symbol]["price"] = price
        equity = self.cash + sum(row["quantity"] * row["price"] for row in self.positions.values())
        self.equity_curve.append({"at": timestamp(now), "equity": equity})
        return equity
