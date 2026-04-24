from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from functools import wraps
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os, random
from sqlalchemy import func
from app.extensions import db
from app.models import Vendor, VendorDocument, Product, ProductCategory, ProductSubCategory, ProductImages, OrderItem, VendorOTP ,Orders,DeliveryBoyDetails, DeliveryTracking
from app.utils.email_utils import send_otp_email

vendor_bp = Blueprint("vendor", __name__, url_prefix="/vendor")

UPLOAD_FOLDER = "static/uploads/vendor_docs"
REQUIRED_DOCS = ["GST Certificate", "PAN Card", "Shop License"]

# =====================
# HELPERS
# =====================
def generate_sku():
    return random.randint(100000, 999999)

def vendor_login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "vendor_id" not in session:
            flash("Please login first", "warning")
            return redirect(url_for("vendor.login"))
        return fn(*args, **kwargs)
    return wrapper

def get_next_delivery_boy():
    active_boys = DeliveryBoyDetails.query.filter_by(status=1).order_by(DeliveryBoyDetails.id).all()
    if not active_boys: return None
    
    last_assignment = DeliveryTracking.query.order_by(DeliveryTracking.id.desc()).first()
    if not last_assignment: return active_boys[0]
    
    last_boy_id = last_assignment.delivery_boy_id
    for i, boy in enumerate(active_boys):
        if boy.id == last_boy_id:
            return active_boys[(i + 1) % len(active_boys)]
    return active_boys[0]


def generate_otp():
    return str(random.randint(100000, 999999))

# =====================
# AUTHENTICATION
# =====================
@vendor_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name")
        contact = request.form.get("contact_number")
        email = request.form.get("email")

        if Vendor.query.filter_by(email=email).first():
            flash("Email already registered", "danger")
            return redirect(url_for("vendor.signup"))

        vendor = Vendor(
            name=name, contact_number=contact, email=email,
            status="pending", registration_date=datetime.utcnow(),
            documents_uploaded=False, documents_verified=False
        )
        db.session.add(vendor)
        db.session.commit()
        flash("Signup successful. Wait for admin approval.", "success")
        return redirect(url_for("vendor.login"))
    return render_template("vendor/signup.html")

@vendor_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        vendor = Vendor.query.filter_by(email=email).first()
        if not vendor:
            flash("Vendor not found", "danger")
            return redirect(url_for("vendor.login"))
        
        # NOTE: If you block login here, they can never reach the dashboard. 
        # Usually, you allow login but block the dashboard.
        
        otp_code = generate_otp()
        expiry = datetime.utcnow() + timedelta(minutes=10)
        otp_entry = VendorOTP(email=email, otp=otp_code, expiry_time=expiry, verified=False)
        db.session.add(otp_entry)
        db.session.commit()

        try:
            send_otp_email(email, otp_code)
            flash("OTP sent to your email", "success")
        except Exception as e:
            flash(f"Failed to send OTP. {str(e)}", "danger")
            return redirect(url_for("vendor.login"))

        session["login_email"] = email
        return redirect(url_for("vendor.verify_otp"))
    return render_template("vendor/login.html")

@vendor_bp.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    email = session.get("login_email")
    if not email:
        return redirect(url_for("vendor.login"))

    if request.method == "POST":
        otp_input = request.form.get("otp")
        otp_entry = VendorOTP.query.filter_by(email=email, verified=False).order_by(VendorOTP.id.desc()).first()
        
        if otp_entry and otp_input == otp_entry.otp and datetime.utcnow() < otp_entry.expiry_time:
            otp_entry.verified = True
            db.session.commit()
            vendor = Vendor.query.filter_by(email=email).first()
            session["vendor_id"] = vendor.id
            
            # --- REDIRECT FLOW ---
            if not vendor.documents_uploaded:
                return redirect(url_for("vendor.upload_documents"))
            if not vendor.documents_verified:
                return redirect(url_for("vendor.waiting_verification"))
            
            return redirect(url_for("vendor.dashboard"))
        
        flash("Invalid or expired OTP", "danger")
    return render_template("vendor/verify_otp.html")

