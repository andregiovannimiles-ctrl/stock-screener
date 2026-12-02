import pandas as pd
import pytest

from app.services.stock_service import (
    InvalidTickerError,
    StockDataError,
    StockNotFoundError,
    StockService,
    TTLCache,
    extract_net_income,
    normalize_ticker,
    parse_news_item,
)

from .conftest import FakeTicker


def test_normalize_ticker():
    assert normalize_ticker("  aapl ") == "AAPL"
    assert normalize_ticker("brk.b") == "BRK.B"
    for bad in ["", "   ", "AAPL; DROP", "../etc", "A" * 20]:
        with pytest.raises(InvalidTickerError):
            normalize_ticker(bad)


def test_extract_net_income_orders_oldest_to_newest():
    df = pd.DataFrame(
        [[300.0, 200.0, float("nan"), 100.0]],
        index=["Net Income"],
        columns=pd.to_datetime(["2025-12-31", "2024-12-31", "2023-12-31", "2022-12-31"]),
    )
    begin, end, hist = extract_net_income(df)
    assert (begin, end) == (200.0, 300.0)
    assert [p["period"] for p in hist] == ["2022-12-31", "2024-12-31", "2025-12-31"]


def test_extract_net_income_handles_empty():
    assert extract_net_income(pd.DataFrame()) == (None, None, [])
    assert extract_net_income(None) == (None, None, [])


def test_summary_computes_metrics(stock_service):
    s = stock_service.get_summary("aapl")
    assert s["symbol"] == "AAPL"
    assert s["pe_ratio"] == 30.0
    assert s["growth_rate"] == pytest.approx(19.15, abs=0.01)  # 94B -> 112B
    assert s["industry"] == "Consumer Electronics"
    assert s["lynch_pass"] is False


def test_summary_falls_back_to_price_over_eps(stock_service):
    s = stock_service.get_summary("PFE")
    assert s["pe_ratio"] == 10.0  # 25 / 2.5
    assert s["growth_rate"] == 300.0
    assert s["lynch_pass"] is True
    assert s["peg_ratio"] == pytest.approx(0.03, abs=0.01)


def test_unknown_ticker_raises_not_found(stock_service):
    with pytest.raises(StockNotFoundError, match="ZZZZZ"):
        stock_service.get_summary("ZZZZZ")


def test_yahoo_404_maps_to_not_found():
    svc = StockService(lambda s: FakeTicker(raise_on_info=Exception("HTTP Error 404: Not Found")), cache_ttl=0)
    with pytest.raises(StockNotFoundError):
        svc.get_summary("NOPE")


def test_network_error_maps_to_data_error():
    svc = StockService(lambda s: FakeTicker(raise_on_info=ConnectionError("timed out")), cache_ttl=0)
    with pytest.raises(StockDataError):
        svc.get_summary("AAPL")


def test_cache_avoids_repeat_calls():
    calls = []

    def factory(sym):
        calls.append(sym)
        return FakeTicker(info={"longName": "X", "currentPrice": 1.0})

    svc = StockService(factory, cache_ttl=60)
    svc.get_summary("X")
    svc.get_summary("X")
    assert calls == ["X"]


def test_ttl_cache_expires():
    cache = TTLCache(ttl_seconds=0)
    cache.set("k", 1)
    assert cache.get("k") is None


def test_get_many_reports_errors_per_symbol(stock_service):
    result = stock_service.get_many(["AAPL", "ZZZZZ"])
    assert result["AAPL"]["pe_ratio"] == 30.0
    assert "error" in result["ZZZZZ"]


def test_detail_includes_extras(stock_service):
    d = stock_service.get_detail("AAPL")
    assert d["analyst"]["target_mean"] == 230.0
    assert d["analyst"]["recommendation"] == "buy"
    assert d["price_history"][-1] == {"date": "2026-01-09", "close": 105.5}


def test_news_new_and_old_formats():
    new = parse_news_item({"content": {"title": "T", "canonicalUrl": {"url": "https://u"},
                                       "provider": {"displayName": "AP"}, "pubDate": "2026-01-01"}})
    assert new == {"title": "T", "publisher": "AP", "url": "https://u", "published": "2026-01-01",
                   "summary": None, "thumbnail": None}
    old = parse_news_item({"title": "Old", "publisher": "WSJ", "link": "https://o", "providerPublishTime": 0})
    assert old["url"] == "https://o" and old["published"].startswith("1970-01-01")
    assert parse_news_item({"content": {"title": None}}) is None


def test_get_news(stock_service):
    news = stock_service.get_news("AAPL")
    assert news[0]["publisher"] == "Reuters"
