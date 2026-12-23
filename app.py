"""Flask application factory and entrypoint for SHAKTIKAVACH."""

import datetime
import os

from flask import Flask, render_template

from config import Config
from extensions import db
from models import CATEGORIES
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.complaints import complaints_bp
from routes.main import main_bp
from security import add_security_headers, current_admin, current_user, get_csrf_token, validate_csrf
from seed import seed_database


def create_app(config_object=Config) -> Flask:
    """Create and configure the SHAKTIKAVACH Flask application."""
    flask_kwargs = {"instance_relative_config": True}
    if getattr(config_object, "IS_VERCEL", False):
        flask_kwargs["instance_path"] = "/tmp/shaktikavach_instance"

    app = Flask(__name__, **flask_kwargs)
    app.config.from_object(config_object)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(complaints_bp)
    app.register_blueprint(admin_bp)

    app.before_request(validate_csrf)
    app.after_request(add_security_headers)

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": get_csrf_token,
            "active_user": current_user(),
            "active_admin": current_admin(),
        }

    @app.errorhandler(404)
    def not_found_error(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.errorhandler(413)
    def file_too_large(_error):
        return (
            render_template(
                "submit.html",
                categories=CATEGORIES,
                today=datetime.date.today().isoformat(),
                user=current_user(),
                form_data={
                    "anonymous": "yes",
                    "reporter_name": "",
                    "category": "",
                    "incident_date": "",
                    "location": "",
                    "description": "",
                    "evidence_text": "",
                },
                error_banner="Uploaded file exceeds the 10 MB size limit. Please choose a smaller file.",
            ),
            413,
        )

    with app.app_context():
        db.create_all()
        if app.config.get("SEED_ON_STARTUP", True):
            seed_database()

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="127.0.0.1", port=port, debug=debug)
