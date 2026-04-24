from flask import Blueprint, request, redirect, url_for, flash
from app.extensions import db
from app.models import Orders, OrderStatusLog
from functools import wraps
from flask import session

admin_order_bp = Blueprint("admin_orders", __name__, url_prefix="/admin/orders")

# ------------------------
# ADMIN AUTH DECORATOR
# ------------------------
def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("admin.login"))
        return func(*args, **kwargs)
    return wrapper

# ------------------------
# UPDATE ORDER STATUS
# ------------------------
@admin_order_bp.route("/update-status/<int:order_id>", methods=["POST"])
@admin_required
def update_order_status(order_id):
    order_status = request.form.get("order_status")
    payment_status = request.form.get("payment_status")
    admin_id = session["admin_id"]

    order = Orders.query.get_or_404(order_id)

    old_status = order.order_status

    # update
    order.order_status = order_status
    order.payment_status = payment_status
    db.session.commit()

    # log
    log = OrderStatusLog(
        order_id=order.id,
        old_status=old_status,
        new_status=order_status,
        changed_by=admin_id,
        changer_role="admin"
    )
    db.session.add(log)
    db.session.commit()

    flash("Order updated successfully", "success")
    return redirect(url_for("admin.orders_list"))
