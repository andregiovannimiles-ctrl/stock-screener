import pytest

from app.services.repository import FavoritesRepository, UserExistsError, UserRepository


def test_create_and_get_user(dynamodb):
    users = UserRepository(dynamodb, "Users")
    users.create("andre", "hash")
    assert users.get("andre")["password_hash"] == "hash"
    assert users.get("nobody") is None


def test_duplicate_user_rejected(dynamodb):
    users = UserRepository(dynamodb, "Users")
    users.create("andre", "hash")
    with pytest.raises(UserExistsError):
        users.create("andre", "other")


@pytest.fixture
def favs(dynamodb):
    repo = FavoritesRepository(dynamodb, "Favorites")
    repo.add("andre", "AAPL", "Apple", "Consumer Electronics", "Technology")
    repo.add("andre", "TSLA", "Tesla", "Auto Manufacturers", "Consumer Cyclical")
    repo.add("andre", "F", "Ford", "Auto Manufacturers", "Consumer Cyclical")
    repo.add("brock", "GM", "GM", "Auto Manufacturers", "Consumer Cyclical")
    return repo


def test_favorites_are_per_user(favs):
    assert {f["symbol"] for f in favs.list_for_user("andre")} == {"AAPL", "TSLA", "F"}
    assert {f["symbol"] for f in favs.list_for_user("brock")} == {"GM"}


def test_filter_by_industry_uses_gsi(favs):
    autos = favs.list_for_user("andre", "Auto Manufacturers")
    assert {f["symbol"] for f in autos} == {"TSLA", "F"}
    assert favs.list_for_user("andre", "Healthcare") == []


def test_industries_for_user(favs):
    assert favs.industries_for_user("andre") == ["Auto Manufacturers", "Consumer Electronics"]


def test_list_by_industry_across_users(favs):
    assert {f["symbol"] for f in favs.list_by_industry("Auto Manufacturers")} == {"TSLA", "F", "GM"}


def test_remove(favs):
    assert favs.remove("andre", "AAPL") is True
    assert favs.remove("andre", "AAPL") is False


def test_re_adding_is_idempotent(favs):
    favs.add("andre", "AAPL", "Apple", "Consumer Electronics", "Technology")
    assert len(favs.list_for_user("andre")) == 3
