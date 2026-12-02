def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


class TestAuth:
    def test_register_and_login(self, client):
        r = client.post("/api/auth/register", json={"username": "Andre", "password": "password123"})
        assert r.status_code == 201 and r.get_json()["username"] == "andre"
        r = client.post("/api/auth/login", json={"username": "andre", "password": "password123"})
        assert r.status_code == 200 and r.get_json()["token"]

    def test_wrong_password(self, client, auth):
        r = client.post("/api/auth/login", json={"username": "andre", "password": "nope-nope"})
        assert r.status_code == 401

    def test_duplicate_username(self, client, auth):
        r = client.post("/api/auth/register", json={"username": "andre", "password": "password123"})
        assert r.status_code == 409

    def test_validation(self, client):
        assert client.post("/api/auth/register", json={"username": "a", "password": "password123"}).status_code == 400
        assert client.post("/api/auth/register", json={"username": "andre", "password": "short"}).status_code == 400

    def test_protected_route_requires_token(self, client):
        assert client.get("/api/stocks/AAPL").status_code == 401
        bad = {"Authorization": "Bearer garbage"}
        assert client.get("/api/stocks/AAPL", headers=bad).status_code == 401

    def test_me(self, client, auth):
        assert client.get("/api/auth/me", headers=auth).get_json() == {"username": "andre"}


class TestStocks:
    def test_search(self, client, auth):
        data = client.get("/api/stocks/nvda", headers=auth).get_json()
        assert data["symbol"] == "NVDA"
        assert data["growth_rate"] == 140.0
        assert data["pe_ratio"] == 50.0
        assert data["lynch_pass"] is True

    def test_not_found_returns_404_with_message(self, client, auth):
        r = client.get("/api/stocks/ZZZZZ", headers=auth)
        assert r.status_code == 404
        assert "not found" in r.get_json()["error"].lower()

    def test_invalid_symbol_400(self, client, auth):
        assert client.get("/api/stocks/BAD$$", headers=auth).status_code == 400

    def test_detail_and_news(self, client, auth):
        assert client.get("/api/stocks/AAPL/detail", headers=auth).get_json()["analyst"]["target_mean"] == 230.0
        assert client.get("/api/stocks/AAPL/news", headers=auth).get_json()[0]["title"] == "Apple news"


class TestFavorites:
    def test_add_list_filter_remove(self, client, auth):
        for sym in ["AAPL", "TSLA", "NVDA"]:
            assert client.post("/api/favorites", json={"symbol": sym}, headers=auth).status_code == 201

        data = client.get("/api/favorites", headers=auth).get_json()
        assert {f["symbol"] for f in data["favorites"]} == {"AAPL", "TSLA", "NVDA"}
        assert data["industries"] == ["Auto Manufacturers", "Consumer Electronics", "Semiconductors"]
        tsla = next(f for f in data["favorites"] if f["symbol"] == "TSLA")
        assert tsla["pe_ratio"] == 180.0 and tsla["growth_rate"] == -42.86

        filtered = client.get("/api/favorites?industry=Semiconductors", headers=auth).get_json()
        assert [f["symbol"] for f in filtered["favorites"]] == ["NVDA"]

        assert client.get("/api/favorites/symbols", headers=auth).get_json() == {"symbols": ["AAPL", "NVDA", "TSLA"]}

        assert client.delete("/api/favorites/AAPL", headers=auth).status_code == 204
        assert client.delete("/api/favorites/AAPL", headers=auth).status_code == 404

    def test_cannot_favorite_unknown_ticker(self, client, auth):
        assert client.post("/api/favorites", json={"symbol": "ZZZZZ"}, headers=auth).status_code == 404

    def test_users_only_see_their_own(self, client, auth, register):
        client.post("/api/favorites", json={"symbol": "AAPL"}, headers=auth)
        other = register("brock")
        client.post("/api/favorites", json={"symbol": "PFE"}, headers=other)
        mine = client.get("/api/favorites", headers=auth).get_json()["favorites"]
        theirs = client.get("/api/favorites", headers=other).get_json()["favorites"]
        assert [f["symbol"] for f in mine] == ["AAPL"]
        assert [f["symbol"] for f in theirs] == ["PFE"]


def test_mock_data_mode(dynamodb):
    from app import create_app

    app = create_app({"TESTING": True, "SECRET_KEY": "x" * 40, "USE_MOCK_DATA": True,
                      "USERS_TABLE": "Users", "FAVORITES_TABLE": "Favorites"}, dynamodb=dynamodb)
    c = app.test_client()
    token = c.post("/api/auth/register", json={"username": "demo", "password": "password123"}).get_json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    assert c.get("/api/stocks/NVDA", headers=h).get_json()["lynch_pass"] is True
    assert c.get("/api/stocks/NOPE", headers=h).status_code == 404
    assert len(c.get("/api/stocks/F/detail", headers=h).get_json()["price_history"]) == 52
