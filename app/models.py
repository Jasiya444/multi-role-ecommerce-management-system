from app.extensions import db
from datetime import datetime

# =====================
# ADMIN & AUTH
# =====================

class AdminRole(db.Model):
    __tablename__ = "admin_role"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))
    status = db.Column(db.Integer, default=1)


class UserAdmin(db.Model):
    __tablename__ = "user_admin"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    contact_number = db.Column(db.String(15))
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    admin_role = db.Column(db.Integer)
    added_by = db.Column(db.Integer)
    status = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class LoginAuditLogs(db.Model):
    __tablename__ = "login_audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_type = db.Column(db.Enum("user", "vendor", "delivery", "admin"))
    reference_id = db.Column(db.Integer)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    login_status = db.Column(db.Enum("success", "failed"))
    logged_at = db.Column(db.DateTime, default=datetime.utcnow)


# =====================
# LOCATION
# =====================

class Country(db.Model):
    __tablename__ = 'country'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    status = db.Column(db.Integer, default=1)


class State(db.Model):
    __tablename__ = 'state'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    country_id = db.Column(db.Integer, db.ForeignKey('country.id', ondelete="SET NULL"))
    status = db.Column(db.Integer, default=1)


class City(db.Model):
    __tablename__ = 'city'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    state_id = db.Column(db.Integer, db.ForeignKey('state.id', ondelete="SET NULL"))
    status = db.Column(db.Integer, default=1)


# =====================
# USER
# =====================

class UserData(db.Model):
    __tablename__ = "user_data"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    contact_number = db.Column(db.String(15))
    email = db.Column(db.String(255), unique=True)
    password = db.Column(db.String(255))
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


class UserAddress(db.Model):
    __tablename__ = "user_address"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    delivery_name = db.Column(db.Text)
    contact = db.Column(db.Text)
    email = db.Column(db.Text)
    address_line1 = db.Column(db.String(40))
    address_line2 = db.Column(db.String(40))
    state = db.Column(db.Integer)
    city = db.Column(db.Integer)
    country = db.Column(db.Integer)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


class UserCart(db.Model):
    __tablename__ = "user_cart"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    product_id = db.Column(db.Integer)
    quantity = db.Column(db.Integer)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


class Wishlist(db.Model):
    __tablename__ = "wishlist"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    product_id = db.Column(db.Integer)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


# =====================
# VENDOR
# =====================
class Vendor(db.Model):
    __tablename__ = "vendor"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact_number = db.Column(db.String(15), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    registration_date = db.Column(db.DateTime, default=db.func.current_timestamp())
    status = db.Column(db.String(20), default="pending")

    documents_uploaded = db.Column(db.Boolean, default=False)
    documents_verified = db.Column(db.Boolean, default=False)

    # ✅ relationship
    documents = db.relationship(
        "VendorDocument",
        backref="vendor",
        cascade="all, delete-orphan",
        lazy=True
    )


class VendorOTP(db.Model):
    __tablename__ = "otp_verification"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, index=True)
    otp = db.Column(db.String(255), nullable=False)
    expiry_time = db.Column(db.DateTime, nullable=False)
    verified = db.Column(db.Boolean, default=False)


class VendorAddress(db.Model):
    __tablename__ = "vendor_address"
    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer)
    address_line1 = db.Column(db.String(100))
    address_line2 = db.Column(db.String(100))
    state = db.Column(db.Integer)
    city = db.Column(db.Integer)
    country = db.Column(db.Integer)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


class VendorDocument(db.Model):
    __tablename__ = "vendor_documents"

    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(
        db.Integer,
        db.ForeignKey("vendor.id", ondelete="CASCADE"),
        nullable=False
    )
    document_type = db.Column(db.String(50), nullable=False)
    document_name = db.Column(db.String(150), nullable=False)
    document_ext = db.Column(db.String(10))
    document_location = db.Column(db.String(255), nullable=False)
    verification_status = db.Column(db.Integer, default=0)  # 0=pending | 1=approved | 2=rejected
    status = db.Column(db.Integer, default=1)
    uploaded_at = db.Column(db.DateTime, default=db.func.current_timestamp())


# =====================
# PRODUCT
# =====================

class ProductCategory(db.Model):
    __tablename__ = "product_category"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    priority = db.Column(db.Integer)
    added_by = db.Column(db.Integer)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


