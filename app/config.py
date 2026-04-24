import os
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# ========================
# STRIPE CONFIG
# ========================

STRIPE_SECRET_KEY = "YOURSECRETKEY"
STRIPE_PUBLIC_KEY = "YOURPUUBLICKEY"
STRIPE_WEBHOOK_SECRET = "WEBHOOKKEY"

class Config:
    SECRET_KEY = "super-secret-key"
    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://root:YOURPASS@localhost/ecommerce_ai"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = "vendor-secret-key"
    JWT_SECRET_KEY = "jwt-secret-key"

    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = "ecommerce.fashion.ai@gmail.com"
    MAIL_PASSWORD = "APPPASSWORD"

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/uploads/vendor_docs")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB
    


