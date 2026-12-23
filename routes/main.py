"""Public landing page routes."""

from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)


@main_bp.route("/", methods=["GET"])
def index():
    """Render the trauma-informed SHAKTIKAVACH home page."""
    return render_template("index.html")