# =====================
# THE LOCK (WAITING PAGE)
# =====================
@vendor_bp.route("/waiting-verification")
@vendor_login_required
def waiting_verification():
    vendor_id = session.get("vendor_id")
    vendor = Vendor.query.get(vendor_id)
    
    # If they somehow got here but are already verified, send them to dashboard
    if vendor.documents_verified:
        return redirect(url_for("vendor.dashboard"))
        
    # Fetch their documents to show the status (Pending/Approved/Rejected)
    documents = VendorDocument.query.filter_by(vendor_id=vendor_id).all()
    
    return render_template("vendor/waiting_verification.html", vendor=vendor, documents=documents)
# =====================
# DASHBOARD
# =====================
@vendor_bp.route("/dashboard")
@vendor_login_required
def dashboard():
    vendor_id = session.get("vendor_id")
    vendor = Vendor.query.get_or_404(vendor_id)

    # 🛑 THE SECURITY LOCK:
    # If the admin hasn't clicked "Approve" (documents_verified is False)
    # the vendor is sent to the waiting page immediately.
    if not vendor.documents_verified:
        return redirect(url_for("vendor.waiting_verification"))

    # Only verified vendors reach this part:
    documents = VendorDocument.query.filter_by(vendor_id=vendor.id).all()
    
    # --- Stats Logic ---
    total_orders = OrderItem.query.filter_by(vendor_id=vendor.id).count()
    pending_statuses = ['placed', 'ordered', 'confirmed', 'packed', 'pending']
    pending_orders = OrderItem.query.filter(OrderItem.vendor_id == vendor.id, func.lower(OrderItem.item_status).in_(pending_statuses)).count()
    shipped_orders = OrderItem.query.filter(OrderItem.vendor_id == vendor.id, func.lower(OrderItem.item_status) == "shipped").count()
    delivered_orders = OrderItem.query.filter(OrderItem.vendor_id == vendor.id, func.lower(OrderItem.item_status) == "delivered").count()

    return render_template("vendor/dashboard.html", 
                           vendor=vendor, 
                           documents=documents, 
                           total_orders=total_orders,
                           pending_orders=pending_orders, 
                           shipped_orders=shipped_orders,
                           delivered_orders=delivered_orders)
# =====================
# UPLOAD DOCUMENTS
# =====================
@vendor_bp.route("/upload-documents", methods=["GET", "POST"])
@vendor_login_required
def upload_documents():
    vendor_id = session.get("vendor_id")
    vendor = Vendor.query.get_or_404(vendor_id)

    # Fetch documents that are NOT rejected
    # This ensures REJECTED docs (Status 2) reappear in the dropdown
    valid_docs = VendorDocument.query.filter(
        VendorDocument.vendor_id == vendor_id,
        VendorDocument.verification_status != 2
    ).all()
    uploaded_types = [d.document_type for d in valid_docs]

    # Fetch all docs (including rejected) to show in the list below the form
    all_docs = VendorDocument.query.filter_by(vendor_id=vendor_id).all()

    if request.method == "POST":
        doc_type = request.form.get("document_type")
        file = request.files.get("document")

        if not file or doc_type not in REQUIRED_DOCS:
            flash("Invalid selection or no file.", "danger")
            return redirect(url_for("vendor.upload_documents"))

        # Check if we are REPLACING an existing rejected document
        existing_doc = VendorDocument.query.filter_by(
            vendor_id=vendor_id, 
            document_type=doc_type
        ).first()

        # File saving logic
        filename = secure_filename(file.filename)
        ext = filename.split(".")[-1]
        folder = os.path.join(current_app.root_path, "static/uploads/vendor_docs", str(vendor_id))
        os.makedirs(folder, exist_ok=True)
        save_name = f"{doc_type.replace(' ', '_')}.{ext}"
        file.save(os.path.join(folder, save_name))

        if existing_doc:
            # Update the existing record and reset status to Pending (0)
            existing_doc.document_name = filename
            existing_doc.document_location = f"uploads/vendor_docs/{vendor_id}/{save_name}"
            existing_doc.verification_status = 0 
            flash(f"Updated {doc_type} successfully.", "success")
        else:
            # Create a brand new record
            new_doc = VendorDocument(
                vendor_id=vendor_id,
                document_type=doc_type,
                document_name=filename,
                document_ext=ext,
                document_location=f"uploads/vendor_docs/{vendor_id}/{save_name}",
                verification_status=0
            )
            db.session.add(new_doc)
            flash(f"Uploaded {doc_type} successfully.", "success")

        db.session.commit()

        # Re-check count: If all 3 are now uploaded/pending, redirect to waiting
        final_count = VendorDocument.query.filter(
            VendorDocument.vendor_id == vendor_id,
            VendorDocument.verification_status != 2
        ).count()
        
        if final_count >= 3:
            vendor.documents_uploaded = True
            db.session.commit()
            return redirect(url_for("vendor.waiting_verification"))

        return redirect(url_for("vendor.upload_documents"))

    return render_template("vendor/upload_documents.html", 
                           uploaded_types=uploaded_types, 
                           all_docs=all_docs,
                           required_docs=REQUIRED_DOCS)

