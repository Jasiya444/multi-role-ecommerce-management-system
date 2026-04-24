from flask import render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db
from app.models import UserData
from app.user import user_bp
@user_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = UserData.query.filter_by(email=email, status=1).first()

        if user and check_password_hash(user.password, password):
            session["user_logged_in"] = True   # ✅ ADD THIS
            session["user_id"] = user.id
            session["user_name"] = user.name

            flash("Login successful", "success")
            return redirect(url_for("user.product_list"))

        flash("Invalid email or password", "danger")

    return render_template("user/login.html")


@user_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        # Pulling data from the form
        name = request.form.get("name")
        email = request.form.get("email")
        contact = request.form.get("contact")  # Matches HTML name="contact"
        password = request.form.get("password")

        # Create new user object
        new_user = UserData(
            name=name,
            email=email,
            contact_number=contact,  # Storing the 'contact' variable here
            password=generate_password_hash(password),
            status=1 # Ensuring user is active
        )
        
        try:
            db.session.add(new_user)
            db.session.commit()
            flash("Account created successfully! Please login.", "success")
            return redirect(url_for("user.login"))
        except Exception as e:
            db.session.rollback()
            flash("Error creating account. Email might already exist.", "danger")
            return redirect(url_for("user.signup"))

    return render_template("user/signup.html")
@user_bp.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for("user.login"))

