import os
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# ========================
# STRIPE CONFIG
# ========================

STRIPE_SECRET_KEY = "sk_test_51Sybg77ze0FVGM3piMACat81v1FJaSoyOTPVqoK4ZVKaV57eRRWJvISmXr1Zc3yjFpQ8efTlVjxclS4sYgxN1Zv700abXfXuSH"
STRIPE_PUBLIC_KEY = "pk_test_51Sybg77ze0FVGM3pGXMOOfeg5XsLdu2MquYkTgRyriHWFNnuxOgGyE5PBXq6bWQO9uadFwsOuKuy6eSrktwdjBBN00Rm9E2NxQ"
STRIPE_WEBHOOK_SECRET = "whsec_86738cd63241cc8e149f21f54522115fa64dab9a7f5b47b29a4c33a7d2bb26df"

class Config:
    SECRET_KEY = "super-secret-key"
    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://root:J%40siya123@localhost/ecommerce_ai"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = "vendor-secret-key"
    JWT_SECRET_KEY = "jwt-secret-key"

    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = "ecommerce.fashion.ai@gmail.com"
    MAIL_PASSWORD = "ifufcxrwrwwfwwkv"

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/uploads/vendor_docs")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB
    


