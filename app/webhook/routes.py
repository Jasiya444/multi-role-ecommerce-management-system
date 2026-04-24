from flask import Blueprint, request, jsonify
import stripe
import random
from datetime import datetime
from app.config import STRIPE_WEBHOOK_SECRET, STRIPE_SECRET_KEY
from app.extensions import db
from app.models import Orders, PaymentTransaction, DeliveryBoyDetails, DeliveryTracking, OrderItem, Product

stripe.api_key = STRIPE_SECRET_KEY
webhook_bp = Blueprint("webhook", __name__)

@webhook_bp.route("/stripe/webhook", methods=["POST"])
def stripe_webhook():
    payload = request.data
    sig_header = request.headers.get("Stripe-Signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    # 1. PAYMENT SUCCESS
    if event["type"] == "payment_intent.succeeded":
        data = event["data"]["object"]
        payment_intent_id = data["id"]
        order_id = data.get("metadata", {}).get("order_id")

        if order_id:
            order = Orders.query.get(int(order_id))
            
            # --- FIX: Only process if not already paid ---
            if order and order.payment_status != "paid":
                order.payment_status = "paid"
                order.order_status = "confirmed"

                # Reduce Stock
                order_items = OrderItem.query.filter_by(order_id=order.id).all()
                for item in order_items:
                    product = Product.query.get(item.product_id)
                    if product:
                        product.stock_quantity -= item.quantity

                # Update Transaction record
                txn = PaymentTransaction.query.filter_by(payment_intent_id=payment_intent_id).first()
                if txn:
                    txn.payment_status = "paid"
                
                db.session.commit()

    # 2. PAYMENT FAILED
    elif event["type"] == "payment_intent.payment_failed":
        data = event["data"]["object"]
        order_id = data.get("metadata", {}).get("order_id")
        error_msg = data.get("last_payment_error", {}).get("message", "Declined")

        if order_id:
            order = Orders.query.get(int(order_id))
            if order:
                # We keep it as 'failed' so the user sees the 'Retry' button
                order.payment_status = "failed"
                order.order_status = "payment_failed" 
            
            txn = PaymentTransaction.query.filter_by(payment_intent_id=data["id"]).first()
            if txn:
                txn.payment_status = "failed"
                txn.gateway_response = error_msg
            
            db.session.commit()

    return jsonify({"status": "success"}), 200