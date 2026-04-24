from flask import Blueprint

user_bp = Blueprint("user", __name__, url_prefix="/user")

from app.user import routes, auth_routes
from app.user.orders import user_orders_bp
