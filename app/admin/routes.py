from flask import Blueprint, render_template, redirect, url_for, flash, session, request
from datetime import datetime
from app.extensions import db
from app.models import Vendor, VendorDocument, Orders ,OrderItem ,Product, DeliveryBoyPayments ,PaymentTransaction ,DeliveryTracking,DeliveryBoyDetails 
from app.utils.auth import admin_login_required
from sqlalchemy import func
from decimal import Decimal
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# =========================
# ADMIN LOGIN
# =========================
@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == "admin" and password == "admin123":
            session["admin_id"] = 1          # 🔥 REQUIRED
            session["admin_logged_in"] = True
            session["admin_name"] = "Admin"

            return redirect(url_for("admin.dashboard"))

        flash("Invalid credentials", "danger")

    return render_template("admin/login.html")


# ADMIN DASHBOARD
@admin_bp.route("/dashboard")
@admin_login_required
def dashboard():
    # Basic Counts
    total_vendors = Vendor.query.count()
    pending_vendors = Vendor.query.filter_by(status="pending").count()
    total_orders = Orders.query.count()

    # Calculate Admin Commission (10% of Delivered Items)
    # We query order_items because commission is earned per item delivered
    delivered_items_sum = db.session.query(func.sum(OrderItem.total_price))\
        .filter(func.lower(OrderItem.item_status) == "delivered").scalar()
    
    gross_delivered_sales = delivered_items_sum if delivered_items_sum else 0
    total_commission = float(gross_delivered_sales) * 0.10

    return render_template("admin/dashboard.html", 
                           total_vendors=total_vendors, 
                           pending_vendors=pending_vendors, 
                           total_orders=total_orders, 
                           total_commission=round(total_commission, 2))

# ================================
# ALL VENDORS LIST (ADMIN)
# ================================


@admin_bp.route("/vendors")
def all_vendors():
    vendors = Vendor.query.order_by(Vendor.id.desc()).all()
    return render_template("admin/vendors.html", vendors=vendors)

# =========================
# PENDING VENDORS
# =========================
@admin_bp.route("/pending-vendors")
@admin_login_required
def pending_vendors():
    vendors = Vendor.query.filter_by(status="pending").all()
    return render_template("admin/pending_vendors.html", vendors=vendors)


# =========================
# ALL VENDOR DOCUMENTS
# =========================
@admin_bp.route("/vendor-documents")
@admin_login_required
def vendor_documents():
    documents = db.session.query(
        VendorDocument, Vendor
    ).join(Vendor, Vendor.id == VendorDocument.vendor_id).all()

    return render_template("admin/vendor_documents.html", documents=documents)


# =========================
# DOCUMENTS TO VERIFY
# =========================
@admin_bp.route("/documents")
@admin_login_required
def documents():
    documents = db.session.query(
        VendorDocument, Vendor
    ).join(Vendor, Vendor.id == VendorDocument.vendor_id)\
     .filter(VendorDocument.verification_status == 0)\
     .all()

    return render_template("admin/documents.html", documents=documents)


# =========================
# APPROVE DOCUMENT
# =========================
# =========================
# APPROVE DOCUMENT (Unlocks Dashboard)
# =========================
@admin_bp.route("/document/approve/<int:doc_id>")
@admin_login_required
def approve_document(doc_id):
    doc = VendorDocument.query.get_or_404(doc_id)
    doc.verification_status = 1  # 1 = Approved
    db.session.commit()

    # Get the vendor associated with this document
    vendor = Vendor.query.get(doc.vendor_id)

    # Count how many REQUIRED documents are still not approved (status 0 or 2)
    # We check if the total number of approved docs for this vendor is 3
    approved_count = VendorDocument.query.filter_by(
        vendor_id=vendor.id, 
        verification_status=1
    ).count()

    # 🔑 LOCK/UNLOCK LOGIC:
    # Only if all 3 documents are approved, we set documents_verified to True
    if approved_count >= 3:
        vendor.documents_verified = True
        db.session.commit()
        flash(f"All documents verified! {vendor.name} now has dashboard access.", "success")
    else:
        # Ensure it stays False if docs are still missing/pending
        vendor.documents_verified = False
        db.session.commit()
        flash(f"Document approved. ({approved_count}/3 verified)", "info")

    return redirect(url_for("admin.documents"))

# =========================
# REJECT DOCUMENT
# =========================
@admin_bp.route("/document/reject/<int:doc_id>")
@admin_login_required
def reject_document(doc_id):
    doc = VendorDocument.query.get_or_404(doc_id)
    doc.verification_status = 2
    db.session.commit()

    flash("Document rejected", "danger")
    return redirect(url_for("admin.documents"))


# =========================
# APPROVE VENDOR
# =========================
@admin_bp.route("/approve-vendor/<int:vendor_id>")
@admin_login_required
def approve_vendor(vendor_id):
    vendor = Vendor.query.get_or_404(vendor_id)

    vendor.status = "approved"
    db.session.commit()

    flash(f"Vendor {vendor.name} is now fully approved and verified!", "success")
    return redirect(url_for("admin.pending_vendors"))

