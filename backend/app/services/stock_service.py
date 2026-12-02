"""Wraps yfinance and turns raw Yahoo data into the JSON the frontend uses.

`ticker_factory` is injectable so tests can pass a fake instead of hitting Yahoo.
"""
from __future__ import annotations

import logging
import math
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from typing import Any, Callable, Optional

from .metrics import build_metrics, pe_ratio

log = logging.getLogger(__name__)

TICKER_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-^=]{0,14}$")


class StockNotFoundError(Exception):
    """Raised when Yahoo has no data for the requested symbol."""


class InvalidTickerError(ValueError):
    """Raised when the symbol is malformed (before any network call)."""


class StockDataError(Exception):
    """Raised when Yahoo is unreachable or returns something unusable."""


def normalize_ticker(symbol: str) -> str:
    cleaned = (symbol or "").strip().upper()
    if not TICKER_RE.match(cleaned):
        raise InvalidTickerError(f"'{symbol}' is not a valid ticker symbol")
    return cleaned


class TTLCache:
    """Tiny thread-safe cache so we don't hammer Yahoo (and get rate limited)."""

    def __init__(self, ttl_seconds: int = 300):
        self.ttl = ttl_seconds
        self._data: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str):
        with self._lock:
            hit = self._data.get(key)
            if hit and time.time() - hit[0] < self.ttl:
                return hit[1]
            self._data.pop(key, None)
            return None

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._data[key] = (time.time(), value)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()


