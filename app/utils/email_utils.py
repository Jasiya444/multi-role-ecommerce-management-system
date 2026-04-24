import smtplib
from email.message import EmailMessage

def send_otp_email(to_email, otp):
    msg = EmailMessage()
    msg["Subject"] = f"{otp} is your Verification Code"
    msg["From"] = "ecommerce.fashion.ai@gmail.com"
    msg["To"] = to_email

    # Plain text version (fallback)
    msg.set_content(f"Your OTP for Vendor Login is {otp}. It is valid for 5 minutes.")

    # Professional HTML version
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <body style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #333; line-height: 1.6;">
        <div style="max-width: 600px; margin: 0 auto; border: 1px solid #e1e4e8; border-radius: 10px; overflow: hidden;">
            <div style="background-color: #0f172a; padding: 20px; text-align: center; color: white;">
                <h1 style="margin: 0; font-size: 24px;">Vendor Dashboard</h1>
            </div>
            <div style="padding: 30px; background-color: #ffffff;">
                <p style="font-size: 16px;">Hello,</p>
                <p style="font-size: 16px;">We received a request to access your Vendor account. Use the verification code below to complete your login:</p>
                
                <div style="text-align: center; margin: 30px 0;">
                    <span style="font-size: 32px; font-weight: bold; letter-spacing: 5px; color: #3b82f6; border: 2px dashed #3b82f6; padding: 10px 20px; border-radius: 5px;">
                        {otp}
                    </span>
                </div>
                
                <p style="font-size: 14px; color: #666;">This code is valid for <strong>5 minutes</strong>. If you did not request this code, please ignore this email or contact support.</p>
            </div>
            <div style="background-color: #f8fafc; padding: 15px; text-align: center; font-size: 12px; color: #94a3b8;">
                &copy; 2026 Ecommerce Fashion AI. All rights reserved.<br>
                Secure Vendor Portal
            </div>
        </div>
    </body>
    </html>
    """
    msg.add_alternative(html_content, subtype='html')

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            # Note: Ensure you use an 'App Password' from Google, not your regular password
            smtp.login("ecommerce.fashion.ai@gmail.com", "ifufcxrwrwwfwwkv")
            smtp.send_message(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

