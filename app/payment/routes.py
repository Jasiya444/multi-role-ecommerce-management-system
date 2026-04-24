from flask import Blueprint, render_template, request, jsonify
from app.stripe_service import create_payment_intent
from app.models import Orders
from app.config import STRIPE_PUBLIC_KEY

payment_bp = Blueprint("payment", __name__, url_prefix="/payment")


@payment_bp.route("/checkout/<int:order_id>")
def checkout(order_id):
    order = Orders.query.get_or_404(order_id)

    return render_template(
        "user/stripe_checkout.html",
        order=order,
        stripe_key=STRIPE_PUBLIC_KEY
    )


@payment_bp.route("/create-payment-intent", methods=["POST"])
def create_payment():
    data = request.get_json()
    order_id = data.get("order_id")

    order = Orders.query.get_or_404(order_id)

    intent = create_payment_intent(order.total_amount, order.id)

    return jsonify({
        "client_secret": intent.client_secret
    })