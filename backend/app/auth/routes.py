import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from sqlalchemy import or_
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, limiter
from app.users.models import TokenBlocklist, User


auth_bp = Blueprint("auth", __name__)


def _error(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def _normalize_email(value):
    return value.strip().lower() if isinstance(value, str) and value.strip() else None


def _normalize_phone(value):
    if not isinstance(value, str) or not value.strip():
        return None
    phone = re.sub(r"[\s()\-]", "", value.strip())
    return phone if re.fullmatch(r"\+?[0-9]{8,15}", phone) else None


def _issue_tokens(user):
    claims = {"role": user.role}
    return {
        "access_token": create_access_token(identity=str(user.id), additional_claims=claims),
        "refresh_token": create_refresh_token(identity=str(user.id), additional_claims=claims),
        "token_type": "Bearer",
        "expires_in": 900,
    }


def _revoke_jwt(payload):
    db.session.add(
        TokenBlocklist(
            jti=payload["jti"],
            token_type=payload["type"],
            user_id=int(payload["sub"]),
        )
    )


@auth_bp.post("/register")
@limiter.limit("5 per minute")
def register():
    data = request.get_json(silent=True) or {}
    email = _normalize_email(data.get("email"))
    phone = _normalize_phone(data.get("phone"))
    password = data.get("password")

    if not email and not phone:
        return _error("validation_error", "ایمیل یا شماره موبایل الزامی است.", 400)
    if email and (len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)):
        return _error("validation_error", "ایمیل معتبر نیست.", 400)
    if data.get("phone") and not phone:
        return _error("validation_error", "شماره موبایل معتبر نیست.", 400)
    if not isinstance(password, str) or len(password) < 10 or len(password) > 128:
        return _error("validation_error", "رمز عبور باید بین ۱۰ تا ۱۲۸ کاراکتر باشد.", 400)

    conditions = []
    if email:
        conditions.append(User.email == email)
    if phone:
        conditions.append(User.phone == phone)
    if db.session.query(User.id).filter(or_(*conditions)).first():
        return _error("account_exists", "حسابی با این ایمیل یا شماره موبایل وجود دارد.", 409)

    user = User(
        email=email,
        phone=phone,
        password_hash=generate_password_hash(password, method="scrypt"),
    )
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "ثبت‌نام با موفقیت انجام شد.", "user": user.to_public_dict()}), 201


@auth_bp.post("/login")
@limiter.limit("10 per minute")
def login():
    data = request.get_json(silent=True) or {}
    identifier = data.get("identifier")
    password = data.get("password")
    if not isinstance(identifier, str) or not identifier.strip() or not isinstance(password, str):
        return _error("validation_error", "شناسه ورود و رمز عبور الزامی است.", 400)

    raw_identifier = identifier.strip()
    email_identifier = _normalize_email(raw_identifier)
    phone_identifier = _normalize_phone(raw_identifier)
    conditions = []
    if email_identifier:
        conditions.append(User.email == email_identifier)
    if phone_identifier:
        conditions.append(User.phone == phone_identifier)
    user = User.query.filter(or_(*conditions)).first() if conditions else None
    if not user or not user.is_active or not check_password_hash(user.password_hash, password):
        return _error("invalid_credentials", "اطلاعات ورود صحیح نیست.", 401)

    response = _issue_tokens(user)
    response["user"] = user.to_public_dict()
    return jsonify(response), 200


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    current = get_jwt()
    user = db.session.get(User, int(get_jwt_identity()))
    if not user or not user.is_active:
        return _error("user_not_found", "کاربر پیدا نشد.", 404)

    # Rotate refresh tokens: a used refresh token cannot be reused.
    _revoke_jwt(current)
    db.session.commit()
    return jsonify(_issue_tokens(user)), 200


@auth_bp.post("/logout")
@jwt_required()
def logout():
    data = request.get_json(silent=True) or {}
    refresh_token = data.get("refresh_token")
    if not isinstance(refresh_token, str) or not refresh_token:
        return _error("validation_error", "ارسال refresh_token الزامی است.", 400)

    try:
        refresh_payload = decode_token(refresh_token)
    except Exception:
        return _error("invalid_refresh_token", "توکن تمدید معتبر نیست.", 400)

    user_id = int(get_jwt_identity())
    if refresh_payload.get("type") != "refresh" or int(refresh_payload.get("sub", -1)) != user_id:
        return _error("invalid_refresh_token", "توکن تمدید معتبر نیست.", 400)

    current = get_jwt()
    _revoke_jwt(current)
    _revoke_jwt(refresh_payload)
    db.session.commit()
    return jsonify({"message": "با موفقیت خارج شدید."}), 200


@auth_bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(User, int(get_jwt_identity()))
    if not user or not user.is_active:
        return _error("user_not_found", "کاربر پیدا نشد.", 404)
    return jsonify({"user": user.to_public_dict()}), 200
