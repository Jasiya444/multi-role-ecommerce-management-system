from flask import Flask
from app.config import Config
from app.extensions import db
from app.vendor.routes import vendor_bp
from app.admin.routes import admin_bp
from app.payment.routes import payment_bp
from app.webhook.routes import webhook_bp
from app.user import user_bp   # ✅ IMPORTANT
from app.user.orders import user_orders_bp
from app.delivery import delivery_bp
from app.admin.delivery_assign import admin_delivery_bp



def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    app.register_blueprint(vendor_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_bp, url_prefix="/user")
    app.register_blueprint(payment_bp, url_prefix="/payment")
    app.register_blueprint(webhook_bp)
    from app.user.orders import user_orders_bp
    app.register_blueprint(user_orders_bp)
    app.register_blueprint(delivery_bp)
    app.register_blueprint(admin_delivery_bp)
    return app
