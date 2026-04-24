from flask import render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from app.delivery import delivery_bp
from app.delivery.auth import delivery_login_required
from app import db
from decimal import Decimal
from sqlalchemy import func
from datetime import datetime
from app.models import (
    Orders,
    DeliveryBoyDetails,
    DeliveryTracking,
    DeliveryBoyPayments,
    UserData,
    UserAddress,
    OrderItem,
    Product,
    Country,  # Add this
    State,    # Add this
    City      # Add this
)

# =====================================================
# LOGIN & SIGNUP
# =====================================================
@delivery_bp.route('/login', methods=['GET', 'POST'])
def delivery_login():
    if request.method == 'POST':
        action = request.form.get('action')

        # -------- LOGIN --------
        if action == 'login':
            email = request.form.get('email')
            password = request.form.get('password')

            delivery_boy = DeliveryBoyDetails.query.filter_by(
                email=email,
                status=1
            ).first()

            if delivery_boy and check_password_hash(delivery_boy.password, password):
                session['delivery_boy_id'] = delivery_boy.id
                session['delivery_boy_name'] = delivery_boy.name
                return redirect(url_for('delivery.dashboard'))
            else:
                flash("Invalid login credentials", "danger")

        # -------- SIGNUP --------
        elif action == 'signup':
            name = request.form.get('name')
            contact = request.form.get('contact')
            email = request.form.get('email')
            password = request.form.get('password')

            if DeliveryBoyDetails.query.filter_by(email=email).first():
                flash("Email already registered!", "danger")
            else:
                hashed_password = generate_password_hash(password)

                new_boy = DeliveryBoyDetails(
                    name=name,
                    contact_number=contact,
                    email=email,
                    password=hashed_password,
                    status=1
                )
                db.session.add(new_boy)
                db.session.commit()

                flash("Signup successful! Please login.", "success")
                return redirect(url_for('delivery.delivery_login'))

    return render_template('delivery/login_signup.html')


# =====================================================
# LOGOUT
# =====================================================
@delivery_bp.route('/logout')
def delivery_logout():
    session.clear()
    return redirect(url_for('delivery.delivery_login'))


# =====================================================
# DASHBOARD
# =====================================================
@delivery_bp.route('/dashboard')
@delivery_login_required
def dashboard():
    delivery_boy_id = session.get('delivery_boy_id')

    assigned = DeliveryTracking.query.filter_by(
        delivery_boy_id=delivery_boy_id
    ).count()

    delivered = DeliveryTracking.query.filter_by(
        delivery_boy_id=delivery_boy_id,
        status='delivered'
    ).count()

    payments = DeliveryBoyPayments.query.filter_by(
        delivery_boy_id=delivery_boy_id
    ).count()

    return render_template(
        'delivery/dashboard.html',
        assigned=assigned,
        delivered=delivered,
        payments=payments
    )


# =====================================================
# ASSIGNED ORDERS LIST
# =====================================================
@delivery_bp.route('/orders')
@delivery_login_required
def delivery_orders():
    delivery_boy_id = session.get('delivery_boy_id')

    orders = db.session.query(
        Orders,
        DeliveryTracking,
        UserData,
        UserAddress
    ) \
    .join(DeliveryTracking, Orders.id == DeliveryTracking.order_id) \
    .join(UserData, Orders.user_id == UserData.id) \
    .outerjoin(UserAddress, Orders.address_id == UserAddress.id) \
    .filter(DeliveryTracking.delivery_boy_id == delivery_boy_id) \
    .all()

    return render_template('delivery/orders.html', orders=orders)

