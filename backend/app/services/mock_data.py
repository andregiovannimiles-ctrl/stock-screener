"""Offline sample data for demos (USE_MOCK_DATA=true).

Yahoo occasionally rate-limits or blocks requests. Flip this on so a live
presentation never depends on the network. Numbers are illustrative only.
"""
from __future__ import annotations

import math

import pandas as pd


class MockTicker:
    def __init__(self, info, net_income, news=None, peers=None):
        self.info = info
        self._ni = net_income
        self.news = news or []
        self.calendar = {}
        self.peers = peers or []

    @property
    def income_stmt(self):
        cols = [pd.Timestamp(d) for d in self._ni]
        return pd.DataFrame([list(self._ni.values())], index=["Net Income"], columns=cols)

    def history(self, period="1y", interval="1wk"):
        start = self.info["currentPrice"] * 0.75
        idx = pd.date_range(end=pd.Timestamp("2026-11-27"), periods=52, freq="W-FRI")
        closes = [start + (self.info["currentPrice"] - start) * i / 51 + math.sin(i / 3) * start * 0.04 for i in range(52)]
        return pd.DataFrame({"Close": closes}, index=idx)


def _news(symbol, name):
    return [
        {"content": {"title": f"{name} ({symbol}) shares move after quarterly update",
                     "canonicalUrl": {"url": f"https://finance.yahoo.com/quote/{symbol}"},
                     "provider": {"displayName": "Sample Wire"}, "pubDate": "2026-12-01T14:00:00Z",
                     "summary": "Sample headline shown in demo mode."}},
        {"content": {"title": f"Analysts weigh in on {name}'s growth outlook",
                     "canonicalUrl": {"url": f"https://finance.yahoo.com/quote/{symbol}/news"},
                     "provider": {"displayName": "Sample Markets"}, "pubDate": "2026-11-28T09:30:00Z"}},
    ]


def _make(symbol, name, price, pe, industry, sector, ni_old, ni_new, target, rec, cap):
    info = {
        "longName": name, "shortName": name, "currentPrice": price, "trailingPE": pe, "forwardPE": round(pe * 0.85, 2),
        "industry": industry, "sector": sector, "marketCap": cap, "beta": 1.1,
        "fiftyTwoWeekHigh": round(price * 1.12, 2), "fiftyTwoWeekLow": round(price * 0.72, 2),
        "targetMeanPrice": target, "targetHighPrice": round(target * 1.2, 2), "targetLowPrice": round(target * 0.8, 2),
        "recommendationKey": rec, "numberOfAnalystOpinions": 38, "earningsTimestamp": 1801526400,
        "longBusinessSummary": f"{name} is shown here with sample data because demo mode is on.",
    }
    return MockTicker(info, {"2025-12-31": ni_new, "2024-12-31": ni_old}, _news(symbol, name))


MOCK_TICKERS = {
    "AAPL": _make("AAPL", "Apple Inc.", 238.0, 36.2, "Consumer Electronics", "Technology", 94e9, 112e9, 255.0, "buy", 3.5e12),
    "NVDA": _make("NVDA", "NVIDIA Corporation", 176.0, 48.5, "Semiconductors", "Technology", 30e9, 72e9, 210.0, "strong_buy", 4.3e12),
    "TSLA": _make("TSLA", "Tesla, Inc.", 402.0, 190.0, "Auto Manufacturers", "Consumer Cyclical", 7.1e9, 4.0e9, 340.0, "hold", 1.3e12),
    "F": _make("F", "Ford Motor Company", 12.4, 9.8, "Auto Manufacturers", "Consumer Cyclical", 4.3e9, 5.9e9, 12.0, "hold", 49e9),
    "NKE": _make("NKE", "NIKE, Inc.", 71.0, 33.0, "Footwear & Accessories", "Consumer Cyclical", 5.7e9, 3.2e9, 80.0, "buy", 105e9),
    "PFE": _make("PFE", "Pfizer Inc.", 25.6, 13.5, "Drug Manufacturers - General", "Healthcare", 2.1e9, 8.0e9, 29.0, "hold", 145e9),
    "MSFT": _make("MSFT", "Microsoft Corporation", 490.0, 36.0, "Software - Infrastructure", "Technology", 88e9, 101e9, 560.0, "strong_buy", 3.6e12),
}


# Fill in peers (same industry) for the in-depth page
for _sym, _t in MOCK_TICKERS.items():
    _t.peers = [{"symbol": s, "name": t.info["longName"]} for s, t in MOCK_TICKERS.items()
                if s != _sym and t.info["sector"] == _t.info["sector"]]


class _NotFound:
    info = {}
    income_stmt = pd.DataFrame()
    news = []
    calendar = {}


def mock_factory(symbol: str):
    return MOCK_TICKERS.get(symbol, _NotFound())
