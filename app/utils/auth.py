from functools import wraps
from flask import session, redirect, url_for, flash

def user_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("user_logged_in"):
            flash("Please login to continue", "warning")
            return redirect(url_for("user.login"))
        return f(*args, **kwargs)
    return decorated_function


def vendor_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("vendor_logged_in"):
            flash("Please login as vendor", "warning")
            return redirect(url_for("vendor.login"))
        return f(*args, **kwargs)
    return decorated_function


def admin_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            flash("Please login as admin", "warning")
            return redirect(url_for("admin.login"))
        return f(*args, **kwargs)
    return decorated_function
