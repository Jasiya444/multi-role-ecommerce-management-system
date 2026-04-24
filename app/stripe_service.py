import stripe
from app.config import STRIPE_SECRET_KEY
from app.extensions import db
from app.models import PaymentTransaction

stripe.api_key = STRIPE_SECRET_KEY


def create_payment_intent(amount, order_id):
    # ---------------------------
    # Create Stripe PaymentIntent
    # ---------------------------
    intent = stripe.PaymentIntent.create(
        amount=int(amount * 100),  # INR → paise
        currency="inr",
        automatic_payment_methods={"enabled": True},
        metadata={
            "order_id": str(order_id)
        }
    )

    # ---------------------------
    # Save transaction (PRE-PAYMENT)
    # ---------------------------
    txn = PaymentTransaction(
        order_id=order_id,
        gateway="stripe",
        transaction_id=None,                 # not yet generated
        payment_intent_id=intent.id,
        payment_method="card",               # ✅ REQUIRED
        amount=amount,
        currency="INR",
        payment_status="created",
        gateway_response=intent
    )
    db.session.add(txn)
    db.session.commit()

    return intent