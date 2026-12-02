import os

import boto3
import pandas as pd
import pytest
from moto import mock_aws

from app import create_app
from app.services.repository import create_tables
from app.services.stock_service import StockService

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")


class FakeTicker:
    """Mimics the parts of yfinance.Ticker we use."""

    def __init__(self, info=None, net_income=None, news=None, calendar=None, raise_on_info=None):
        self._info = info or {}
        self._net_income = net_income or {}
        self.news = news or []
        self.calendar = calendar or {}
        self._raise = raise_on_info

    @property
    def info(self):
        if self._raise:
            raise self._raise
        return self._info

    @property
    def income_stmt(self):
        if not self._net_income:
            return pd.DataFrame()
        cols = [pd.Timestamp(d) for d in self._net_income]
        return pd.DataFrame([list(self._net_income.values())], index=["Net Income"], columns=cols)

    def history(self, period="1y", interval="1wk"):
        idx = pd.to_datetime(["2026-01-02", "2026-01-09"])
        return pd.DataFrame({"Close": [100.0, 105.5]}, index=idx)


FAKE_DATA = {
    "AAPL": FakeTicker(
        info={"longName": "Apple Inc.", "currentPrice": 200.0, "trailingPE": 30.0,
              "industry": "Consumer Electronics", "sector": "Technology",
              "targetMeanPrice": 230.0, "recommendationKey": "buy"},
        net_income={"2025-09-30": 112_000_000_000, "2024-09-30": 94_000_000_000},
        news=[{"content": {"title": "Apple news", "canonicalUrl": {"url": "https://x.com/a"},
                           "provider": {"displayName": "Reuters"}, "pubDate": "2026-12-01T10:00:00Z"}}],
    ),
    "NVDA": FakeTicker(
        info={"longName": "NVIDIA", "currentPrice": 150.0, "trailingPE": 50.0,
              "industry": "Semiconductors", "sector": "Technology"},
        net_income={"2026-01-31": 72_000_000_000, "2025-01-31": 30_000_000_000},
    ),
    "TSLA": FakeTicker(
        info={"longName": "Tesla", "currentPrice": 400.0, "trailingPE": 180.0,
              "industry": "Auto Manufacturers", "sector": "Consumer Cyclical"},
        net_income={"2025-12-31": 4_000_000_000, "2024-12-31": 7_000_000_000},
    ),
    "PFE": FakeTicker(
        info={"longName": "Pfizer", "currentPrice": 25.0, "trailingEps": 2.5,
              "industry": "Drug Manufacturers", "sector": "Healthcare"},
        net_income={"2025-12-31": 8_000_000_000, "2024-12-31": 2_000_000_000},
    ),
}


def fake_factory(symbol):
    return FAKE_DATA.get(symbol, FakeTicker(info={"trailingPegRatio": None}))


@pytest.fixture
def stock_service():
    return StockService(ticker_factory=fake_factory, cache_ttl=0)


@pytest.fixture
def dynamodb():
    with mock_aws():
        resource = boto3.resource("dynamodb", region_name="us-east-1")
        create_tables(resource, "Users", "Favorites")
        yield resource


@pytest.fixture
def app(dynamodb, stock_service):
    return create_app(
        {"TESTING": True, "SECRET_KEY": "test-secret-that-is-at-least-32-bytes-long", "USERS_TABLE": "Users", "FAVORITES_TABLE": "Favorites"},
        dynamodb=dynamodb,
        stock_service=stock_service,
    )


@pytest.fixture
def client(app):
    return app.test_client()


def _register(client, username="andre", password="password123"):
    resp = client.post("/api/auth/register", json={"username": username, "password": password})
    return {"Authorization": f"Bearer {resp.get_json()['token']}"}


@pytest.fixture
def auth(client):
    return _register(client)


@pytest.fixture
def register(client):
    return lambda username: _register(client, username)
