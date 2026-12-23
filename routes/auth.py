"""User registration, login, logout, and personal portal routes."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from extensions import db
from models import Complaint, User
from security import current_user, login_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new user account with unique username validation and password hashing."""
    if current_user() is not None:
        return redirect(url_for("auth.portal"))

    form_data = {"username": "", "name": ""}

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        form_data = {"username": username, "name": name}

        if not username or not name or not password:
            flash("Please complete all required fields.", "error")
            return render_template("register.html", form_data=form_data), 400

        if len(username) < 3:
            flash("Username must be at least 3 characters long.", "error")
            return render_template("register.html", form_data=form_data), 400

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("register.html", form_data=form_data), 400

        if password != confirm_password:
            flash("Passwords do not match. Please re-enter them.", "error")
            return render_template("register.html", form_data=form_data), 400

        existing = db.session.execute(
            db.select(User).where(User.username == username)
        ).scalar_one_or_none()
        if existing is not None:
            flash("Username already exists!", "error")
            return render_template("register.html", form_data=form_data), 409

        user = User(username=username, name=name)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Registration successful! You can now log in safely.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing individual user."""
    if current_user() is not None:
        return redirect(url_for("auth.portal"))

    username_val = ""

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        username_val = username

        user = db.session.execute(
            db.select(User).where(User.username == username)
        ).scalar_one_or_none()

        if user is None or not user.check_password(password):
            flash("Invalid username or password!", "error")
            return render_template("login.html", username=username_val), 401

        session["user_id"] = user.id
        session["user_name"] = user.name
        flash(f"Welcome, {user.name}", "success")
        return redirect(url_for("auth.portal"))

    return render_template("login.html", username=username_val)


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Clear the active user session while leaving any separate admin session intact."""
    session.pop("user_id", None)
    session.pop("user_name", None)
    flash("You have been logged out safely.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/portal", methods=["GET"])
@login_required
def portal():
    """Render the logged-in user's personal portal with quick actions and non-anonymous reports."""
    user = current_user()
    user_complaints = db.session.execute(
        db.select(Complaint)
        .where(Complaint.user_id == user.id)
        .order_by(Complaint.submitted_date.desc(), Complaint.id.desc())
    ).scalars().all()
    return render_template("portal.html", user=user, complaints=user_complaints)
