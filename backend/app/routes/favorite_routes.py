from flask import Blueprint, current_app, g, jsonify, request

from ..auth import require_auth
from ..services.stock_service import normalize_ticker

bp = Blueprint("favorites", __name__, url_prefix="/api/favorites")


def _favs():
    return current_app.extensions["favorites"]


@bp.get("")
@require_auth
def list_favorites():
    """Current user's favorites with live metrics. ?industry=X filters via the GSI."""
    industry = (request.args.get("industry") or "").strip() or None
    favorites = _favs().list_for_user(g.user, industry)
    live = current_app.extensions["stocks"].get_many([f["symbol"] for f in favorites])
    items = []
    for fav in favorites:
        data = live.get(fav["symbol"], {})
        # stored industry wins so filtering stays consistent with the GSI
        items.append({**data, "symbol": fav["symbol"], "name": data.get("name") or fav.get("name"),
                      "industry": fav["industry"], "sector": fav.get("sector"), "added_at": fav.get("added_at")})
    return jsonify(favorites=items, industries=_favs().industries_for_user(g.user))


@bp.get("/industries")
@require_auth
def industries():
    return jsonify(industries=_favs().industries_for_user(g.user))


@bp.get("/symbols")
@require_auth
def symbols():
    """Cheap list of favorited symbols (no market data) so pages can show the star state."""
    return jsonify(symbols=sorted(f["symbol"] for f in _favs().list_for_user(g.user)))


@bp.post("")
@require_auth
def add_favorite():
    body = request.get_json(silent=True) or {}
    symbol = normalize_ticker(body.get("symbol", ""))
    # Look the stock up server-side so the industry we store is trustworthy
    # (and so you can't favorite a ticker that doesn't exist).
    stock = current_app.extensions["stocks"].get_summary(symbol)
    item = _favs().add(g.user, symbol, stock["name"], stock["industry"], stock["sector"])
    return jsonify(item), 201


@bp.delete("/<symbol>")
@require_auth
def remove_favorite(symbol):
    symbol = normalize_ticker(symbol)
    if not _favs().remove(g.user, symbol):
        return jsonify(error=f"{symbol} is not in your favorites"), 404
    return "", 204
