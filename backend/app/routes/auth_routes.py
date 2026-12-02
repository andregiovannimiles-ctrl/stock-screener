import re

from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from ..auth import create_token, require_auth
from ..services.repository import UserExistsError

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,30}$")


def _credentials():
    body = request.get_json(silent=True) or {}
    return (body.get("username") or "").strip().lower(), body.get("password") or ""


@bp.post("/register")
def register():
    username, password = _credentials()
    if not USERNAME_RE.match(username):
        return jsonify(error="Username must be 3-30 letters, numbers, _ . or -"), 400
    if len(password) < 8:
        return jsonify(error="Password must be at least 8 characters"), 400
    try:
        current_app.extensions["users"].create(username, generate_password_hash(password))
    except UserExistsError:
        return jsonify(error="That username is taken"), 409
    return jsonify(token=create_token(username), username=username), 201


@bp.post("/login")
def login():
    username, password = _credentials()
    user = current_app.extensions["users"].get(username)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify(error="Invalid username or password"), 401
    return jsonify(token=create_token(username), username=username)


@bp.get("/me")
@require_auth
def me():
    return jsonify(username=g.user)
