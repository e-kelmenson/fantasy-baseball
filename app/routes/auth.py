from flask import Blueprint, render_template, request, flash, redirect, url_for
from .. import db, limiter
from ..models import User
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, login_required, logout_user, current_user

auth_bp = Blueprint('auth', __name__)

@auth_bp.route("/login", methods=['GET', 'POST'])
@limiter.limit("10 per minute; 50 per hour", methods=['POST'])  # Limit login attempts 
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            flash("Please enter your email and password.", category="error")
        else:
            user = User.query.filter_by(email=email).first()

            if user is None or not check_password_hash(user.password, password):
                flash("Email or password is incorrect.", category="error")
            else:
                flash("Logged in successfully!", category='success')
                login_user(user, remember=True)
                return redirect(url_for("home"))

    return render_template("login.html", user=current_user)


@auth_bp.route("/logout", methods=['POST'])
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@auth_bp.route("/sign-up", methods=['GET', 'POST'])
@limiter.limit("5 per minute; 20 per hour", methods=["POST"])
def sign_up():
    if request.method == 'POST':
        email = (request.form.get("email") or "").strip().lower()
        first_name = (request.form.get("firstName") or "").strip()
        password1 = request.form.get("password1") or ""
        password2 = request.form.get("password2") or ""

        if not email or not first_name or not password1 or not password2:
            flash("Please fill out all fields.", category="error")
        elif len(email) < 4:
            flash("Email must be at least 4 characters.", category="error")
        elif len(email) > 150:
            flash("Email must be at most 150 characters.", category="error")
        elif len(first_name) < 2:
            flash("First name must be at least 2 characters.", category="error")
        elif len(first_name) > 150:
            flash("First name must be at most 150 characters.", category="error")
        elif password1 != password2:
            flash("Passwords do not match. Please try again.", category="error")
        elif len(password1) < 10:
            flash("Password must be at least 10 characters.", category="error")
        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists. Please log in.", category="error")

        else:
            new_user = User(
                email=email, 
                first_name=first_name, 
                password=generate_password_hash(password1, method='pbkdf2:sha256'),
            )
            db.session.add(new_user)
            db.session.commit()
            flash("Account created successfully!", category="success")
            login_user(new_user, remember=True)
            return redirect(url_for("home"))
    return render_template("signup.html", user=current_user)