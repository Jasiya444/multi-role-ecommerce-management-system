from flask import render_template, redirect, url_for, session, flash, request, jsonify
from app.extensions import db
from app.models import Product, ProductImages, Orders, OrderItem, UserAddress, UserData,DeliveryBoyDetails, DeliveryTracking,ProductCategory, Wishlist
from app.models import Country, State, City
from app.utils.auth import user_login_required
from app.user import user_bp   # ✅ IMPORT blueprint (do not create)
import uuid
from sqlalchemy import func
import random
from datetime import datetime

#helpers

def safe_int(val):
    try:
        return int(val)
    except (TypeError, ValueError):
        return None

def safe_float(val):
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


# ======================================================
# PRODUCT LISTING (WITH WISHLIST & RANDOM)
# ======================================================
# ======================================================
# PRODUCT LISTING (WITH WISHLIST & RANDOM)
# ======================================================
@user_bp.route("/")
@user_bp.route("/products")
def product_list():
    user_id = session.get("user_id")

    cat_id = request.args.get("category", type=int)
    search = request.args.get("search", type=str)

    # -----------------------------
    # Base Query
    # -----------------------------
    query = db.session.query(Product, ProductImages).outerjoin(
        ProductImages,
        (Product.id == ProductImages.product_id) &
        (ProductImages.image_front_display == 1)
    ).filter(Product.status == 1)

    # -----------------------------
    # Search Filter
    # -----------------------------
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))

    # -----------------------------
    # Category Filter
    # -----------------------------
    if cat_id:
        query = query.filter(Product.product_category == cat_id)

    # -----------------------------
    # Fetch Products (Random order)
    # -----------------------------
    products_data = query.order_by(func.random()).all()

    categories = ProductCategory.query.filter_by(status=1).all()

    # -----------------------------
    # Format Product Data
    # -----------------------------
    formatted_products = []

    for product, image in products_data:

        selling_price = float(product.selling_price)

        # fake MRP price (30% higher)
        old_price = round(selling_price * 1.3)

        formatted_products.append({
            "product": product,
            "image": image,
            "selling_price": selling_price,
            "old_price": old_price
        })

    # -----------------------------
    # Wishlist Products
    # -----------------------------
    wishlist_ids = []

    if user_id:
        wishlist_ids = [
            item.product_id
            for item in Wishlist.query.filter_by(user_id=user_id).all()
        ]

    # -----------------------------
    # Cart Count
    # -----------------------------
    cart = session.get("cart", {})
    cart_count = sum(item["quantity"] for item in cart.values())

    # -----------------------------
    # Render Template
    # -----------------------------
    return render_template(
        "user/product_list.html",
        data=formatted_products,
        categories=categories,
        wishlist_ids=wishlist_ids,
        cart_count=cart_count
    )
@user_bp.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    images = ProductImages.query.filter_by(product_id=product_id).all()
    return render_template("user/product_detail.html", product=product, images=images)

