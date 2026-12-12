from flask import Flask, jsonify
from dotenv import load_dotenv

from config import Config
from app.extensions import db, jwt, limiter, migrate


def create_app(config_class=Config):
    load_dotenv()
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)

    # Import models so Flask-Migrate can discover them.
    from app.users.models import User  # noqa: F401
    from app.auth.routes import auth_bp

    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")

    @app.get("/api/v1/health")
    def health():
        return jsonify({"status": "ok", "service": "store-api"}), 200

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": {"code": "not_found", "message": "مسیر موردنظر پیدا نشد."}}), 404

    return app
