
import secrets
import hashlib

from datetime import timedelta
from django.utils import timezone

from .models import CustomerActivation


def generate_customer_activation_token(customer):
    # Generate a cryptographically secure random token
    raw_token = secrets.token_urlsafe(32)

    # Store only its SHA-256 hash
    token_hash = hashlib.sha256(
        raw_token.encode()
    ).hexdigest()

    # Invalidate previous unused activation tokens
    CustomerActivation.objects.filter(
        customer=customer,
        is_used=False
    ).update(is_used=True)

    # Store the new token hash with 24-hour expiry
    CustomerActivation.objects.create(
        customer=customer,
        token_hash=token_hash,
        expires_at=timezone.now() + timedelta(hours=24)
    )

    # Return raw token only for sending through email
    return raw_token



from django.core.mail import send_mail
from django.conf import settings


def send_customer_activation_email(customer, raw_token):
    activation_link = (
        f"{settings.FRONTEND_URL}/activate-account/{raw_token}"
    )

    subject = "Activate Your CargoFlow Customer Account"

    message = f"""
Hello {customer.full_name},

Your CargoFlow customer account has been created.

Please click the link below to activate your account and create your password:

{activation_link}

This link expires in 24 hours and can only be used once.

If you did not expect this email, please contact CargoFlow support.

Regards,
CargoFlow Logistics Team
"""

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[customer.user.email],
        fail_silently=False,
    )