# ======================================================
# ADD TO CART
# ======================================================
# ======================================================
# ADD TO CART
# ======================================================
@user_bp.route("/add-to-cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    
    # 1. Get the quantity from the form input, default to 1
    qty_requested = int(request.form.get("quantity", 1))

    # 2. Professional Stock Validation
    if product.stock_quantity < qty_requested:
        flash(f"Only {product.stock_quantity} units available in stock.", "danger")
        return redirect(url_for("user.product_detail", product_id=product_id))

    cart = session.get("cart", {})
    pid = str(product_id)

    # 3. Handle Cart Update
    if pid in cart:
        # Check if adding more exceeds stock
        new_total_qty = cart[pid]["quantity"] + qty_requested
        if product.stock_quantity < new_total_qty:
            flash("Adding this would exceed available stock.", "danger")
            return redirect(url_for("user.cart"))
        cart[pid]["quantity"] = new_total_qty
    else:
        # Add new item to cart
        img = ProductImages.query.filter_by(
            product_id=product_id,
            image_front_display=1
        ).first()

        cart[pid] = {
            "name": product.name,
            "price": float(product.selling_price),
            "quantity": qty_requested,
            "image": img.image_store_path if img else None
        }

    session["cart"] = cart
    session.modified = True # Ensure the session saves the update
    flash("Product added to cart!", "success")
    return redirect(url_for("user.cart"))
# ======================================================
# CART
# ======================================================
@user_bp.route("/cart")
def cart():
    cart = session.get("cart", {})
    total = sum(item["price"] * item["quantity"] for item in cart.values())

    return render_template("user/cart.html", cart=cart, total=total)

# =============================
# INCREASE QUANTITY
# =============================
@user_bp.route("/cart/increase/<product_id>")
def increase_qty(product_id):
    cart = session.get("cart", {})
    if product_id in cart:
        cart[product_id]["quantity"] += 1
    session["cart"] = cart
    return redirect(url_for("user.cart"))


# =============================
# DECREASE QUANTITY
# =============================
@user_bp.route("/cart/decrease/<product_id>")
def decrease_qty(product_id):
    cart = session.get("cart", {})
    if product_id in cart:
        if cart[product_id]["quantity"] > 1:
            cart[product_id]["quantity"] -= 1
        else:
            cart.pop(product_id)
    session["cart"] = cart
    return redirect(url_for("user.cart"))



# ======================================================
# REMOVE
# ======================================================
@user_bp.route("/remove/<product_id>")
def remove(product_id):
    cart = session.get("cart", {})
    cart.pop(product_id, None)
    session["cart"] = cart
    return redirect(url_for("user.cart"))

# =========================
# ADD ADDRESS
# =========================
@user_bp.route("/add-address", methods=["GET", "POST"])
@user_login_required
def add_address():
    if request.method == "POST":
        address = UserAddress(
            user_id=session.get("user_id"),
            delivery_name=request.form.get("delivery_name"),
            contact=request.form.get("contact"),
            email=request.form.get("email"),
            address_line1=request.form.get("address_line1"),
            address_line2=request.form.get("address_line2"),
            country=int(request.form.get("country")),  # FK
            state=int(request.form.get("state")),      # FK
            city=int(request.form.get("city")),        # FK
            added_on=datetime.utcnow(),
            status=1
        )

        db.session.add(address)
        db.session.commit()

        flash("Address added successfully", "success")
        return redirect(url_for("user.checkout"))

    countries = Country.query.filter_by(status=1).all()

    return render_template(
        "user/add_address.html",
        countries=countries
    )

# =========================
# APIs
# =========================
@user_bp.route('/api/countries')
def get_countries():
    countries = Country.query.filter_by(status=1).all()
    return jsonify([{'id': c.id, 'name': c.name} for c in countries])

@user_bp.route('/api/states/<int:country_id>')
def get_states(country_id):
    states = State.query.filter_by(country_id=country_id, status=1).all()
    return jsonify([{'id': s.id, 'name': s.name} for s in states])

@user_bp.route('/api/cities/<int:state_id>')
def get_cities(state_id):
    cities = City.query.filter_by(state_id=state_id, status=1).all()
    return jsonify([{'id': c.id, 'name': c.name} for c in cities])


# ===============================
# CHECKOUT (UPDATED FOR RETRY LOGIC)
# ===============================
@user_bp.route("/checkout", methods=["GET", "POST"])
@user_login_required
def checkout():
    # Define user_id at the start to resolve the Pylance 'undefined' error
    user_id = session.get("user_id")
    
    # 1. Handle Retry Logic
    # If the user is coming from the "Retry" button (in order_detail.html)
    retry_order_id = request.args.get('retry_order_id')
    if retry_order_id:
        # Redirect directly to the payment route to re-process this specific order
        return redirect(url_for("payment.checkout", order_id=retry_order_id))

    # 2. Standard Checkout Logic
    cart = session.get("cart", {})
    if not cart:
        flash("Your cart is empty", "warning")
        return redirect(url_for("user.product_list"))

    # Now that user_id is defined, it is safe to use in the query
    addresses = UserAddress.query.filter_by(user_id=user_id, status=1).all()
    total = sum(item["price"] * item["quantity"] for item in cart.values())

    if request.method == "POST":
        address_id = request.form.get("address_id")
        if not address_id:
            flash("Please select delivery address", "danger")
            return redirect(url_for("user.checkout"))

        order_number = f"ORD-{uuid.uuid4().hex[:10].upper()}"
        address = UserAddress.query.get(int(address_id))

        # Create the Order
        order = Orders(
            user_id=user_id,
            order_number=order_number,
            customer_name=address.delivery_name,
            customer_email=address.email,
            customer_phone=address.contact,
            total_amount=total,
            payment_status="pending",
            order_status="payment_pending", 
            address_id=int(address_id),
            payment_gateway="STRIPE",
            created_at=datetime.utcnow(),
            status=1
        )
        db.session.add(order)
        db.session.commit() 

        # Add Order Items
        for pid, item in cart.items():
            product = Product.query.get(int(pid))
            if product:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    vendor_id=product.added_by,
                    quantity=item["quantity"],
                    price=item["price"],
                    total_price=item["price"] * item["quantity"],
                    item_status="ordered",
                    created_at=datetime.utcnow()
                )
                db.session.add(order_item)
        
        db.session.commit()
        session.pop("cart", None)
        return redirect(url_for("payment.checkout", order_id=order.id))

    return render_template("user/checkout.html", cart=cart, total=total, addresses=addresses)
# ============================
# ORDER SUCCESS PAGE
# ============================
@user_bp.route("/order-success/<int:order_id>")
def order_success(order_id):
    order = Orders.query.get_or_404(order_id)

    # update order after payment success
    order.payment_status = "paid"
    order.order_status = "confirmed"
    db.session.commit()

    return render_template("user/order_success.html", order=order)


# ======================================================
# WISHLIST PAGE & TOGGLE
# ======================================================
@user_bp.route("/wishlist")
@user_login_required
def wishlist():
    user_id = session.get('user_id')
    # Fetch products that are in the user's wishlist
    items = db.session.query(Product, ProductImages).join(
        Wishlist, Product.id == Wishlist.product_id
    ).outerjoin(
        ProductImages, (Product.id == ProductImages.product_id) & (ProductImages.image_front_display == 1)
    ).filter(Wishlist.user_id == user_id).all()
    
    return render_template("user/wishlist.html", products=items)

@user_bp.route("/toggle-wishlist/<int:product_id>", methods=["POST"])
def toggle_wishlist(product_id):

    if "user_id" not in session:
        return jsonify({"status": "error"}), 401

    user_id = session["user_id"]

    existing = Wishlist.query.filter_by(
        user_id=user_id,
        product_id=product_id
    ).first()

    if existing:
        db.session.delete(existing)
    else:
        db.session.add(Wishlist(user_id=user_id, product_id=product_id))

    db.session.commit()

    # Detect AJAX request
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"status": "success"})

    # Otherwise redirect (wishlist remove button)
    return redirect(url_for("user.wishlist"))