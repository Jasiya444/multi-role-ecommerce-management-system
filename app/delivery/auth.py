from functools import wraps
from flask import session, redirect, url_for, flash
from app.models import DeliveryBoyDetails


def delivery_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'delivery_boy_id' not in session:
            flash("Please login as delivery partner", "danger")
            return redirect(url_for('delivery.delivery_login'))
        return f(*args, **kwargs)
    return decorated_function
