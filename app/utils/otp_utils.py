import random
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db
from app.models import OTPVerification

def generate_and_store_otp(email):
    otp = str(random.randint(100000, 999999))
    hashed_otp = generate_password_hash(otp)

    # delete old OTPs
    OTPVerification.query.filter_by(email=email).delete()

    record = OTPVerification(
        email=email,
        otp=hashed_otp,
        expiry_time=datetime.utcnow() + timedelta(minutes=5),
        verified=False
    )

    db.session.add(record)
    db.session.commit()

    return otp  # plain OTP ONLY for email


def verify_otp(email, entered_otp):
    record = OTPVerification.query.filter_by(email=email, verified=False).first()

    if not record:
        return False, "OTP not found"

    if record.expiry_time < datetime.utcnow():
        return False, "OTP expired"

    if not check_password_hash(record.otp, entered_otp):
        return False, "Invalid OTP"

    record.verified = True
    db.session.commit()
    return True, "OTP verified"