# =====================
# ADD PRODUCT
# =====================
@vendor_bp.route("/add-product", methods=["GET", "POST"])
@vendor_login_required
def add_product():
    vendor = Vendor.query.get(session["vendor_id"])
    if not vendor.documents_verified:
        return redirect(url_for("vendor.waiting_verification"))

    categories = ProductCategory.query.filter_by(status=1).all()
    if request.method == "POST":
        product = Product(
            name=request.form.get("name"),
            product_category=int(request.form.get("product_category")),
            product_sub_category=int(request.form.get("product_sub_category")),
            sku=generate_sku(),
            selling_price=float(request.form.get("selling_price")),
            discount_price=float(request.form.get("discount_price") or 0),
            stock_quantity=int(request.form.get("stock_quantity")),
            short_description=request.form.get("short_description"),
            long_description=request.form.get("long_description"),
            added_by=vendor.id,
            status=1,
            added_on=datetime.utcnow()
        )
        db.session.add(product)
        db.session.commit()
        flash("Product added successfully", "success")
        return redirect(url_for("vendor.upload_product_images", product_id=product.id))

    return render_template("vendor/add_product.html", categories=categories)

# =====================
# AJAX: GET SUBCATEGORIES
# =====================
@vendor_bp.route("/get-subcategories/<int:category_id>")
def get_subcategories(category_id):
    subcats = ProductSubCategory.query.filter_by(category_id=category_id, status=1).all()
    html = ''.join([f'<option value="{s.id}">{s.name}</option>' for s in subcats])
    return html