# =========================
# ADMIN ORDER LIST
# =========================
@admin_bp.route("/orders")
@admin_login_required
def orders():
    # We join all three tables so Jinja doesn't have to "guess" the relationship
    orders_data = db.session.query(Orders, DeliveryTracking, DeliveryBoyDetails)\
        .outerjoin(DeliveryTracking, Orders.id == DeliveryTracking.order_id)\
        .outerjoin(DeliveryBoyDetails, DeliveryTracking.delivery_boy_id == DeliveryBoyDetails.id)\
        .order_by(Orders.created_at.desc()).all()
    
    return render_template("admin/orders.html", orders=orders_data)


# =========================
# ADMIN ORDER DETAIL
# =========================
@admin_bp.route("/orders/<int:order_id>")
@admin_login_required
def order_detail(order_id):
    order = Orders.query.get_or_404(order_id)

    # -----------------------------
    # Order Items
    # -----------------------------
    items = (
        db.session.query(OrderItem, Product)
        .join(Product, Product.id == OrderItem.product_id)
        .filter(OrderItem.order_id == order_id)
        .all()
    )

    # -----------------------------
    # Payment Transaction
    # -----------------------------
    payment = PaymentTransaction.query.filter_by(order_id=order_id).first()

    return render_template(
        "admin/order_detail.html",
        order=order,
        items=items,
        payment=payment   # ✅ send to template
    )
# =========================
# UPDATE ORDER STATUS (ADMIN)
# =========================
@admin_bp.route("/orders/update/<int:order_id>", methods=["POST"])
@admin_login_required
def update_order_status(order_id):
    order = Orders.query.get_or_404(order_id)

    new_status = request.form.get("order_status")
    new_payment = request.form.get("payment_status")

    order.order_status = new_status
    order.payment_status = new_payment

    # --- ADDED LOGIC ---
    # If admin marks as failed, remove any delivery assignments to keep the system clean
    if new_status == 'payment_failed' or new_payment == 'failed':
        from app.models import DeliveryTracking
        DeliveryTracking.query.filter_by(order_id=order_id).delete()
    # -------------------

    db.session.commit()

    # Sync all items status with order
    items = OrderItem.query.filter_by(order_id=order_id).all()
    for item in items:
        item.item_status = new_status
    db.session.commit()

    flash(f"Order {order.order_number} updated to {new_status}", "success")
    return redirect(url_for("admin.order_detail", order_id=order_id))
#platform earning
@admin_bp.route("/platform-earnings")
@admin_login_required
def platform_earnings():
    commission_rate = 0.10 
    
    # 1. Fetch ALL order items that aren't cancelled
    all_items = OrderItem.query.filter(func.lower(OrderItem.item_status) != "cancelled").all()
    
    total_sales = 0
    total_commission = 0
    vendor_share = 0
    item_count = 0

    # 2. Dictionary to hold stats for EVERY vendor
    vendor_stats_dict = {}

    for item in all_items:
        price = float(item.total_price or 0)
        comm = price * commission_rate
        payout = price - comm
        status = (item.item_status or "").lower()

        # Only add to "Platform Revenue" if it is actually delivered
        if status == "delivered":
            total_sales += price
            total_commission += comm
            vendor_share += payout
            item_count += 1

        # Group data by vendor so NO ONE is left out
        v_id = item.vendor_id
        if v_id not in vendor_stats_dict:
            vendor_obj = Vendor.query.get(v_id)
            vendor_stats_dict[v_id] = {
                'name': vendor_obj.name if vendor_obj else f"Unknown ({v_id})",
                'total_sales': 0,
                'commission': 0,
                'payout': 0,
                'status': status.capitalize()
            }
        
        vendor_stats_dict[v_id]['total_sales'] += price
        vendor_stats_dict[v_id]['commission'] += comm
        vendor_stats_dict[v_id]['payout'] += payout

    return render_template(
        "admin/platform_earnings.html",
        total_sales=total_sales,
        total_commission=total_commission,
        vendor_share=vendor_share,
        vendor_stats=vendor_stats_dict.values(),
        item_count=item_count,
        now=datetime.utcnow()
    )
#delivery
@admin_bp.route("/delivery-payments")
@admin_login_required
def delivery_payments():
    # This fetches the pending payments from your DB
    payments = DeliveryBoyPayments.query.filter_by(status='Pending').all()
    return render_template("admin/delivery_payments.html", payments=payments)

# =========================
# PAY DELIVERY PARTNER (ADMIN)
# =========================
@admin_bp.route("/pay-delivery-partner/<int:payment_id>", methods=["POST"])
@admin_login_required
def pay_delivery_partner(payment_id):
    payment = DeliveryBoyPayments.query.get_or_404(payment_id)
    if payment.status.lower() == 'pending':
        payment.status = 'Paid'
        db.session.commit()
        flash(f"Payment for Order #{payment.order_id} successful!", "success")
    
    return redirect(url_for('admin.delivery_payments')) # Redirects back to the list
# =========================
# LOGOUT
# =========================
@admin_bp.route("/logout")
@admin_login_required
def logout():
    session.pop("admin_logged_in", None)   # ✅ safe logout
    return redirect(url_for("admin.login"))
