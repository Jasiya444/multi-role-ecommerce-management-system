from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.extensions import db
from app.models import Orders, DeliveryBoyDetails, DeliveryTracking
from functools import wraps

admin_delivery_bp = Blueprint("admin_delivery", __name__, url_prefix="/admin/delivery")

def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("admin.login"))
        return func(*args, **kwargs)
    return wrapper


@admin_delivery_bp.route("/assign/<int:order_id>", methods=["GET", "POST"])
@admin_required
def assign_delivery(order_id):
    order = Orders.query.get_or_404(order_id)
    boys = DeliveryBoyDetails.query.filter_by(status=1).all()

    if request.method == "POST":
        boy_id = request.form.get("delivery_boy_id")

        track = DeliveryTracking(
            order_id=order.id,
            delivery_boy_id=boy_id,
            status="assigned"
        )
        db.session.add(track)
        db.session.commit()

        flash("Delivery boy assigned successfully", "success")
        return redirect(url_for("admin.orders"))

    return render_template("admin/assign_delivery.html", order=order, boys=boys)
