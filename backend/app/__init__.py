"""Flask app factory."""
from __future__ import annotations

import logging

from flask import Flask, jsonify
from flask_cors import CORS

from .config import Config
from .services.repository import FavoritesRepository, UserRepository, make_resource
from .services.stock_service import InvalidTickerError, StockDataError, StockNotFoundError, StockService


def create_app(config: type | dict | None = None, *, dynamodb=None, stock_service=None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if isinstance(config, dict):
        app.config.update(config)
    elif config is not None:
        app.config.from_object(config)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    CORS(app, origins=app.config["CORS_ORIGINS"])

    resource = dynamodb or make_resource(app.config["DYNAMODB_ENDPOINT"], app.config["AWS_REGION"])
    app.extensions["users"] = UserRepository(resource, app.config["USERS_TABLE"])
    app.extensions["favorites"] = FavoritesRepository(resource, app.config["FAVORITES_TABLE"])
    if stock_service is None:
        if app.config.get("USE_MOCK_DATA"):
            from .services.mock_data import mock_factory

            app.logger.warning("USE_MOCK_DATA is on: serving sample data, not live prices")
            stock_service = StockService(ticker_factory=mock_factory, cache_ttl=app.config["CACHE_TTL_SECONDS"])
        else:
            stock_service = StockService(cache_ttl=app.config["CACHE_TTL_SECONDS"])
    app.extensions["stocks"] = stock_service

    from .routes import auth_routes, favorite_routes, stock_routes

    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(stock_routes.bp)
    app.register_blueprint(favorite_routes.bp)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    @app.errorhandler(StockNotFoundError)
    def not_found(exc):
        return jsonify(error=str(exc) or "Ticker not found"), 404

    @app.errorhandler(InvalidTickerError)
    def bad_ticker(exc):
        return jsonify(error=str(exc)), 400

    @app.errorhandler(StockDataError)
    def upstream(exc):
        return jsonify(error=str(exc)), 502

    @app.errorhandler(404)
    def route_404(_):
        return jsonify(error="Not found"), 404

    @app.errorhandler(500)
    def server_error(_):
        return jsonify(error="Something went wrong on our end"), 500

    return app
