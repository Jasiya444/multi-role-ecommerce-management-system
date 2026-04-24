from flask import Blueprint, render_template, session, redirect, url_for, abort
from functools import wraps
from app.extensions import db
from app.models import (Orders, OrderItem, Product, ProductImages, UserAddress, 
                        Country, State, City, DeliveryTracking, DeliveryBoyDetails)

user_orders_bp = Blueprint("user_orders", __name__, url_prefix="/user")

def user_login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("user.login")) # Ensure this points to your login route
        return func(*args, **kwargs)
    return wrapper

@user_orders_bp.route("/orders")
@user_login_required
def my_orders():
    user_id = session["user_id"]
    orders = db.session.query(Orders).filter(
        Orders.user_id == user_id, Orders.status == 1
    ).order_by(Orders.created_at.desc()).all()
    return render_template("user/my_orders.html", orders=orders)

@user_orders_bp.route("/order/<int:order_id>")
@user_login_required
def order_detail(order_id):
    user_id = session["user_id"]
    
    # Fetch Order + Address + Locations joined
    order_data = db.session.query(
        Orders, UserAddress, Country.name, State.name, City.name
    ).outerjoin(
        UserAddress, Orders.address_id == UserAddress.id
    ).outerjoin(
        Country, UserAddress.country == Country.id
    ).outerjoin(
        State, UserAddress.state == State.id
    ).outerjoin(
        City, UserAddress.city == City.id
    ).filter(
        Orders.id == order_id, Orders.user_id == user_id
    ).first()

    if not order_data:
        abort(404)

    order, address, country, state, city = order_data
    
    # Fetch Items (Using image_front_display for consistency across app)
    items = db.session.query(OrderItem, Product, ProductImages).join(
        Product, OrderItem.product_id == Product.id
    ).outerjoin(
        ProductImages, (ProductImages.product_id == Product.id) & (ProductImages.image_front_display == 1)
    ).filter(OrderItem.order_id == order_id).all()

    # =========================
    # TRACKING LOGIC
    # =========================
    status_order = {
        "placed": 1,
        "confirmed": 2,
        "packed": 3,
        "assigned": 4,
        "shipped": 5,
        "out_for_delivery": 6,
        "delivered": 7
    }

    # Use the highest item_status among order items to reflect overall progress
    item_statuses = [ (item.item_status or "placed").lower() for item, _, _ in items ]
    tracking_status = max(item_statuses, key=lambda x: status_order.get(x, 0), default="placed")

    # Fetch delivery boy if assigned
    delivery_tracking = DeliveryTracking.query.filter_by(order_id=order.id).first()
    delivery_boy = None
    if delivery_tracking:
        delivery_boy = DeliveryBoyDetails.query.get(delivery_tracking.delivery_boy_id)

    return render_template(
        "user/order_detail.html",
        order=order,
        address=address,
        location={'country': country, 'state': state, 'city': city},
        items=items,
        tracking_status=tracking_status,   # 🔥 Pass to template
        delivery_boy=delivery_boy           # Optional: show delivery partner
    )