# =====================================================
# ORDER DETAIL PAGE
# =====================================================
@delivery_bp.route('/order/<int:order_id>')
@delivery_login_required
def order_detail(order_id):
    delivery_boy_id = session.get('delivery_boy_id')

    # Ensure this task belongs to the logged-in delivery boy
    track = DeliveryTracking.query.filter_by(
        order_id=order_id,
        delivery_boy_id=delivery_boy_id
    ).first_or_404()

    order = Orders.query.get_or_404(order_id)
    user = UserData.query.get(order.user_id)

    # 🟢 FETCH ITEMS: Join OrderItem and Product for the table
    items = db.session.query(OrderItem, Product).join(
        Product, OrderItem.product_id == Product.id
    ).filter(OrderItem.order_id == order_id).all()

    address = None
    if order.address_id:
        address = UserAddress.query.get(order.address_id)
        if address:
            # Safe location fetching
            city_obj = City.query.get(address.city)
            address.city_name = city_obj.name if city_obj else "Unknown"
            state_obj = State.query.get(address.state)
            address.state_name = state_obj.name if state_obj else "Unknown"

    return render_template(
        'delivery/order_detail.html',
        order=order,
        track=track,
        user=user,
        address=address,
        items=items
    )
# =====================================================
# UPDATE ORDER STATUS (BASIC)
# =====================================================
@delivery_bp.route('/update-delivery-status/<int:order_id>', methods=['POST'])
@delivery_login_required
def update_delivery_status(order_id):
    new_status = request.form.get('status')  # 'picked', 'on_the_way', 'delivered'
    delivery_boy_id = session.get('delivery_boy_id')

    # 1. Update Tracking Table
    track = DeliveryTracking.query.filter_by(
        order_id=order_id, 
        delivery_boy_id=delivery_boy_id
    ).first_or_404()
    track.status = new_status

    # 2. Update Main Orders Table
    order = Orders.query.get_or_404(order_id)
    order.order_status = new_status 
    
    # 3. 🟢 THE CRITICAL ADDITION: Handle 'delivered' logic
    if new_status.lower() == 'delivered':
        # A. Update all OrderItems for this order to 'delivered' 
        # (This makes the Vendor Earnings and Admin Platform Revenue increase)
        items = OrderItem.query.filter_by(order_id=order_id).all()
        for item in items:
            item.item_status = 'delivered'

        # B. Create the Delivery Boy Payment record for the Admin to see
        # Check if record already exists to prevent double payment
        existing_pay = DeliveryBoyPayments.query.filter_by(order_id=order_id).first()
        if not existing_pay:
            new_payment = DeliveryBoyPayments(
                delivery_boy_id=delivery_boy_id,
                order_id=order_id,
                amount=Decimal('50.0'),  # Set your per-order fee here
                status='pending',        # Admin will change this to 'paid' later
                payment_type='DELIVERY_FEE',
                created_at=datetime.utcnow()
            )
            db.session.add(new_payment)
    
    db.session.commit()
    flash(f"Status updated to {new_status}", "success")
    return redirect(url_for('delivery.order_detail', order_id=order_id))
#earnings
@delivery_bp.route('/earnings')
@delivery_login_required
def delivery_earnings():
    delivery_boy_id = session.get('delivery_boy_id')

    # FIX: Change 'or 0' to 'or Decimal("0.0")'
    total_earning = db.session.query(func.sum(DeliveryBoyPayments.amount))\
        .filter_by(delivery_boy_id=delivery_boy_id).scalar() or Decimal('0.0')

    paid_earning = db.session.query(func.sum(DeliveryBoyPayments.amount))\
        .filter_by(delivery_boy_id=delivery_boy_id, status='paid').scalar() or Decimal('0.0')

    pending_earning = db.session.query(func.sum(DeliveryBoyPayments.amount))\
        .filter_by(delivery_boy_id=delivery_boy_id, status='pending').scalar() or Decimal('0.0')

    # Now this calculation will not crash
    # total_check = paid_earning + pending_earning 

    earnings_list = DeliveryBoyPayments.query\
        .filter_by(delivery_boy_id=delivery_boy_id)\
        .order_by(DeliveryBoyPayments.created_at.desc())\
        .all()

    return render_template(
        'delivery/earnings.html',
        total_earning=total_earning,
        paid_earning=paid_earning,
        pending_earning=pending_earning,
        earnings_list=earnings_list
    )
