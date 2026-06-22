"""Email functions for the payments app.

All payment-related email sending logic lives here, keeping views
focused on HTTP request/response handling.

Uses async for non-blocking email delivery — the view doesn't wait
for the SMTP connection to complete before responding to the user.
"""
from asgiref.sync import sync_to_async
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


async def send_payment_receipt(user, payment, site_url):
    """Send a payment receipt email asynchronously.

    Async design:
    - Template rendering (render_to_string) works natively in async context.
    - msg.send() is wrapped in sync_to_async because it opens a blocking
      SMTP connection — this prevents it from blocking the event loop.

    Args:
        user: The user who made the payment.
        payment: The Payment model instance.
        site_url: Absolute URL to the polls page (built by the view).
    """
    context = {
        "payment": payment,
        "site_url": site_url,
    }

    text_content = render_to_string(
        "payments/emails/payment_receipt.txt", context
    )
    html_content = render_to_string(
        "payments/emails/payment_receipt.html", context
    )

    msg = EmailMultiAlternatives(
        subject=f"Payment Receipt — {payment.get_plan_display()}",
        body=text_content,
        from_email=None,  # uses DEFAULT_FROM_EMAIL from settings
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")

    # send() opens a blocking SMTP connection — run it off the event loop
    await sync_to_async(msg.send)()