class ProductSubCategory(db.Model):
    __tablename__ = "product_sub_category"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    priority = db.Column(db.Integer)
    category_id = db.Column(db.Integer, db.ForeignKey("product_category.id", ondelete="SET NULL"))
    added_by = db.Column(db.Integer)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


class Product(db.Model):
    __tablename__ = "product"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    product_category = db.Column(
        db.Integer, db.ForeignKey("product_category.id", ondelete="SET NULL")
    )
    product_sub_category = db.Column(
        db.Integer, db.ForeignKey("product_sub_category.id", ondelete="SET NULL")
    )
    sku = db.Column(db.Integer, unique=True)
    selling_price = db.Column(db.Numeric(8, 2))
    discount_price = db.Column(db.Numeric(8, 2))
    stock_quantity = db.Column(db.Integer, default=0)
    short_description = db.Column(db.String(200))
    long_description = db.Column(db.Text)
    added_by = db.Column(db.Integer)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


class ProductImages(db.Model):
    __tablename__ = "product_images"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer)
    image_name = db.Column(db.String(100))
    image_ext_type = db.Column(db.String(25))
    image_store_path = db.Column(db.Text)
    image_priority = db.Column(db.Integer)
    image_front_display = db.Column(db.Integer)
    added_by = db.Column(db.Integer)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


class ProductReviews(db.Model):
    __tablename__ = "product_reviews"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer)
    user_id = db.Column(db.Integer)
    rating = db.Column(db.Integer)
    review = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


# ======================
# ORDERS
# ======================
class Orders(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    order_number = db.Column(db.String(50), unique=True, nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_status = db.Column(db.Enum('pending', 'paid', 'failed', 'refunded'), default='pending')
    
    # 🟢 FIX 1: Change to String(50) to match your DESC orders output
    # This stops the "LookupError: 'picked' is not among defined enum"
    order_status = db.Column(db.String(50), default='pending')
    
    address_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 🟢 FIX 2: Ensure this exists so you don't get AttributeError: no attribute 'status'
    status = db.Column(db.Integer, default=1) 
    
    payment_gateway = db.Column(db.String(20), default='razorpay')
    customer_name = db.Column(db.String(100))
    customer_email = db.Column(db.String(120))
    customer_phone = db.Column(db.String(20))

class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)

    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendor.id"), nullable=False)

    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=True)

    # 🔥 PROFESSIONAL STATUS FIELD (NO ENUM)
    item_status = db.Column(db.String(30), default="pending")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)

class OrderStatusLog(db.Model):
    __tablename__ = "order_status_logs"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer)
    old_status = db.Column(db.String(50))
    new_status = db.Column(db.String(50))
    changed_by = db.Column(db.Integer)
    changer_role = db.Column(db.Enum("admin","vendor","system"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)

class PaymentTransaction(db.Model):
    __tablename__ = "payment_transactions"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)

    gateway = db.Column(db.String(20), default="stripe")
    payment_method = db.Column(db.String(50))   # card / upi / cod / netbanking

    transaction_id = db.Column(db.String(100), unique=True)
    payment_intent_id = db.Column(db.String(100), unique=True)

    razorpay_order_id = db.Column(db.String(100))
    razorpay_payment_id = db.Column(db.String(100))
    razorpay_signature = db.Column(db.String(200))

    amount = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(10), default="INR")

    payment_status = db.Column(db.String(20), default="created")
    gateway_response = db.Column(db.JSON)

    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
# ======================
# DELIVERY TRACKING
# ======================
class DeliveryTracking(db.Model):
    __tablename__ = "delivery_tracking"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"))
    delivery_boy_id = db.Column(db.Integer, db.ForeignKey("delivery_boy_details.id"))

    status = db.Column(db.String(30), default="assigned")  # ✅ FIXED
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)



# ======================
# DELIVERY PARTNER
# ======================

class DeliveryBoyDetails(db.Model):
    __tablename__ = "delivery_boy_details"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact_number = db.Column(db.String(15), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.Integer, default=1)


# ======================
# DELIVERY BOY PAYMENTS
# ======================
class DeliveryBoyPayments(db.Model):
    __tablename__ = 'delivery_boy_payments'

    id = db.Column(db.Integer, primary_key=True)
    delivery_boy_id = db.Column(db.Integer, nullable=False)
    order_id = db.Column(db.Integer, nullable=True)
    amount = db.Column(db.Float, nullable=False)
    payment_type = db.Column(db.String(50))
    status = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