# =====================
# UPLOAD PRODUCT IMAGES
# =====================
@vendor_bp.route("/upload-product-images/<int:product_id>", methods=["GET", "POST"])
@vendor_login_required
def upload_product_images(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == "POST":
        images = request.files.getlist("images[]")
        folder = os.path.join(current_app.root_path, "static/uploads/products", str(product_id))
        os.makedirs(folder, exist_ok=True)

        for index, img in enumerate(images):
            filename = secure_filename(img.filename)
            img.save(os.path.join(folder, filename))

            image = ProductImages(
                product_id=product_id,
                image_name=filename,
                image_ext_type=filename.rsplit(".", 1)[-1],
                image_store_path=f"uploads/products/{product_id}/{filename}",
                image_priority=index+1,
                image_front_display=1 if index==0 else 0,
                added_by=session["vendor_id"],
                status=1
            )
            db.session.add(image)

        db.session.commit()
        flash("Images uploaded successfully", "success")
        return redirect(url_for("vendor.manage_product_images", product_id=product_id))

    return render_template("vendor/upload_product_images.html", product=product)

# =====================
# MANAGE PRODUCT IMAGES
# =====================
@vendor_bp.route("/manage-product-images/<int:product_id>")
@vendor_login_required
def manage_product_images(product_id):
    product = Product.query.get_or_404(product_id)
    images = ProductImages.query.filter_by(product_id=product_id).all()
    return render_template("vendor/manage_product_images.html", product=product, images=images)

# =====================
# SET FRONT IMAGE
# =====================
@vendor_bp.route("/set-front-image/<int:image_id>", methods=["POST"])
@vendor_login_required
def set_front_image(image_id):
    vendor = Vendor.query.get(session["vendor_id"])
    image = ProductImages.query.get_or_404(image_id)
    if image.added_by != vendor.id:
        flash("Unauthorized action", "danger")
        return redirect(url_for("vendor.my_products"))

    ProductImages.query.filter_by(product_id=image.product_id).update({"image_front_display": 0})
    image.image_front_display = 1
    db.session.commit()
    flash("Front image updated", "success")
    return redirect(url_for("vendor.manage_product_images", product_id=image.product_id))

# =====================
# DELETE PRODUCT IMAGE
# =====================
@vendor_bp.route("/delete-product-image/<int:image_id>", methods=["POST"])
@vendor_login_required
def delete_product_image(image_id):
    image = ProductImages.query.get_or_404(image_id)
    vendor = Vendor.query.get(session["vendor_id"])
    if image.added_by != vendor.id:
        flash("Unauthorized action", "danger")
        return redirect(url_for("vendor.my_products"))

    try:
        os.remove(os.path.join(current_app.root_path, "static", image.image_store_path))
    except Exception:
        pass

    db.session.delete(image)
    db.session.commit()
    flash("Image deleted", "success")
    return redirect(url_for("vendor.manage_product_images", product_id=image.product_id))

# =====================
# MY PRODUCTS
# =====================
@vendor_bp.route("/my-products")
@vendor_login_required
def my_products():
    vendor = Vendor.query.get(session["vendor_id"])
    products = Product.query.filter_by(added_by=vendor.id).all()

    product_images = {}
    for p in products:
        front_img = ProductImages.query.filter_by(product_id=p.id, image_front_display=1).first()
        if front_img:
            product_images[p.id] = front_img

    return render_template("vendor/my_products.html", products=products, product_images=product_images)

#edit-product
# =====================
# EDIT PRODUCT
# =====================
@vendor_bp.route("/edit-product/<int:product_id>", methods=["GET", "POST"])
@vendor_login_required
def edit_product(product_id):
    vendor = Vendor.query.get(session["vendor_id"])
    product = Product.query.get_or_404(product_id)

    if product.added_by != vendor.id:
        flash("Unauthorized action", "danger")
        return redirect(url_for("vendor.my_products"))

    categories = ProductCategory.query.filter_by(status=1).all()
    subcategories = ProductSubCategory.query.filter_by(category_id=product.product_category, status=1).all()

    if request.method == "POST":
        product.name = request.form.get("name")
        product.product_category = int(request.form.get("product_category"))
        product.product_sub_category = int(request.form.get("product_sub_category"))
        product.selling_price = float(request.form.get("selling_price"))
        product.discount_price = float(request.form.get("discount_price") or 0)
        product.stock_quantity = int(request.form.get("stock_quantity"))
        product.short_description = request.form.get("short_description")
        product.long_description = request.form.get("long_description")
        product.added_on = datetime.utcnow()
        db.session.commit()
        flash("Product updated successfully", "success")
        return redirect(url_for("vendor.my_products"))

    return render_template(
        "vendor/edit_product.html",
        product=product,
        categories=categories,
        subcategories=subcategories
    )


# =====================
# DELETE PRODUCT
# =====================
@vendor_bp.route("/delete-product/<int:product_id>", methods=["POST"])
@vendor_login_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    vendor = Vendor.query.get(session["vendor_id"])
    if product.added_by != vendor.id:
        flash("Unauthorized action", "danger")
        return redirect(url_for("vendor.my_products"))

    # Delete all images first
    images = ProductImages.query.filter_by(product_id=product.id).all()
    for img in images:
        try:
            os.remove(os.path.join(current_app.root_path, "static", img.image_store_path))
        except Exception:
            pass
        db.session.delete(img)

    # Delete related order items
    order_items = OrderItem.query.filter_by(product_id=product.id).all()
    for item in order_items:
        db.session.delete(item)

    # Finally delete the product
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted successfully", "success")
    return redirect(url_for("vendor.my_products"))

# =====================
# VENDOR ORDERS LIST (MAIN PAGE)
# =====================
@vendor_bp.route("/orders")
@vendor_login_required
def vendor_orders():
    vendor = Vendor.query.get_or_404(session["vendor_id"])
    if not vendor.documents_verified:
        return redirect(url_for("vendor.waiting_verification"))

    items = db.session.query(OrderItem, Product, Orders).join(Product).join(Orders)\
            .filter(OrderItem.vendor_id == vendor.id).order_by(OrderItem.created_at.desc()).all()
    return render_template("vendor/vendor_orders.html", items=items)
# =========================
# VENDOR ORDER DETAIL (ONLY THEIR ITEMS)
# =========================
@vendor_bp.route("/orders/<int:order_id>")
@vendor_login_required
def vendor_order_detail(order_id):
    vendor_id = session["vendor_id"]

    order = Orders.query.get_or_404(order_id)

    items = (
        db.session.query(OrderItem, Product)
        .join(Product, Product.id == OrderItem.product_id)
        .filter(
            OrderItem.order_id == order_id,
            OrderItem.vendor_id == vendor_id
        )
        .order_by(OrderItem.created_at.desc())
        .all()
    )

    return render_template(
        "vendor/order_detail.html",
        order=order,
        items=items
    )

# =========================
# UPDATE ITEM STATUS (VENDOR)
# =========================
@vendor_bp.route("/update-item-status", methods=["POST"])
@vendor_login_required
def update_item_status():
    vendor_id = session.get("vendor_id")
    item_id = request.form.get("item_id")
    new_status = request.form.get("status") # e.g., 'packed', 'shipped', 'delivered'
    
    item = OrderItem.query.filter_by(id=item_id, vendor_id=vendor_id).first_or_404()
    main_order = Orders.query.get(item.order_id)
    
    if new_status:
        item.item_status = new_status
        
        # 1. TRIGGER ROUND ROBIN ONLY ON SHIPMENT
        if new_status == 'shipped':
            existing = DeliveryTracking.query.filter_by(order_id=main_order.id).first()
            if not existing:
                # Assuming you added the helper function from before
                boy = get_next_delivery_boy() 
                if boy:
                    db.session.add(DeliveryTracking(
                        order_id=main_order.id,
                        delivery_boy_id=boy.id,
                        status="assigned",
                        updated_at=datetime.utcnow()
                    ))
        
        # 2. UPDATE MAIN ORDER STATUS FOR PROGRESS BAR
        # We explicitly set the main order status here
        main_order.order_status = new_status
        
        db.session.commit()
        flash(f"Status updated to {new_status.replace('_', ' ')}", "success")
    
    return redirect(url_for("vendor.vendor_order_detail", order_id=item.order_id))
# =====================
# EARNINGS
# =====================
@vendor_bp.route("/earnings")
@vendor_login_required
def earnings():
    vendor = Vendor.query.get_or_404(session["vendor_id"])
    commission_rate = 0.10
    
    all_items = OrderItem.query.filter_by(vendor_id=vendor.id).all()
    
    earnings_list = []
    total_delivered_net = 0
    total_admin_share = 0
    pending_bal = 0

    for item in all_items:
        price = float(item.total_price or 0)
        comm = price * commission_rate
        net = price - comm
        status = (item.item_status or "").lower()

        # Add calculated fields to the object for the HTML table
        item.commission_fee = round(comm, 2)
        item.net_amount = round(net, 2)

        if status == "delivered":
            total_delivered_net += net
            total_admin_share += comm
            earnings_list.append(item) # Show in the "Delivered" table
        elif status not in ["cancelled", "returned"]:
            # This is the "Pending Balance"
            pending_bal += net

    return render_template(
        "vendor/earnings.html",
        earnings_list=earnings_list,
        total_earning=round(total_delivered_net, 2),
        pending_balance=round(pending_bal, 2),
        admin_share=round(total_admin_share, 2),
        commission_percent=10
    )
# LOGOUT
# =====================
@vendor_bp.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully", "success")
    return redirect(url_for("vendor.login"))
