from flask import Blueprint, current_app, jsonify

from ..auth import require_auth

bp = Blueprint("stocks", __name__, url_prefix="/api/stocks")


def _svc():
    return current_app.extensions["stocks"]


@bp.get("/<symbol>")
@require_auth
def summary(symbol):
    """Search result: P/E, growth rate, PEG and Lynch check."""
    return jsonify(_svc().get_summary(symbol))


@bp.get("/<symbol>/detail")
@require_auth
def detail(symbol):
    """In-depth mode: analyst targets, next earnings, peers, 1y price history."""
    return jsonify(_svc().get_detail(symbol))


@bp.get("/<symbol>/news")
@require_auth
def news(symbol):
    return jsonify(_svc().get_news(symbol))