def _num(value) -> Optional[float]:
    """Convert pandas/numpy numbers to plain floats; drop NaN/inf."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _to_iso(value) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc).isoformat()
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def extract_net_income(income_stmt) -> tuple[Optional[float], Optional[float], list[dict]]:
    """Return (beginning, ending, history) from a yfinance annual income statement.

    yfinance returns a DataFrame: rows are line items ("Net Income"),
    columns are fiscal year-end dates, newest first.
    """
    if income_stmt is None or getattr(income_stmt, "empty", True):
        return None, None, []
    row_name = next(
        (n for n in ("Net Income", "Net Income Common Stockholders", "NetIncome") if n in income_stmt.index),
        None,
    )
    if row_name is None:
        return None, None, []
    series = income_stmt.loc[row_name]
    points = []
    for col, val in series.items():
        v = _num(val)
        if v is not None:
            points.append({"period": _to_iso(col)[:10], "net_income": v})
    points.sort(key=lambda p: p["period"])  # oldest -> newest
    if len(points) < 2:
        return None, None, points
    return points[-2]["net_income"], points[-1]["net_income"], points


def _default_factory(symbol: str):
    import yfinance as yf  # imported lazily so tests never need network

    return yf.Ticker(symbol)


class StockService:
    def __init__(self, ticker_factory: Callable[[str], Any] = _default_factory, cache_ttl: int = 300):
        self._factory = ticker_factory
        self.cache = TTLCache(cache_ttl)

    # ---------- core lookup ----------
    def _info(self, ticker) -> dict:
        try:
            info = ticker.info or {}
        except Exception as exc:  # yfinance raises many things for bad symbols / network
            msg = str(exc).lower()
            if "404" in msg or "not found" in msg or "no data" in msg:
                raise StockNotFoundError from exc
            raise StockDataError(f"Could not reach market data provider: {exc}") from exc
        has_name = info.get("shortName") or info.get("longName")
        has_price = _num(info.get("currentPrice")) or _num(info.get("regularMarketPrice"))
        if not has_name and not has_price:
            raise StockNotFoundError
        return info

    def get_summary(self, symbol: str) -> dict:
        """Metrics shown on the search card and favorites list."""
        symbol = normalize_ticker(symbol)
        cached = self.cache.get(f"summary:{symbol}")
        if cached:
            return cached

        ticker = self._factory(symbol)
        try:
            info = self._info(ticker)
        except StockNotFoundError:
            raise StockNotFoundError(f"Ticker '{symbol}' was not found") from None

        price = _num(info.get("currentPrice")) or _num(info.get("regularMarketPrice"))
        pe = _num(info.get("trailingPE")) or pe_ratio(price, _num(info.get("trailingEps")))

        try:
            begin_ni, end_ni, ni_history = extract_net_income(ticker.income_stmt)
        except Exception as exc:
            log.warning("income statement failed for %s: %s", symbol, exc)
            begin_ni, end_ni, ni_history = None, None, []

        summary = {
            "symbol": symbol,
            "name": info.get("longName") or info.get("shortName") or symbol,
            "price": price,
            "currency": info.get("currency", "USD"),
            "industry": info.get("industry") or "Other",
            "sector": info.get("sector") or "Other",
            "market_cap": _num(info.get("marketCap")),
            "fifty_two_week_high": _num(info.get("fiftyTwoWeekHigh")),
            "fifty_two_week_low": _num(info.get("fiftyTwoWeekLow")),
            "net_income_history": ni_history,
            **build_metrics(pe, begin_ni, end_ni),
        }
        self.cache.set(f"summary:{symbol}", summary)
        return summary

    def get_many(self, symbols: list[str]) -> dict[str, dict]:
        """Fetch summaries in parallel. Failed symbols map to {'symbol', 'error'}."""
        results: dict[str, dict] = {}

        def one(sym):
            try:
                return sym, self.get_summary(sym)
            except Exception as exc:
                return sym, {"symbol": sym, "error": str(exc)}

        with ThreadPoolExecutor(max_workers=min(8, max(1, len(symbols)))) as pool:
            for sym, data in pool.map(one, symbols):
                results[sym] = data
        return results

    # ---------- in-depth page ----------
    def get_detail(self, symbol: str) -> dict:
        symbol = normalize_ticker(symbol)
        cached = self.cache.get(f"detail:{symbol}")
        if cached:
            return cached

        summary = self.get_summary(symbol)
        ticker = self._factory(symbol)
        info = self._info(ticker)

        detail = {
            **summary,
            "description": info.get("longBusinessSummary"),
            "website": info.get("website"),
            "employees": info.get("fullTimeEmployees"),
            "forward_pe": _num(info.get("forwardPE")),
            "dividend_yield": _num(info.get("dividendYield")),
            "beta": _num(info.get("beta")),
            "analyst": {
                "target_mean": _num(info.get("targetMeanPrice")),
                "target_high": _num(info.get("targetHighPrice")),
                "target_low": _num(info.get("targetLowPrice")),
                "recommendation": info.get("recommendationKey"),
                "num_analysts": info.get("numberOfAnalystOpinions"),
            },
            "next_earnings": self._next_earnings(ticker, info),
            "peers": getattr(ticker, "peers", None) or self._peers(info, symbol),
            "price_history": self._history(ticker),
        }
        self.cache.set(f"detail:{symbol}", detail)
        return detail

    def _next_earnings(self, ticker, info) -> Optional[str]:
        try:
            cal = ticker.calendar
            if isinstance(cal, dict):
                dates = cal.get("Earnings Date") or []
                if dates:
                    return _to_iso(dates[0])
        except Exception as exc:
            log.info("calendar unavailable: %s", exc)
        ts = info.get("earningsTimestamp") or info.get("earningsTimestampStart")
        return _to_iso(ts)[:10] if ts else None

    def _peers(self, info, symbol) -> list[dict]:
        key = info.get("industryKey")
        if not key:
            return []
        try:
            import yfinance as yf

            top = yf.Industry(key).top_companies
            peers = []
            if top is not None and not top.empty:
                for sym, row in top.head(6).iterrows():
                    if sym != symbol:
                        peers.append({"symbol": sym, "name": row.get("name")})
            return peers[:5]
        except Exception as exc:
            log.info("peers unavailable: %s", exc)
            return []

    def _history(self, ticker) -> list[dict]:
        try:
            hist = ticker.history(period="1y", interval="1wk")
            return [
                {"date": _to_iso(idx)[:10], "close": round(float(row["Close"]), 2)}
                for idx, row in hist.iterrows()
                if _num(row.get("Close")) is not None
            ]
        except Exception as exc:
            log.info("history unavailable: %s", exc)
            return []

    # ---------- news ----------
    def get_news(self, symbol: str, limit: int = 10) -> list[dict]:
        symbol = normalize_ticker(symbol)
        cached = self.cache.get(f"news:{symbol}")
        if cached is not None:
            return cached
        try:
            raw = self._factory(symbol).news or []
        except Exception as exc:
            raise StockDataError(f"Could not load news: {exc}") from exc
        items = [n for n in (parse_news_item(r) for r in raw) if n]
        items = items[:limit]
        self.cache.set(f"news:{symbol}", items)
        return items


def parse_news_item(raw: dict) -> Optional[dict]:
    """yfinance has shipped two news formats; support both."""
    if not isinstance(raw, dict):
        return None
    content = raw.get("content")
    if isinstance(content, dict):  # newer format
        url = (content.get("canonicalUrl") or {}).get("url") or (content.get("clickThroughUrl") or {}).get("url")
        thumb = None
        resolutions = (content.get("thumbnail") or {}).get("resolutions") or []
        if resolutions:
            thumb = resolutions[-1].get("url")
        item = {
            "title": content.get("title"),
            "publisher": (content.get("provider") or {}).get("displayName"),
            "url": url,
            "published": content.get("pubDate"),
            "summary": content.get("summary"),
            "thumbnail": thumb,
        }
    else:  # older flat format
        item = {
            "title": raw.get("title"),
            "publisher": raw.get("publisher"),
            "url": raw.get("link"),
            "published": _to_iso(raw.get("providerPublishTime")),
            "summary": None,
            "thumbnail": None,
        }
    return item if item["title"] and item["url"] else None
